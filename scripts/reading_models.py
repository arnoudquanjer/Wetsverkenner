"""Preserved v1 reading-model checks, adapted from the original wetsanalyse reader.
Standalone project copy: no runtime dependency on the vault or original skills.
"""
import json,re
from validate_bundle import pointer
from pathlib import Path

def structure(value,schema,path='$'):
    errors=[]
    def err(msg): errors.append(f'{path}: {msg}')
    if 'const' in schema and value!=schema['const']:err('unexpected constant')
    if 'enum' in schema and value not in schema['enum']:err('not in enum')
    kinds={'object':lambda v:isinstance(v,dict),'array':lambda v:isinstance(v,list),'string':lambda v:isinstance(v,str),'null':lambda v:v is None,'boolean':lambda v:isinstance(v,bool),'integer':lambda v:isinstance(v,int) and not isinstance(v,bool),'number':lambda v:isinstance(v,(int,float)) and not isinstance(v,bool)}
    t=schema.get('type'); ts=t if isinstance(t,list) else [t] if t else []
    if ts and not any(kinds[k](value) for k in ts):err(f'expected {t}');return errors
    if isinstance(value,str):
        if len(value)<schema.get('minLength',0):err('string too short')
        if 'pattern' in schema and not re.search(schema['pattern'],value):err('pattern mismatch')
    if isinstance(value,list):
        if len(value)<schema.get('minItems',0):err('too few items')
        for i,v in enumerate(value):errors+=structure(v,schema.get('items',{}),f'{path}[{i}]')
    if isinstance(value,dict):
        for k in schema.get('required',[]):
            if k not in value:err(f'missing {k}')
        props=schema.get('properties',{});extra=schema.get('additionalProperties',True)
        for k,v in value.items():
            if k in props:errors+=structure(v,props[k],f'{path}.{k}')
            elif extra is False:err(f'unknown {k}')
            elif isinstance(extra,dict):errors+=structure(v,extra,f'{path}.{k}')
    return errors


def validate(analysis):
    if 'reading_models' not in analysis:return []
    model=analysis['reading_models']
    schema=json.loads((Path(__file__).resolve().parents[1]/'contracts/reading-models.schema.json').read_text())
    errors=structure(model,schema,'$.reading_models')
    if errors:return errors
    def check(ok,msg):
        if not ok:errors.append('reading_models: '+msg)
    def unique(values,label):check(len(values)==len(set(values)),label+' duplicates')
    check(model['analysis_id']==analysis['analysis_id'],'analysis_id mismatch')
    check(model['reference_date']==analysis['scope'].get('reference_date'),'reference_date mismatch')
    elements={e['id']:e for e in analysis['elements']};relations={r['id']:r for r in analysis['relations']};sources={s['id'] for s in analysis['sources']};claims={c['id']:c for c in analysis['claims']};subjects={**elements,**relations}
    process_ids={e['id'] for e in elements.values() if e['kind']=='process'}
    event_layer='event_clusters' in model or 'event_coverage' in model
    check(not event_layer or 'event_clusters' in model and 'event_coverage' in model,'event_clusters and event_coverage must be supplied together')
    if errors:return errors
    clusters=model.get('event_clusters',[])
    ids=[x['id'] for t in model['topics'] for x in [t]+t['know']+t['flow']]+[x['id'] for c in clusters for x in [c]+c['flow']];unique(ids,'presentation IDs')
    check(not set(ids)&set(subjects),'presentation IDs overlap canonical IDs')
    topics={t['id']:t for t in model['topics']}
    def active(r):return r.get('properties',{}).get('lifecycle',{}).get('status')!='historisch' and r.get('status') not in ['onopgelost','open_kandidaat','verworpen'] and r.get('properties',{}).get('review_status') not in ['onopgelost','open_kandidaat','verworpen']
    def evidence(refs,allowed,topic,label):
        unique(refs,label+' evidence_refs')
        for cid in refs:
            c=claims.get(cid)
            if not c:check(False,label+' unknown claim '+cid);continue
            check(c['subject_id'] in allowed,label+' claim subject outside referenced records: '+cid)
            check(c.get('status')!='onopgelost',label+' unresolved claim: '+cid)
            check(bool(c.get('source_refs')),label+' claim without source: '+cid)
            check(set(c.get('source_refs',[]))<=sources,label+' claim unknown source: '+cid)
            check(set(c.get('source_refs',[]))<=set(topic['source_refs']),label+' claim sources outside topic: '+cid)
            try:check(json.dumps(pointer(subjects[c['subject_id']],c['field']),sort_keys=True,ensure_ascii=False)==json.dumps(c['value'],sort_keys=True,ensure_ascii=False),label+' claim value mismatch: '+cid)
            except (KeyError,IndexError,ValueError,TypeError):check(False,label+' invalid claim pointer: '+cid)
    def flow_check(topic):
        tid=topic['id']
        for node in topic['flow']:
            label=tid+'/'+node['id'];unique(node['record_refs'],label+' record_refs')
            check(all(elements.get(r,{}).get('kind') in {'process','activity'} for r in node['record_refs']),label+' wrong or missing record kind')
            evidence(node['evidence_refs'],set(node['record_refs']),topic,label)
        steps={step['id']:step for step in topic['flow']};seen_links=set()
        for link in topic['flow_links']:
            label=tid+'/'+link['source_id']+'→'+link['target_id'];key=(link['source_id'],link['target_id'],link['semantics'])
            check(key not in seen_links,label+' duplicate flow link');seen_links.add(key)
            check(link['source_id'] in steps and link['target_id'] in steps,label+' missing own flow step')
            check(link['source_id']!=link['target_id'],label+' self link')
            unique(link['relation_refs'],label+' relation_refs')
            left=set(steps.get(link['source_id'],{}).get('record_refs',[]));right=set(steps.get(link['target_id'],{}).get('record_refs',[]))
            for rid in link['relation_refs']:
                r=relations.get(rid)
                check(bool(r) and active(r),label+' unknown or inactive relation '+rid)
                if r:check(r['source_id'] in left and r['target_id'] in right,label+' relation direction/endpoints mismatch '+rid)
            evidence(link['evidence_refs'],left|right|set(link['relation_refs']),topic,label)
            if link['semantics']=='wettelijke_volgorde':
                check(bool(link['relation_refs']),label+' legal order requires precedes')
                for rid in link['relation_refs']:
                    check(relations.get(rid,{}).get('type')=='precedes',label+' legal order requires directed precedes '+rid)
                    check(any(claims.get(cid,{}).get('subject_id')==rid for cid in link['evidence_refs']),label+' legal order lacks relation claim '+rid)
    for topic in model['topics']:
        tid=topic['id'];unique(topic['source_refs'],tid+' source_refs');unique(topic['process_refs'],tid+' process_refs')
        check(set(topic['source_refs'])<=sources,tid+' unknown source')
        check(set(topic['process_refs'])<=process_ids,tid+' process_refs must be canonical processes')
        for axis,kinds in [('know',{'legal_norm','rule','business_object'})]:
            for node in topic[axis]:
                label=tid+'/'+node['id'];unique(node['record_refs'],label+' record_refs')
                check(all(elements.get(r,{}).get('kind') in kinds for r in node['record_refs']),label+' wrong or missing record kind')
                evidence(node['evidence_refs'],set(node['record_refs']),topic,label)
        flow_check(topic)
    coverage=model['coverage'];unique([c['process_id'] for c in coverage],'coverage process IDs')
    check({c['process_id'] for c in coverage}==process_ids,'coverage must explicitly contain every canonical process exactly once')
    for row in coverage:
        pid=row['process_id'];unique(row['topic_refs'],pid+' coverage topic_refs')
        expected={t['id'] for t in model['topics'] if pid in t['process_refs']}
        check(set(row['topic_refs'])==expected,pid+' coverage and topic.process_refs mismatch')
        check(bool(row['topic_refs']) if row['status']=='onderzocht' else not row['topic_refs'],pid+' coverage status/topic_refs mismatch')
        check(set(row['topic_refs'])<=set(topics),pid+' unknown topic')
    if event_layer:
        event_ids={e['id'] for e in elements.values() if e['kind']=='event'}
        cluster_ids={c['id'] for c in clusters}
        for cluster in clusters:
            cid=cluster['id'];flow_check(cluster)
            for field in ['event_refs','entry_relation_refs','topic_refs','source_refs']:
                unique(cluster[field],cid+' '+field)
            check(set(cluster['event_refs'])<=event_ids,cid+' event_refs must be canonical events')
            check(set(cluster['topic_refs'])<=set(topics),cid+' unknown knowledge topic')
            check(set(cluster['source_refs'])<=sources,cid+' unknown source')
            refs=[rid for node in cluster['flow'] for rid in node['record_refs']]
            allowed=set(cluster['event_refs'])|set(cluster['entry_relation_refs'])
            evidence(cluster['evidence_refs'],allowed,cluster,cid)
            for event_id in cluster['event_refs']:
                check(any(relations.get(rid,{}).get('source_id')==event_id for rid in cluster['entry_relation_refs']),cid+' event lacks explicit entry trigger '+event_id)
                check(any(claims.get(c,{}).get('subject_id')==event_id for c in cluster['evidence_refs']),cid+' event lacks own claim '+event_id)
            for rid in cluster['entry_relation_refs']:
                relation=relations.get(rid)
                check(bool(relation) and active(relation),cid+' missing or inactive entry trigger '+rid)
                if relation:
                    check(relation['type']=='triggers',cid+' entry relation must be triggers '+rid)
                    check(relation['source_id'] in cluster['event_refs'],cid+' entry source outside event_refs '+rid)
                    check(elements.get(relation['target_id'],{}).get('kind') in {'process','activity'},cid+' entry target must be process/activity '+rid)
                    check(refs.count(relation['target_id'])==1,cid+' entry target must occur exactly once in flow '+rid)
                check(any(claims.get(c,{}).get('subject_id')==rid for c in cluster['evidence_refs']),cid+' entry trigger lacks own claim '+rid)
        rows=model['event_coverage'];unique([r['event_id'] for r in rows],'event coverage IDs')
        check({r['event_id'] for r in rows}==event_ids,'event coverage must contain every canonical event exactly once')
        for row in rows:
            eid=row['event_id'];unique(row['cluster_refs'],eid+' coverage cluster_refs')
            expected={c['id'] for c in clusters if eid in c['event_refs']}
            check(set(row['cluster_refs'])==expected,eid+' event coverage and cluster.event_refs mismatch')
            check(set(row['cluster_refs'])<=cluster_ids,eid+' unknown event cluster')
            check(row['status']!='onopgelost' or not row['cluster_refs'],eid+' unresolved event cannot be clustered')
            check(row['classification'] not in {'intern_resultaat','tijdsignaal'} or not row['cluster_refs'],eid+' internal/time event cannot be promoted to an external entry cluster')
    return errors

def load(analysis):
    errors=validate(analysis)
    if errors:raise ValueError('Invalid reading_models: '+'; '.join(errors))
    return analysis.get('reading_models')
