"""Read-only detail bundles following original explicit element/model identities."""
import copy
import json
from migration_store import safe,digest


def selected_records(reader,collection,field,ids):
    """Verify tokens and expand only records with an exact requested identity."""
    def unwrap(value):
        while isinstance(value,dict) and set(value)=={'r'}:value=reader.pool.entry(value['r'])
        return value
    def value_at(token):
        row=unwrap(token)
        if set(row)=={'c'}:
            if field in ('id','subject_id','field','value'):return reader.pool.decode(row['c'][('id','subject_id','field','value').index(field)])
            return None
        if set(row)=={'o'}:
            vector=row['o'];keys=reader.pool.schemas[vector[0]]
            if len(keys)!=len(vector)-1:raise ValueError('Ongeldige detailveldset')
            return reader.pool.decode(vector[keys.index(field)+1]) if field in keys else None
        return reader.pool.decode(row.get(field))
    total=0
    for part in collection['parts']:
        raw=safe(reader.root,part['path']).read_bytes()
        if digest(raw)!=part['sha256']:raise ValueError('Detailcollectiehash wijkt af')
        shared=part.get('encoding')=='shared-json-v1';rows=unwrap(json.loads(raw)) if shared else json.loads(raw)
        if not isinstance(rows,list) or len(rows)!=part['count']:raise ValueError('Detailcollectieaantal wijkt af')
        for row in rows:
            total+=1
            if (value_at(row) if shared else row.get(field)) in ids:
                yield reader.pool.decode(row) if shared else row
    if total!=collection['count']:raise ValueError('Detailtotaal wijkt af')


def source_refs(value):
    refs=set()
    if isinstance(value,dict):
        for k,v in value.items():
            if k=='source_refs' and isinstance(v,list):
                refs.update(x if isinstance(x,str) else x.get('source_id',x.get('id')) for x in v if isinstance(x,(str,dict)))
            else:refs.update(source_refs(v))
    elif isinstance(value,list):
        for child in value:refs.update(source_refs(child))
    return refs-{None}


def load(reader,folder,analysis,manifest,graph,identity,kind='elements'):
    if kind not in ('elements','relations','sources'):raise ValueError('Onbekende detailsoort')
    if manifest['schema_version'] in ('3.0','4.0'):
        docs=json.loads((folder/'bronnen.json').read_bytes())['documents']
        analysis={**analysis,'scope':{**analysis['scope'],'laws':[{'id':d['id'],'title':d['title'],'official_url':d['official_url'],'version_date':d['version_date'],'source_status':d['validity_status']} for d in docs]}}
    if kind=='sources':
        if manifest['schema_version']=='3.1':
            rows=list(selected_records(reader,analysis['collections']['sources'],'id',{identity}));metadata=reader.obj(analysis['metadata'])
        else:
            from read_analysis import native_collection
            rows=[s for s in native_collection(folder,manifest,'sources') if s['id']==identity];metadata=analysis
        if len(rows)!=1:raise LookupError('Bron ontbreekt of heeft ambigue identiteit')
        return {'stand_id':manifest['stand_id'],'revision':manifest['revision'],'id':identity,'record':rows[0],'record_type':'sources','sources':rows,'laws':metadata.get('scope',{}).get('laws',[]),'unfiltered':True}
    original=graph['elements' if kind=='elements' else 'relation_index'].get(identity)

    if original is None:raise LookupError('Detail ontbreekt in deze analysestand')
    row=copy.deepcopy(original);is_element=kind=='elements';models=[];decisions=[]
    if manifest['schema_version']=='3.1':
        claims=list(selected_records(reader,analysis['collections']['claims'],'subject_id',{identity}))
        model_index=json.loads((folder/'modellen.json').read_bytes())
        for model in model_index['models']:
            meta=reader.obj(model['metadata']);mid=meta.get('model_id')
            refs=[r for r in row.get('model_refs',[]) if r['model']==mid]
            if not refs:continue
            if 'decisions' in model['collections']:
                subjects={r.get('element',r.get('relation')) for r in refs}
                decisions.extend(selected_records(reader,model['collections']['decisions'],'subject_id',subjects))
            models.append({'id':model['path'],'name':meta.get('name') or mid,'notation':meta.get('notation'),'counts':{k:v['count'] for k,v in model['collections'].items()},'references':refs})
            if row.get('layer')=='architectuur':
                key='elements' if is_element else 'relations';recordid=refs[0].get('element' if is_element else 'relation')
                native=next(selected_records(reader,model['collections'][key],'id',{recordid}),None)
                if native:
                    row.update({k:v for k,v in native.items() if k not in ('id','source_id','target_id','kind')})
                    row['model_type']=native.get('model_type');row['_model_record']=native
        sources=list(selected_records(reader,analysis['collections']['sources'],'id',source_refs([row,claims,decisions])))
    else:
        from read_analysis import native_collection
        claims=[c for c in native_collection(folder,manifest,'claims') if c.get('subject_id')==identity]
        refs=source_refs([row,claims,decisions]);sources=[s for s in native_collection(folder,manifest,'sources') if s['id'] in refs]
    relations=[copy.deepcopy(r) for r in graph['relations'] if is_element and identity in (r['source_id'],r['target_id'])]
    ids={r[k] for r in relations for k in ('source_id','target_id')}
    if not is_element:ids.update(row[k] for k in ('source_id','target_id'))
    labels={i:{'id':i,'name':graph['elements'][i]['name'],'kind':graph['elements'][i]['kind'],'layer':graph['elements'][i]['layer']} for i in ids if i in graph['elements']}
    metadata=reader.obj(analysis['metadata']) if manifest['schema_version']=='3.1' else analysis
    from model_service import catalog
    view_catalog,_=catalog(reader.root,manifest) if reader and manifest.get('schema_version')=='3.1' else ({'views':[]},None)
    if manifest.get('schema_version')=='4.0':
        import native_models
        view_catalog=native_models.catalog(folder,manifest)
    model_views=[v for v in view_catalog['views'] if identity in v.get('analysis_refs',[])]
    row.pop('claims',None)
    return {'stand_id':manifest['stand_id'],'revision':manifest['revision'],'id':identity,'record':row,
        'record_type':'elements' if is_element else 'relations','claims':claims,'decisions':decisions,'sources':sources,
        'relations':relations,'neighbors':labels,'models':models,'model_views':model_views,'laws':metadata.get('scope',{}).get('laws',[]),'unfiltered':True}
