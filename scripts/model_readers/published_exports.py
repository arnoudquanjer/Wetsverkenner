"""Read explicitly registered self-contained exports without altering analysis/model records.

No discovery by date/name, no archive model import, no inferred canonical identities.
"""
import hashlib,importlib.util,json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
NS='http://www.opengroup.org/xsd/archimate/3.0/'
Q=lambda x:'{'+NS+'}'+x
XSI='{http://www.w3.org/2001/XMLSchema-instance}type'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def safe(v,p):
 p=Path(p)
 if p.is_absolute()or '..'in p.parts:raise ValueError('Unsafe explicit export path')
 f=v/p
 if f.is_symlink()or not f.resolve().is_relative_to(v.resolve())or not f.is_file():raise ValueError('Missing/unsafe explicit export input')
 return f

def render(root,mapping,view,bindings):
 # Existing renderer, original node coordinates and bendpoints; no model relayout.
 from . import archimate_geometry as r
 xv=next(x for x in root.findall('.//'+Q('diagrams')+'/'+Q('view'))if x.get('identifier')==view['id'])
 els={e['id']:{**e,'model_type':e['type']}for e in mapping['elements']};rels={e['id']:{**e,'model_type':e['type']}for e in mapping['relations']}
 native_relations={e.get('identifier'):e for e in root.findall(Q('relationships')+'/'+Q('relationship'))}
 for id,rel in rels.items():rel['properties']={k:v for k,v in native_relations[id].attrib.items()if k in ['accessType','isDirected']}
 if any(not n.get('elementRef')or n.findall(Q('node'))for n in xv.findall(Q('node'))):raise ValueError('Unsupported nested/label export view; no flattening')
 nodes,edges=r.old_geometry(xv);texts={}
 for n in xv.findall(Q('node')):
  nid=n.get('identifier');x,y,w,h=nodes[nid];e=els[n.get('elementRef')];lines=r.wrapped(e['name'],max(12,int((w-20)/8.3)));step=min(19,max(10,(h-25)/max(1,len(lines))));start=y+(h-step*len(lines)-15)/2+step
  texts[nid]=[((x+w/2,start+i*step),line,0)for i,line in enumerate(lines)]+[((x+w/2,y+h-9),r.TYPES.get(e['model_type'],e['model_type']),0)]
 connections={c.get('identifier'):c for c in xv.findall(Q('connection'))}
 for e in edges:e['relationship']=connections[e['id']].get('relationshipRef')
 raw=r.svg(view['name'],'Bestaand exportmodel; onveranderde modelgeometrie. Niet gekoppelde modelelementen zijn alleen in het model beschikbaar.',nodes,texts,edges,[],els,rels,xv).encode()
 svg=ET.fromstring(raw)
 # This renderer also serves relayouts with header space. Existing exports may
 # start at y=40: retain their geometry, omit only the renderer's added captions.
 # The app supplies the model title/purpose outside the diagram.
 for node in list(svg):
  if node.tag=='{http://www.w3.org/2000/svg}text':svg.remove(node)
 for node in svg.iter():
  marker=node.get('data-element')
  if marker in bindings:node.set('data-element',bindings[marker])
 return ET.tostring(svg,encoding='utf-8',xml_declaration=True)

def apply(v,a,binding,media):
 """Append views only. Canonical elements/relations and existing BPMN are immutable."""
 if binding.get('schema_version')!='1.0':raise ValueError('Unknown explicit export binding')
 if binding.get('analysis_id')!=a['id']or binding.get('version_id','')!=a.get('version_id',''):raise ValueError('Wrong explicit export stand')
 if binding.get('analysis_sha256')!=a.get('analysis_sha256'):raise ValueError('Stale explicit export analysis')
 inputs={}
 def load(field):
  p=safe(v,binding[field]);raw=p.read_bytes()
  if sha(raw)!=binding[field+'_sha256']:raise ValueError('Stale explicit export '+field)
  inputs[binding[field]]=sha(raw);return raw
 raw=load('exchange');m=json.loads(load('mapping'))
 if m.get('profile')!='archimate-omzettingsprofiel-2026-11-13'or m.get('analysis_id')!=a['id']:raise ValueError('Unknown/wrong export mapping profile')
 source=[x for x in m['inputs']if x.get('role')=='analysis']
 if len(source)!=1 or source[0]['sha256']!=a['analysis_sha256']:raise ValueError('Export mapping analysis binding mismatch')
 archive=safe(v,binding['mapping']).parent/'Invoer'
 for proof in m['inputs']:
  f=Path(proof['path'])
  if not f.is_absolute():f=archive.parent/f
  if '..'in f.parts or f.is_symlink()or not f.resolve().is_relative_to(archive.resolve())or not f.is_file():raise ValueError('Unsafe archived export proof')
  if sha(f.read_bytes())!=proof['sha256']:raise ValueError('Stale archived export proof')
  inputs[str(f.relative_to(v))]=proof['sha256']
 if b'<!DOCTYPE'in raw.upper()or b'<!ENTITY'in raw.upper():raise ValueError('Export XML entities rejected')
 root=ET.fromstring(raw)
 if root.tag!=Q('model')or root.get('identifier')!=binding['model_id']:raise ValueError('Wrong export XML model identity')
 ids=[n.get('identifier')for n in root.iter()if n.get('identifier')];assert_unique(ids,'XML')
 me=unique(m['elements'],'elements');mr=unique(m['relations'],'relations');mv=unique(m['views'],'views');xe={e.get('identifier'):e for e in root.findall(Q('elements')+'/'+Q('element'))};xr={e.get('identifier'):e for e in root.findall(Q('relationships')+'/'+Q('relationship'))};xv={e.get('identifier'):e for e in root.findall('.//'+Q('diagrams')+'/'+Q('view'))}
 if me.keys()!=xe.keys()or mr.keys()!=xr.keys()or mv.keys()!=xv.keys():raise ValueError('Export mapping/XML record inventory mismatch')
 for id,e in me.items():
  if xe[id].get(XSI)!=e['type']or xe[id].findtext(Q('name'))!=e['name']:raise ValueError('Export element identity/type/name mismatch')
 for id,e in mr.items():
  if e['source']not in me or e['target']not in me or(xr[id].get('source'),xr[id].get('target'),xr[id].get(XSI))!=(e['source'],e['target'],e['type']):raise ValueError('Export relation mismatch')
 existing={e['id']for e in a['elements']};bindings={id:e['analysis_id']for id,e in me.items()if e.get('analysis_id')in existing}
 export=asset(raw,'.xml',media);new=[]
 for id,view in mv.items():
  xml=xv[id];nodes=xml.findall(Q('node'));connections=xml.findall(Q('connection'))
  if xml.findtext(Q('name'))!=view['name']:raise ValueError('Export view name mismatch')
  if set(view['element_refs'])!={n.get('elementRef')for n in nodes}or set(view['relation_refs'])!={n.get('relationshipRef')for n in connections}:raise ValueError('Export view membership mismatch')
  if not set(view['element_refs'])<=me.keys()or not set(view['relation_refs'])<=mr.keys():raise ValueError('Export view dangling mapping')
  nodeids={n.get('identifier'):n.get('elementRef')for n in nodes}
  for c in connections:
   r=mr[c.get('relationshipRef')]
   if(nodeids.get(c.get('source')),nodeids.get(c.get('target')))!=(r['source'],r['target']):raise ValueError('Export connection endpoint mismatch')
  eb=[{'entity':bindings[eid],'element':eid,'type':me[eid]['type']}for eid in view['element_refs']if eid in bindings]
  new.append({'id':binding['model_id']+':'+id,'name':view['name'],'purpose':'Bestaand expliciet geselecteerd exportmodel. Niet-gekoppelde modelinhoud blijft zichtbaar zonder verzonnen analysegegevens.','notation':'ArchiMate','group':view['category'],'explanatory':False,'note_path':None,'preview':asset(render(root,m,view,bindings),'.svg',media),'export':export,'entity_refs':sorted({x['entity']for x in eb}),'relation_refs':[],'connection_refs':{},'export_bindings':eb})
 if {x['id']for x in new}&{x['id']for x in a['views']}:raise ValueError('Explicit export view collision')
 a['views'].extend(new);a.setdefault('published_model_exports',[]).append(dict(binding));a.setdefault('input_hashes',{}).update(inputs);a['fingerprint']=sha(json.dumps(a['input_hashes'],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
 return {'views':len(new),'bound_elements':len(set(bindings.values())),'unbound_model_elements':len(me)-len(bindings),'export':export,'source_analysis_unchanged':True}

def assert_unique(ids,label):
 if any(not x for x in ids) or len(ids)!=len(set(ids)):raise ValueError('Duplicate/missing export '+label)
def unique(rows,label):
 assert_unique([x.get('id')for x in rows],label);return{x['id']:x for x in rows}
def asset(raw,suffix,media):
 name=sha(raw)[:24]+suffix
 if name in media and media[name]!=raw:raise ValueError('Media hash collision')
 media[name]=raw;return 'media/'+name

def retain(previous,dataset,v,media):
 def contexts(data):return{(a['id'],a.get('version_id','')):a for root in data.get('analyses',[])for a in[root]+[r['data']for r in(root.get('versioning')or{}).get('versions',[])]}
 old=contexts(previous)
 for key,a in contexts(dataset).items():
  before=old.get(key,{})
  for binding in before.get('published_model_exports',[]):
   if binding not in a.get('published_model_exports',[]):apply(v,a,binding,media)
