"""Read and render native 4.0 model views without changing canonical analysis."""
import json,math
from functools import lru_cache
from pathlib import Path
from migration_store import digest
from validate_bundle import validate
from model_readers.archimate_notation import node,decorate
from model_readers.archimate_geometry import attrs as relation_attrs,DEFS
from model_readers.scene import convert
from model_readers import svg_identity
from xml.etree import ElementTree as ET

def archimate_fill(kind):
 if kind.startswith('Application') or kind=='DataObject':return '#c7e9f2'
 if kind.startswith(('Technology','System','Communication','Distribution')) or kind in {'Node','Device','Artifact','Equipment','Facility','Material','Path'}:return '#d2ebcf'
 if kind in {'Stakeholder','Driver','Assessment','Goal','Outcome','Principle','Requirement','Constraint','Meaning','Value'}:return '#e5d7ed'
 if kind in {'Capability','Resource','CourseOfAction'}:return '#f6d5bd'
 if kind in {'Grouping','Location','Junction'}:return '#f5f5f5'
 return '#fff1c7'

@lru_cache(maxsize=8)
def load(folder,manifest_sha):
 folder=Path(folder)
 if digest((folder/'manifest.json').read_bytes())!=manifest_sha:raise ValueError('Native manifesthash wijkt af')
 validate(folder)
 return json.loads((folder/'modellen.json').read_bytes())['models']

def models(folder,manifest):return load(str(folder),digest((Path(folder)/'manifest.json').read_bytes()))
def catalog(folder,manifest):
 views=[]
 for m in models(folder,manifest):
  for v in m['views']:
   views.append({'id':json.dumps([m['id'],v['id']],separators=(',',':')),'model_id':m['id'],'model_path':m['id'],'view_id':v['id'],'name':v['name'],'purpose':v['purpose'],'notation':m['notation'],'group':m['name'],'element_count':len(v['nodes']),'relation_count':len(v['edges']),'analysis_refs':sorted({e['analysis_element_id'] for e in m['elements'] if e['analysis_element_id'] and any(n['model_element_id']==e['id'] for n in v['nodes'])}),'available':True,'native_contract':'4.0','source':{'manifest_sha256':digest((Path(folder)/'manifest.json').read_bytes())}})
 return {'views':views,'available':True}

def find(folder,manifest,mid):
 matches=[m for m in models(folder,manifest) if m['id']==mid]
 if len(matches)!=1:raise LookupError('Onbekend native model')
 return matches[0]
def identity(mid,kind,key):return json.dumps([mid,kind,key],separators=(',',':'))
def frame(folder,manifest,key):
 try:mid,vid=json.loads(key)
 except (ValueError,TypeError):raise ValueError('Ongeldige native viewidentiteit')
 m=find(folder,manifest,mid);rows=[v for v in m['views'] if v['id']==vid]
 if len(rows)!=1:raise LookupError('Onbekende native view')
 view=rows[0];row=next(r for r in catalog(folder,manifest)['views'] if r['id']==key);els={e['id']:e for e in m['elements']};rels={r['id']:r for r in m['relations']};children=[];nav={};nodes={n['id']:n for n in view['nodes']};typed={}
 def n(tag,attrs=None,children=None,text=''):return node(tag,attrs,children,text)
 children.append(n('defs',children=[n('marker',{'id':'message-origin','markerWidth':8,'markerHeight':8,'refX':4,'refY':4},[n('circle',{'cx':4,'cy':4,'r':3,'fill':'white','stroke':'#30435b'})])]))
 # Native ArchiMate relationship markers use the established original renderer.
 defs=ET.fromstring('<svg xmlns="http://www.w3.org/2000/svg">'+DEFS+'</svg>')
 def tree(x):return [x.tag.split('}')[-1],dict(x.attrib),x.text or '',[tree(c) for c in x],x.tail or '',None]
 children.extend(tree(c) for c in defs)
 children.append(n('defs',children=[n('marker',{'id':'sequence','viewBox':'0 0 10 10','refX':9,'refY':5,'markerWidth':7,'markerHeight':7,'orient':'auto'},[n('path',{'d':'M0 0L10 5L0 10Z','fill':'#30435b'})])]))
 def box(v):
  e=els[v['model_element_id']];b=v['bounds'];x,y,w,h=(b[k] for k in ('x','y','width','height'));typ=e['model_type'];a={'fill':archimate_fill(typ) if m['notation']=='ArchiMate' else '#fff','stroke':'#30435b','stroke-width':1.5};kids=[n('title',text=e['name']+' · '+typ)]
  if m['notation']=='BPMN' and typ.endswith('Event'):
   kids.append(n('ellipse',{**a,'cx':x+w/2,'cy':y+h/2,'rx':w/2,'ry':h/2,'stroke-width':3 if typ=='endEvent' else 1.5}))
   if typ in ('intermediateCatchEvent','intermediateThrowEvent','boundaryEvent'):kids.append(n('ellipse',{**a,'cx':x+w/2,'cy':y+h/2,'rx':max(1,w/2-4),'ry':max(1,h/2-4),'fill':'none'}))
  elif m['notation']=='BPMN' and typ.endswith('Gateway'):
   kids.append(n('polygon',{**a,'points':f'{x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h} {x},{y+h/2}'}));symbol={'parallelGateway':'+','exclusiveGateway':'×','inclusiveGateway':'○','complexGateway':'✳','eventBasedGateway':'◇'}[typ];kids.append(n('text',{'x':x+w/2,'y':y+h/2+7,'text-anchor':'middle','font-size':24},text=symbol))
  else:kids.append(n('rect',{**a,'x':x,'y':y,'width':w,'height':h,'rx':8 if m['notation']=='BPMN' and typ.endswith(('Task','Process')) or typ in ('task','subProcess') else 0}))
  import textwrap
  lines=textwrap.wrap(e['name'],max(6,int((w-16)/7)),break_long_words=False) or [e['name']]
  if not (m['notation']=='BPMN' and typ.endswith('Gateway')):
   for i,line in enumerate(lines):kids.append(n('text',{'x':x+w/2,'y':y+h/2+(i-(len(lines)-1)/2)*16,'text-anchor':'middle','font-family':'Arial, sans-serif','font-size':13,'fill':'#20344c'},text=line))
  g=n('g',children=kids);g[5]=['elements',e['id']];typed[id(g)]=typ;nav['elements:'+e['id']]={'id':identity(mid,'elements',e['id']),'collection':'model-records','name':e['name']};return g
 # Draw containers behind connections, all coordinates are explicit absolute bounds.
 parents={v['parent_node_id'] for v in view['nodes'] if v['parent_node_id']};children.extend(box(v) for v in view['nodes'] if v['id'] in parents)
 for e in view['edges']:
  r=rels[e['model_relation_id']];a={'points':' '.join(str(p['x'])+','+str(p['y']) for p in e['waypoints']),'fill':'none','stroke':'#30435b','stroke-width':1.5}
  if m['notation']=='ArchiMate':
   attrs=ET.fromstring('<path'+relation_attrs({'model_type':r['model_type'],'properties':r['properties']})+'/>').attrib;a.update(attrs)
  elif r['model_type'] in ('sequenceFlow','messageFlow'):a['marker-end']='url(#sequence)' if r['model_type']=='sequenceFlow' else 'url(#open)'
  if m['notation']=='BPMN' and r['model_type']=='messageFlow':a['marker-start']='url(#message-origin)'
  if m['notation']=='BPMN' and r['model_type']!='sequenceFlow':a['stroke-dasharray']='6 4'
  g=n('g',children=[n('title',text=r['name'] or r['model_type']),n('polyline',a)]);g[5]=['relations',r['id']];children.append(g);nav['relations:'+r['id']]={'id':identity(mid,'relations',r['id']),'collection':'model-records','name':r['name'] or r['model_type']}
 children.extend(box(v) for v in view['nodes'] if v['id'] not in parents)
 points=[p for e in view['edges'] for p in e['waypoints']];x=min([0]+[v['bounds']['x']-24 for v in view['nodes']]+[p['x']-24 for p in points]);y=min([0]+[v['bounds']['y']-24 for v in view['nodes']]+[p['y']-24 for p in points]);w=max([400]+[v['bounds']['x']+v['bounds']['width']+24 for v in view['nodes']]+[p['x']+24 for p in points])-x;h=max([240]+[v['bounds']['y']+v['bounds']['height']+24 for v in view['nodes']]+[p['y']+24 for p in points])-y
 root=n('svg',{'viewBox':f'{x} {y} {w} {h}'},children);icons=decorate(root,m,typed)
 row['scene']={'profile':'inert-svg-primitives-v1','tree':root,'view_box':[x,y,w,h],'navigation':nav,'notation_icons':icons};return row

def record(folder,manifest,key,analysis):
 try:mid,kind,rid=json.loads(key)
 except (ValueError,TypeError):raise ValueError('Ongeldige native recordidentiteit')
 if kind not in ('elements','relations'):raise ValueError('Onbekende modelnaamruimte')
 m=find(folder,manifest,mid);matches=[r for r in m[kind] if r['id']==rid]
 if len(matches)!=1:raise LookupError('Onbekend modelrecord')
 r=matches[0];canonical={e['id']:e for e in analysis['elements']};relations={e['id']:e for e in analysis['relations']};refs=[]
 for eid in list(dict.fromkeys(r['analysis_refs']+([r['analysis_element_id']] if kind=='elements' and r['analysis_element_id'] else []))):
  if eid in canonical:refs.append({'id':eid,'name':canonical[eid]['name'],'collection':'elements'})
  elif eid in relations:refs.append({'id':eid,'name':relations[eid]['meaning'],'collection':'relations'})
 from read_analysis import native_collection
 b={'passages':native_collection(folder,manifest,'sources')};decisions=[d for d in m['decisions'] if d['subject_id']==rid];sourceids=set(r['source_refs'])|{s for d in decisions for s in d['source_refs']}
 return {'id':key,'record':r,'record_kind':kind,'notation':m['notation'],'model_id':mid,'model_path':mid,'decisions':decisions,'issues':[i for i in m['issues'] if i['subject_id'] in {rid,*[d['id'] for d in decisions]}],'references':refs,'sources':[s for s in b['passages'] if s['id'] in sourceids],'endpoints':[{'id':identity(mid,'elements',r[k]),'name':next(e['name'] for e in m['elements'] if e['id']==r[k]),'collection':'model-records'} for k in ('source_id','target_id')] if kind=='relations' else []}
