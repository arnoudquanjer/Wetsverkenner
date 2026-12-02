#!/usr/bin/env python3
"""Write a new manifest with payload hashes, then validate; never repair input."""
import argparse
import hashlib
import json
from pathlib import Path
from validate_bundle import FILES, check_schema, read, validate, CONTRACTS


def seal(folder, metadata):
    folder = Path(folder)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Eigen bundelmap ontbreekt of is een symlink')
    if {p.name for p in folder.iterdir()} != set(FILES):
        raise ValueError('Vereist vier payloads en nog geen manifest of overige bestanden')
    manifest = dict(metadata)
    manifest['files'] = {}
    for name in FILES:
        p = folder / name
        if p.is_symlink() or not p.is_file():
            raise ValueError('Onveilige payload: ' + name)
        manifest['files'][name] = hashlib.sha256(p.read_bytes()).hexdigest()
    check_schema(manifest, read(CONTRACTS / ('v4-manifest.schema.json' if manifest.get('schema_version')=='4.0' else 'manifest.schema.json')))
    target = folder / 'manifest.json'
    # Exclusive creation also guards a competing writer between listing and write.
    with target.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    try:
        return validate(folder)
    except Exception:
        target.unlink()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--metadata', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = seal(args.bundle, read(args.metadata))
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
