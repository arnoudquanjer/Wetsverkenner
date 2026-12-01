#!/usr/bin/env python3
"""Independent, read-only byte/record retention verification for imported stands."""
import argparse
import gc
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
from migration_store import Reader, safe, digest, encoded
from json_pool import compact

PAYLOADS = ('analyse.json', 'bronnen.json', 'documenten.json', 'modellen.json')


def load(path):
    return json.loads(Path(path).read_bytes())


def file_sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare_records(reader, ref, expected, label):
    require(ref['count'] == len(expected), 'Aantal records verschilt: ' + label)
    stream = iter(reader.records(ref))
    for value in expected:
        actual = next(stream)
        require(compact(actual) == compact(value), 'Recordinhoud/volgorde verschilt: ' + label)
    require(next(stream, None) is None, 'Extra records: ' + label)
    return len(expected)


def reconstruct(reader, descriptor):
    d = dict(reader.obj(descriptor['metadata']))
    for key, ref in descriptor['collections'].items():
        d[key] = list(reader.records(ref))
    return d


def validate_imported(root, manifest_path, reader=None, check_bytes=True):
    root = Path(root)
    reader = reader or Reader(root)
    path = safe(root, manifest_path)
    m = load(path)
    require(m['schema_version'] == '3.1' and m['profile'] == 'legacy-preserving-v1', 'Onbekend migratieprofiel')
    require(m['status'] == 'draft', 'Migratie mag geen juridische review toekennen')
    require(set(m['files']) == set(PAYLOADS), 'Onjuiste migratiepayloads')
    require({x.name for x in path.parent.iterdir()} == {'manifest.json', *PAYLOADS}, 'Extra/ontbrekende bundelingangen')
    data = {}
    for name in PAYLOADS:
        p = path.parent / name
        require(not p.is_symlink() and file_sha(p) == m['files'][name], 'Payloadhash wijkt af: ' + name)
        d = load(p)
        for key in ('schema_version', 'profile', 'analysis_id', 'stand_id', 'revision'):
            require(d[key] == m[key], 'Revisie-/standvermenging: ' + name)
        data[name] = d
    a, b, d, models = [data[x] for x in PAYLOADS]
    recipes = {}
    byte_count = 0
    for recipe in reader.records(d['files']):
        require(recipe['path'] not in recipes, 'Dubbel bronpad')
        safe(root, recipe['path'])  # Reject traversal; does not open a file at this virtual path.
        recipes[recipe['path']] = recipe
        if check_bytes and recipe.get('encoding') != 'shared-json-v1':
            for block in reader.file_bytes(recipe):
                byte_count += len(block)
    require(len(recipes) == m['source_file_count'], 'Bestandsaantal verschilt')
    require(sum(x['size'] for x in recipes.values()) == m['source_bytes'], 'Invoerbyteaantal verschilt')
    source_recipe = recipes[m['origin']['analysis_path']]
    require(source_recipe['sha256'] == m['origin']['analysis_sha256'], 'Verkeerde oorspronkelijke analyse')
    original = reader.file_json(source_recipe)
    reconstructed = reader.obj(a['metadata'])
    counts = {}
    for key, ref in a['collections'].items():
        counts[key] = compare_records(reader, ref, original.get(key, []), m['stand_id'] + '/' + key)
        reconstructed[key] = list(reader.records(ref))
    # Absence versus an explicitly empty collection is retained by original metadata.
    for key in set(reconstructed) - set(original):
        require(reconstructed[key] == [], 'Onverwachte nieuwe inhoud')
        del reconstructed[key]
    require(compact(reconstructed) == compact(original), 'Volledige analyse-roundtrip verschilt')
    require(original['analysis_id'] == m['analysis_id'], 'Analyse-ID veranderd')
    require(counts == m['counts'], 'Manifestcollectietellingen verschillen')
    compare_records(reader, b['passages'], original.get('sources', []), 'bronpassages')
    compare_records(reader, b['laws'], original['scope'].get('laws', []), 'bronselectie')
    source_binding_differences=[]
    for law in original['scope'].get('laws',[]):
        relative=law.get('local_path')
        if relative and relative not in b['missing_sources']:
            require(relative in recipes,'Vereist brondocument is niet meegenomen: '+relative)
            if law.get('sha256') and law['sha256']!=recipes[relative]['sha256']:
                source_binding_differences.append({'path':relative,'recorded_sha256':law['sha256'],'actual_sha256':recipes[relative]['sha256']})
    for recipe in reader.records(b['original_sources']):
        require(recipe == recipes[recipe['path']], 'Bronverwijzing komt uit andere stand')
    del reconstructed,original
    concept_count = 0
    for c in a['concept_registers']:
        before = reader.file_json(recipes[c['path']])
        after = reconstruct(reader, c)
        require(compact(before) == compact(after), 'Begrippenregister/URI/bewijs veranderd: ' + c['path'])
        concept_count += len(before.get('concepts', []))
    model_count = 0
    for model in models['models']:
        before = reader.file_json(recipes[model['path']])
        after = reconstruct(reader, model)
        require(compact(before) == compact(after), 'Modelrecords/bewijs/views veranderd: ' + model['path'])
        model_count += 1
    text_count = 0
    for note in reader.records(d['texts']):
        recipe = recipes[note['path']]
        raw = b''.join(reader.file_bytes(recipe))
        require(raw.decode('utf-8-sig') == note['body'], 'Notitietekst veranderd: ' + note['path'])
        require(note['original_sha256'] == recipe['sha256'], 'Notitieherkomst veranderd')
        text_count += 1
    for register in reader.records(a['registers']):
        require(register['file'] == recipes[register['path']], 'Register komt uit andere stand')
    return {'stand_id': m['stand_id'], 'status': 'passed', 'counts': counts, 'concepts': concept_count,
            'models': model_count, 'texts': text_count, 'files': len(recipes), 'verified_bytes': byte_count,
            'existing_source_binding_differences':source_binding_differences,'existing_missing_full_sources':b['missing_sources']}


def verify_repository(root, source_vault=None):
    root = Path(root).resolve()
    reader = Reader(root)
    catalog = load(root / 'catalogus.json')
    require(catalog['schema_version'] == '3.1', 'Verkeerde catalogusversie')
    rows = []
    ids = set()
    for i, entry in enumerate(catalog['analyses'], 1):
        print(json.dumps({'phase': 'verify', 'index': i, 'total': len(catalog['analyses']), 'stand': entry['stand_id']}), flush=True)
        require(entry['stand_id'] not in ids, 'Dubbele stand-ID')
        ids.add(entry['stand_id'])
        require(file_sha(safe(root, entry['path'])) == entry['sha256'], 'Catalogusmanifesthash verschilt')
        row = validate_imported(root, entry['path'], reader)
        require(row['counts'] == entry['counts'], 'Catalogustellingen verschillen')
        rows.append(row)
        gc.collect()
    registrations = list(reader.records(catalog['registrations']))
    for item in registrations:
        if item.get('encoding') == 'shared-json-v1':
            reader.file_json(item)
        else:
            for _ in reader.file_bytes(item):
                pass
    original_files = 0
    semantic_files = 0
    if source_vault is not None:
        vault = Path(source_vault).resolve()
        recipes_by_source = {}
        for entry in catalog['analyses']:
            m = load(safe(root, entry['path']))
            d = load(safe(root, str(Path(entry['path']).parent / 'documenten.json')))
            for recipe in reader.records(d['files']):
                source = (Path(m['origin']['root']) / recipe['path']).as_posix()
                recipes_by_source[source] = recipe
        recipes_by_source.update({x['path']: x for x in registrations})
        for item in load(root / 'invoer-inventaris.json')['files']:
            p = safe(vault, item['source'])
            require(p.is_file() and p.stat().st_size == item['size'] and file_sha(p) == item['sha256'],
                    'Oorspronkelijk bestand gewijzigd: ' + item['source'])
            original_files += 1
            recipe = recipes_by_source[item['source']]
            if recipe.get('encoding') == 'shared-json-v1':
                original = load(p)
                require(reader.pool.compare(recipe['root'], original),
                        'Genormaliseerde JSON verliest inhoud: ' + item['source'])
                semantic_files += 1
                del original
                if semantic_files % 100 == 0:
                    print(json.dumps({'phase':'originals_compared','files':original_files,'json':semantic_files}),flush=True)
    report = {'schema_version': '3.1', 'status': 'passed', 'verified_at': datetime.now(timezone.utc).isoformat(),
              'stands': rows, 'original_files_rehashed_unchanged': original_files,
              'json_files_compared_with_independent_stdlib_parser': semantic_files,
              'archive_packs_verified': len(reader.verified_packs),
              'registrations_verified': len(registrations),
              'checks': ['Payload- en objecthashes', 'Bron- en notitiebytes herstelbaar; JSON semantisch genormaliseerd',
                         'Exacte canonieke recordwaarden en volgorde', 'Begrips-IDs, URI’s en bewijs',
                         'Modelrecords, views en beslissingen', 'Notitietekstbehoud', 'Standisolatie'],
              'limits': ['Geen nieuwe juridische of menselijke review.',
                         'Bestaande lacunes en afwijkingen staan ongewijzigd in migratie-diagnostiek.json.',
                         'Ongeregistreerde externe tijdelijke/herstelmappen zijn geen geselecteerde analysestand.']}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('--source-vault', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        report = verify_repository(args.repository, args.source_vault)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False))
        return 1
    if args.report:
        with args.report.open('x', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write('\n')
    print(json.dumps({'phase': 'verified', 'status': report['status'], 'stands': len(report['stands']),
                      'original_files_rehashed_unchanged': report['original_files_rehashed_unchanged']}), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
