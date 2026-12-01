#!/usr/bin/env python3
"""Read-only smoke test of running Wetsverkenner + Wetsanalyse; no data copies."""
import argparse
import json
import time
from urllib.parse import urlencode, quote
from urllib.request import urlopen


def run(base):
    checks = []
    def get(path, **params):
        start = time.monotonic()
        with urlopen(base.rstrip('/') + path + ('?' + urlencode(params) if params else ''), timeout=180) as r:
            data = json.load(r)
        checks.append({'route': path, 'seconds': round(time.monotonic()-start, 2), 'passed': True})
        return data
    health = get('/health')
    assert health['service'] == 'wetsverkenner' and health['upstream']['readonly']
    catalog = get('/api/analyses')
    assert len(catalog['analyses']) == 7
    for a in catalog['analyses']:
        prefix = '/api/analyses/' + quote(a['stand_id'], safe='')
        manifest = get(prefix + '/manifest')
        assert manifest['stand_id'] == a['stand_id'] and manifest['revision'] == a['revision']
        assert manifest['reference_date'] == a['reference_date']
        rows = get(prefix + '/elements', limit=1)
        assert rows['stand_id'] == a['stand_id'] and rows['total'] == a['counts']['elements'] and len(rows['records']) == 1
    stand = 'schuldhulpverlening-2026-07-01'
    prefix = '/api/analyses/' + stand
    rows = get(prefix + '/elements', limit=1)
    record = rows['records'][0]
    result = get(prefix + '/elements', id=record['id'], limit=1)
    assert result['total'] == 1 and result['records'][0] == record
    result = get(prefix + '/elements', q=record['id'], kind=record['kind'], limit=1)
    assert result['records'] and result['records'][0]['id'] == record['id']
    result = get(prefix + '/relations', subject=record['id'], limit=100)
    assert all(record['id'] in (r['source_id'],r['target_id']) for r in result['records'])
    for source in record['source_refs'][:1]:
        result = get(prefix + '/sources', id=source, limit=1)
        assert result['records'][0]['id'] == source and result['records'][0]['excerpt']
    for collection in ('concepts', 'documents', 'models', 'issues', 'coverage', 'claims'):
        result = get(prefix + '/' + collection, limit=1)
        assert result['records'], collection
        if collection == 'models':
            model = get(prefix + '/models', id=result['records'][0]['id'], limit=1)['records'][0]
            assert model['elements'] and model['relations']
    return {'status': 'passed', 'checks': checks, 'scope': 'HTTP integration, selected stands, exact ID evidence, explicit relationships, existing model JSON. No legal review.'}


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://localhost:8082');args=parser.parse_args()
    print(json.dumps(run(args.url),ensure_ascii=False,indent=2))
