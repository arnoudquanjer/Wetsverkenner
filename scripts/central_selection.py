"""Stand-bound navigation using the original reviewed Wetsverkenner policies.
No legal edges or source records are created. Models remain outside the projection.
"""
from collections import defaultdict
import json
from pathlib import Path
from organization_context import derive
from migration_store import digest

VERSION = '1.0'
DIMENSIONS = ('instruments', 'actors', 'contexts')
TYPE_MAP = {'BusinessActor':'actor','BusinessRole':'role','BusinessProcess':'process',
 'BusinessEvent':'event','BusinessObject':'business_object','DataObject':'data_object',
 'BusinessService':'service','Capability':'capability','Requirement':'requirement',
 'Outcome':'outcome','Driver':'driver','Goal':'goal','Constraint':'constraint',
 'BusinessFunction':'function','Product':'product','Contract':'contract',
 'Representation':'representation','Grouping':'group'}


def model_identity(e, elements, canonical):
    """Original reader identity: explicit analysis reference; never names alone."""
    kind = TYPE_MAP.get(e['model_type'], 'architecture')
    refs = e.get('analysis_refs', [])
    identity = e.get('properties', {}).get('canonical_identity')
    if identity is not None:
        if not isinstance(identity, dict):
            raise ValueError('Ongeldige canonieke modelidentiteit')
        target = identity.get('analysis_id')
        allowed = {'BusinessProcess': {'process','activity'}, 'BusinessFunction': {'process','activity'}}.get(e['model_type'], {kind})
        sources = identity.get('source_refs')
        if (target not in canonical or refs != [target] or elements[target]['kind'] not in allowed
            or not isinstance(identity.get('reason'), str) or not identity['reason'].strip()
            or not isinstance(sources, list) or not sources
            or any(s not in elements[target].get('source_refs', []) for s in sources)):
            raise ValueError('Niet onderbouwde canonieke modelidentiteit')
        return target
    if (len(refs) == 1 and refs[0] in canonical and elements[refs[0]]['kind'] == kind
        and elements[refs[0]]['name'] == e['name']):
        return refs[0]
    return None


def active(r):
    return (r.get('properties', {}).get('lifecycle', {}).get('status') != 'historisch'
        and r.get('status') != 'onopgelost'
        and r.get('properties', {}).get('review_status') != 'onopgelost'
        and not any(c.get('status') == 'onopgelost' for c in r.get('claims', [])))


def actor_context(elements, relations, actor):
    """Exact two-step actor-role reader navigation, not an unrestricted closure."""
    def assignment(r):
        return (active(r) and r['type'] in ('assigned_to','Assignment')
                and elements[r['source_id']]['kind'] == 'actor'
                and elements[r['target_id']]['kind'] == 'role')
    adjacent = defaultdict(list)
    for r in relations:
        if not active(r) or r['type'] in ('grounds','concerns'):
            continue
        for key in (r['source_id'],r['target_id']):
            adjacent[key].append(r)
    seen, frontier = {actor}, [actor]
    for depth in range(2):
        following = []
        for key in frontier:
            if depth > 0 and elements[key]['kind'] == 'actor':
                continue
            for r in adjacent[key]:
                other = r['target_id'] if r['source_id'] == key else r['source_id']
                if elements[other]['kind'] in ('actor','role') and (depth != 0 or not assignment(r)):
                    continue
                if r['type'] in ('assigned_to','Assignment') and not assignment(r):
                    continue
                if other not in seen:
                    seen.add(other); following.append(other)
        frontier = following
    return seen


def projected_records(reader, collection, fields):
    """Select fields from verified pool tokens without expanding claim values."""
    from migration_store import safe
    from collections import OrderedDict
    cache = OrderedDict()
    def unwrap(value):
        while isinstance(value,dict) and set(value) == {'r'}:
            value = reader.pool.entry(value['r'])
        return value
    def decode(value):
        if isinstance(value,dict) and set(value) == {'r'}:
            key = value['r']
            if key not in cache:
                cache[key] = reader.pool.decode(value)
                if len(cache) > 10000:
                    cache.popitem(last=False)
            cache.move_to_end(key)
            return cache[key]
        return reader.pool.decode(value)
    def project(value, wanted):
        value = unwrap(value)
        if not isinstance(value,dict):
            raise ValueError('Recordprojectie vereist een JSON-object')
        if set(value) == {'c'}:
            parts = value['c']
            result = project(parts[5], wanted)
            result.update(project(parts[4], wanted))
            for i,key in enumerate(('id','subject_id','field','value')):
                if key in wanted:
                    result[key] = decode(parts[i])
            return result
        if set(value) == {'o'}:
            vector = value['o']; keys = reader.pool.schemas[vector[0]]
            if len(keys) != len(vector)-1:
                raise ValueError('Veldsetlengte wijkt af')
            return {key:decode(token) for key,token in zip(keys,vector[1:]) if key in wanted}
        return {key:decode(token) for key,token in value.items() if key in wanted}
    count = 0
    for ref in collection['parts']:
        raw = safe(reader.root,ref['path']).read_bytes()
        if digest(raw) != ref['sha256']:
            raise ValueError('Collectiehash wijkt af bij filterprojectie')
        value = json.loads(raw)
        if ref.get('encoding') == 'shared-json-v1':
            rows = unwrap(value)
            if not isinstance(rows,list) or len(rows) != ref['count']:
                raise ValueError('Collectieaantal wijkt af bij filterprojectie')
            for row in rows:
                count += 1
                yield project(row,fields)
        else:
            if not isinstance(value,list) or len(value) != ref['count']:
                raise ValueError('Collectieaantal wijkt af')
            for row in value:
                count += 1
                yield {k:v for k,v in row.items() if k in fields}
    if count != collection['count']:
        raise ValueError('Collectietotaal wijkt af bij filterprojectie')


def build_graph(elements, relations, sources, claims, models, profile, manifest):
    """Rehydrate only the existing records needed by the original navigation rules."""
    needed = set()
    for group in (profile or {}).get('organizations', []):
        for member in group.get('members', []):
            needed.update(member.get('evidence_refs', []))
        for limit in group.get('navigation_limits', {}).get('limits', []):
            needed.update(limit.get('evidence_refs', []))
            for rep in limit.get('step_representations', []):
                needed.update(rep.get('evidence_refs', []))
    els = {e['id']: {**e, 'layer':'analyse', 'claims':[], 'decisions':[], 'model_refs':[]} for e in elements}
    canonical = set(els)
    historical = {r['id'] for r in relations if r.get('properties', {}).get('lifecycle', {}).get('status') == 'historisch'}
    edges = [{**r,'layer':'analyse','claims':[]} for r in relations if r['id'] not in historical]
    subjects = {**els, **{r['id']: r for r in edges}}
    source_laws = {r['id']: r.get('law_id') for r in sources}
    evidence = {key: set(e.get('source_refs', [])) for key,e in els.items()}
    for claim in claims:
        subject = claim.get('subject_id')
        if subject in evidence:
            evidence[subject].update(claim.get('source_refs', []))
        if subject in subjects and (claim['id'] in needed or claim.get('status') == 'onopgelost'):
            subjects[subject]['claims'].append(claim)
    aliases, relation_aliases, model_ids = {}, {}, set()
    for meta, records in models:
        if meta.get('notation') != 'ArchiMate':
            continue
        if meta.get('analysis_id') != manifest['analysis_id']:
            raise ValueError('Modelcontext hoort bij een andere analyse')
        mid = meta['model_id']
        if mid in model_ids:
            raise ValueError('Dubbele modelidentiteit bij contextselectie')
        model_ids.add(mid)
        me = list(records('elements'))
        if me and all(e.get('properties', {}).get('explanatory_only') for e in me):
            continue
        # Keep only selected decision evidence; source unions remain complete.
        decisions, model_sources = defaultdict(list), defaultdict(set)
        for decision in records('decisions'):
            model_sources[decision['subject_id']].update(decision.get('source_refs', []))
            if decision['id'] in needed:
                decisions[decision['subject_id']].append(decision)
        mapping = {}
        for e in me:
            same = model_identity(e, els, canonical)
            key = same or '@' + mid + ':' + e['id']
            mapping[e['id']] = key; aliases[mid,e['id']] = key
            if not same:
                els[key] = {'id':key,'name':e['name'],'kind':TYPE_MAP.get(e['model_type'],'architecture'),
                    'basis':'ontwerpkeuze','layer':'architectuur','source_refs':sorted(model_sources[e['id']]),
                    'claims':[],'decisions':[],'model_refs':[]}
                evidence[key] = set(model_sources[e['id']])
            else:
                evidence[key].update(model_sources[e['id']])
            els[key]['decisions'].extend(decisions[e['id']])
            els[key]['model_refs'].append({'model':mid,'element':e['id'],'type':e['model_type']})
        for r in records('relations'):
            key = '@' + mid + ':' + r['id']
            relation_aliases[key] = r.get('analysis_refs', [])
            edges.append({'id':key,'source_id':mapping[r['source_id']],'target_id':mapping[r['target_id']],
                'type':r['model_type'],'layer':'architectuur','basis':'ontwerpkeuze',
                'properties':r.get('properties',{}),'claims':[],'decisions':decisions[r['id']],
                'model_refs':[{'model':mid,'relation':r['id']}]})
    groups = derive(profile, manifest['analysis_id'], els, edges, source_laws, canonical, aliases,
        analysis_sha256=manifest.get('origin', {}).get('analysis_sha256'), relation_aliases=relation_aliases) if profile else []
    by_entity = {key: {source_laws[s] for s in refs if source_laws.get(s)} for key,refs in evidence.items()}
    direct = {key: set(value) for key,value in by_entity.items()}
    for r in edges:
        if r['type'] == 'grounds' and els[r['source_id']]['kind'] in ('legal_norm','rule'):
            by_entity[r['target_id']].update(direct[r['source_id']])
    return {'elements':els,'canonical':canonical,'relations':edges,'sources':source_laws,
            'evidence':by_entity,'groups':{g['id']:g for g in groups},'actor_cache':{},'aliases':aliases,'source_labels':{r['id']:r.get('locator') or ('Artikel '+str(r['article']) if r.get('article') else r['id']) for r in sources},'relation_index':{r['id']:r for r in edges}}


def normalize(selection, stand, revision=None):
    if not isinstance(selection, dict) or selection.get('schema_version') != VERSION:
        raise ValueError('Onbekende centrale filterversie')
    if selection.get('stand_id') != stand:
        raise ValueError('Deze filterkeuzes horen bij een andere analysestand')
    if revision is not None and selection.get('revision') != revision:
        raise ValueError('Deze filterkeuzes horen bij een andere revisie')
    if selection.get('context_reach') not in ('direct','context'):
        raise ValueError('Onbekend contextbereik')
    result = {'schema_version':VERSION,'stand_id':stand,'context_reach':selection['context_reach'], 'revision':selection.get('revision')}
    for dimension in DIMENSIONS:
        value = selection.get(dimension)
        if (not isinstance(value, dict) or value.get('mode') not in ('all','selected')
            or not isinstance(value.get('ids'), list) or len(value['ids']) > 500
            or any(not isinstance(x,str) or not x or len(x) > 500 for x in value['ids'])):
            raise ValueError('Ongeldige centrale filterkeuze: ' + dimension)
        result[dimension] = {'mode':value['mode'],'ids':list(dict.fromkeys(value['ids']))}
    return result


def allowed_ids(graph, selection):
    known = {'instruments':graph.get('known_laws',set(graph['sources'].values())),
        'actors':{k for k,e in graph['elements'].items() if e['kind'] in ('actor','role')},
        'contexts':set(graph['groups'])}
    unknown = {d:[x for x in selection[d]['ids'] if x not in known[d]] for d in DIMENSIONS}
    actor_ids = set()
    if selection['actors']['mode'] == 'selected':
        for actor in selection['actors']['ids']:
            if actor in known['actors']:
                if actor not in graph['actor_cache']:
                    graph['actor_cache'][actor] = actor_context(graph['elements'],graph['relations'],actor)
                actor_ids.update(graph['actor_cache'][actor])
    context_ids = set()
    if selection['contexts']['mode'] == 'selected':
        for context in selection['contexts']['ids']:
            for key,entry in graph['groups'].get(context,{}).get('entries',{}).items():
                if selection['context_reach'] == 'context' or entry.get('own_scope',entry.get('level')=='direct'):
                    context_ids.add(key)
    result = set()
    for key in graph['elements']:
        if selection['instruments']['mode'] == 'selected' and not graph['evidence'].get(key,set()).intersection(selection['instruments']['ids']):
            continue
        if selection['actors']['mode'] == 'selected' and key not in actor_ids:
            continue
        if selection['contexts']['mode'] == 'selected' and key not in context_ids:
            continue
        result.add(key)
    return result, unknown


def default_dimension(value):
    if value == 'all':
        return {'mode':'all','ids':[]}
    if not isinstance(value, list):
        raise ValueError('Standaardselectie vereist Alles of een lijst met ids')
    return {'mode':'selected','ids':value}


def options(graph, laws, manifest):
    defaults_path = Path(__file__).with_name('filter_defaults.json')
    entries = json.loads(defaults_path.read_text()) if defaults_path.exists() else {}
    default = entries.get(manifest['analysis_id']+'@'+manifest['stand_id'])
    selection = {'schema_version':VERSION,'stand_id':manifest['stand_id'],'revision':manifest['revision'],'context_reach':'direct',
        'instruments':default_dimension(default['instruments'] if default else []),
        'actors':{'mode':'all','ids':[]},
        'contexts':default_dimension(default['contexts'] if default else [])}
    return {'schema_version':VERSION,'analysis_id':manifest['analysis_id'],'stand_id':manifest['stand_id'],
        'revision':manifest['revision'],'defaults':selection,
        'instruments':[{'id':law['id'],'name':law.get('title',law['id']),
            'version_date':law.get('version_date'),'source_status':law.get('source_status')} for law in laws],
        'actors':[{'id':key,'name':e['name'],'kind':e['kind'],'layer':e['layer']} for key,e in graph['elements'].items() if e['kind'] in ('actor','role')],
        'contexts':[{'id':g['id'],'name':g['name'],'description':g['description'],
            'members':g['members'],'counts':g['counts'],'policy':g['policy'],
            'navigation_limits':g.get('navigation_limits')} for g in graph['groups'].values()],
        'source_labels':{ref:graph['source_labels'].get(ref,ref) for g in graph['groups'].values() for row in g['members']+g.get('navigation_limits',{}).get('limits',[]) for ref in row.get('source_refs',[])},
        'unlinked_elements':sum(not graph['evidence'].get(key) for key in graph['canonical']),
        'scope':'Canonieke inhoudsregistraties en hun bestaande modelnavigatie. Modellen en oorspronkelijke documenten blijven volledig.'}
