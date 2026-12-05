"""Expose the exact source-backed motivation supplement for a selected revision."""
from change_overview import load_assessment

PROFILE = 'motivation-v1'


def load(root, entry, catalog):
    return load_assessment(root, entry, catalog, PROFILE, 'motivation-binding-v1', project,
                           'Voor deze analyserevisie is geen motivatieaanvulling geregistreerd.')


def project(analysis, sources, manifest, entry, ref):
    if (manifest['reference_date'] != entry['reference_date'] or
            not any(row['sha256'] == entry['sha256'] for row in analysis['lineage'])):
        raise ValueError('Motivatieaanvulling hoort bij een andere revisie of peildatum')
    articles = {row['id']: row for row in sources['articles']}
    documents = {row['id']: row for row in sources['documents']}
    passages = {}
    for row in sources['passages']:
        article = articles[row['article_id']]
        doc = documents[article['document_id']]
        passages[row['id']] = {
            'id': row['id'], 'quote': row['excerpt'], 'locator': row['locator'] or article['locator'],
            'source_title': doc['title'], 'official_url': doc['official_url'],
            'source_status': doc['validity_status'], 'version_date': doc['version_date'],
        }
    claims = {}
    for row in analysis['claims']:
        claims.setdefault(row['subject_id'], []).append(row)
    records = []
    for row in analysis['elements']:
        own = claims.get(row['id'], [])
        if (row['kind'] not in ('goal', 'driver') or not row['source_refs'] or
                not any(c['field'] == '/properties' and set(c['source_refs']) == set(row['source_refs']) for c in own)):
            raise ValueError('Motivatierecord mist een geldig type of veldbewijs')
        records.append({**row, 'claims': own, 'sources': [passages[s] for s in row['source_refs']]})
    return {'available': True, 'records': records, 'scope': analysis['scope'],
            'issues': analysis['issues'], 'manifest': manifest, 'assessment': ref}
