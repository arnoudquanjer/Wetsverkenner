"""Read-only scope-json-v1 projection; explicit IDs are the only identity evidence.

The source register and every original record remain intact in native_report /
native_record. Normalization only supplies the existing explorer presentation contract.
"""
import copy
import json
import re


GROUPS = {'species': 'gegevenssoorten', 'flows': 'stromen',
          'operations': 'gegevenshandelingen', 'restrictions': 'beperkingen',
          'issues': 'onzekerheden', 'relations': 'modelmatches'}
KINDS = {'dataobject': {'data_object'}, 'bedrijfsobject': {'business_object'}, 'bedrijfsrol': {'role'},
         'actorcontext': {'actor', 'role'}, 'proces': {'process'}, 'event': {'event'}}
STATUSES = {'gekoppeld', 'ambigu', 'ontbreekt', 'nog niet gecontroleerd', 'kandidaat'}
LABELS = {'name': 'Naam', 'definition': 'Definitie en afbakening',
          'wettelijke_term': 'Wettelijke term', 'composition': 'Samenstelling',
          'carrier': 'Drager', 'classification': 'Classificatie', 'basis': 'Bewijsniveau',
          'description': 'Omschrijving', 'reasoning': 'Motivering', 'purpose': 'Doel',
          'trigger': 'Aanleiding', 'status': 'Status', 'conditions': 'Voorwaarden en uitzonderingen',
          'norm_conditions': 'Bronvoorwaarden en uitzonderingen', 'deadline': 'Termijn / frequentie',
          'channel': 'Kanaal', 'flow_type': 'Soort stroom', 'question': 'Concrete vraag/conflict',
          'impact': 'Effect', 'needed_source_or_verification': 'Verificatie of vervolgstap',
          'attribute_scope': 'Attribuutafbakening'}


def load(v, analysis, config, media, shared):
    safe, digest = shared['safe_path'], shared['digest']
    path = safe(v, config['report']); raw = path.read_bytes(); d = json.loads(raw)
    ap = analysis['folder'] + '/analyse.json'; ah = shared['source_identity_at'](v, ap)
    if (d.get('schema_version') != '1.0' or d.get('analysis_id') != analysis['id']
            or d.get('reference_date') != analysis['reference_date']
            or d.get('analysis_sha256') != ah or analysis.get('input_hashes', {}).get(ap) != ah):
        raise ValueError('Scope-register hoort niet bij exacte analysestand/hash')
    note = safe(v, config['report_note'])
    inputs = {str(path.relative_to(v)): digest(raw), str(note.relative_to(v)): digest(note.read_bytes())}
    entities = {e['id']: e for e in analysis['elements']}
    sources = {s['id']: s for s in analysis['sources']}
    technical = {s['id']: s for s in d.get('technical_sources', [])}
    if len(technical) != len(d.get('technical_sources', [])):
        raise ValueError('Dubbele technische bronidentiteit')
    links, source_targets = set(), {}

    def checked(target):
        base, sep, anchor = target.partition('#'); p = safe(v, base); b = p.read_bytes()
        inputs[base] = digest(b)
        if sep and not any(line.lstrip('#').strip() == anchor for line in b.decode().splitlines() if line.startswith('#')):
            raise ValueError('Scope-registerheading ontbreekt: ' + target)
        links.add(target)
        return b

    def proof(refs):
        out = []
        for sid in refs:
            if sid not in sources: raise ValueError('Onbekende scope-bronidentiteit: ' + str(sid))
            s = sources[sid]; base = s['note_path']; checked(base)
            target = base + '#source-id=' + sid
            label = s.get('citation') or s.get('name') or s.get('title') or base.rsplit('/', 1)[-1].removesuffix('.md')
            if s.get('paragraph'): label += ' — lid ' + str(s['paragraph'])
            if s.get('item'): label += ' — onderdeel ' + str(s['item'])
            links.add(target)
            source_targets[target] = dict(kind='canonical', source_id=sid, label=label, note_path=base)
            out.append('[[' + target + '|' + label + ']]')
        return '\n'.join(out) or 'Niet afzonderlijk vastgelegd'

    originals = {}
    for key in list(GROUPS.values()) + ['standaarden', 'berichten', 'modelkandidaten']:
        if not isinstance(d.get(key), list): raise ValueError('Scope-registergroep ontbreekt: ' + key)
        for row in d[key]:
            rid = row.get('id')
            if not isinstance(rid, str) or not rid or rid in originals:
                raise ValueError('Dubbele/ongeldige scope-registeridentiteit')
            originals[rid] = row
    species_ids = {r['id'] for r in d['gegevenssoorten']}
    issue_ids = {r['id'] for r in d['onzekerheden']}
    flow_ids = {r['id'] for r in d['stromen']}
    report_ids = {r['id'] for k in ('gegevenssoorten', 'stromen', 'gegevenshandelingen', 'beperkingen') for r in d[k]}

    def refs(value):
        # Validate source IDs even in nested field-specific proof/criteria.
        if isinstance(value, dict):
            proof(value.get('source_refs', []))
            if set(value.get('technical_source_refs', [])) - technical.keys(): raise ValueError('Onbekend technisch scope-bewijs')
            if set(value.get('on_refs', [])) - issue_ids: raise ValueError('Onbekende scope-onzekerheid')
            for child in value.values(): refs(child)
        elif isinstance(value, list):
            for child in value: refs(child)
    refs(d)
    for manifest in d.get('technical_source_manifest', []):
        b = checked(manifest['path'])
        if digest(b) != manifest['sha256'] or ('bytes' in manifest and shared['source_size'](b) != manifest['bytes']):
            raise ValueError('Technische scope-bron gewijzigd: ' + manifest['path'])
    for source in technical.values():
        if source.get('local_path') and digest(checked(source['local_path'])) != source.get('sha256'):
            raise ValueError('Technisch scope-bewijs gewijzigd: ' + source['id'])
    for binding in d.get('source_bindings', []):
        s = sources.get(binding['source_id'])
        if not s or s.get('note_path') != binding['note_path'] or digest(checked(binding['note_path'])) != binding['note_sha256']:
            raise ValueError('Scope-bronbinding wijkt af')

    def linked(eid, kinds=None):
        e = entities.get(eid)
        if not e or (kinds and e.get('kind') not in kinds):
            raise ValueError('Scope-modelidentiteit/type wijkt af: ' + str(eid))
        checked(e['note_path'])
        return eid + ' — [[' + e['note_path'] + '|' + e['name'] + ']]'

    def text(value):
        return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    groups = {k: [] for k in GROUPS}
    for category, key in GROUPS.items():
        for row in d[key]:
            rid = row['id']
            if set(row.get('gs_refs', [])) - species_ids: raise ValueError('Onbekende scope-gegevenssoort')
            if set(row.get('norm_refs', [])) - entities.keys(): raise ValueError('Onbekende scope-norm')
            if set(row.get('affected_record_ids', [])) - (originals.keys() | entities.keys()): raise ValueError('Onbekend geraakt scope-record')
            fields = {LABELS[k]: text(val) for k, val in row.items() if k in LABELS and val is not None}
            fields['Grondslag'] = proof(row.get('source_refs', []))
            if 'gs_refs' in row: fields['GS-ids'] = ', '.join(row['gs_refs'])
            r = dict(id=rid, name=row.get('name') or row.get('question') or rid,
                     category=category, fields=fields, issue_ids=list(row.get('on_refs', [])), native_record=row)
            if category == 'flows':
                if not row.get('gs_refs') or not isinstance(row.get('source'), str) or not isinstance(row.get('target'), str):
                    raise ValueError('Scope-stroom mist inhoud/eindpunten')
                for field, kinds in [('source_id', {'actor', 'role'}), ('target_id', {'actor', 'role'}),
                                     ('process_ref', {'process'}), ('event_ref', {'event'}), ('object_ref', {'business_object'})]:
                    if row.get(field): linked(row[field], kinds)
                fields.update({'Norm en status': row.get('status', 'Niet vastgelegd'),
                               'Bron / beschikbaarsteller': row['source'], 'Bestemming / raadpleger': row['target']})
                r.update(source=row['source'], target=row['target'], species_ids=row['gs_refs'])
            if category == 'species' and row.get('object_ref'):
                fields['Objectmatch'] = linked(row['object_ref'], {'business_object'})
            if category == 'relations':
                report, eid, status = row.get('report_ref'), row.get('analysis_element_id'), row.get('status')
                kinds = KINDS.get(row.get('modelcategory'))
                if report not in report_ids or status not in STATUSES or not kinds:
                    raise ValueError('Ongeldige scope-modelmatch')
                # Validate all explicit candidate endpoints, but never promote a candidate.
                target_link = linked(eid, kinds) if eid else 'Niet gekoppeld'
                if status == 'gekoppeld' and not eid: raise ValueError('Gekoppelde scope-match zonder doel')
                ends = (row.get('source_id'), row.get('target_id'))
                if report not in ends or (eid and set(ends) != {report, eid}) or (not eid and any(x not in (report, None) for x in ends)):
                    raise ValueError('Scope-modelmatch heeft afwijkende eindpunten')
                direction = ' → '.join(ends) if all(ends) else ''
                fields.update({'Analyse-id': report, 'Doelmodel-id en gecontroleerde vindplaats': target_link,
                               'Matchstatus': status, 'Semantische relatie': row.get('meaning', ''),
                               'Richting': direction, 'Matchmotivering en relatieredenering': row.get('reasoning', '')})
                r.update(analysis_id=report, target_id=eid if status == 'gekoppeld' else None,
                         status=status, model_category=row['modelcategory'])
            groups[category].append(r)

    standards, legal_evidence = [], []
    standard_ids = {s['id'] for s in d['standaarden']}
    messages = {m['id']: m for m in d['berichten']}
    for m in messages.values():
        if m.get('standard_id') not in standard_ids or set(m.get('flow_refs', [])) - flow_ids:
            raise ValueError('Scope-bericht heeft onbekende standaard/stroom')
        if set(m.get('object_matches', [])) - originals.keys(): raise ValueError('Onbekende scope-berichtmatch')
        if m.get('schema_local_path') and digest(checked(m['schema_local_path'])) != m.get('schema_sha256'):
            raise ValueError('Scope-berichtschema gewijzigd')
    model_links, message_notes = [], {}
    for e in entities.values():
        p = e.get('properties', {}); evidence = p.get('specification_evidence', {})
        mid, sid = evidence.get('message_id'), evidence.get('standard_id')
        if not mid and not sid: continue
        if e.get('model_type') != 'DataObject': continue
        if mid not in messages or messages[mid]['standard_id'] != sid:
            raise ValueError('Scope-DataObject wijkt af van expliciete berichtidentiteit')
        if e.get('note_path'):
            checked(e['note_path']); message_notes.setdefault(mid, set()).add(e['note_path'])
        model_links.append(dict(standard_id=sid, message_id=mid, entity_id=e['id']))
    for s in d['standaarden']:
        # Preserve textual legal chain; UI expects a list of evidence keys.
        row = copy.deepcopy(s)
        row.update(native_record=s, legal_analysis=s.get('description', ''), scope=s.get('legal_chain', ''),
                   manager_statutory=s.get('management'), release_peildatum=text(s.get('release_assessment', s.get('release'))),
                   transitions=s.get('transition'), uncertainties=[originals[x].get('question', originals[x].get('name', x)) for x in s.get('on_refs', [])])
        row['legal_chain'] = list(s.get('source_refs', []))
        for source_id in row['legal_chain']:
            if not any(x['key'] == source_id for x in legal_evidence):
                legal_evidence.append(dict(key=source_id, canonical_source_id=source_id))
        row['messages'] = []
        for m in messages.values():
            if m['standard_id'] != s['id']: continue
            message = copy.deepcopy(m); message['native_record'] = m
            if m.get('note_path'): checked(m['note_path'])
            elif len(message_notes.get(m['id'], set())) == 1: message['note_path'] = next(iter(message_notes[m['id']]))
            row['messages'].append(message)
        standards.append(row)

    routes, covered, route_ids = [], set(), set()
    flowmap = {r['id']: r for r in groups['flows']}
    for route in config.get('routes', []):
        ids = route['flow_ids']
        if not re.fullmatch('[a-z0-9-]+', route['id']) or route['id'] in route_ids or not route.get('name') or not ids or len(ids) != len(set(ids)) or set(ids) - flow_ids:
            raise ValueError('Ongeldige scope-leesroute')
        route_ids.add(route['id']); covered.update(ids); sheets = []
        for i in range(0, len(ids), 6):
            markup = shared['svg_sheet']([flowmap[x] for x in ids[i:i+6]], route['name'], route['id']+'-'+str(i//6))
            name = 'gegevensstromen-' + digest(markup.encode())[:24] + '.svg'; media[name] = markup.encode()
            sheets.append(dict(markup=markup, path='media/'+name, flow_ids=ids[i:i+6]))
        routes.append(dict(id=route['id'], name=route['name'], flow_ids=ids, sheets=sheets))
    if covered != flow_ids: raise ValueError('Niet alle scope-stromen hebben een leesroute')
    result = dict(schema_version='1.0', report_format='scope-json-v1', report_path=str(note.relative_to(v)),
                  register_path=str(path.relative_to(v)), report_name=note.stem, report_id=d['analysis_id'],
                  reference_date=d['reference_date'], test_date=None, routes=routes, sources=[],
                  validated_links=sorted(links), source_targets=source_targets,
                  scope_text=d.get('scope', '')+'\n'+d.get('coverage_statement', ''),
                  evidence_text='Eigen registerclaims; geen nieuwe juridische duiding of bewezen uitvoering.',
                  counts={k: len(x) for k, x in groups.items()}, native_report=d,
                  standards=standards, standards_register=dict(standards=standards, legal_evidence=legal_evidence,
                  technical_evidence=d.get('technical_sources', [])), standards_model_links=model_links, **groups)
    result['overall'] = shared['overall_diagram'](result, entities, media)
    return result, inputs
