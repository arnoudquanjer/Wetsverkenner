"""Read reviewed organization groupings and derive bounded, explainable navigation.
No new actor, relationship, legal responsibility or claim is created.
"""
from collections import Counter, defaultdict

POLICY='bounded-organization-context-v1'
DERIVED_POLICY='bounded-organization-context-v3-own-context'
ACTORS={'actor','role'}
BEHAVIOR={'process','activity','function','service'}
CONTENT={'business_object','data_object','output','outcome','capability','event','requirement','constraint','product','contract','representation','goal','driver','legal_norm','rule'}


def _ref(ref,canonical_ids,aliases):
    if not isinstance(ref,dict) or set(ref)-{'element_id','model_id'}:raise ValueError('Ongeldige organisatiereferentie')
    if ref.get('model_id'):
        key=(ref['model_id'],ref.get('element_id'))
        if key not in aliases:raise ValueError('Organisatie verwijst naar onbekend modelelement: '+str(key))
        return aliases[key]
    if ref.get('element_id') not in canonical_ids:raise ValueError('Organisatie verwijst naar onbekend analyse-element: '+str(ref))
    return ref['element_id']


def contextual_step(r,from_id,els):
    """Typed, directed permissions for *navigation*, not derived architecture edges."""
    s,t=els[r['source_id']]['kind'],els[r['target_id']]['kind']; typ=r['type'];forward=from_id==r['source_id']
    a,b=(s,t) if forward else (t,s)
    if a in {'actor','role','legal_norm','rule','constraint','driver'}:return False
    if typ=='grounds':return not forward and b=='legal_norm'  # proof is terminal, never a bridge
    if typ=='concerns':return not forward and b=='rule' and a=='business_object'
    if typ in {'performs','provides','receives','assigned_to','Assignment','Serving'}:
        return b in ACTORS and a in BEHAVIOR  # chain partner, not a member; stop there
    if typ=='accesses':return forward and a in BEHAVIOR and b=='data_object'
    if typ in {'uses','produces','Access'}:return a in BEHAVIOR and b in {'business_object','output'}
    if typ in {'triggers','Triggering'}:return a=='process' and b=='event'
    if forward and a=='service' and b=='capability' and typ in {'supports','realizes','Realization','associated_with','Association'}:return True
    if typ in {'supports'}:return a=='process' and b=='capability'
    if typ in {'part_of','Composition'}:
        return (a,b) in {('process','activity'),('process','process')}
    if typ in {'realizes','Realization'}:
        return (a,b) in {('process','service'),('service','process'),('function','service'),('service','function'),('process','requirement'),('business_object','representation'),('representation','business_object')}
    if typ in {'Aggregation'}:
        return (a=='product' and b in {'service','contract','business_object'}) or (b=='product' and a in {'service','contract','business_object'})
    if typ=='Influence':
        return (a,b) in {('capability','goal'),('requirement','goal'),('goal','driver')}
    if typ in {'associated_with','Association'}:
        return (a,b) in {
            ('process','capability'),('process','requirement'),('process','constraint'),('process','business_object'),
            ('process','function'),('function','process'),('function','function'),('service','business_object'),('service','output'),('service','requirement'),('service','constraint'),
            ('business_object','rule'),('business_object','requirement'),('business_object','constraint'),('business_object','representation'),
            ('requirement','business_object'),('requirement','constraint'),('product','actor'),('process','role'),('function','role'),
        }
    return False


def _derive_v1(data,analysis_id,els,relations,sources,canonical_ids,aliases,runtimes=None):
    if data.get('schema_version')!='1.0' or data.get('analysis_id')!=analysis_id or data.get('policy')!=POLICY:
        raise ValueError('Onbekend of verkeerd gekoppeld organisatiecontextprofiel')
    groups=data.get('organizations')
    if not isinstance(groups,list):raise ValueError('Organisaties moeten een lijst zijn')
    ids=[g.get('id') for g in groups]
    if any(not isinstance(x,str) or not x.strip() for x in ids) or len(set(ids))!=len(ids):raise ValueError('Ontbrekende/dubbele organisatie-ID')
    names=[g.get('name','').casefold() for g in groups]
    if not all(names) or len(set(names))!=len(names):raise ValueError('Ontbrekende/dubbele organisatienaam')
    adj=defaultdict(list)
    for r in relations:
        for i in (r['source_id'],r['target_id']):adj[i].append(r)
    for rs in adj.values():rs.sort(key=lambda r:(r.get('layer')=='architectuur',r['id']))
    result=[]
    for g in groups:
        if g.get('review_status')!='beoordeeld' or not g.get('description') or not g.get('members'):raise ValueError('Organisatie-indeling is niet gemotiveerd/beoordeeld: '+g['id'])
        members=[];seen=set()
        for m in g['members']:
            key=_ref(m['entity_ref'],canonical_ids,aliases)
            if key in seen or els[key]['kind'] not in ACTORS:raise ValueError('Dubbel of ongeldig organisatielid: '+key)
            seen.add(key);ev={c['id'] for c in els[key].get('claims',[])+els[key].get('decisions',[])}
            if not m.get('reason') or not m.get('evidence_refs') or not set(m['evidence_refs'])<=ev:raise ValueError('Organisatielid mist geldig bestaand bewijs: '+key)
            if not set(m.get('source_refs',[]))<=set(sources):raise ValueError('Organisatielid verwijst naar onbekende bron: '+key)
            linked_sources={s for c in els[key].get('claims',[])+els[key].get('decisions',[]) if c['id'] in m['evidence_refs'] for s in c.get('source_refs',[])}
            if not set(m.get('source_refs',[]))<=linked_sources:raise ValueError('Organisatiebron niet gedragen door gekozen bewijs: '+key)
            members.append({**m,'entity_id':key})
        entries={};anchors={};runtime=(runtimes or {}).get(g['id'])
        def put(target,member,path,level,context_depth=0,own_scope=True):
            if target in {s['from_id'] for s in path}:return False
            if runtime and (target not in runtime.allowed or runtime.blocked(path)):return False
            design=any(els[i].get('basis')=='ontwerpkeuze' or els[i].get('layer')=='architectuur' for i in [member]+[s['to_id'] for s in path]) or any(step['layer']=='architectuur' or step['basis']=='ontwerpkeuze' for step in path)
            value={'entity_id':target,'member_id':member,'level':level,'path':path,'context_depth':context_depth,'includes_design':design,'own_scope':own_scope,'scope_category':('direct' if level=='direct' else 'own_context') if own_scope else 'chain_partner'}
            score=lambda x:(not x['own_scope'],x['level']!='direct',x['includes_design'],len(x['path']),tuple(s['relation_id'] for s in x['path']),x['member_id'])
            improved=target not in entries or score(value)<score(entries[target])
            if improved:entries[target]=value
            return runtime.candidate(value,score) if runtime else improved
        def step(r,from_id):
            return {'from_id':from_id,'to_id':r['target_id'] if from_id==r['source_id'] else r['source_id'],'relation_id':r['id'],'forward':from_id==r['source_id'],'layer':r.get('layer','analyse'),'basis':r.get('basis','niet aangegeven')}
        for m in members:
            k=m['entity_id'];candidate=put(k,k,[],'direct');anchors[k]=entries[k]
            if runtime and candidate:runtime.anchors.append((k,candidate))
        # Actor -> role is the only anchor expansion. Shared roles do not merge actors.
        for key,entry in list(anchors.items()):
            if els[key]['kind']!='actor':continue
            for r in adj[key]:
                if r['source_id']==key and r['type'] in {'assigned_to','Assignment'} and els[r['target_id']]['kind']=='role':
                    st=step(r,key);target=st['to_id'];limit=runtime.terminal(st) if runtime else None
                    if limit:
                        candidate=put(target,entry['member_id'],[st],'context',own_scope=False)
                        if candidate:candidate.update(scope_category='conditional_context',navigation_limit_refs=[limit['id']],scope_note=limit['reason'])
                        continue
                    candidate=put(target,entry['member_id'],[st],'direct');anchors[target]=entries[target]
                    if runtime and candidate:runtime.anchors.append((target,candidate))
        # Explicit providers/performers are navigation boundaries, not inferred owners.
        # Generic associations, names and shared norms do not establish management.
        def outside_assignment(target):
            assigned=set()
            for rel in adj[target]:
                if rel['target_id']!=target:continue
                source=els[rel['source_id']]
                if source['kind'] in ACTORS and rel['type'] in {'performs','provides','Assignment','manages','owns','maintains','responsible_for'}:
                    assigned.add(rel['source_id'])
            # Explicit own involvement survives a co-performer/provider. Receives,
            # associations and shared objects never supply this positive anchor.
            return bool(assigned-set(anchors)) and not bool(assigned & set(anchors))
        def own_step(entry,r,target):
            if not entry['own_scope'] or outside_assignment(target):return False
            kind=els[target]['kind']; origin=els[entry['entity_id']]['kind']
            if kind in ACTORS:return target in anchors
            if kind in BEHAVIOR:
                # Service/function links and aggregation do not establish a work perimeter.
                return target in anchors or (origin=='process' and
                    ((r['type'] in {'part_of','Composition'} and kind in {'process','activity'}) or
                     (r['type'] in {'realizes','Realization'} and kind=='service')))
            return True
        # One eligible link from a reviewed actor or its assigned role: direct involvement.
        for key,entry in (runtime.anchors if runtime else sorted(anchors.items())):
            for r in adj[key]:
                st=step(r,key);target=st['to_id'];kind=els[target]['kind'];forward=st['forward'];typ=r['type']
                accepted=(forward and typ in {'performs','provides','receives','Assignment'} and kind in BEHAVIOR) or (typ=='Serving' and not forward and kind=='service') or (typ in {'associated_with','Association'} and kind in BEHAVIOR|CONTENT) or (typ in {'grounds','concerns'} and not forward and kind in {'legal_norm','rule'})
                if accepted:put(target,entry['member_id'],entry['path']+[st],'direct',own_scope=not outside_assignment(target) and not (typ=='receives' or typ=='Serving'))
        # Up to three tightly typed context steps. Norms, actors and constraints never become bridges.
        queue=[(e,0) for e in (runtime.seeds if runtime else list(entries.values())) if els[e['entity_id']]['kind'] not in ACTORS|{'legal_norm','rule','constraint'}]
        if runtime:runtime.seeding=False
        while queue:
            entry,depth=queue.pop(0)
            if depth>=3:continue
            key=entry['entity_id']
            for r in adj[key]:
                if not contextual_step(r,key,els):continue
                st=step(r,key);target=st['to_id'];path=entry['path']+[st]
                candidate=put(target,entry['member_id'],path,'context',depth+1,own_step(entry,r,target))
                if candidate:
                    # An external process reached via service/function is terminal, not a new work perimeter.
                    external_behavior=els[target]['kind'] in BEHAVIOR and els[key]['kind'] in {'service','function'}
                    terminal_capability=els[key]['kind']=='service' and els[target]['kind']=='capability'
                    if not external_behavior and not terminal_capability:queue.append((candidate if runtime else entries[target],depth+1))
        counts=Counter(e['level'] for e in entries.values())
        result.append({'id':g['id'],'name':g['name'],'description':g['description'],'membership_basis':'navigatiekeuze','members':members,'entries':dict(sorted(entries.items())),'counts':{'direct':counts['direct'],'context':counts['context'],'own_scope':sum(e['own_scope'] for e in entries.values()),'chain_partner':sum(not e['own_scope'] for e in entries.values()),'not_established':len(els)-len(entries)},'policy':DERIVED_POLICY,'membership_policy':POLICY})
    return sorted(result,key=lambda g:(g['name'].casefold(),g['id']))


def derive(data,analysis_id,els,relations,sources,canonical_ids,aliases,analysis_sha256=None,relation_aliases=None):
    if data.get('schema_version')=='1.0':return _derive_v1(data,analysis_id,els,relations,sources,canonical_ids,aliases)
    if data.get('schema_version')!='1.1':raise ValueError('Onbekende organisatiecontextversie')
    import organization_limits as limits
    base={**data,'schema_version':'1.0'}
    baseline=_derive_v1(base,analysis_id,els,relations,sources,canonical_ids,aliases)
    runtimes={}
    for group in data['organizations']:
        runtime=limits.compile_group(data,group,els,relations,sources,canonical_ids,analysis_sha256,relation_aliases)
        runtime.allowed=set(next(g for g in baseline if g['id']==group['id'])['entries']);runtimes[group['id']]=runtime
    result=_derive_v1(base,analysis_id,els,relations,sources,canonical_ids,aliases,runtimes)
    for group in result:
        runtime=runtimes[group['id']]
        assert set(group['entries'])<=runtime.allowed
        group['policy']=limits.DERIVED_POLICY
        group['navigation_limits']={**runtime.spec,'analysis_sha256':analysis_sha256,'applied_counts':runtime.hits,'interpretation':'Brongebonden navigatiegrenzen; eigen context is geen juridisch eigendom of volledige taaktoedeling.'}
    return result
