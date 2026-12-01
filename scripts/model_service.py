"""Read exact, hash-pinned original model scenes; no model/layout derivation."""
import base64,gzip,io,json,math
from collections import OrderedDict
from pathlib import Path
from migration_store import safe,digest
from detail_service import selected_records,source_refs

INDEX_CACHE=OrderedDict();SCENE_CACHE=OrderedDict()
def catalog(root,manifest):
 p=Path(__file__).with_name('model_publications.json');config=json.loads(p.read_bytes()) if p.exists() else {};ref=config.get(manifest['stand_id'])
 if not ref:return {'schema_version':'1.0','views':[],'models':[],'available':False,'reason':'Geen oorspronkelijke modelviews voor deze stand gepubliceerd.'},None
 path=safe(root,ref['path']);raw=path.read_bytes()
 if digest(raw)!=ref['sha256']:raise ValueError('Modelviewindexhash wijkt af')
 key=(str(root),ref['sha256'])
 if key not in INDEX_CACHE:
  INDEX_CACHE[key]=json.loads(raw)
  while len(INDEX_CACHE)>8:INDEX_CACHE.popitem(last=False)
 index=INDEX_CACHE[key]
 if (index.get('profile')!='original-model-scenes-v1' or index['analysis_id']!=manifest['analysis_id'] or index['stand_id']!=manifest['stand_id'] or index['revision']!=manifest['revision'] or index['analysis_sha256']!=manifest['origin']['analysis_sha256'] or index['manifest_sha256']!=ref['manifest_sha256']):raise ValueError('Modelviews horen bij een andere analysestand')
 return index,path.parent.parent

def check_manifest(index,raw):
 if index.get('manifest_sha256') and index['manifest_sha256']!=digest(raw):raise ValueError('Modelviews horen bij een andere manifestrevisie')

def scene(root,ref):
 key=(str(root),ref['sha256'])
 if key not in SCENE_CACHE:
  raw=safe(root,ref['path']).read_bytes()
  if digest(raw)!=ref['sha256']:raise ValueError('Modelscènehash wijkt af')
  envelope=json.loads(raw)
  if envelope.get('encoding')!='gzip-base64-json-v1':raise ValueError('Onbekende modelscènecodering')
  with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(envelope['data'],validate=True))) as f:raw=f.read(16*1024*1024+1)
  if len(raw)>16*1024*1024 or len(raw)!=ref['decoded_bytes'] or digest(raw)!=ref['decoded_sha256'] or envelope.get('decoded_sha256')!=ref['decoded_sha256']:raise ValueError('Modelscène-inhoud wijkt af')
  value=json.loads(raw)
  if value.get('profile')!='inert-svg-primitives-v1':raise ValueError('Onbekend modelscèneprofiel')
  box=value.get('view_box',[])
  if len(box)!=4 or not all(isinstance(n,(int,float)) and math.isfinite(n) for n in box) or min(box[2:])<=0:raise ValueError('Ongeldige modelafmetingen')
  SCENE_CACHE[key]=value
  while len(SCENE_CACHE)>8:SCENE_CACHE.popitem(last=False)
 return SCENE_CACHE[key]

def model_index(folder):return json.loads((folder/'modellen.json').read_bytes())['models']
def descriptor(folder,path):
 matches=[m for m in model_index(folder) if m['path']==path]
 if len(matches)!=1:raise LookupError('Model ontbreekt of heeft ambigue identiteit')
 return matches[0]
def record_id(path,kind,identity):return json.dumps([path,kind,identity],ensure_ascii=False,separators=(',',':'))

def frame(root,folder,reader,manifest,graph,identity):
 index,scenes=catalog(root,manifest)
 matches=[v for v in index['views'] if v['id']==identity]
 if len(matches)!=1:raise LookupError('View ontbreekt of heeft ambigue identiteit')
 row=dict(matches[0])
 if not row['available']:return row
 drawing=scene(scenes,row['scene']);navigation={};nodes=[];edges=[]
 if row.get('export_binding'):
  if row['export_binding']['analysis_sha256']!=manifest['origin']['analysis_sha256']:raise ValueError('Verouderde exportbinding')
  def walk(node):
   target=node[5]
   if target and target[0]=='canonical':
    if target[1] not in graph['canonical']:raise ValueError('Onbekend expliciet exportdoel')
    navigation['canonical:'+target[1]]={'collection':'elements','id':target[1],'name':graph['elements'][target[1]]['name']}
   for child in node[3]:walk(child)
  walk(drawing['tree'])
 else:
  m=descriptor(folder,row['model_path'])
  if m['original_sha256']!=row['model_sha256']:raise ValueError('View hoort bij andere modelbytes')
  meta=reader.obj(m['metadata'])
  if meta['model_id']!=row['model_id']:raise ValueError('View heeft andere modelidentiteit')
  view=next(selected_records(reader,m['collections']['views'],'id',{row['view_id']}),None)
  if not view:raise ValueError('View ontbreekt in oorspronkelijke modelregistratie')
  nodes=list(selected_records(reader,m['collections']['elements'],'id',set(view['element_refs'])));edges=list(selected_records(reader,m['collections']['relations'],'id',set(view['relation_refs'])))
  if {n['id'] for n in nodes}!=set(view['element_refs']) or {e['id'] for e in edges}!=set(view['relation_refs']):raise ValueError('View heeft ontbrekende oorspronkelijke records')
  for n in nodes:
   canonical=graph['aliases'].get((meta['model_id'],n['id']))
   navigation['elements:'+n['id']]={'collection':'elements','id':canonical,'name':n.get('name') or n['model_type']+' · '+n['id']} if canonical else {'collection':'model-records','id':record_id(m['path'],'elements',n['id']),'name':n.get('name') or n['model_type']+' · '+n['id']}
  for e in edges:
   canonical='@'+meta['model_id']+':'+e['id']
   navigation['relations:'+e['id']]={'collection':'relations','id':canonical,'name':e.get('name') or e['model_type']} if canonical in graph['relation_index'] else {'collection':'model-records','id':record_id(m['path'],'relations',e['id']),'name':e.get('name') or e['model_type']}
 row['scene']={**drawing,'navigation':navigation};row['nodes']=[{k:n[k] for k in ('id','name','model_type','analysis_refs') if k in n} for n in nodes];row['edges']=[{k:e[k] for k in ('id','name','model_type','source_id','target_id') if k in e} for e in edges]
 return row

def record(folder,reader,analysis,manifest,graph,identity):
 try:path,kind,key=json.loads(identity)
 except (ValueError,TypeError):raise ValueError('Onjuiste modelrecordidentiteit')
 if kind not in ('elements','relations') or not all(isinstance(x,str) for x in (path,key)):raise ValueError('Onjuiste modelrecordnaamruimte')
 m=descriptor(folder,path);rows=list(selected_records(reader,m['collections'][kind],'id',{key}))
 if len(rows)!=1:raise LookupError('Modelrecord ontbreekt of heeft ambigue identiteit')
 native=rows[0];meta=reader.obj(m['metadata']);decisions=list(selected_records(reader,m['collections']['decisions'],'subject_id',{key})) if 'decisions' in m['collections'] else []
 sources=list(selected_records(reader,analysis['collections']['sources'],'id',source_refs([native,decisions])))
 refs=[]
 for rid in native.get('analysis_refs',[]):
  if rid in graph['elements']:refs.append({'id':rid,'name':graph['elements'][rid]['name'],'collection':'elements'})
  elif rid in graph['relation_index']:refs.append({'id':rid,'name':graph['relation_index'][rid].get('name') or rid,'collection':'relations'})
 endpoints=[]
 if kind=='relations':
  for key in ('source_id','target_id'):
   target=native[key];n=next(selected_records(reader,m['collections']['elements'],'id',{target}),None)
   if n:endpoints.append({'id':record_id(path,'elements',target),'name':n['name'],'collection':'model-records'})
 return {'id':identity,'name':native.get('name') or native.get('model_type') or key,'notation':meta['notation'],'model_id':meta['model_id'],'model_path':path,'record':native,'record_kind':kind,'decisions':decisions,'sources':sources,'references':refs,'endpoints':endpoints,'original_model_sha256':m['original_sha256']}
