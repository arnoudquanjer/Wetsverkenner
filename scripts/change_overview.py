"""Read an explicitly registered, immutable date-comparison assessment bundle."""
import json
from datetime import date
from migration_store import safe, digest
from validate_bundle import validate

PROFILE = 'date-change-overview-v1'
PUBLICATION = 'date-change-binding-v1'
SECTIONS = ('confirmed', 'conditional', 'proposals', 'not_new', 'coverage')


def load(root, entry, catalog):
    return load_assessment(root, entry, catalog, 'date-changes-v1', PUBLICATION, project,
                           'Voor deze analyserevisie is nog geen onderbouwde datumvergelijking geregistreerd.')


def load_assessment(root, entry, catalog, directory, profile, projector, missing_message):
    publication_path = safe(root, f"publications/{directory}/{entry['sha256']}.json")
    if not publication_path.exists():
        return {'available': False, 'records': [], 'message': missing_message}
    publication = json.loads(publication_path.read_bytes())
    if publication.get('profile') != profile or publication.get('target_manifest_sha256') != entry['sha256']:
        raise ValueError('Beoordeling hoort niet bij deze analyserevisie')
    ref = publication['assessment']
    matches = [r for r in catalog.get('revisions', catalog['analyses'])
               if all(r.get(k) == ref.get(k) for k in ('analysis_id', 'stand_id', 'revision', 'sha256'))]
    if len(matches) != 1:
        raise ValueError('Exacte beoordelingsrevisie ontbreekt of is dubbel')
    path = safe(root, matches[0]['path'])
    if digest(path.read_bytes()) != ref['sha256']:
        raise ValueError('Manifesthash beoordeling wijkt af')
    manifest = json.loads(path.read_bytes())
    if manifest.get('schema_version') != '4.0' or any(manifest.get(k) != ref.get(k) for k in ('analysis_id', 'stand_id', 'revision')):
        raise ValueError('Beoordelingsmanifest heeft een afwijkende identiteit')
    validate(path.parent, repository=root)
    analysis = json.loads((path.parent / 'analyse.json').read_bytes())
    source_data = json.loads((path.parent / 'bronnen.json').read_bytes())
    return projector(analysis, source_data, manifest, entry, ref)


def project(analysis, sources, manifest, entry, ref):
    metadata = [e for e in analysis['elements'] if e['properties'].get('assessment_profile') == PROFILE and e['properties'].get('section') == 'metadata']
    if len(metadata) != 1:
        raise ValueError('Vergelijkingsscope ontbreekt of is dubbel')
    meta = metadata[0]['properties']
    for field in ('from_date', 'to_date', 'knowledge_date'):
        date.fromisoformat(meta[field])
    if meta['target_manifest_sha256'] != entry['sha256'] or meta['target_stand_id'] != entry['stand_id'] or meta['target_revision'] != entry['revision']:
        raise ValueError('Vergelijkingsscope wijkt af van bronanalyse')
    if not meta['from_date'] < meta['to_date'] or manifest['reference_date'] != meta['to_date']:
        raise ValueError('Ongeldige richting of peildatum')
    claims = {}
    for c in analysis['claims']:
        claims.setdefault(c['subject_id'], []).append(c)
    articles = {a['id']: a for a in sources['articles']}
    documents = {d['id']: d for d in sources['documents']}
    passages = {p['id']: {**p, 'quote': p['excerpt'], 'locator': p.get('locator') or articles[p['article_id']]['locator'],
                'source_title': documents[articles[p['article_id']]['document_id']]['title'],
                'official_url': documents[articles[p['article_id']]['document_id']]['official_url'],
                'source_status': documents[articles[p['article_id']]['document_id']]['validity_status']}
                for p in sources['passages']}
    rows = []
    for e in analysis['elements']:
        p = e['properties']
        if e['kind'] != 'assessment' or p.get('assessment_profile') != PROFILE:
            raise ValueError('Onbekend vergelijkingsrecord')
        own = claims.get(e['id'], [])
        if not any(c['field'] == '/properties' and c['value'] == p for c in own):
            raise ValueError('Vergelijking mist eigen veldbewijs')
        if p['section'] == 'metadata':
            continue
        if p['section'] not in SECTIONS:
            raise ValueError('Onbekende vergelijkingsrubriek')
        if p['section'] == 'confirmed':
            if p.get('effective_date') != meta['to_date'] or not all(p.get('evidence_groups', {}).get(k) for k in ('before', 'after', 'timing')):
                raise ValueError('Bevestigde verandering mist oude/nieuwe situatie of ingangsbron')
        refs = set(e['source_refs'])
        for group in p.get('evidence_groups', {}).values():
            if not set(group) <= refs:
                raise ValueError('Vergelijkingsbewijs valt buiten eigen bronnen')
        rows.append({**e, 'claims': own, 'sources': [passages[s] for s in e['source_refs']]})
    return {'available': True, 'profile': PROFILE, 'metadata': meta, 'manifest': manifest,
            'assessment': ref, 'records': rows, 'issues': analysis['issues'],
            'counts': {section: sum(r['properties']['section'] == section for r in rows) for section in SECTIONS}}
