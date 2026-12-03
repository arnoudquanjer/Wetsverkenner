"""Apply a reviewed, read-only mapping for one exact manifest and report."""
import json
from migration_store import safe


def apply(root, manifest_hash, report_hash, flows, citations, sources):
    path = safe(root, f'publications/flow-citation-reviews-v1/{manifest_hash}.json')
    if not path.exists():
        return
    review = json.loads(path.read_bytes())
    if (review.get('profile'), review.get('target_manifest_sha256'), review.get('report_sha256')) != (
            'flow-citation-review-v1', manifest_hash, report_hash):
        raise ValueError('Bronbeoordeling hoort niet bij deze analyse- en rapportversie')

    flow_names = {row['id']: row['name'] for row in flows}
    source_index = {row['id']: row for row in sources}
    updates = []
    seen = set()
    for row in review['flows']:
        flow_id = row['flow_id']
        if flow_id in seen or flow_names.get(flow_id) != row['name']:
            raise ValueError('Bronbeoordeling mist een exacte stroomidentiteit')
        seen.add(flow_id)
        original = {(c['label'], c['url']): c for c in citations.get(flow_id, [])}
        assessed = {(c['label'], c['url']): c for c in row['citations']}
        if (len(assessed) != len(row['citations']) or original.keys() != assessed.keys()
                or any(c['source_id'] for c in original.values())):
            raise ValueError('Bronbeoordeling wijkt af van de open rapportverwijzingen')
        for key, finding in assessed.items():
            citation = original[key]
            ids = finding['source_ids']
            if (not citation['instrument_id'] or finding['instrument_id'] != citation['instrument_id']
                    or len(ids) != len(set(ids)) or (not ids and not finding.get('remaining'))
                    or any(source_index.get(s, {}).get('law_id') != citation['instrument_id']
                           or not source_index[s].get('excerpt') for s in ids)):
                raise ValueError('Bronbeoordeling verwijst naar ongeldige eigen passages')
            updates.append((citation, {
                'reviewed_passages': [{'id': s, 'kind': source_index[s].get('excerpt_kind'),
                                       'locator': source_index[s].get('locator')} for s in ids],
                'reviewed_relation': finding.get('relation'),
                'remaining': finding.get('remaining'),
            }))
    for citation, fields in updates:
        citation.update(fields)
