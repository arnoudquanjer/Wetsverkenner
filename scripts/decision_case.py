"""Project an explicitly bound, source-backed example decision tree."""
from datetime import date
from change_overview import load_assessment

PROFILE = 'decision-case-v1'


def load(root, entry, catalog):
    return load_assessment(root, entry, catalog, PROFILE, 'decision-case-binding-v1', project,
                           'Voor deze analyserevisie is geen voorbeeldzaak geregistreerd.')


def project(analysis, sources, manifest, entry, ref):
    rows = {e['id']: e for e in analysis['elements']}
    if any(e['kind'] != 'assessment' or e['properties'].get('assessment_profile') != PROFILE
           for e in rows.values()):
        raise ValueError('Onbekend record in de voorbeeldzaak')
    metadata = [e for e in rows.values() if e['properties']['type'] == 'case']
    if len(metadata) != 1:
        raise ValueError('De voorbeeldzaak vereist één casusbeschrijving')
    case = metadata[0]
    meta = case['properties']
    if (meta['target_manifest_sha256'], meta['target_stand_id'], meta['target_revision'],
        manifest['reference_date']) != (entry['sha256'], entry['stand_id'], entry['revision'], entry['reference_date']):
        raise ValueError('Voorbeeldzaak hoort bij een andere stand, revisie of peildatum')
    if date.fromisoformat(meta['knowledge_date']) > date.fromisoformat(manifest['reference_date']):
        raise ValueError('Kennisdatum ligt na de peildatum')
    nodes = {key: row['properties'] for key, row in rows.items() if key != case['id']}
    visited = set()

    def visit(key, ancestors):
        if key in ancestors or key not in nodes:
            raise ValueError('Beslisboom bevat een cyclus of een ontbrekende stap')
        if key in visited:
            return
        node = nodes[key]
        choices = node['choices']
        if node['type'] not in ('question', 'outcome') or bool(choices) != (node['type'] == 'question'):
            raise ValueError('Onjuiste vertakkingen in de beslisboom')
        if choices and (len(choices) < 2 or len({c['label'] for c in choices}) != len(choices)
                        or sum(c.get('example') is True for c in choices) != 1):
            raise ValueError('Een vraag vereist onderscheiden antwoorden en één voorbeeldkeuze')
        for choice in choices:
            visit(choice['next'], ancestors | {key})
        visited.add(key)

    visit(meta['start'], set())
    if visited != set(nodes):
        raise ValueError('Er zijn onbereikbare beslisstappen')
    by_article = {row['id']: row for row in sources['articles']}
    by_doc = {row['id']: row for row in sources['documents']}
    evidence = {}
    for passage in sources['passages']:
        article = by_article[passage['article_id']]
        doc = by_doc[article['document_id']]
        evidence[passage['id']] = {
            'title': doc['title'], 'locator': passage['locator'] or article['locator'],
            'excerpt': passage['excerpt'], 'url': doc['official_url'], 'version': doc['version_date'],
            'status': doc['validity_status'],
        }
    checked = {c['subject_id']: c['reasoning'] for c in analysis['claims'] if c['field'] == '/properties'
               and c['subject_id'] in rows and c['value'] == rows[c['subject_id']]['properties']
               and set(c['source_refs']) == set(rows[c['subject_id']]['source_refs'])}
    if set(checked) != set(rows) or any(not row['source_refs'] for row in rows.values()):
        raise ValueError('Voorbeeldzaak mist bronbewijs bij een beslisstap')
    workplan = meta.get('workplan', [])
    for index, step in enumerate(workplan):
        refs = set(step['source_refs'])
        if not refs or not refs <= set(case['source_refs']) or not any(
                claim['subject_id'] == case['id'] and claim['field'] == f'/properties/workplan/{index}'
                and claim['value'] == step and set(claim['source_refs']) == refs
                for claim in analysis['claims']):
            raise ValueError('Uitvoeringsstap mist eigen bronbewijs')
    return {'available': True, 'case': {**case, 'reasoning': checked[case['id']]},
            'records': [{**rows[k], 'reasoning': checked[k]} for k in nodes],
            'sources': evidence, 'manifest': manifest, 'assessment': ref, 'issues': analysis['issues']}
