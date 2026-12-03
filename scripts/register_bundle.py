#!/usr/bin/env python3
"""Validate and register immutable native revisions; reuse exact source blobs."""
import argparse,copy,fcntl,hashlib,json,os,shutil,tempfile
from pathlib import Path
from validate_bundle import validate,FILES,read
from migration_store import safe
from source_store import source_bytes,store

def encoded(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def catalog_path(root):
 return safe(root,'registry/catalogus.json') if (root/'registry/catalogus.json').exists() else safe(root,'catalogus.json')
def atomic(path,data):
 fd,name=tempfile.mkstemp(prefix='.pending-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(encoded(data));f.flush();os.fsync(f.fileno())
  os.replace(name,path)
 finally:
  if os.path.exists(name):os.unlink(name)

def register(root,bundle,select_revision=False):
 root=Path(root).resolve();bundle=Path(bundle)
 if bundle.is_symlink():raise ValueError('Bundelmap is een symlink')
 bundle=bundle.resolve();manifest=read(bundle/'manifest.json')
 if manifest['schema_version']!='4.0':raise ValueError('Registratie schrijft uitsluitend nieuwe native 4.0-revisies; geen automatische legacy-migratie')
 validate(bundle)
 root.mkdir(parents=True,exist_ok=True)
 if (root/'.registration.lock').is_symlink():raise ValueError('Onveilige registratielock')
 with (root/'.registration.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);path=catalog_path(root);catalog=read(path) if path.exists() else {'schema_version':'4.0','analyses':[]}
  prior=next((x for x in catalog['analyses'] if x['stand_id']==manifest['stand_id']),None)
  revisions=list(catalog.get('revisions',catalog['analyses']))
  if any(x['stand_id']==manifest['stand_id'] and x['revision']==manifest['revision'] for x in revisions):raise ValueError('Deze stand/revisie is al geregistreerd')
  if prior and not select_revision:raise ValueError('Nieuwe revisie vereist expliciet --select-revision; bestaande selectie blijft intact')
  if prior and (prior['analysis_id']!=manifest['analysis_id'] or prior.get('reference_date')!=manifest['reference_date']):raise ValueError('Andere analyse/peildatum vereist eigen stand-ID')
  target_id=sha(encoded([manifest['analysis_id'],manifest['stand_id'],manifest['revision']]))
  parent=safe(root,'analyses');parent.mkdir(exist_ok=True);target=parent/('native4-'+target_id)
  if target.exists():raise ValueError('Bestaande revisiemap wordt niet overschreven')
  staging=Path(tempfile.mkdtemp(prefix='.incoming-',dir=parent));moved=False;committed=False
  try:
   data={name:read(bundle/name) for name in FILES};b=data['bronnen.json'];raw_bytes=0
   for doc in b['documents']:
    raw=source_bytes(doc,folder=bundle);raw_bytes+=len(raw);doc['raw_ref']=store(root,raw);doc['raw_base64']=None
   output=copy.deepcopy(manifest);output['files']={}
   for name,value in data.items():
    raw=encoded(value);(staging/name).write_bytes(raw);output['files'][name]=sha(raw)
   raw=encoded(output);(staging/'manifest.json').write_bytes(raw);validate(staging,repository=root)
   entry={'path':str((target/'manifest.json').relative_to(root)),'sha256':sha(raw),'schema_version':'4.0','analysis_id':manifest['analysis_id'],'stand_id':manifest['stand_id'],'revision':manifest['revision'],'title':manifest['title'],'reference_date':manifest['reference_date'],'kind':'native','counts':{**{k:len(data['analyse.json'][k]) for k in ('elements','relations','claims','coverage','issues','lineage')},'sources':len(b['passages']),'models':len(data['modellen.json']['models'])},'input_manifest_sha256':sha((bundle/'manifest.json').read_bytes())}
   new=copy.deepcopy(catalog);new['analyses']=[x for x in new['analyses'] if x['stand_id']!=manifest['stand_id']]+[entry];new['revisions']=revisions+[entry]
   registry=safe(root,'registry');registry.mkdir(exist_ok=True);destination=registry/'catalogus.json'
   if destination.is_symlink():raise ValueError('Onveilige catalogus')
   os.rename(staging,target);moved=True;atomic(destination,new);committed=True
   return {'status':'registered','entry':entry,'source_bytes':raw_bytes,'bundle_bytes':sum(p.stat().st_size for p in target.iterdir()),'preserved_prior_revision':prior,'source_storage':'content-addressed-json','history_entries':len(new['revisions'])}
  finally:
   if not moved:shutil.rmtree(staging)
   elif not committed:shutil.rmtree(target)

def export(root,stand,revision,output):
 root=Path(root);c=read(catalog_path(root));rows=c.get('revisions',c['analyses']);entry=next((r for r in rows if r['stand_id']==stand and r['revision']==revision),None)
 if not entry:raise ValueError('Onbekende stand/revisie')
 folder=safe(root,entry['path']).parent
 if sha((folder/'manifest.json').read_bytes())!=entry['sha256']:raise ValueError('Revisiehash wijkt af')
 validate(folder,repository=root);out=Path(output)
 if out.exists():raise ValueError('Export vereist een nieuwe map')
 out.mkdir(parents=True)
 try:
  import base64
  manifest=read(folder/'manifest.json')
  for name in FILES:
   data=read(folder/name)
   if name=='bronnen.json':
    for doc in data['documents']:doc['raw_base64']=base64.b64encode(source_bytes(doc,folder,root)).decode();doc['raw_ref']=None
   raw=encoded(data);(out/name).write_bytes(raw);manifest['files'][name]=sha(raw)
  (out/'manifest.json').write_bytes(encoded(manifest));return validate(out)
 except Exception:
  shutil.rmtree(out);raise

def revisions(root):
 c=read(catalog_path(Path(root)));return {'selected':c['analyses'],'revisions':c.get('revisions',c['analyses'])}

def select(root,stand,revision):
 root=Path(root).resolve()
 if not root.is_dir():raise ValueError('Repository ontbreekt')
 if (root/'.registration.lock').is_symlink():raise ValueError('Onveilige registratielock')
 with (root/'.registration.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);c=read(catalog_path(root));rows=c.get('revisions',c['analyses']);entry=next((x for x in rows if x['stand_id']==stand and x['revision']==revision),None)
  if not entry:raise ValueError('Onbekende stand/revisie')
  folder=safe(root,entry['path']).parent
  if sha((folder/'manifest.json').read_bytes())!=entry['sha256']:raise ValueError('Revisiehash wijkt af')
  validate(folder,repository=root);before=next((x for x in c['analyses'] if x['stand_id']==stand),None)
  if before==entry:return {'status':'already_selected','entry':entry}
  c['analyses']=[x for x in c['analyses'] if x['stand_id']!=stand]+[entry]
  from datetime import datetime,timezone
  c.setdefault('selection_events',[]).append({'stand_id':stand,'previous_manifest_sha256':before['sha256'] if before else None,'selected_manifest_sha256':entry['sha256'],'selected_at':datetime.now(timezone.utc).isoformat()})
  registry=safe(root,'registry');registry.mkdir(exist_ok=True);atomic(registry/'catalogus.json',c)
  return {'status':'selected','entry':entry,'previous':before}

def verify(root,include_legacy=False):
 root=Path(root).resolve();data=revisions(root);checked=[];skipped=[]
 for entry in data['revisions']:
  path=safe(root,entry['path']);m=read(path)
  if sha(path.read_bytes())!=entry['sha256']:raise ValueError('Revisiehash wijkt af')
  if m['schema_version']!='4.0' and not include_legacy:skipped.append(entry['path']);continue
  validate(path.parent,repository=root);checked.append(entry['path'])
 return {'status':'passed','checked_revisions':checked,'legacy_not_revalidated':skipped,'limits':['Integriteits-/contractcontrole, geen juridische actualiteits- of volledigheidsverklaring.']}

def main():
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
 r=sub.add_parser('register');r.add_argument('repository',type=Path);r.add_argument('bundle',type=Path);r.add_argument('--select-revision',action='store_true')
 e=sub.add_parser('export');e.add_argument('repository',type=Path);e.add_argument('--stand',required=True);e.add_argument('--revision',required=True);e.add_argument('--output',type=Path,required=True)
 l=sub.add_parser('list');l.add_argument('repository',type=Path)
 t=sub.add_parser('select');t.add_argument('repository',type=Path);t.add_argument('--stand',required=True);t.add_argument('--revision',required=True)
 v=sub.add_parser('verify');v.add_argument('repository',type=Path);v.add_argument('--include-legacy',action='store_true')
 a=p.parse_args()
 try:result=register(a.repository,a.bundle,a.select_revision) if a.action=='register' else export(a.repository,a.stand,a.revision,a.output) if a.action=='export' else revisions(a.repository) if a.action=='list' else select(a.repository,a.stand,a.revision) if a.action=='select' else verify(a.repository,a.include_legacy);print(json.dumps(result,ensure_ascii=False,indent=2))
 except (ValueError,OSError,KeyError) as exc:print(json.dumps({'status':'failed','error':str(exc)},ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__':main()
