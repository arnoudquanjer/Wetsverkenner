#!/usr/bin/env python3
"""Read paged canonical records from a migrated JSON repository."""
import argparse
import itertools
import json
from pathlib import Path
from migration_store import Reader, safe, digest


def catalog(root):
 path=root/'registry/catalogus.json';return json.loads((path if path.exists() else root/'catalogus.json').read_bytes())


def native_collection(folder,manifest,collection):
 targets={'sources':('bronnen.json','passages'),'documents':('documenten.json','documents'),'models':('modellen.json','models')}
 name,key=targets.get(collection,('analyse.json',collection))
 p=folder/name
 if p.is_symlink() or digest(p.read_bytes())!=manifest['files'][name]:raise ValueError('Native payloadhash wijkt af')
 data=json.loads(p.read_bytes())
 for field in ('schema_version','analysis_id','stand_id','revision'):
  if data[field]!=manifest[field]:raise ValueError('Native stand/revisie wijkt af')
 if collection=='sources':
  docs={d['id']:d for d in data['documents']};articles={a['id']:a for a in data['articles']}
  return [{**p,'law_id':articles[p['article_id']]['document_id'],'article':articles[p['article_id']]['number'],'excerpt_kind':'quote','source_status':docs[articles[p['article_id']]['document_id']]['validity_status'],'official_url':docs[articles[p['article_id']]['document_id']]['official_url']} for p in data['passages']]
 if collection=='concepts':return [x for x in data['elements'] if x['kind']=='concept']
 if key not in data or not isinstance(data[key],list):raise ValueError('Onbekende native collectie')
 return data[key]


def records(root,stand,collection):
 root=Path(root);c=catalog(root)
 entry=next((x for x in c['analyses'] if x['stand_id']==stand),None)
 if entry is None:raise ValueError('Onbekende analysestand')
 mp=safe(root,entry['path'])
 if digest(mp.read_bytes())!=entry['sha256']:raise ValueError('Catalogushash wijkt af')
 m=json.loads(mp.read_bytes());p=mp.parent/'analyse.json'
 if digest(p.read_bytes())!=m['files']['analyse.json']:raise ValueError('Analyse-inganghash wijkt af')
 a=json.loads(p.read_bytes())
 if m['schema_version'] in ('3.0','4.0'):
  yield from native_collection(mp.parent,m,collection)
  return
 r=Reader(root)
 if collection in a['collections']:
  yield from r.records(a['collections'][collection])
 elif collection=='concepts':
  for register in a['concept_registers']:
   if 'concepts' in register['collections']:yield from r.records(register['collections']['concepts'])
 elif collection=='registers':yield from r.records(a['registers'])
 else:raise ValueError('Onbekende collectie')


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('repository',type=Path);p.add_argument('--stand');p.add_argument('--collection',default='elements');p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=20);a=p.parse_args()
 try:
  if a.stand:
   if a.offset<0 or not 1<=a.limit<=1000:raise ValueError('Ongeldige offset/limit')
   result={'stand_id':a.stand,'collection':a.collection,'offset':a.offset,'records':list(itertools.islice(records(a.repository,a.stand,a.collection),a.offset,a.offset+a.limit))}
  else:result={'analyses':catalog(a.repository)['analyses']}
  print(json.dumps(result,ensure_ascii=False,indent=2));return 0
 except (OSError,ValueError,KeyError) as e:
  print(json.dumps({'status':'failed','error':str(e)},ensure_ascii=False));return 1


if __name__=='__main__':raise SystemExit(main())
