"""Explicit, hash-bound native assessments over an unchanged legacy event view.

Publications contain only a revision binding, never copied classifications.
Assessment and original evidence retain separate namespaces and statuses.
"""
import copy
import json
import re
from migration_store import safe, digest
from validate_bundle import validate
from source_store import source_bytes
from read_analysis import native_collection

PROFILE = 'process-relative-event-review-v1'
PUBLICATION = 'event-assessment-binding-v1'
CLASSES = {'extern_signaal', 'ketensignaal', 'samengesteld', 'intern_resultaat',
           'tijdsignaal', 'conditie', 'buiten_procesgrens'}


def binding(root, target_hash):
    if not re.fullmatch('[a-f0-9]{64}', target_hash):
        raise ValueError('Ongeldige manifesthash voor gebeurtenisbeoordeling')
    path = safe(root, 'publications/event-assessments-v1/' + target_hash + '.json')
    if not path.exists():
        return None, None
    raw = path.read_bytes(); item = json.loads(raw)
    if item.get('profile') != PUBLICATION or item.get('target_manifest_sha256') != target_hash:
        raise ValueError('Gebeurtenisbeoordeling hoort niet bij deze manifestversie')
    return item, digest(raw)


def load(root, publication, catalog):
    ref = publication['assessment']
    rows = [e for e in catalog.get('revisions', catalog['analyses'])
            if all(e.get(k) == ref.get(k) for k in ('analysis_id', 'stand_id', 'revision', 'sha256'))]
    if len(rows) != 1:
        raise ValueError('Exacte beoordelingsrevisie ontbreekt of is dubbel')
    path = safe(root, rows[0]['path']); raw = path.read_bytes()
    if digest(raw) != ref['sha256']:
        raise ValueError('Manifesthash van gebeurtenisbeoordeling wijkt af')
    manifest = json.loads(raw)
    if manifest.get('schema_version') != '4.0' or any(manifest[k] != ref[k] for k in ('analysis_id', 'stand_id', 'revision')):
        raise ValueError('Gebeurtenisbeoordeling vereist eigen native 4.0-revisie')
    validate(path.parent, repository=root)
    analysis = json.loads((path.parent / 'analyse.json').read_bytes())
    sources = json.loads((path.parent / 'bronnen.json').read_bytes())
    # A full original snapshot, not an unchecked label or name match, binds proof.
    original_docs = [d for d in sources['documents'] if d['sha256'] == publication['target_analysis_sha256']]
    manifest_docs = [d for d in sources['documents'] if d['sha256'] == publication['target_manifest_sha256']]
    if len(original_docs) != 1 or len(manifest_docs) != 1:
        raise ValueError('Beoordeling mist exact oorspronkelijk analyse- en manifestbewijs')
    original = json.loads(source_bytes(original_docs[0], path.parent, root))
    target_manifest = json.loads(source_bytes(manifest_docs[0], path.parent, root))
    if target_manifest.get('origin', {}).get('analysis_sha256') != publication['target_analysis_sha256']:
        raise ValueError('Analysesnapshot is niet de oorsprong van het gebonden manifest')
    return dict(manifest=manifest, manifest_sha256=ref['sha256'], analysis=analysis,
                original=original, target_manifest=target_manifest,
                sources=native_collection(path.parent, manifest, 'sources'))


def apply(data, review, manifest, target_hash):
    if data.get('projection_kind') != 'canonical-event-navigation-v1':
        raise ValueError('Aanvullende beoordeling vereist canonieke gebeurtenisweergave')
    if review['target_manifest'] != manifest or review['manifest']['reference_date'] != manifest['reference_date']:
        raise ValueError('Beoordeling wijkt af van eigen bronstand of peildatum')
    original = review['original']
    if original['analysis_id'] != manifest['analysis_id'] or original['scope']['reference_date'] != manifest['reference_date']:
        raise ValueError('Oorspronkelijk analysebewijs wijkt af')
    old_records = {r['id']: r for k in ('elements', 'relations') for r in original[k]}
    for r in data['elements'] + data['relations']:
        if old_records.get(r['id']) != r:
            raise ValueError('Oorspronkelijk beoordeeld record wijkt af: ' + r['id'])
    old_claims = {c['id']: c for c in original['claims']}
    if any(old_claims.get(c['id']) != c for c in data['claims']):
        raise ValueError('Oorspronkelijk bewijs wijkt af van beoordelingssnapshot')
    expected = {e['id'] for e in data['elements'] if e['kind'] == 'event'}
    assessed = {}; a = review['analysis']
    for e in a['elements']:
        p = e['properties']
        if e['kind'] != 'assessment' or p.get('assessment_profile') != PROFILE:
            raise ValueError('Onbekend gebeurtenisbeoordelingsprofiel')
        b = p['source_binding']; eid = b['event_id']
        identity = {k: manifest[k] for k in ('analysis_id', 'stand_id', 'revision', 'reference_date')}
        identity.update(manifest_sha256=target_hash, analysis_sha256=manifest['origin']['analysis_sha256'])
        if any(b.get(k) != v for k, v in identity.items()) or eid not in expected or eid in assessed:
            raise ValueError('Dubbele, onbekende of afwijkende gebeurtenisbinding')
        r = old_records.get(b['trigger_id'], {}); process = old_records.get(b['process_id'], {})
        if r.get('type') != 'triggers' or r.get('source_id') != eid or r.get('target_id') != b['process_id'] or process.get('kind') not in ('process', 'activity'):
            raise ValueError('Beoordeling mist eigen gerichte proceskoppeling')
        links = [r for r in data['relations'] if r['type'] == 'triggers' and r['source_id'] == eid]
        if len(links) != 1 or links[0]['id'] != b['trigger_id']:
            raise ValueError('Beoordeling dekt niet exact de eigen procesgrens')
        if p.get('classification') not in CLASSES or type(p.get('external_for_process')) is not bool:
            raise ValueError('Onbekende of onbesliste externe beoordeling')
        if p['external_for_process'] and p['classification'] not in ('extern_signaal', 'ketensignaal', 'samengesteld'):
            raise ValueError('Interne/termijnbeoordeling kan geen externe start zijn')
        own = [c for c in a['claims'] if c['subject_id'] == e['id']]
        if any(c['status'] == 'onopgelost' for c in own) or not any(c['field'] == '/properties' and c['value'] == p for c in own):
            raise ValueError('Beoordeling mist bruikbaar eigen veldbewijs')
        assessed[eid] = e
    if set(assessed) != expected:
        raise ValueError('Gebeurtenisbeoordeling dekt niet alle eigen gebeurtenissen')
    result = copy.deepcopy(data)
    result['assessment'] = {k: review[k] for k in ('manifest', 'manifest_sha256', 'sources')}
    result['assessment'].update(elements=a['elements'], claims=a['claims'], issues=a['issues'], reviews=a['reviews'])
    model = result['model']; all_clusters = model['event_clusters']
    by_event = {c['event_refs'][0]: c for c in all_clusters if len(c['event_refs']) == 1}
    if set(by_event) != expected:
        raise ValueError('Beoordeling kan niet op ontbrekende/onopgeloste procesingangen worden toegepast')
    model['reviewed_events'] = all_clusters
    model['event_clusters'] = []
    for row in model['event_coverage']:
        e = assessed[row['event_id']]; p = e['properties']; c = by_event[row['event_id']]
        c['assessment_id'] = e['id']
        c['registration_kind'] = 'external' if p['external_for_process'] else 'non_external'
        # Preserve the original cluster limits; show the superseding review explicitly.
        c['original_limits'] = c['limits']
        c['limits'] = [p['boundaries'], 'Aanvullende beoordeling; oorspronkelijke records, proceskoppeling en bewijs zijn ongewijzigd.']
        if p['external_for_process']:
            model['event_clusters'].append(c)
        row['original_assessment'] = {k: row[k] for k in ('classification', 'status', 'reason', 'cluster_refs')}
        row.update(classification=p['classification'], status='aanvullend_beoordeeld', reason=p['conclusion'],
                   assessment_id=e['id'], external_for_process=p['external_for_process'], cluster_refs=[c['id']])
    return result
