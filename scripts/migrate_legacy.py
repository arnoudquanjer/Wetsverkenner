#!/usr/bin/env python3
"""Migrate registered analysis stands without altering or re-interpreting source data."""
import argparse
import collections
import gc
import hashlib
import json
import os
from pathlib import Path
import re
from datetime import datetime, timezone
from migration_store import Store, Reader, digest, encoded, write_json

EXCLUDED_DIRS = {'.git', '.obsidian', '__pycache__', 'Invoer', 'Tijdelijk', 'Historie', 'Controle'}
DERIVED_JSON = {'Vergelijkingsbasis.json'}
COLLECTIONS = ('elements', 'relations', 'claims', 'sources', 'coverage', 'issues', 'lineage')


def load(p):
    return json.loads(Path(p).read_bytes())


def slug(value):
    return re.sub('[^a-z0-9]+', '-', value.lower()).strip('-')[:100]


def hash_file(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def walk(root, exclude=None):
    for base, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS and (exclude is None or Path(base) / d != exclude))
        for d in dirs:
            if (Path(base) / d).is_symlink():
                raise ValueError('Symlinkmap in invoer: ' + str(Path(base) / d))
        for name in sorted(names):
            p = Path(base) / name
            if p.is_symlink():
                raise ValueError('Symlink in invoer: ' + str(p))
            yield p


def discover(vault):
    result = []
    for base, dirs, files in os.walk(vault / 'Wetsanalyse'):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS | {'Tijdelijk', 'Invoer', 'Historie', 'Versiebeheer'})
        if 'analyse.json' not in files:
            continue
        folder = Path(base)
        regpath = folder / 'Beheer/Versiebeheer/Register.json'
        reg = load(regpath) if regpath.exists() else {}
        row = dict(id='dossierbasis-' + slug(folder.relative_to(vault).as_posix()), kind='dossier',
                   root=vault, folder=folder, title=folder.name, registrations=[], expected={})
        if regpath.exists():
            row['registrations'].append(regpath)
            protection = reg.get('protection')
            if protection:
                p = vault / protection['path']
                if hash_file(p) != protection['sha256']:
                    raise ValueError('Beschermingsregistratiehash wijkt af: ' + str(p))
                row['registrations'].append(p)
                protected = load(p)
                row['expected'].update(protected.get('files', {}))
        result.append(row)
        for entry in reg.get('workspaces', []):
            p = vault / entry['path']
            if hash_file(p) != entry['sha256']:
                raise ValueError('Werkstandregistratiehash wijkt af: ' + str(p))
            w = load(p)
            root = vault / w['root']
            if not root.resolve().is_relative_to(vault.resolve()):
                raise ValueError('Werkstand buiten vault')
            result.append(dict(id=w['id'], kind='werkstand', root=root, folder=root / Path(w['analysis_path']).parent,
                               title=w.get('label', folder.name), registrations=[p], expected={}))
        for entry in reg.get('versions', []):
            p = vault / entry['manifest']
            if hash_file(p) != entry['sha256']:
                raise ValueError('Versiemanifesthash wijkt af: ' + str(p))
            m = load(p)
            root = p.parent / 'files'
            result.append(dict(id=m['id'], kind='bewaarde-versie', root=root,
                               folder=root / Path(m['analysis_path']).parent, title=m.get('label', folder.name),
                               registrations=[p], expected=m.get('files', {})))
    return result


def origin(row, relative, pointer=''):
    return {'path': relative, 'pointer': pointer}


def migrate(vault, output, selection=None):
    vault, output = Path(vault).resolve(), Path(output).resolve()
    if output.is_relative_to(vault) or vault.is_relative_to(output):
        raise ValueError('Uitvoer mag bronvault niet overlappen')
    for forbidden in ('catalogus.json', 'archive', 'objects', 'analyses'):
        if (output / forbidden).exists():
            raise ValueError('Bestaande migratie wordt niet overschreven: ' + forbidden)
    output.mkdir(parents=True, exist_ok=True)
    store = Store(output)
    rows = discover(vault)
    if selection is not None:
        wanted = {x['stand_id']: x for x in selection['analyses']}
        rows = [r for r in rows if r['kind'] == 'werkstand' and r['id'] in wanted]
        if {r['id'] for r in rows} != set(wanted):
            raise ValueError('Geselecteerde werkstand ontbreekt')
        for r in rows:
            actual = load(r['folder'] / 'analyse.json')['scope']['reference_date']
            if actual != wanted[r['id']]['reference_date']:
                raise ValueError('Peildatum wijkt af voor geselecteerde wet')
    catalog = []
    external_records = {}
    diagnostics = []
    started = datetime.now(timezone.utc).isoformat()
    source_index = []
    for number, row in enumerate(rows, 1):
        print(json.dumps({'phase': 'migrate', 'stand': row['id'], 'index': number, 'total': len(rows)}, ensure_ascii=False), flush=True)
        root, folder = row['root'], row['folder']
        legacy_path = folder / 'analyse.json'
        a = load(legacy_path)
        header = {'schema_version': '3.1', 'profile': 'legacy-preserving-v1',
                  'analysis_id': a['analysis_id'], 'stand_id': row['id'], 'revision': 'migratie-1'}
        stand_key = slug(row['id']) + '-' + digest(str(folder.relative_to(vault)).encode())[:8]
        dest = output / 'analyses' / stand_key
        dest.mkdir(parents=True)
        scan_root = folder if row['kind'] == 'dossier' else root
        exclusion = folder / 'Beheer/Versiebeheer' if row['kind'] == 'dossier' else None
        all_files = list(walk(scan_root, exclusion))
        def reusable(p):
            if p.suffix.lower() in {'.py', '.pyc', '.cjs', '.js', '.css', '.log', '.zip', '.xlsx', '.archimate', '.bpmn', '.svg'}:
                return False
            if p.suffix.lower() == '.xml' and 'Modellen' in p.relative_to(root).parts:
                return False
            return p.name not in DERIVED_JSON and p.name != '.DS_Store'
        files = [p for p in all_files if reusable(p)]
        omitted = [str(p.relative_to(root)) for p in all_files if p not in files]
        # Required original sources are resolved only against this exact stand root.
        expected = row['expected']
        required = {law['local_path'] for law in a['scope'].get('laws', []) if law.get('local_path')}
        required |= set(expected)
        missing = []
        for relative in required:
            p = root / relative
            if not p.resolve().is_relative_to(root.resolve()) or p.is_symlink():
                raise ValueError('Onveilige bronverwijzing: ' + relative)
            if p.is_file():
                if p not in files:
                    files.append(p)
            else:
                missing.append(relative)
        files = sorted(set(files))
        recipes, by_path = [], {}
        total_bytes, expected_mismatches = 0, []
        for p in files:
            relative = p.relative_to(root).as_posix()
            recipe = store.archive_file(p)
            item = {'path': relative, **recipe}
            recipes.append(item)
            by_path[relative] = item
            total_bytes += item['size']
            source_index.append({'source': str(p.relative_to(vault)), 'sha256': item['sha256'], 'size': item['size']})
            if relative in expected and item['sha256'] != expected[relative]:
                expected_mismatches.append({'path': relative, 'expected': expected[relative], 'actual': item['sha256']})
        registration_refs = []
        for p in row['registrations']:
            rel = p.relative_to(vault).as_posix()
            if rel not in external_records:
                recipe = store.archive_file(p)
                external_records[rel] = {'path': rel, **recipe}
                source_index.append({'source': rel, 'sha256': recipe['sha256'], 'size': recipe['size']})
            registration_refs.append(external_records[rel])
        analysis_rel = legacy_path.relative_to(root).as_posix()
        collections_out = {}
        for key in COLLECTIONS:
            collections_out[key] = store.records(a.get(key, []), origin(row, analysis_rel, '/' + key))
        metadata = {k: v for k, v in a.items() if k not in COLLECTIONS}
        metadata_ref = store.obj(metadata)
        subjects = {x['id']: x for k in ('elements', 'relations') for x in a.get(k, [])}
        source_ids = {x['id'] for x in a.get('sources', [])}
        claim_ids = {x['id'] for x in a.get('claims', [])}
        dangling = []
        for key in ('elements', 'relations', 'claims'):
            for record in a.get(key, []):
                for s in record.get('source_refs', []):
                    if s not in source_ids:
                        dangling.append({'id': record['id'], 'field': 'source_refs', 'missing': s})
        for rel in a.get('relations', []):
            for key in ('source_id', 'target_id'):
                if rel[key] not in subjects:
                    dangling.append({'id': rel['id'], 'field': key, 'missing': rel[key]})
        for claim in a.get('claims', []):
            if claim['subject_id'] not in subjects:
                dangling.append({'id': claim['id'], 'field': 'subject_id', 'missing': claim['subject_id']})
        registers, concept_registers, model_indexes, texts = [], [], [], []
        for p in files:
            rel = p.relative_to(root).as_posix()
            recipe = by_path[rel]
            parts = p.relative_to(folder).parts if p.is_relative_to(folder) else ()
            archived = any(x in parts for x in ('Invoer','Historie','Tijdelijk','Revisies'))
            if p.suffix.lower() == '.md':
                raw = p.read_bytes()
                try:
                    body = raw.decode('utf-8-sig')
                    texts.append({'path': rel, 'format': 'markdown', 'body': body, 'original_sha256': recipe['sha256'], 'archival_input': archived})
                except UnicodeDecodeError:
                    diagnostics.append({'stand': row['id'], 'type': 'non_utf8_note_archived', 'path': rel})
            elif p.suffix.lower() == '.json' and p != legacy_path:
                category = parts[0] if parts else 'bronbestand'
                registers.append({'path': rel, 'category': category, 'archival_input': archived, 'file': recipe})
                # Extract only explicit current concept registers; archive copies remain fully available.
                if p.name == 'begrippen.json' and p.parent == folder/'Begrippen':
                    c = load(p)
                    concept_registers.append({'path': rel, 'metadata': store.obj({k: v for k, v in c.items() if not isinstance(v, list)}),
                        'collections': {k: store.records(v, origin(row, rel, '/' + k)) for k, v in c.items() if isinstance(v, list)}})
                if p.name in ('model.json', 'conceptueel-model.json') and not archived and parts and parts[0]=='Modellen':
                    model = load(p)
                    model_indexes.append({'path': rel, 'original_sha256': recipe['sha256'],
                        'metadata': store.obj({k: v for k, v in model.items() if not isinstance(v, list)}),
                        'collections': {k: store.records(v, origin(row, rel, '/' + k)) for k, v in model.items() if isinstance(v, list)}})
                    del model
        analyses = header | {'legacy_schema_version': a.get('schema_version'), 'metadata': metadata_ref,
                            'collections': collections_out, 'concept_registers': concept_registers,
                            'registers': store.records(registers), 'registrations': registration_refs,
                            'migration_status': 'imported_without_new_legal_review'}
        sources = header | {'passages': collections_out['sources'], 'laws': store.records(a['scope'].get('laws', [])),
                           'original_sources': store.records([x for x in recipes if x['path'] in required]),
                           'missing_sources': missing}
        documents = header | {'texts': store.records(texts), 'files': store.records(recipes)}
        models = header | {'models': model_indexes}
        payloads = {'analyse.json': analyses, 'bronnen.json': sources, 'documenten.json': documents, 'modellen.json': models}
        hashes = {}
        for name, value in payloads.items():
            hashes[name] = write_json(dest / name, value)['sha256']
        manifest = header | {'title': row['title'], 'reference_date': a['scope'].get('reference_date'),
                             'created_at': started, 'status': 'draft', 'files': hashes,
                             'origin': {'root': root.relative_to(vault).as_posix(), 'folder': folder.relative_to(root).as_posix(),
                                        'analysis_path': analysis_rel, 'analysis_sha256': by_path[analysis_rel]['sha256'], 'kind': row['kind']},
                             'counts': {key: len(a.get(key, [])) for key in COLLECTIONS},
                             'source_file_count': len(recipes), 'source_bytes': total_bytes}
        write_json(dest / 'manifest.json', manifest)
        report = {'stand': row['id'], 'missing_sources': missing, 'registered_hash_mismatches': expected_mismatches,
                  'omitted_derived_or_runtime_files': omitted,
                  'existing_reference_gaps': dangling, 'new_legal_review': False}
        diagnostics.append(report)
        catalog.append({'path': dest.relative_to(output).as_posix() + '/manifest.json', 'sha256': hash_file(dest / 'manifest.json'),
                        'analysis_id': a['analysis_id'], 'stand_id': row['id'], 'kind': row['kind'], 'title': row['title'],
                        'reference_date':manifest['reference_date'], 'revision':manifest['revision'],
                        'counts': manifest['counts'], 'source_file_count': len(recipes), 'source_bytes': total_bytes})
        del a, subjects, texts, recipes, by_path, model_indexes, collections_out, payloads
        gc.collect()
    # Preserve all version-control metadata and comparative reviews, not only registered manifests.
    for row in rows:
        if row['kind'] != 'dossier':
            continue
        version_root = row['folder'] / 'Beheer/Versiebeheer'
        if not version_root.exists():
            continue
        for base, dirs, names in os.walk(version_root):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS | {'Werkstanden', 'Versies'})
            for name in sorted(names):
                p = Path(base) / name
                rel = p.relative_to(vault).as_posix()
                if rel not in external_records:
                    recipe = store.archive_file(p)
                    external_records[rel] = {'path': rel, **recipe}
                    source_index.append({'source': rel, 'sha256': recipe['sha256'], 'size': recipe['size']})
    publication = vault / 'Wetsverkenner/instellingen.json'
    if publication.exists():
        recipe = store.archive_file(publication)
        rel = publication.relative_to(vault).as_posix()
        external_records[rel] = {'path': rel, **recipe}
        source_index.append({'source': rel, 'sha256': recipe['sha256'], 'size': recipe['size']})
    write_json(output / 'catalogus.json', {'schema_version': '3.1', 'profile': 'legacy-preserving-v1', 'created_at': started,
                                         'analyses': catalog, 'registrations': store.records(list(external_records.values()))})
    # store.records writes ordinary JSON objects and introduces no new byte blocks after finish.
    write_json(output / 'migratie-diagnostiek.json', {'schema_version': '3.1', 'diagnostics': diagnostics,
        'selection': selection or 'Alle geregistreerde standen',
        'excluded_runtime_directories': sorted(EXCLUDED_DIRS),
        'not_selected': 'Ongeregistreerde Tijdelijk-/herstelwerkmappen buiten de geregistreerde standroots zijn geen geselecteerde analysestand.'})
    write_json(output / 'invoer-inventaris.json', {'schema_version': '3.1', 'files': source_index})
    store.finish()
    print(json.dumps({'phase': 'migration_written', 'stands': len(catalog), 'source_files': len(source_index),
                      'source_bytes': sum(x['source_bytes'] for x in catalog), 'unique_archive_bytes': store.unique_bytes}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--selection', type=Path)
    args = parser.parse_args()
    migrate(args.vault, args.output, load(args.selection) if args.selection else None)


if __name__ == '__main__':
    main()
