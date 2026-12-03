"""Bounded display projection of existing canonical events and directed triggers.

This is not a new reading_models registration or an external-event assessment.
Unclassified events remain separate. Only stored member_of links expose groups.
"""
from collections import defaultdict
from validate_bundle import equal, pointer

CLASSIFICATIONS = {
    ('event_type', 'externe aanleiding'): 'extern_signaal',
    ('event_kind', 'externe_bekendmaking'): 'extern_signaal',
    **{('classification', k): k for k in ('extern_signaal', 'ketensignaal', 'intern_resultaat', 'tijdsignaal', 'samengesteld')},
}


def subjects(elements, relations):
    es = {e['id']: e for e in elements}
    events = {e['id'] for e in elements if e['kind'] == 'event'}
    triggers = [r for r in relations if r['type'] == 'triggers' and r['source_id'] in events]
    for r in triggers:
        if r['target_id'] not in es or es[r['target_id']]['kind'] not in ('process', 'activity'):
            raise ValueError('Aanleidingsrelatie mist een eigen proces of handeling: ' + r['id'])
    work = {r['target_id'] for r in triggers}
    groups = {r['target_id'] for r in relations if r['type'] == 'member_of' and r['source_id'] in work
              and es.get(r['target_id'], {}).get('kind') == 'group'}
    memberships = [r for r in relations if r['type'] == 'member_of' and r['target_id'] in groups
                   and es.get(r['source_id'], {}).get('kind') in ('process', 'activity')]
    ids = events | work | groups | {r['source_id'] for r in memberships}
    return ids | {r['id'] for r in triggers + memberships}


def build(elements, relations, claims, sources, manifest, graph, issues=()):
    es = {e['id']: e for e in elements}; rs = {r['id']: r for r in relations}
    if len(es) != len(elements) or len(rs) != len(relations):
        raise ValueError('Dubbele canonieke identiteit in aanleidingsregistratie')
    selected = subjects(elements, relations); records = {**es, **rs}
    sources_by_id = {s['id']: s for s in sources}
    by_subject = defaultdict(list); seen = set()
    for c in claims:
        if c['subject_id'] not in selected:
            continue
        if c['id'] in seen:
            raise ValueError('Dubbele bewijsclaim bij aanleidingen')
        seen.add(c['id'])
        try: matches = equal(pointer(records[c['subject_id']], c['field']), c['value'])
        except (KeyError, ValueError, IndexError, TypeError): matches = False
        if not matches or not set(c.get('source_refs', [])) <= set(sources_by_id):
            raise ValueError('Bewijswaarde of bronbinding bij aanleiding wijkt af: ' + c['id'])
        by_subject[c['subject_id']].append(c)
    def evidence(ids):return [c['id'] for key in ids for c in by_subject[key]]
    def proven(key, field):
        return any(c.get('status') != 'onopgelost' and (field == c['field'] or field.startswith(c['field'] + '/')) for c in by_subject[key])
    def active(key):
        r = records[key]
        return r.get('status') not in ('onopgelost', 'verworpen', 'open_kandidaat') and r.get('properties', {}).get('lifecycle', {}).get('status') != 'historisch' and r.get('properties', {}).get('review_status') not in ('onopgelost', 'verworpen', 'open_kandidaat')
    def refs(ids):return sorted({s for key in ids for s in records[key].get('source_refs', [])} | {s for key in ids for c in by_subject[key] for s in c.get('source_refs', [])})
    def check_link(r):
        if not all(proven(r['id'], '/' + k) for k in ('source_id', 'target_id', 'type')):
            raise ValueError('Aanleidings-/groepsrelatie mist passend veldbewijs: ' + r['id'])
    def node(key, prefix):
        e = es[key]
        if not proven(key, '/name') or not by_subject[key]:
            raise ValueError('Werkrecord mist eigen bewijs: ' + key)
        return dict(id=prefix+key, name=e['name'], description=e.get('description', ''), record_refs=[key], evidence_refs=evidence([key]))
    events = [e for e in elements if e['kind'] == 'event']
    links = [r for r in relations if r['id'] in selected and r['type'] == 'triggers']
    memberships = [r for r in relations if r['id'] in selected and r['type'] == 'member_of']
    for r in links + memberships:check_link(r)
    groups = {r['target_id'] for r in memberships}; topics = []
    for gid in sorted(groups):
        own = [r for r in memberships if r['target_id'] == gid and active(r['id']) and active(r['source_id']) and active(gid)]
        work = list(dict.fromkeys(r['source_id'] for r in own))
        if not work:continue
        if not proven(gid, '/name'):raise ValueError('Leesgroep mist eigen naambewijs: ' + gid)
        g = es[gid]; own_ids = [gid] + [r['id'] for r in own]
        topics.append(dict(id='@group:'+gid, canonical_group_id=gid, name=g['name'], description=g.get('description',''),
                           basis=g.get('basis'), source_refs=refs(own_ids), evidence_refs=evidence(own_ids),
                           know=[], flow=[node(k,'@group-work:'+gid+':') for k in work], flow_links=[],
                           process_refs=[k for k in work if es[k]['kind']=='process'],
                           membership_relation_refs=[r['id'] for r in own],
                           limits=['Bestaande leesgroep via expliciete member_of-relaties; geen nieuwe onderwerpclassificatie, hiërarchie of procesvolgorde.']))
    clusters=[]; coverage=[]
    for e in events:
        eid=e['id']; classification_fields=[(k,v) for k,v in e.get('properties',{}).items() if isinstance(v,str) and (k,v) in CLASSIFICATIONS]
        classifications={CLASSIFICATIONS[k,v] for k,v in classification_fields if proven(eid,'/properties/'+k)}
        classification=next(iter(classifications)) if len(classifications)==1 else 'niet_vastgesteld'
        own=[r for r in links if r['source_id']==eid and active(r['id']) and active(r['target_id']) and active(eid)]
        work=list(dict.fromkeys(r['target_id'] for r in own)); chosen=[eid]+[r['id'] for r in own]
        blocked=any(c.get('status')=='onopgelost' for key in chosen for c in by_subject[key])
        external=classification in ('extern_signaal','ketensignaal','samengesteld')
        reason=('Externe typering is expliciet vastgelegd in de eigen eigenschappen; bewijsstatus blijft behouden.' if external else
                'Geen eenduidige externe classificatie vastgelegd. Deze registratie wordt uitsluitend als nog niet extern beoordeelde gebeurtenis getoond.' if classification=='niet_vastgesteld' else
                'Bestaande interne of tijdclassificatie; niet opgenomen als externe aanleiding.')
        cid='@event:'+eid
        show=bool(work) and not blocked and (external or classification=='niet_vastgesteld')
        if show:
            if not proven(eid,'/name'):raise ValueError('Gebeurtenis mist eigen naambewijs: '+eid)
            clusters.append(dict(id=cid, name=e['name'], description=e.get('description',''),
                registration_kind='external' if external else 'unclassified', event_refs=[eid],
                entry_relation_refs=[r['id'] for r in own], topic_refs=[t['id'] for t in topics if any(k in work for n in t['flow'] for k in n['record_refs'])],
                source_refs=refs(chosen), evidence_refs=evidence(chosen), flow=[node(k,'@event-work:'+eid+':') for k in work], flow_links=[],
                limits=['Alleen bestaande gebeurtenis, gerichte triggerrelaties en groepslidmaatschappen worden gelezen. Geen automatische toekenning of nieuwe juridische afleiding.',reason]))
        coverage.append(dict(event_id=eid,classification=classification,status='onopgelost' if blocked else 'bestaande_registratie',
                             cluster_refs=[cid] if show else [],reason=reason+(' Geen bruikbare directe proceskoppeling beschikbaar.' if not work else '')+(' Onopgelost bewijs; niet als geldige ingang ontsloten.' if blocked else '')))
    presentation_ids=[c['id'] for c in clusters]+[t['id'] for t in topics]
    if set(presentation_ids)&set(records):raise ValueError('Presentatie-ID valt samen met canonieke identiteit')
    used_claims=[c for key in sorted(selected) for c in by_subject[key]]
    labels={}
    for sid in refs(sorted(selected)):
        if sid not in sources_by_id:raise ValueError('Onbekende bron bij aanleidingen: '+sid)
        source=sources_by_id[sid]; parts=[graph.get('law_labels',{}).get(source.get('law_id'),source.get('law_id') or sid)]
        for field,label in (('article','artikel'),('paragraph','lid'),('item','onderdeel')):
            if source.get(field):parts.append(label+' '+str(source[field]))
        labels[sid]=' · '.join(parts)
    return dict(available=True,events_available=True,projection_kind='canonical-event-navigation-v1',
        model=dict(analysis_id=manifest['analysis_id'],reference_date=manifest['reference_date'],topics=topics,event_clusters=clusters,event_coverage=coverage,
                   limits=['Deze weergave volgt uitsluitend canonieke IDs en expliciete trigger- en groepsrelaties. Onbekende externe classificatie blijft apart zichtbaar; conceptbewijs is niet juridisch geaccordeerd.']),
        elements=[e for e in elements if e['id'] in selected],relations=[r for r in relations if r['id'] in selected],claims=used_claims,source_labels=labels,
        issues=[i for i in issues if i.get('subject_id') in selected],
        origin={'profile':'canonical-event-navigation-v1','schema_version':manifest['schema_version']})
