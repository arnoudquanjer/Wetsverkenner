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

DATA = Path(os.environ.get('WETSANALYSE_ROOT', '/data'))
LOCK = threading.Lock()
READERS = {}
COLLECTION_CACHE = OrderedDict()



def get_catalog(root):
    return json.loads((root / 'catalogus.json').read_bytes())


def query_records(root, stand, collection, offset, limit, filters=None):
    filters = filters or {}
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
    if manifest.get('schema_version') not in ('3.0', '3.1'):
        raise ValueError('Niet-ondersteund JSON-contract')
    if manifest['stand_id'] != stand or manifest['revision'] != entry.get('revision', manifest['revision']):
        raise ValueError('Stand of revisie wijkt af')
    if manifest['schema_version'] == '3.1' and manifest.get('profile') != 'legacy-preserving-v1':
        raise ValueError('Niet-ondersteund migratieprofiel')
    for name in ('analyse.json', 'bronnen.json', 'documenten.json', 'modellen.json'):
        payload = path.parent / name
        if payload.is_symlink() or digest(payload.read_bytes()) != manifest['files'][name]:
            raise ValueError('Payloadhash wijkt af: ' + name)
        metadata = json.loads(payload.read_bytes())
        for field in ('schema_version', 'analysis_id', 'stand_id', 'revision'):
            if metadata.get(field) != manifest[field]:
                raise ValueError('Payloadidentiteit wijkt af: ' + name)
    if collection == 'manifest':
        return manifest
    ap = path.parent / 'analyse.json'
    if digest(ap.read_bytes()) != manifest['files']['analyse.json']:
        raise ValueError('Analyse-inganghash wijkt af')
    a = json.loads(ap.read_bytes())
    if manifest['schema_version']=='3.0':
        native=native_collection(path.parent,manifest,collection)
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


def page_records(rows, stand, collection, offset, limit, filters):
    """Filter within the selected stand only; never join records by name."""
    def matches(r):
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
                page.append(row)
            total += 1
    if filters.get('_summary'):
        return {'stand_id': stand, 'collection': 'summary', 'total': total, 'kinds': kinds, 'bases': bases}
    return {'stand_id': stand, 'collection': collection, 'offset': offset,
            'limit': limit, 'total': total, 'records': page}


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
                return self.send_json(200, query_records(DATA, parts[2], parts[3], offset, limit, {k: q[k][0] for k in ('q', 'kind', 'kinds', 'basis', 'id', 'subject') if k in q and q[k][0]}))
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
