#!/usr/bin/env python3
"""Local read-only JSON data service for the new Wetsverkenner."""
import itertools
from collections import OrderedDict
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
from urllib.parse import parse_qs, unquote, urlsplit
from migration_store import Reader, safe, digest
from read_analysis import native_collection
import central_selection as central
import flow_service
import detail_service
import model_service
import event_service
import event_assessments
import change_overview
import decision_case
import motivation
from load_progress import RegistryProgress

DATA = Path(os.environ.get('WETSANALYSE_ROOT', '/data'))
LOCK = threading.Lock()
READERS = {}
COLLECTION_CACHE = OrderedDict()
CENTRAL_CACHE = OrderedDict()
FLOW_CACHE = OrderedDict()
EVENT_CACHE = OrderedDict()
LOAD_PROGRESS = RegistryProgress()



def get_catalog(root):
    path=root/'registry/catalogus.json'
    return json.loads((path if path.exists() else root/'catalogus.json').read_bytes())


def filter_graph(root, entry, folder, manifest, analysis):
    key = (str(root), entry['sha256'])
    with LOCK:
        if key in CENTRAL_CACHE:
            CENTRAL_CACHE.move_to_end(key)
            return CENTRAL_CACHE[key]
        report=lambda percent,label:LOAD_PROGRESS.update(key,percent,label)
        report(0,'Gedeelde gegevensregistraties laden')
        if manifest['schema_version'] in ('3.0','4.0'):
            elements = native_collection(folder, manifest, 'elements')
            relations = native_collection(folder, manifest, 'relations')
            sources = native_collection(folder, manifest, 'sources')
            claims = native_collection(folder, manifest, 'claims')
            metadata = {**analysis,'scope':{**analysis['scope'],'laws':[{'id':d['id'],'title':d['title'],'version_date':d['version_date'],'source_status':d['validity_status']} for d in json.loads((folder/'bronnen.json').read_bytes())['documents']]}}
            profile, models = None, []
        else:
            if str(root) not in READERS or READERS[str(root)] is None:
                READERS[str(root)] = Reader(root,progress=lambda done,total:report(50*done/max(1,total),'Gedeelde gegevensregistraties laden'))
            report(50,'Bron- en actorregistraties lezen')
            reader = READERS[str(root)]
            metadata = reader.obj(analysis['metadata'])
            elements = reader.records(analysis['collections']['elements'])
            relations = list(reader.records(analysis['collections']['relations']))
            report(55,'Bronregistraties lezen')
            sources = list(reader.records(analysis['collections']['sources']))
            report(60,'Bewijs en bestuurscontext lezen')
            claims = central.projected_records(reader,analysis['collections']['claims'],{'id','subject_id','source_refs','status'})
            target = manifest['origin']['folder'] + '/Organisatiecontext.json'
            candidates = [r for r in reader.records(analysis['registers'])
                          if r['path'] == target and not r.get('archival_input')]
            if len(candidates) > 1:
                raise ValueError('Ambigue organisatiecontextregistratie')
            profile = None
            if candidates:
                recipe = candidates[0]['file']
                if recipe.get('encoding') != 'shared-json-v1':
                    raise ValueError('Organisatiecontext is geen geregistreerde JSON')
                profile = reader.pool.decode(recipe['root'])
            model_index = json.loads((folder/'modellen.json').read_bytes())
            def models_iter():
                for model in model_index['models']:
                    meta = reader.obj(model['metadata'])
                    if meta.get('notation') == 'ArchiMate':
                        def records(name, model=model):
                            descriptor = model['collections'].get(name)
                            return (central.projected_records(reader,descriptor,{'id','subject_id','source_refs','status'}) if name == 'decisions' else reader.records(descriptor)) if descriptor else iter(())
                        yield meta, records
            models = models_iter()
        report(70,'Actoren, modellen en bestuurscontext controleren')
        graph = central.build_graph(elements, relations, sources, claims, models, profile, manifest)
        graph['reading_models'] = metadata.get('reading_models')
        graph['scope'] = {key: metadata.get('scope', {}).get(key) for key in ('title', 'organization', 'exclusions')}
        report(90,'Bron- en begripskoppelingen controleren')
        laws = metadata.get('scope', {}).get('laws', [])
        graph['law_labels'] = {law['id']: law.get('title', law['id']) for law in laws}
        graph['known_laws'] = {law['id'] for law in laws}
        graph['concept_sources'], graph['concept_links'] = {}, {}
        if manifest['schema_version'] == '3.1':
            registers = list(reader.records(analysis['registers']))
            for concept_register in analysis.get('concept_registers', []):
                descriptor = concept_register['collections'].get('sources')
                for row in reader.records(descriptor) if descriptor else []:
                    if row.get('canonical_source_ref') not in graph['sources']:
                        raise ValueError('Begripsbron ontbreekt in eigen analysestand')
                    graph['concept_sources'][row['id']] = row.get('law_id')
                target = str(Path(concept_register['path']).with_name('Elementkoppelingen.json'))
                matches = [r for r in registers if r['path'] == target and not r.get('archival_input')]
                if len(matches) > 1:
                    raise ValueError('Ambigue begripskoppelingen')
                if not matches:
                    continue
                links = reader.pool.decode(matches[0]['file']['root'])
                concept_file = next(r for r in registers if r['path'] == concept_register['path'])
                if (links.get('analysis_sha256') != manifest['origin']['analysis_sha256']
                    or links.get('concepts_sha256') != concept_file['file']['sha256']):
                    raise ValueError('Begripskoppelingen horen niet bij deze exacte stand')
                for model_path, sha in links.get('model_hashes', {}).items():
                    if not any(m['path'] == model_path and m['original_sha256'] == sha for m in model_index['models']):
                        raise ValueError('Modelbinding van begripskoppeling wijkt af')
                for link in links['links']:
                    target_ref = link['target']
                    target_id = target_ref['id'] if target_ref['type'] == 'analysis_element' else graph['aliases'].get((target_ref['model_id'],target_ref['id']))
                    if target_id not in graph['elements']:
                        raise ValueError('Begripskoppeling mist eigen geregistreerd doel')
                    graph['concept_links'].setdefault(link['concept_uri'],set()).add(target_id)

        report(95,'Selectieopties voorbereiden')
        value = (graph, central.options(graph, laws, manifest))
        if manifest['schema_version'] in ('3.0','4.0'):
            for dimension in ('instruments','contexts'):value[1]['defaults'][dimension]={'mode':'all','ids':[]}
        CENTRAL_CACHE[key] = value
        while len(CENTRAL_CACHE) > 2:
            CENTRAL_CACHE.popitem(last=False)
        report(100,'Registraties geladen')
        return value


def query_records(root, stand, collection, offset, limit, filters=None):
    filters = dict(filters or {})
    if collection == 'summary':
        return query_records(root, stand, 'elements', 0, 1, {**filters, '_summary': True})
    c = get_catalog(root)
    entry = next((e for e in c['analyses'] if e['stand_id'] == stand), None)
    if entry is None:
        raise LookupError('Onbekende analysestand')
    path = safe(root, entry['path'])
    if digest(path.read_bytes()) != entry['sha256']:
        raise ValueError('Catalogushash wijkt af')
    manifest = json.loads(path.read_bytes())
    if manifest.get('schema_version') not in ('3.0', '3.1','4.0'):
        raise ValueError('Niet-ondersteund JSON-contract')
    if manifest['stand_id'] != stand or manifest['revision'] != entry.get('revision', manifest['revision']):
        raise ValueError('Stand of revisie wijkt af')
    if manifest['schema_version'] == '3.1' and manifest.get('profile') != 'legacy-preserving-v1':
        raise ValueError('Niet-ondersteund migratieprofiel')
    if collection == 'load-progress':
        key=(str(root),entry['sha256'])
        return {'stand_id':stand,'revision':manifest['revision'],**LOAD_PROGRESS.snapshot(key,key in CENTRAL_CACHE)}
    for name in ('analyse.json', 'bronnen.json', 'documenten.json', 'modellen.json'):
        payload = path.parent / name
        if payload.is_symlink() or digest(payload.read_bytes()) != manifest['files'][name]:
            raise ValueError('Payloadhash wijkt af: ' + name)
        metadata = json.loads(payload.read_bytes())
        for field in ('schema_version', 'analysis_id', 'stand_id', 'revision'):
            if metadata.get(field) != manifest[field]:
                raise ValueError('Payloadidentiteit wijkt af: ' + name)
    if collection == 'date-changes':
        return change_overview.load(root, entry, c)
    if collection == 'decision-case':
        return decision_case.load(root, entry, c)
    if collection == 'motivation':
        return motivation.load(root, entry, c)
    if collection == 'manifest':
        return manifest
    ap = path.parent / 'analyse.json'
    if digest(ap.read_bytes()) != manifest['files']['analyse.json']:
        raise ValueError('Analyse-inganghash wijkt af')
    a = json.loads(ap.read_bytes())
    if collection in ('model-views','model-records'):
        if manifest['schema_version']=='4.0':
            import native_models
            identity=filters.get('id')
            if collection=='model-records':value=native_models.record(path.parent,manifest,identity,a)
            elif identity:value=native_models.frame(path.parent,manifest,identity)
            else:
                rows=[r for r in native_models.catalog(path.parent,manifest)['views'] if (not filters.get('kind') or r['notation']==filters['kind']) and (not filters.get('subject') or r['model_path']==filters['subject'])]
                return page_records(rows,stand,collection,offset,limit,{k:v for k,v in filters.items() if k=='q'})
            return {'stand_id':stand,'collection':collection,'total':1,'records':[value],'offset':0,'limit':1}
        if manifest['schema_version']!='3.1':raise ValueError('Oorspronkelijke modelscènes vereisen profiel 3.1')
        identity=filters.get('id');index,_=model_service.catalog(root,manifest);model_service.check_manifest(index,path.read_bytes())
        if collection=='model-views' and not identity:
            rows=[v for v in index['views'] if (not filters.get('kind') or v['notation']==filters['kind']) and (not filters.get('subject') or v['model_path']==filters['subject'])]
            return page_records(rows,stand,collection,offset,limit,{k:v for k,v in filters.items() if k in ('q',)})
        graph,_=filter_graph(root,entry,path.parent,manifest,a)
        with LOCK:
            reader=READERS[str(root)]
            value=model_service.frame(root,path.parent,reader,manifest,graph,identity) if collection=='model-views' else model_service.record(path.parent,reader,a,manifest,graph,identity)
        return {'stand_id':stand,'collection':collection,'total':1,'records':[value],'offset':0,'limit':1}
    selection_raw = filters.pop('selection', None)
    if collection == 'filter-options' or selection_raw:
        selection = central.normalize(json.loads(selection_raw), stand, manifest['revision']) if selection_raw else None
        graph, choices = filter_graph(root, entry, path.parent, manifest, a)
        if collection == 'filter-options':
            return choices
        allowed, unknown = central.allowed_ids(graph, selection)
        filters = {**filters, '_allowed': allowed, '_central_collection': collection,
                   '_selection': selection, '_unknown': unknown, '_graph': graph}
    if collection == 'reading-models':
        graph, _ = filter_graph(root, entry, path.parent, manifest, a)
        publication, publication_hash = event_assessments.binding(root, entry['sha256'])
        review = event_assessments.load(root, publication, c) if publication else None
        key = (str(root), entry['sha256'], publication_hash)
        with LOCK:
            if key not in EVENT_CACHE:
                if manifest['schema_version'] == '3.1':
                    EVENT_CACHE[key] = event_service.load(READERS[str(root)], a, manifest, graph)
                else:
                    EVENT_CACHE[key] = event_service.load_native(path.parent, a, manifest, graph)
                if publication:
                    # Do not cache an unassessed packet if review verification fails.
                    original_packet = EVENT_CACHE.pop(key)
                    EVENT_CACHE[key] = event_assessments.apply(original_packet, review, manifest, entry['sha256'])
                while len(EVENT_CACHE) > 2:
                    EVENT_CACHE.popitem(last=False)
            EVENT_CACHE.move_to_end(key)
            data = event_service.project(EVENT_CACHE[key], filters.get('_allowed'), filters.get('_unknown'))
        return {'stand_id': stand, 'revision': manifest['revision'], 'analysis_id': manifest['analysis_id'],
                'reference_date': manifest['reference_date'], **data}
    if collection == 'details':
        identity=filters.get('id')
        if not identity:raise ValueError('Detail-ID vereist')
        graph,_=filter_graph(root,entry,path.parent,manifest,a)
        with LOCK:
            return detail_service.load(READERS.get(str(root)),path.parent,a,manifest,graph,identity,filters.get('kind','elements'))
    if collection in flow_service.COLLECTIONS or collection == 'flow-overview':
        if manifest['schema_version']=='4.0':
            import native_flows
            return native_flows.query(path.parent,manifest,a,collection,offset,limit,filters)
        if manifest['schema_version'] != '3.1':
            raise ValueError('Deze aanvullende rapportlezer vereist migratieprofiel 3.1')
        graph, choices = filter_graph(root, entry, path.parent, manifest, a)
        key = (str(root),entry['sha256'])
        with LOCK:
            if key not in FLOW_CACHE:
                try:
                    FLOW_CACHE[key] = flow_service.load(READERS[str(root)],path.parent,a,manifest,graph)
                except ValueError as exc:
                    FLOW_CACHE[key] = flow_service.blocked(READERS[str(root)],path.parent,a,manifest,exc)
                while len(FLOW_CACHE) > 2:
                    FLOW_CACHE.popitem(last=False)
            FLOW_CACHE.move_to_end(key)
            data = FLOW_CACHE[key]
        selected = flow_service.projection(data,graph,filters.get('_selection'),filters.get('_allowed',set()))
        if collection == 'flow-overview':
            return flow_service.describe(data,selected,manifest)
        category = flow_service.COLLECTIONS[collection]
        rows = [data['original_report']] if category=='archive_records' and data.get('original_report') else selected.get(category,[])
        route_id=filters.pop('route',None)
        if route_id:
            if collection!='flows':raise ValueError('Leesroute is uitsluitend een stroomselectie')
            original_route=next((r for r in data['routes'] if r['id']==route_id),None)
            if original_route is None:raise ValueError('Leesroute ontbreekt in deze stand')
            rows=[r for r in rows if r['id'] in original_route['flow_ids']]
        result = page_records(rows,stand,collection,offset,limit,filters)
        model_index = json.loads((path.parent/'modellen.json').read_bytes())
        with LOCK:
            reader = READERS[str(root)]
            model_paths = {}
            for model in model_index['models']:
                meta = reader.obj(model['metadata'])
                if 'model_id' in meta:model_paths[meta['model_id']] = model['path']
        result['records'] = [flow_service.enrich(row,category,data,graph,model_paths) for row in result['records']]
        result['available'] = data['available']
        result['reason'] = data.get('reason')
        result['unfiltered_total'] = 1 if category=='archive_records' and data.get('original_report') else len(data.get(category,[]))
        result['routes'] = selected['routes'] if collection == 'flows' else []
        return result
    if manifest['schema_version'] in ('3.0','4.0'):
        native=native_collection(path.parent,manifest,collection)
        if collection=='models' and manifest['schema_version']=='4.0' and not filters.get('id'):
            native=[{'id':m['id'],'name':m['name'],'notation':m['notation'],'metadata':{'notation':m['notation']},'counts':{k:len(m[k]) for k in ('elements','relations','views')}} for m in native]
        return {'stand_id':stand,'collection':collection,'offset':offset,'limit':limit,
                'total':len(native),'records':native[offset:offset+limit]} if not filters else page_records(native, stand, collection, offset, limit, filters)
    if collection in a['collections']:
        descriptors = [a['collections'][collection]]
    elif collection == 'concepts':
        descriptors = [r['collections']['concepts'] for r in a['concept_registers'] if 'concepts' in r['collections']]
    elif collection in ('documents', 'models'):
        name = 'documenten.json' if collection == 'documents' else 'modellen.json'
        payload = path.parent / name
        if digest(payload.read_bytes()) != manifest['files'][name]:
            raise ValueError('Payloadhash wijkt af')
        extra = json.loads(payload.read_bytes())
        if collection == 'documents':
            descriptors = [extra['texts']]
        else:
            rows = [{'id': m['path'], 'path': m['path'], 'name': m['path'].split('/Modellen/')[-1],
                     'original_sha256': m['original_sha256'],
                     'counts': {k: v['count'] for k, v in m['collections'].items()}} for m in extra['models']]
            if filters.get('id'):
                selected = next((m for m in extra['models'] if m['path'] == filters['id']), None)
                if selected:
                    with LOCK:
                        if str(root) not in READERS or READERS[str(root)] is None:
                            READERS[str(root)] = Reader(root)
                        reader = READERS[str(root)]
                        row = next(r for r in rows if r['id'] == filters['id'])
                        row['metadata'] = reader.obj(selected['metadata'])
                        for key in ('elements', 'relations', 'views'):
                            if key in selected['collections']:
                                row[key] = list(reader.records(selected['collections'][key]))
            return page_records(rows, stand, collection, offset, limit, filters)
    elif collection == 'registers':
        descriptors = [a['registers']]
    else:
        raise LookupError('Onbekende collectie')
    # One shared reader avoids reloading the global index for every page.
    # Serialise access to its bounded package cache.
    with LOCK:
        reader = READERS.setdefault(str(root), None)
        if reader is None:
            reader = READERS[str(root)] = Reader(root)
        cache_key = (str(root), entry['sha256'], collection)
        rows = COLLECTION_CACHE.get(cache_key)
        if rows is not None:
            COLLECTION_CACHE.move_to_end(cache_key)
        else:
            rows = itertools.chain.from_iterable(reader.records(d) for d in descriptors)
            if collection in ('elements', 'concepts', 'relations', 'sources', 'issues', 'coverage'):
                rows = list(rows)
                COLLECTION_CACHE[cache_key] = rows
                while len(COLLECTION_CACHE) > 6:
                    COLLECTION_CACHE.popitem(last=False)
        if filters:
            return page_records(rows, stand, collection, offset, limit, filters)
        page = list(itertools.islice(rows, offset, offset + limit))
    return {'stand_id': stand, 'collection': collection, 'offset': offset,
            'limit': limit, 'total': sum(d['count'] for d in descriptors), 'records': page}


def time_and_exceptions(row):
    """Project authored temporal fields without interpreting narrative text."""
    properties = row.get('properties') or {}
    fields = {
        'deadlines': ('deadlines', 'deadline', 'temporal_scope'),
        'exceptions': ('exceptions',),
    }
    result = {}
    for group, keys in fields.items():
        values = []
        for key in keys:
            value = properties.get(key)
            if value and value not in values:
                values.append(value)
        if values:
            result[group] = values
    return result


def page_records(rows, stand, collection, offset, limit, filters):
    """Filter within the selected stand only; never join records by name."""
    def central_match(r):
        if '_allowed' not in filters:
            return True
        allowed, collection = filters['_allowed'], filters['_central_collection']
        selection, graph = filters['_selection'], filters['_graph']
        if collection == 'elements':
            return r.get('id') in allowed
        if collection == 'relations':
            return r.get('source_id') in allowed and r.get('target_id') in allowed
        if collection == 'claims':
            subject = r.get('subject_id')
            if subject in allowed:
                return True
            relation = graph['relation_index'].get(subject)
            return bool(relation and relation['source_id'] in allowed and relation['target_id'] in allowed)
        if collection == 'sources':
            return selection['instruments']['mode'] == 'all' or r.get('law_id') in selection['instruments']['ids']
        if collection == 'concepts':
            instruments = selection['instruments']
            source_ok = instruments['mode'] == 'all' or any(graph.get('concept_sources',{}).get(ref,graph['sources'].get(ref)) in instruments['ids'] for ref in r.get('source_refs', []))
            context_ok = (selection['actors']['mode'] == selection['contexts']['mode'] == 'all'
                          or bool((set(r.get('analysis_element_refs', [])) | graph.get('concept_links',{}).get(r.get('uri'),set())) & allowed))
            return source_ok and context_ok
        return True  # Original documents, models and analysis-wide findings are not record projections.
    def matches(r):
        if collection == 'elements' and filters.get('route') == 'terms' and not time_and_exceptions(r):
            return False
        if not central_match(r):
            return False
        if filters.get('id') and str(r.get('id', r.get('uri', r.get('path', '')))) != filters['id']:
            return False
        if filters.get('kinds') and r.get('kind') not in filters['kinds'].split(','):
            return False
        if filters.get('basis') and r.get('basis') != filters['basis']:
            return False
        if filters.get('kind') and r.get('kind') != filters['kind']:
            return False
        subject = filters.get('subject')
        if subject and subject not in (r.get('subject_id'), r.get('source_id'), r.get('target_id')):
            return False
        q = filters.get('q', '').casefold()
        return not q or q in json.dumps(r, ensure_ascii=False).casefold()
    page, total, kinds, bases = [], 0, {}, {}
    for row in rows:
        if matches(row):
            if filters.get('_summary'):
                kind, basis = row.get('kind', 'unknown'), row.get('basis', 'unknown')
                kinds[kind] = kinds.get(kind, 0) + 1
                bases[basis] = bases.get(basis, 0) + 1
            if offset <= total < offset + limit:
                page.append({**row, 'reading_terms': time_and_exceptions(row)}
                            if collection == 'elements' and filters.get('route') == 'terms' else row)
            total += 1
    result = {'stand_id': stand, 'collection': 'summary', 'total': total, 'kinds': kinds, 'bases': bases} if filters.get('_summary') else {
        'stand_id': stand, 'collection': collection, 'offset': offset, 'limit': limit, 'total': total, 'records': page}
    if filters.get('_summary') and '_graph' in filters:
        result['scope'] = filters['_graph']['scope']
    if '_selection' in filters:
        result['selection'] = filters['_selection']
        result['unavailable_choices'] = filters['_unknown']
    return result


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        raw = json.dumps(value, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        route = urlsplit(self.path)
        try:
            if route.path == '/health':
                c = get_catalog(DATA)
                return self.send_json(200, {'status': 'ok', 'analyses': len(c['analyses']),
                                            'readonly': True, 'frontend_available': False})
            if route.path == '/':
                return self.send_json(200, {'name': 'Wetsanalyse', 'service': 'JSON-gegevensinvoer voor Wetsverkenner',
                    'frontend_available': False, 'readonly': True,
                    'routes': ['/health', '/api/analyses', '/api/analyses/{stand_id}/{collection}?offset=0&limit=20']})
            if route.path == '/api/analyses':
                return self.send_json(200, get_catalog(DATA))
            parts = [unquote(x) for x in route.path.split('/') if x]
            if len(parts) == 4 and parts[:2] == ['api', 'analyses']:
                q = parse_qs(route.query)
                offset, limit = int(q.get('offset', ['0'])[0]), int(q.get('limit', ['20'])[0])
                if offset < 0 or not 1 <= limit <= 100:
                    raise ValueError('Gebruik offset >= 0 en limit tussen 1 en 100')
                return self.send_json(200, query_records(DATA, parts[2], parts[3], offset, limit, {k: q[k][0] for k in ('q', 'kind', 'kinds', 'basis', 'id', 'subject', 'selection', 'route') if k in q and q[k][0]}))
            self.send_json(404, {'error': 'Onbekende route'})
        except LookupError as exc:
            self.send_json(404, {'error': str(exc)})
        except ValueError as exc:
            self.send_json(400, {'error': str(exc)})
        except (OSError, KeyError) as exc:
            self.log_error('Invoer niet beschikbaar: %s', type(exc).__name__)
            self.send_json(503, {'error': 'De geselecteerde JSON-invoer is niet beschikbaar.'})


if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
