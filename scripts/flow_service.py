"""Read existing flow reports from the selected JSON archive, using explicit profiles."""
import copy
import json
from pathlib import Path
from flow_readers.archive import Archive, source_identity
from flow_readers import data_flows as reader_module
from flow_readers import citation_review, revalidation, report_citations
from migration_store import digest

GROUPS = ('flows','species','operations','restrictions','issues','relations')
COLLECTIONS = {'flows':'flows','flow-species':'species','flow-operations':'operations',
 'flow-restrictions':'restrictions','flow-issues':'issues','flow-relations':'relations',
 'standards':'standards','flow-sources':'flow_sources','flow-archive':'archive_records'}


def publication_entry(manifest):
    p=Path(__file__).with_name('flow_publications.json')
    return (json.loads(p.read_text()) if p.exists() else {}).get(manifest['analysis_id']+'@'+manifest['stand_id'])


def configured_report(archive, manifest):
    settings = archive.files.get('Werkstandinstellingen.json')
    config = json.loads(archive.bytes('Werkstandinstellingen.json')).get('gegevensstromen') if settings else None
    if config is not None:
        return config, 'preserved-workspace-settings'
    entry = publication_entry(manifest)
    if entry is None:
        return None, 'not-configured'
    if entry['analysis_sha256'] != manifest['origin']['analysis_sha256']:
        raise ValueError('Gegevensstromenpublicatie hoort bij een andere analyse')
    if 'config_path' in entry:
        raw = archive.bytes(entry['config_path'])
        if source_identity(raw) != entry['config_sha256']:
            raise ValueError('Bestaande gegevensstromenconfiguratie gewijzigd')
        return json.loads(raw), 'explicit-preserved-report-configuration'
    config = entry['config']
    raw = archive.bytes(config['report'])
    if source_identity(raw) != entry['report_sha256']:
        raise ValueError('Expliciet geselecteerd gegevensstromenregister gewijzigd')
    return config, 'explicit-existing-json-profile'


def load(reader, folder, analysis, manifest, graph):
    documents = json.loads((folder/'documenten.json').read_bytes())
    files = list(reader.records(documents['files']))
    archive = Archive(reader,files)
    config, origin = configured_report(archive,manifest)
    if config is None:
        return {'available':False,'reason':'Geen expliciete gegevensstromenconfiguratie in deze stand.',
                **{g:[] for g in GROUPS},'standards':[],'routes':[],'source_targets':{},'flow_sources':[]}
    ap = manifest['origin']['folder']+'/analyse.json'
    if archive.files.get(ap,{}).get('sha256') != manifest['origin']['analysis_sha256']:
        raise ValueError('Gegevensstromen missen eigen analyse-identiteit')
    elements = copy.deepcopy(list(graph['elements'].values()))
    by_id = {e['id']:e for e in elements}
    index = json.loads((folder/'modellen.json').read_bytes())
    for model in index['models']:
        meta = reader.obj(model['metadata'])
        if meta.get('notation') != 'ArchiMate':continue
        mid = meta['model_id'];notes={}
        parent = str(Path(model['path']).parent)
        for name in ('Motivatie.json','Architectuurverrijking.json'):
            path = parent+'/'+name
            if path in archive.files:notes.update(json.loads(archive.bytes(path)).get('element_notes',{}))
        for e in reader.records(model['collections']['elements']):
            key=graph['aliases'].get((mid,e['id']))
            if key not in by_id:continue
            row=by_id[key]
            row.setdefault('model_type',e['model_type'])
            if row['layer']=='architectuur':row['properties']=copy.deepcopy(e.get('properties',{}))
            if not row.get('note_path'):
                path=notes.get(e['id']) or e.get('properties',{}).get('traceability')
                if isinstance(path,str) and path in archive.files:row['note_path']=path
    sources = list(reader.records(analysis['collections']['sources']))
    view = {'id':manifest['analysis_id'],'folder':manifest['origin']['folder'],
        'reference_date':manifest['reference_date'],'elements':elements,'relations':graph['relations'],
        'sources':sources,'input_hashes':{ap:manifest['origin']['analysis_sha256']}}
    binding=revalidation.prepare(archive,reader.root,publication_entry(manifest) or {},manifest)
    data, inputs = reader_module.load(archive.root(),view,config,{})
    if config.get('format') in (None, reader_module.contract.VERSION):
        metadata = reader.obj(analysis['metadata'])
        data['report_citations'] = report_citations.index_citations(
            (row for group in GROUPS for row in data[group]),
            metadata.get('scope', {}).get('laws', []), sources)
        citation_review.apply(reader.root, digest((folder/'manifest.json').read_bytes()),
                              source_identity(archive.bytes(config['report'])), data['flows'],
                              data['report_citations'], sources)
    if binding:
        data['dependency_revalidation']={k:binding[k] for k in ('profile','original_report_analysis_sha256','target_analysis_sha256','report_sha256','limits','reason')}
        data['dependency_revalidation']['verified_element_count']=len(binding['dependencies']['elements'])
    if data.get('reference_date') and data['reference_date'] != manifest['reference_date']:
        raise ValueError('Gegevensstromenrapport heeft een andere peildatum')
    for route in data['routes']:route.pop('sheets',None)
    data.pop('overall',None)
    data['standards']=copy.deepcopy(data.get('standards',[]))
    for standard in data['standards']:
        for message in standard.get('messages',[]):
            if 'stream_ids' in message and 'flow_refs' not in message:
                message['flow_refs']=list(message['stream_ids'])  # explicit register profile field, no identity guess
    data.update(available=True,report_format=config.get('format') or 'markdown-v1',config_origin=origin,
        input_verification=archive.used,
        verification_profile='migration-3.1-recorded-source-identity-v1')
    native_sources = data.get('native_report',{}).get('sources',[])
    technical = data.get('standards_register',{}).get('technical_evidence',[])
    source_rows={}
    for row in [*native_sources,*technical]:
        key=row.get('id')
        if key:
            if key in source_rows and source_rows[key] != row:raise ValueError('Ambigue rapportbronidentiteit')
            source_rows[key]=row
    for path,target in data.get('source_targets',{}).items():
        if target['kind']=='local':
            source_rows['note:'+path]={'id':'note:'+path,'name':target.get('label',path),'description':target.get('excerpt'),
                'scope_note':target.get('scope_note'),'note_path':target.get('note_path')}
    data['flow_sources']=list(source_rows.values())
    raw=archive.bytes(config['report'])
    data['original_report']={'id':'original-report','name':'Oorspronkelijk bewaard rapport',
        'description':'Bewaarde bronregistratie; geen filtering of nieuwe juridische duiding.',
        'binding_status':'dependency-revalidated' if binding else 'profile-validated','source_path':config['report'],'original_sha256':source_identity(raw),
        **({'native_record':json.loads(raw)} if config.get('format') in reader_module.contract.JSON_FORMATS else {'source_text':raw.decode('utf-8')})}
    return data


def blocked(reader, folder, analysis, manifest, error):
    """Keep a failed report visible as an unbound original, never as current facts."""
    documents=json.loads((folder/'documenten.json').read_bytes())
    archive=Archive(reader,list(reader.records(documents['files'])))
    config, origin=configured_report(archive,manifest)
    original=None
    if config and config.get('report') in archive.files:
        raw=archive.bytes(config['report'])
        if config.get('format') in reader_module.contract.JSON_FORMATS:
            original={'id':'original-report','name':'Bewaard bronrapport — koppeling aan deze stand geblokkeerd',
                'description':str(error),'binding_status':'blocked',
                'source_path':config['report'],'original_sha256':source_identity(raw),
                'native_record':json.loads(raw)}
        else:
            original={'id':'original-report','name':'Bewaard bronrapport — koppeling aan deze stand geblokkeerd',
                'description':str(error),'binding_status':'blocked',
                'source_path':config['report'],'original_sha256':source_identity(raw),'source_text':raw.decode('utf-8')}
    return {'available':False,'blocked':True,'reason':str(error),
        'report_format':config.get('format') if config else None,'config_origin':origin,
        **{g:[] for g in GROUPS},'standards':[],'routes':[],'source_targets':{},'flow_sources':[],
        'original_report':original}

def projection(data, graph, selection, allowed):
    """Original central-filter semantics: source AND actor/context, explicit links only."""
    if selection is None or not data['available']:return data
    def source_allowed(refs):
        if selection['instruments']['mode']=='all':return True
        aliases={s['id']:s.get('canonical_source_ref',s['id']) for s in data.get('native_report',{}).get('sources',[])}
        return any(graph['sources'].get(aliases.get(ref,ref)) in selection['instruments']['ids'] for ref in refs)
    unrestricted_context=selection['actors']['mode']==selection['contexts']['mode']=='all'
    linked={r['analysis_id'] for r in data['relations'] if r.get('status')=='gekoppeld' and r.get('target_id') in allowed}
    def record_allowed(row):
        native=row.get('native_record',{})
        refs=set(row.get('source_refs',[]))|set(native.get('source_refs',[]))
        import re
        for value in row.get('fields',{}).values():
            if not isinstance(value,str):continue
            for match in re.finditer(r'\[\[([^\]|]+)(?:\|[^\]]*)?\]\]',value):
                target=data.get('source_targets',{}).get(match[1],{})
                if target.get('kind')=='canonical':refs.add(target['source_id'])
        context_refs=[*native.get('norm_refs',[]),native.get('process_ref'),native.get('event_ref'),native.get('analysis_element_id')]
        citation_instruments = {citation['instrument_id'] for citation in
                                data.get('report_citations', {}).get(row['id'], [])}
        instrument_ok = source_allowed(refs) or bool(citation_instruments.intersection(selection['instruments']['ids']))
        return instrument_ok and (unrestricted_context or row['id'] in linked or any(isinstance(ref,str) and ref in allowed for ref in context_refs))
    groups={key:[row for row in data[key] if record_allowed(row)] for key in GROUPS if key!='relations'}
    visible={row['id'] for rows in groups.values() for row in rows}
    groups['relations']=[r for r in data['relations'] if r.get('status')=='gekoppeld' and r.get('analysis_id') in visible and r.get('target_id') in allowed]
    visible_flows={row['id'] for row in groups['flows']}
    legal=data.get('standards_register',{}).get('legal_evidence',[])
    standards=[]
    for standard in data.get('standards',[]):
        refs=[r['canonical_source_id'] for r in legal if r.get('key') in standard.get('legal_chain',[])]
        contexts=(unrestricted_context or any(link['standard_id']==standard['id'] and link['entity_id'] in allowed for link in data.get('standards_model_links',[]))
                  or any(set(message.get('flow_refs',[]))&visible_flows for message in standard.get('messages',[])))
        if source_allowed(refs) and contexts:standards.append(standard)
    return {**data,**groups,'standards':standards,
        'routes':[{**route,'flow_ids':[i for i in route['flow_ids'] if i in visible_flows]} for route in data['routes'] if any(i in visible_flows for i in route['flow_ids'])]}


def describe(data, selected, manifest):
    return {'stand_id':manifest['stand_id'],'revision':manifest['revision'],
        'reference_date':manifest['reference_date'],'available':data['available'],'blocked':data.get('blocked',False),'reason':data.get('reason'),'original_report_available':bool(data.get('original_report')),
        'report_format':data.get('report_format'),'config_origin':data.get('config_origin'),
        'counts':{key:len(data.get(key,[])) for key in (*GROUPS,'standards')},
        'selected_counts':{key:len(selected.get(key,[])) for key in (*GROUPS,'standards')},
        'routes':selected['routes'],'scope_text':data.get('scope_text'),
        'evidence_text':data.get('evidence_text'),'dependency_revalidation':data.get('dependency_revalidation'),'verification_profile':data.get('verification_profile')}


def enrich(row, category, data, graph, model_paths):
    """Navigation metadata is separate from unchanged native_record / source fields."""
    import re
    result={**row};references=[];sources=[];seen=set();source_aliases={}
    canonical_sources=graph['sources']
    native_sources={s['id']:s for s in data.get('native_report',{}).get('sources',[])}
    technical_sources={s['id']:s for s in data.get('flow_sources',[])}
    def source(ref, technical=False):
        native=native_sources.get(ref,{})
        canonical=native.get('canonical_source_ref',ref)
        collection='sources' if canonical in canonical_sources and (not technical or native.get('canonical_source_ref')) else 'flow-sources'
        key=canonical if collection=='sources' else ref
        if collection=='flow-sources' and ref not in technical_sources:return
        source_aliases[ref]={'id':key,'collection':collection,'label':graph['source_labels'].get(canonical) if collection=='sources' else technical_sources.get(ref,{}).get('title') or technical_sources.get(ref,{}).get('name') or ref}
        if (collection,key) in seen:return
        seen.add((collection,key));sources.append({'id':key,'collection':collection,
            'label':graph['source_labels'].get(canonical) if collection=='sources' else technical_sources[ref].get('title') or technical_sources[ref].get('name') or ref,
            'category':'canoniek bronbewijs' if collection=='sources' else 'afzonderlijk rapport-/technisch bewijs'})
    raw=row.get('native_record',{})
    for ref in list(row.get('source_refs',[]))+list(raw.get('source_refs',[])):
        source(ref,category=='standards')
    for ref in list(row.get('technical_source_refs',[]))+list(raw.get('technical_source_refs',[])):
        source(ref,True)
    for value in row.get('fields',{}).values():
        if not isinstance(value,str):continue
        for match in re.finditer(r'\[\[([^\]|]+)(?:\|[^\]]*)?\]\]',value):
            target=data.get('source_targets',{}).get(match[1],{})
            if target.get('kind')=='canonical':source(target['source_id'])
            elif target.get('kind')=='canonical_group':
                for ref in target['source_ids']:source(ref)
            elif target.get('kind')=='local':source('note:'+match[1])
    for proof in row.get('evidence',[]):
        for ref in proof.get('source_refs',[]):source(ref)
        for ref in proof.get('technical_source_refs',[]):source(ref,True)
    for evidence in raw.get('field_evidence',{}).values():
        for ref in evidence.get('source_refs',[]):source(ref)
        for ref in evidence.get('technical_source_refs',[]):source(ref,True)
    relations=[r for r in data['relations'] if r.get('analysis_id')==row['id']]
    for relation in relations:
        target=graph['elements'].get(relation.get('target_id'))
        if target:
            model=next((m for m in target.get('model_refs',[]) if m['model'] in model_paths),None)
            references.append({'id':target['id'],'name':target['name'],'kind':target['kind'],
                'layer':target['layer'],'relation':relation,
                'model_path':model_paths.get(model['model']) if model else None})
    by_id={r['id']:('flows' if group=='flows' else 'flow-'+group) for group in GROUPS for r in data[group]}
    related=[*row.get('species_ids',[]),*row.get('issue_ids',[])]
    for ref in related:
        if ref in by_id:references.append({'id':ref,'collection':by_id[ref],
            'name':next(r['name'] for group in GROUPS for r in data[group] if r['id']==ref)})
    if category=='standards':
        for link in data.get('standards_model_links',[]):
            if link['standard_id']!=row['id']:continue
            target=graph['elements'].get(link['entity_id'])
            if not target:continue
            model=next((m for m in target.get('model_refs',[]) if m['model'] in model_paths),None)
            references.append({'id':target['id'],'name':target['name'],'kind':target['kind'],'layer':target['layer'],'model_path':model_paths.get(model['model']) if model else None})
        legal=data.get('standards_register',{}).get('legal_evidence',[])
        for evidence in legal:
            if evidence.get('key') in row.get('legal_chain',[]):source(evidence['canonical_source_id'])
        for message in row.get('messages',[]):
            for ref in message.get('source_refs',[]):source(ref,True)
            for ref in message.get('technical_source_refs',[]):source(ref,True)
            for ref in message.get('flow_refs',[]):
                if ref in by_id:references.append({'id':ref,'name':next(r['name'] for r in data['flows'] if r['id']==ref),'collection':by_id[ref]})
    result['_navigation']={'report_citations':data.get('report_citations',{}).get(row['id'],[]),'references':references,'sources':sources,'source_aliases':source_aliases,'matches':relations}
    return result
