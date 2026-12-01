#!/usr/bin/env python3
"""Retain authoritative XLSX/ZIP source attachments, without copying generated backups."""
import argparse
import json
from pathlib import Path
from migration_store import Store, Reader, encoded, digest


def rewrite(path,value):path.write_bytes(encoded(value))


def complete(root,vault):
 root=Path(root);vault=Path(vault);reader=Reader(root);store=Store(root)
 index=json.loads((root/'pool/index.json').read_bytes())
 store.pool.entries=reader.pool.entries;store.pool.schemas=reader.pool.schemas;store.pool.original_values=index['unique_values'];store.pool.shared_values=index['reused_values']
 store.blocks=json.loads((root/'archive/index.json').read_bytes())['blocks']
 catalog=json.loads((root/'catalogus.json').read_bytes());inventory=json.loads((root/'invoer-inventaris.json').read_bytes());diag=json.loads((root/'migratie-diagnostiek.json').read_bytes());added=0
 for entry in catalog['analyses']:
  mp=root/entry['path'];m=json.loads(mp.read_bytes());folder=mp.parent;dp=folder/'documenten.json';sp=folder/'bronnen.json'
  docs=json.loads(dp.read_bytes());sources=json.loads(sp.read_bytes());recipes=list(reader.records(docs['files']));known={x['path'] for x in recipes};new=[]
  source_root=vault/m['origin']['root']
  for p in sorted(source_root.rglob('*')):
   if not p.is_file() or p.suffix.lower() not in {'.xlsx','.zip'}:continue
   relative=p.relative_to(source_root)
   if any(x in relative.parts for x in ['Invoer','Tijdelijk','Historie','Controle','__pycache__']):continue
   if 'Beheer' in relative.parts and 'Bronnen' not in relative.parts:continue
   if relative.as_posix() in known:continue
   recipe={'path':relative.as_posix(),**store.archive_file(p)};new.append(recipe);added+=1
   inventory['files'].append({'source':p.relative_to(vault).as_posix(),'sha256':recipe['sha256'],'size':recipe['size']})
  if not new:continue
  docs['files']=store.records(sorted(recipes+new,key=lambda x:x['path']))
  sources['original_sources']=store.records(list(reader.records(sources['original_sources']))+new)
  rewrite(dp,docs);rewrite(sp,sources)
  m['files']['documenten.json']=digest(dp.read_bytes());m['files']['bronnen.json']=digest(sp.read_bytes())
  m['source_file_count']+=len(new);m['source_bytes']+=sum(x['size'] for x in new);rewrite(mp,m)
  entry['sha256']=digest(mp.read_bytes());entry['source_file_count']=m['source_file_count'];entry['source_bytes']=m['source_bytes']
  for row in diag['diagnostics']:
   if row.get('stand')==m['stand_id']:
    row['omitted_derived_or_runtime_files']=[x for x in row['omitted_derived_or_runtime_files'] if x not in {n['path'] for n in new}]
 rewrite(root/'catalogus.json',catalog);rewrite(root/'invoer-inventaris.json',inventory);rewrite(root/'migratie-diagnostiek.json',diag)
 store.flush_pack();rewrite(root/'archive/index.json',{'format':'archive-index-v1','blocks':store.blocks});store.pool.finish()
 print(json.dumps({'phase':'source_binaries_retained','count':added}))


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('repository',type=Path);p.add_argument('--vault',type=Path,required=True);a=p.parse_args();complete(a.repository,a.vault)
