"""Exact shared source bytes in JSON; hashes, sizes and paths are closed by design."""
import base64,hashlib,json,os,tempfile
from pathlib import Path

def location(root,sha):
 if len(sha)!=64 or any(c not in '0123456789abcdef' for c in sha):raise ValueError('Ongeldige bronhash')
 path=Path(root)/'blobs/sources'/sha[:2]/(sha+'.json')
 if path.is_symlink() or not path.resolve().is_relative_to(Path(root).resolve()):raise ValueError('Onveilige bronblob')
 return path

def source_bytes(doc,folder=None,repository=None):
 ref=doc.get('raw_ref');inline=doc.get('raw_base64')
 if ref is not None:
  if inline is not None or ref['sha256']!=doc['sha256']:raise ValueError('Dubbele/afwijkende bronopslag')
  root=Path(repository) if repository else next((p for p in Path(folder).resolve().parents if (p/'catalogus.json').is_file() or (p/'registry/catalogus.json').is_file()),None)
  if root is None:raise ValueError('Bronblob vereist eigen repository of inline bronbytes')
  data=json.loads(location(root,ref['sha256']).read_bytes())
  if data.get('encoding')!='base64-source-v1' or data.get('sha256')!=ref['sha256']:raise ValueError('Ongeldig bronblobprofiel')
  raw=base64.b64decode(data['data'],validate=True)
  if type(ref['bytes']) is not int or len(raw)!=ref['bytes'] or data.get('bytes')!=len(raw):raise ValueError('Brongrootte wijkt af')
 else:
  if not isinstance(inline,str) or not inline:raise ValueError('Bronbytes ontbreken')
  raw=base64.b64decode(inline,validate=True)
 if hashlib.sha256(raw).hexdigest()!=doc['sha256']:raise ValueError('Bronhash wijkt af: '+doc['id'])
 return raw

def store(root,raw):
 sha=hashlib.sha256(raw).hexdigest();p=location(root,sha);data={'encoding':'base64-source-v1','sha256':sha,'bytes':len(raw),'data':base64.b64encode(raw).decode()};encoded=json.dumps(data,sort_keys=True,separators=(',',':')).encode()
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():
  old=json.loads(p.read_bytes())
  if old!=data:raise ValueError('Bestaande bronblob wijkt af')
 else:
  fd,tmp=tempfile.mkstemp(prefix='.pending-',dir=p.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(encoded);f.flush();os.fsync(f.fileno())
   try:os.link(tmp,p)
   except FileExistsError:
    if json.loads(p.read_bytes())!=data:raise ValueError('Bronblobconflict')
  finally:os.unlink(tmp)
 return {'sha256':sha,'bytes':len(raw)}
