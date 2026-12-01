"""Read-only projection of the explicit scope-bound register-json-v1 contract.

This is deliberately distinct from native-json-v1. Keys/names never establish
model identity; only the register's explicit relation and source IDs do.
"""
import json
import re
from .revalidation import accepts


def load(v, analysis, config, media, shared):
    safe, digest = shared['safe_path'], shared['digest']
    path = safe(v, config['report']); raw = path.read_bytes(); d = json.loads(raw)
    scope = d.get('scope', {})
    analysis_path = analysis['folder'] + '/analyse.json'
    actual_hash = shared['source_identity_at'](v, analysis_path)
    if (d.get('schema_version') != '1.0' or scope.get('analysis_id') != analysis['id']
            or scope.get('reference_date') != analysis['reference_date']
            or (scope.get('analysis_sha256') != actual_hash and not accepts(v,scope,raw,actual_hash))
            or analysis.get('input_hashes', {}).get(analysis_path) != actual_hash):
        raise ValueError('Gegevensstromenregister hoort niet bij exacte analysestand/hash')
    note = safe(v, config['report_note'])
    inputs = {str(path.relative_to(v)): digest(raw), str(note.relative_to(v)): digest(note.read_bytes())}
    links, source_targets = set(), {}
    entities = {e['id']: e for e in analysis['elements']}
    sources = {s['id']: s for s in analysis['sources']}
    def checked_note(target):
        base, sep, anchor = target.partition('#')
        p = safe(v, base); b = p.read_bytes(); inputs[base] = digest(b)
        if sep and not any(line.lstrip('#').strip() == anchor for line in b.decode().splitlines() if line.startswith('#')):
            raise ValueError('Registerheading ontbreekt: ' + target)
        links.add(target)
    def proof(refs):
        out = []
        for sid in refs:
            if sid not in sources: raise ValueError('Onbekende registerbron: ' + str(sid))
            s = sources[sid]; base = s['note_path']; checked_note(base)
            # Identity key, not a claimed Markdown heading: multiple explicit
            # fragments of one source note must stay independently selectable.
            target = base + '#source-id=' + sid
            label = s.get('name') or s.get('title') or base.rsplit('/', 1)[-1].removesuffix('.md')
            if s.get('paragraph'): label += ' — lid ' + str(s['paragraph'])
            if s.get('item'): label += ' — onderdeel ' + str(s['item'])
            links.add(target)
            source_targets[target] = dict(kind='canonical', source_id=sid, label=label, note_path=base)
            out.append('[[' + target + '|' + label + ']]')
        return '\n'.join(out) or 'Niet afzonderlijk vastgelegd'
    groups = {k: [] for k in ('species', 'flows', 'operations', 'restrictions', 'issues', 'relations')}
    originals = {}
    for category in groups:
        rows = d.get(category)
        if not isinstance(rows, list): raise ValueError('Registergroep ontbreekt: ' + category)
        for row in rows:
            rid = row.get('id')
            if not isinstance(rid, str) or not rid or rid in originals: raise ValueError('Dubbele/ongeldige registeridentiteit')
            originals[rid] = row
    def nested_ids(value):
        if isinstance(value, dict):
            return ({value['id']} if isinstance(value.get('id'), str) else set()).union(*(nested_ids(x) for x in value.values()))
        if isinstance(value, list): return set().union(*(nested_ids(x) for x in value))
        return set()
    registered_ids = set(originals) | nested_ids(d.get('standards', {}))
    species_ids = {r['id'] for r in d['species']}; issue_ids = {r['id'] for r in d['issues']}
    flow_ids = {r['id'] for r in d['flows']}
    evidence = {}
    evidence_ids = set()
    technical = {e['id']: e for e in d.get('standards', {}).get('technical_evidence', [])}
    def technical_refs(refs):
        for tid in refs:
            if tid not in technical: raise ValueError('Onbekend technisch registerbewijs: ' + str(tid))
    for e in d.get('evidence', []):
        if e.get('id') in evidence_ids or e.get('subject_id') not in originals: raise ValueError('Ongeldige registerbewijsidentiteit')
        evidence_ids.add(e.get('id')); subject = originals[e['subject_id']]
        value = subject
        try:
            for key in e['field'].lstrip('/').split('/'):
                key = key.replace('~1', '/').replace('~0', '~')
                value = value[int(key)] if isinstance(value, list) else value[key]
        except (KeyError, IndexError, ValueError, TypeError): raise ValueError('Registerbewijs wijst niet naar eigen veld')
        if value != e.get('value'): raise ValueError('Registerbewijswaarde wijkt af van eigen veld')
        proof(e.get('source_refs', [])); technical_refs(e.get('technical_source_refs', []))
        if set(e.get('uncertainty_ids', [])) - issue_ids: raise ValueError('Onbekende bewijsonzekerheid')
        evidence.setdefault(e['subject_id'], []).append(e)
    labels = {'name':'Naam','definition':'Definitie en afbakening','statutory_term':'Wettelijke term','composition':'Samenstelling','carrier':'Drager','classification':'Classificatie','basis':'Bewijsniveau','reason':'Motivering','conditions':'Voorwaarden en uitzonderingen','condition':'Beperking','scope':'Toepassingsbereik','purpose':'Doel','trigger':'Aanleiding','norm':'Norm en status','channel':'Kanaal','time':'Termijn / frequentie','flow_kind':'Soort stroom','question':'Concrete vraag/conflict','effect':'Effect','verification':'Verificatie of vervolgstap','status':'Status'}
    def text(value):
        return value if isinstance(value,str) else json.dumps(value,ensure_ascii=False)
    for category in groups:
        for row in d[category]:
            rid = row['id']; uncertainty = row.get('uncertainties', [])
            if set(uncertainty) - issue_ids: raise ValueError('Onbekende registeronzekerheid')
            if set(row.get('species_ids', [])) - species_ids: raise ValueError('Onbekende registergegevenssoort')
            if set(row.get('affected_ids', [])) - registered_ids: raise ValueError('Onbekend geraakt registerrecord')
            if set(row.get('refines_flow_ids', [])) - flow_ids: raise ValueError('Onbekende verfijnde stroom')
            technical_refs(row.get('technical_source_refs', []))
            fields = {labels[k]:text(value) for k,value in row.items() if k in labels and value is not None}
            fields['Grondslag'] = proof(row.get('source_refs', []))
            if 'species_ids' in row: fields['GS-ids'] = ', '.join(row['species_ids'])
            r = dict(id=rid, name=row.get('name') or row.get('question') or rid, category=category, fields=fields, issue_ids=list(uncertainty), native_record=row, evidence=evidence.get(rid, []))
            if category == 'flows':
                if not row.get('species_ids') or not isinstance(row.get('source'),str) or not isinstance(row.get('destination'),str): raise ValueError('Registerstroom mist inhoud/eindpunten')
                fields['Bron / beschikbaarsteller'] = row['source']; fields['Bestemming / raadpleger'] = row['destination']
                r.update(source=row['source'],target=row['destination'],species_ids=row['species_ids'])
            if category == 'relations':
                if row.get('report_id') not in originals or row.get('match_status') not in ('gekoppeld','ambigu','ontbreekt','nog niet gecontroleerd'): raise ValueError('Ongeldige registermodelmatch')
                target = row.get('target_id'); status = row['match_status']; target_link = 'Niet gekoppeld'
                if status == 'gekoppeld':
                    e = entities.get(target)
                    if not e or row.get('target_kind') != e.get('kind') or row.get('note_path') != e.get('note_path'): raise ValueError('Registermodelmatch wijkt af van eigen identiteit/pad/type: '+str(target))
                    checked_note(row['note_path']); target_link = target + ' — [[' + row['note_path'] + '|' + e['name'] + ']]'
                else: target = None
                fields.update({'Analyse-id':row['report_id'],'Doelmodel-id en gecontroleerde vindplaats':target_link,'Matchstatus':status,'Semantische relatie':row.get('meaning',''),'Richting':row.get('direction',''),'Matchmotivering en relatieredenering':row.get('match_reason','')})
                r.update(analysis_id=row['report_id'],target_id=target,status=status,model_category=row.get('category',''))
            groups[category].append(r)
    standards = d.get('standards', {})
    if not isinstance(standards,dict): raise ValueError('Ongeldig standaardregister')
    # Technical evidence is hashed independently; never substitute a remote URL.
    for manifest in d.get('technical_source_manifest', []):
        p = safe(v, manifest['path']); b = p.read_bytes()
        if digest(b) != manifest['sha256'] or shared['source_size'](b) != manifest['bytes']: raise ValueError('Technische registerbron gewijzigd: '+manifest['path'])
        inputs[manifest['path']] = digest(b)
    for e in standards.get('technical_evidence', []):
        if e.get('local_path'):
            p = safe(v,e['local_path']); b = p.read_bytes()
            if digest(b) != e.get('sha256'): raise ValueError('Technisch standaardbewijs gewijzigd')
            inputs[e['local_path']] = digest(b)
    for e in standards.get('legal_evidence', []): proof([e['canonical_source_id']])
    for standard in standards.get('standards', []) + standards.get('other_candidates', []):
        if standard.get('note_path'): checked_note(standard['note_path'])
        technical_refs(standard.get('source_refs', []))
        for message in standard.get('messages', []):
            if message.get('note_path'): checked_note(message['note_path'])
            technical_refs(message.get('source_refs', []))
            if set(message.get('stream_ids', [])) - flow_ids: raise ValueError('Standaardbericht verwijst naar onbekende stroom')
    routes = []; covered = set(); route_ids = set(); flowmap = {r['id']:r for r in groups['flows']}
    for route in config.get('routes', []):
        ids = route['flow_ids']
        if not re.fullmatch('[a-z0-9-]+',route['id']) or route['id'] in route_ids or not route.get('name') or not ids or len(ids)!=len(set(ids)) or set(ids)-flow_ids: raise ValueError('Ongeldige registerleesroute')
        route_ids.add(route['id']); covered.update(ids); sheets=[]
        for i in range(0,len(ids),6):
            markup=shared['svg_sheet']([flowmap[x] for x in ids[i:i+6]],route['name'],route['id']+'-'+str(i//6)); name='gegevensstromen-'+digest(markup.encode())[:24]+'.svg'; media[name]=markup.encode(); sheets.append(dict(markup=markup,path='media/'+name,flow_ids=ids[i:i+6]))
        routes.append(dict(id=route['id'],name=route['name'],flow_ids=ids,sheets=sheets))
    if covered != flow_ids: raise ValueError('Niet alle registerstromen hebben een leesroute')
    result = dict(schema_version='1.0',report_format='register-json-v1',report_path=str(note.relative_to(v)),register_path=str(path.relative_to(v)),report_name=note.stem,report_id=scope['analysis_id'],reference_date=scope['reference_date'],test_date=None,routes=routes,sources=[],validated_links=sorted(links),source_targets=source_targets,scope_text=scope.get('completion',''),evidence_text=scope.get('source_status',''),counts={k:len(x) for k,x in groups.items()},native_report=d,standards=standards.get('standards',[]),standards_register=standards,**groups)
    candidates = {c['id']:c for c in standards.get('all_data_object_candidates', [])}
    messages = {m['id']:std['id'] for std in standards.get('standards', []) for m in std.get('messages', [])}
    model_links = []
    for e in entities.values():
        props = e.get('properties', {})
        candidate_id = props.get('report_candidate_id')
        standard_id = props.get('standard_id')
        if not candidate_id or not standard_id: continue
        candidate = candidates.get(candidate_id)
        # A model may refer to a different report. Never match its name or
        # construct a candidate identity by concatenating technical IDs.
        if not candidate: continue
        message_id = candidate.get('technical_message_id')
        if messages.get(message_id) != standard_id:
            raise ValueError('Standaardmodelidentiteit wijkt af van expliciete kandidaat')
        model_links.append(dict(standard_id=standard_id,message_id=message_id,entity_id=e['id']))
    result['standards_model_links'] = model_links
    result['overall'] = shared['overall_diagram'](result,entities,media)
    return result,inputs
