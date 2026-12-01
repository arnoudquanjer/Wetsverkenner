#!/usr/bin/env python3
"""Publish read-only original model geometry as compact JSON; never rewrite analyses."""
import argparse,base64,gzip,hashlib,json,re
from pathlib import Path
from collections import defaultdict
from migration_store import safe,digest
from model_readers.scene import convert
from model_readers import svg_identity,published_exports

def encoded(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def read(root,path):
 p=safe(root,path)
 if not p.is_file():raise ValueError('Ontbrekende geregistreerde modelbron: '+path)
 b=p.read_bytes();return b,digest(b)
def scene_file(out,scene):
 raw=encoded(scene);sha=digest(raw);rel='objects/'+sha[:2]+'/'+sha+'.json';p=out/rel
 if not p.exists():
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(encoded({'encoding':'gzip-base64-json-v1','decoded_sha256':sha,'data':base64.b64encode(gzip.compress(raw,mtime=0)).decode()}))
 return {'path':rel,'sha256':digest(p.read_bytes()),'decoded_sha256':sha,'decoded_bytes':len(raw)}
def view_register(root,model_path,model):
 folder=Path(model_path).parent;known={v['id'] for v in model['views']};rows={};inputs={}
 path=str(folder/'Viewnotities.json')
 if safe(root,path).exists():
  raw,sha=read(root,path);data=json.loads(raw);items=data if isinstance(data,list) else data.get('views',[]);inputs[path]=sha
  for r in items:
   key=r.get('view_id',r.get('id'))
   if key not in known or key in rows:raise ValueError('Ongeldige/dubbele viewnotitie-identiteit')
   rows[key]=r
 else:
  for p in (safe(root,str(folder))/'Views').glob('*.md'):
   text=p.read_text();front=re.match(r'^---\s*\n(.*?)\n---',text,re.S)
   if not front:continue
   m=re.search(r'^model_view_id:\s*["\']?([^\n"\']+?)["\']?\s*$',front[1],re.M)
   if not m or m[1].strip() not in known:continue
   embeds=re.findall(r'!\[\[([^\]|]+\.svg)\]\]',text)
   if len(embeds)!=1:raise ValueError('Viewnotitie mist één SVG-identiteit')
   key=m[1].strip()
   if key in rows:raise ValueError('Dubbele viewnotitie-identiteit')
   rows[key]={'preview_path':embeds[0],'note_path':str(p.relative_to(root))};inputs[str(p.relative_to(root))]=digest(p.read_bytes())
 # Existing geometry JSON binds diagram ID and exact registered model records.
 candidates=defaultdict(list);byid={v['id']:v for v in model['views']};elements={e['id']:e for e in model['elements']}
 for p in sorted(safe(root,str(folder)).glob('*geometry.json')):
  data=json.loads(p.read_bytes());key=data.get('diagram_id') if isinstance(data,dict) else None
  if key in known and data.get('svg_file'):
   inputs[str(p.relative_to(root))]=digest(p.read_bytes());candidates[key].append(data)
 for key,options in candidates.items():
  if key in rows:continue  # Preserve the original explicit Viewnotities binding.
  if len({x['svg_file'] for x in options})==1:rows[key]={'preview_path':options[0]['svg_file']};continue
  matches=[]
  for option in options:
   ns=[x for x in option.get('nodes',[])+option.get('annotations',[]) if isinstance(x,dict)]
   actual={x.get('id') for x in ns}|{option.get('process_id')}
   # Names only validate an already exact ID binding; never establish identity.
   consistent=all(x.get('id') not in elements or not x.get('name') or x['name']==elements[x['id']].get('name') for x in ns)
   if set(byid[key]['element_refs'])<=actual and consistent:matches.append(option)
  if len({x['svg_file'] for x in matches})==1:rows[key]={'preview_path':matches[0]['svg_file']}
 single=list(safe(root,str(folder)).glob('*.svg'))
 if len(single)==1:
  for key in known:rows.setdefault(key,{'preview_path':str(single[0].relative_to(root))})
 return rows,inputs

def compile_all(vault,data_root,out,bindings,stands=None):
 out.mkdir(parents=True,exist_ok=True);config={};summary=[]
 if stands:
  config=json.loads((data_root/'scripts/model_publications.json').read_bytes())
  if not set(stands)<=config.keys():raise ValueError('Onbekende geselecteerde modelstand')
  summary=[s for s in json.loads((out/'compilation-check.json').read_bytes())['stands'] if s['stand_id'] not in stands]
 for mp in sorted((data_root/'analyses').glob('*/manifest.json')):
  manifest=json.loads(mp.read_bytes());stand=manifest['stand_id']
  if stands and stand not in stands:continue
  source_root=safe(vault,manifest['origin']['root']);index=json.loads((mp.parent/'modellen.json').read_bytes());views=[];models=[];errors=[]
  for descriptor in index['models']:
   path=descriptor['path'];raw,sha=read(source_root,path)
   if sha!=descriptor['original_sha256']:raise ValueError('Modelbron wijkt af van gemigreerde stand: '+path)
   model=json.loads(raw)
   if model.get('analysis_id')!=manifest['analysis_id'] or model.get('schema_version')!='2.0':raise ValueError('Model hoort niet bij geselecteerde analyse')
   model_views=model.get('views',[]);model_info={'path':path,'id':model['model_id'],'notation':model['notation'],'view_count':len(model_views),'element_count':len(model['elements']),'relation_count':len(model['relations'])};models.append(model_info)
   try:register,inputs=view_register(source_root,path,model)
   except ValueError as exc:register={};inputs={};errors.append({'model_path':path,'reason':str(exc)})
   connections={};serialized=model.get('serialization',{}).get('file');serialization_sha=None
   if serialized:
    try:
     native,serialization_sha=read(source_root,serialized)
     if model['notation']=='BPMN':connections=svg_identity.bpmn_model_connections(native,model,defaultdict(list))
     elif model['notation']=='ArchiMate':connections=svg_identity.model_connections(native,model,{e['id']:e['id'] for e in model['elements']})
    except (ValueError,KeyError) as exc:errors.append({'model_path':path,'reason':'Native verbindingen niet gekoppeld: '+str(exc)})
   for view in model_views:
    metadata={'id':json.dumps([path,view['id']],ensure_ascii=False,separators=(',',':')),'model_path':path,'model_id':model['model_id'],'view_id':view['id'],'name':view['name'],'purpose':view.get('purpose',''),'notation':model['notation'],'group':register.get(view['id'],{}).get('group') or ('Hoofdprocessen' if model['notation']=='BPMN' else 'Architectuur'),'element_count':len(view['element_refs']),'relation_count':len(view['relation_refs']),'model_sha256':sha,'analysis_refs':sorted({ref for element in model['elements'] if element['id'] in set(view['element_refs']) for ref in element.get('analysis_refs',[])}),'available':False}
    try:
     preview=register.get(view['id'],{}).get('preview_path')
     if not preview:raise ValueError('Geen expliciet gekoppelde oorspronkelijke preview')
     if not safe(source_root,preview).resolve().is_relative_to(safe(source_root,str(Path(path).parent)).resolve()):raise ValueError('Preview buiten eigen modelmap')
     raw,preview_sha=read(source_root,preview);conn=connections if model['notation']=='BPMN' else connections.get(view['id'],{})
     scene=convert(raw,model,view,conn)
     metadata.update(available=True,scene=scene_file(out,scene),source={'preview_path':preview,'preview_sha256':preview_sha,'serialization_sha256':serialization_sha,'registration_hashes':inputs},linked_shapes=scene['linked_shapes'],linked_connections=scene['linked_connections'])
    except (ValueError,KeyError) as exc:metadata['reason']=str(exc)
    views.append(metadata)
  for binding in bindings:
   if binding.get('analysis_id')!=manifest['analysis_id'] or binding.get('version_id')!=stand:continue
   if binding['analysis_sha256']!=manifest['origin']['analysis_sha256']:raise ValueError('Bestaande exportbinding verwijst naar andere analyse')
   # The original export reader validates the complete XML/mapping inventory and archived proof.
   a={'id':manifest['analysis_id'],'version_id':stand,'analysis_sha256':binding['analysis_sha256'],'elements':[{'id':e['id']} for e in json.loads(read(source_root,manifest['origin']['analysis_path'])[0])['elements']],'views':[]};media={};published_exports.apply(vault,a,binding,media)
   mapping=json.loads(read(vault,binding['mapping'])[0]);native_model={'model_id':binding['model_id'],'notation':'ArchiMate','elements':[{'id':e['id'],'model_type':e['model_type']} for e in mapping['elements']],'relations':[{'id':r['id'],'source_id':r['source'],'target_id':r['target']} for r in mapping['relations']]}
   for view in a['views']:
    declared=next(v for v in mapping['views'] if view['id']==binding['model_id']+':'+v['id']);targets={x['entity']:x['entity'] for x in view['export_bindings']};raw=media[view['preview'].split('/')[-1]];native_model['element_type_aliases']={x['entity']:x['type'] for x in view['export_bindings']};scene=convert(raw,native_model,declared,published_targets=targets);views.append({'id':json.dumps(['export:'+binding['model_id'],declared['id']],separators=(',',':')),'model_path':'export:'+binding['model_id'],'model_id':binding['model_id'],'view_id':declared['id'],'name':view['name'],'purpose':view['purpose'],'notation':'ArchiMate','group':view['group'],'element_count':len(declared['element_refs']),'relation_count':len(declared['relation_refs']),'available':True,'scene':scene_file(out,scene),'export_binding':binding,'analysis_refs':view['entity_refs'],'linked_shapes':scene['linked_shapes'],'linked_connections':scene['linked_connections']})
  payload={'schema_version':'1.0','profile':'original-model-scenes-v1','analysis_id':manifest['analysis_id'],'stand_id':stand,'revision':manifest['revision'],'manifest_sha256':digest(mp.read_bytes()),'analysis_sha256':manifest['origin']['analysis_sha256'],'models':models,'views':views,'diagnostics':errors};p=out/'indexes'/str(stand+'.json');p.parent.mkdir(exist_ok=True);p.write_bytes(encoded(payload));config[stand]={'path':str(p.relative_to(data_root)),'sha256':digest(p.read_bytes()),'manifest_sha256':digest(mp.read_bytes())};summary.append({'stand_id':stand,'models':len(models),'views':len(views),'available':sum(v['available'] for v in views),'blocked':[{'name':v['name'],'reason':v.get('reason')} for v in views if not v['available']],'diagnostics':errors});print(stand,summary[-1]['views'],summary[-1]['available'],'available',flush=True)
 (out/'compilation-check.json').write_bytes(encoded({'status':'completed','source_files_read_only':True,'stands':summary}));return config

def main():
 p=argparse.ArgumentParser();p.add_argument('--vault',type=Path,required=True);p.add_argument('--data-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--export-bindings',type=Path);p.add_argument('--stand',action='append');args=p.parse_args();binding_path=args.export_bindings or args.output/'export-bindings.json';bindings=json.loads(binding_path.read_bytes()) if args.export_bindings or binding_path.exists() else [];config=compile_all(args.vault,args.data_root,args.output,bindings,args.stand);(args.data_root/'scripts/model_publications.json').write_bytes(encoded(config))
if __name__=='__main__':main()
