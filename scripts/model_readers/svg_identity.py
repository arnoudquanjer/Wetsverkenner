"""Compile presentation-only, exact SVG node links from an already validated catalogue.

Never reads an analysis or guesses identities from labels. Original media/downloads
are untouched. Callable by the normal builder or for an asset-only app refresh.
"""
import collections, hashlib, json, re
from pathlib import Path
import xml.etree.ElementTree as ET

NS='http://www.w3.org/2000/svg'
ALLOWED={'svg','g','rect','path','line','polyline','polygon','circle','ellipse','text','tspan','title','desc','defs','marker','clipPath','mask','linearGradient','radialGradient','stop','pattern','use'}
SHAPES={'rect','path','polygon','circle','ellipse'}
def local(tag):return tag.split('}')[-1]
def unsafe_paint(value):
 return any(not m.group(1).startswith('#') for m in re.finditer(r'''url\(\s*["']?([^\s)"']+)''',value,re.I))
def key(a,v):return a['id']+'@'+(a.get('version_id') or '')+'::'+v['id']
def model_connections(raw,m,mapping):
 if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('Exchange DTD/entities rejected')
 root=ET.fromstring(raw);ns={'a':'http://www.opengroup.org/xsd/archimate/3.0/'};relations={r['id']:r for r in m['relations']};result={}
 for view in root.findall('.//a:diagrams/a:view',ns):
  nodes={n.get('identifier'):n.get('elementRef') for n in view.findall('a:node',ns)};rows={}
  for c in view.findall('a:connection',ns):
   rid=c.get('relationshipRef');r=relations.get(rid)
   if not r or (nodes.get(c.get('source')),nodes.get(c.get('target')))!=(r['source_id'],r['target_id']):raise ValueError('Exchange connection identity/endpoints mismatch: '+str(c.get('identifier')))
   if r['source_id'] in mapping and r['target_id'] in mapping:rows[c.get('identifier')]={'relation':'@'+m['model_id']+':'+rid,'source_id':mapping[r['source_id']],'target_id':mapping[r['target_id']]}
  result[view.get('identifier')]=rows
 return result

BPMN_NS='http://www.omg.org/spec/BPMN/20100524/MODEL'
BPMN_FLOW_TYPES={'sequenceFlow','messageFlow','association','dataInputAssociation','dataOutputAssociation'}
def bpmn_model_connections(raw,m,decisions):
 """Read existing native flow identity/DI, never infer canonical relationships."""
 if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('BPMN DTD/entities rejected')
 root=ET.fromstring(raw);nodes={n.get('id'):n for n in root.iter() if n.get('id')};me={e['id']:e for e in m['elements']};routes=collections.defaultdict(list)
 for edge in root.iter('{http://www.omg.org/spec/BPMN/20100524/DI}BPMNEdge'):
  pts=[(float(n.get('x')),float(n.get('y')))for n in edge if local(n.tag)=='waypoint']
  if len(pts)>1:routes[edge.get('bpmnElement')].append(pts)
 result={}
 for r in m['relations']:
  typ=r['model_type'];n=nodes.get(r['id'])
  if typ not in BPMN_FLOW_TYPES or n is None or n.tag!='{'+BPMN_NS+'}'+typ:continue
  source=n.get('sourceRef') or n.findtext('{'+BPMN_NS+'}sourceRef');target=n.get('targetRef') or n.findtext('{'+BPMN_NS+'}targetRef')
  if (source,target)!=(r['source_id'],r['target_id']):continue
  def endpoint(eid):
   e=me[eid];return {'id':eid,'name':e.get('name') or nodes[eid].get('name') or eid,'type':e['model_type']}
  cond=n.find('{'+BPMN_NS+'}conditionExpression');props=r.get('properties',{})
  result[r['id']]={'id':r['id'],'type':typ,'name':r.get('name') or n.get('name') or '', 'source':endpoint(source),'target':endpoint(target),'condition':''.join(cond.itertext()).strip() if cond is not None else None,'mapped_condition':props.get('condition'),'is_default':nodes.get(source) is not None and nodes[source].get('default')==r['id'],'documentation':[''.join(x.itertext()).strip() for x in n.findall('{'+BPMN_NS+'}documentation') if ''.join(x.itertext()).strip()],'source_refs':sorted({s for d in decisions.get(r['id'],[]) for s in d.get('source_refs',[])}),'analysis_refs':r.get('analysis_refs',[]),'waypoints':routes.get(r['id'],[])}
 return result

def straight_svg_points(n):
 """Strict full-route equivalence only. No nearest-point or name matching."""
 number=r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?'
 if local(n.tag)=='polyline':
  value=n.get('points','');tokens=re.findall(number,value)
  if re.sub(number,'',value).strip(' ,\t\n\r') or len(tokens)%2:return None
  return list(zip(map(float,tokens[::2]),map(float,tokens[1::2])))
 if local(n.tag)=='line':return [(float(n.get('x1',0)),float(n.get('y1',0))),(float(n.get('x2',0)),float(n.get('y2',0)))]
 if local(n.tag)!='path':return None
 value=n.get('d','');tokens=re.findall(r'[MLHVmlhv]|'+number,value)
 if re.sub(r'[MLHVmlhv]|'+number,'',value).strip(' ,\t\n\r'):return None
 pts=[];i=0;cmd=None;x=y=0
 try:
  while i<len(tokens):
   if tokens[i] in 'MLHVmlhv':cmd=tokens[i];i+=1
   if cmd is None:return None
   low=cmd.lower();relative=cmd.islower()
   if low in ('m','l'):
    a,b=float(tokens[i]),float(tokens[i+1]);i+=2;x,y=(x+a,y+b)if relative else(a,b)
   elif low=='h':a=float(tokens[i]);i+=1;x=x+a if relative else a
   else:a=float(tokens[i]);i+=1;y=y+a if relative else a
   pts.append((x,y))
   if low=='m':cmd='l' if relative else 'L'
 except (ValueError,IndexError):return None
 return pts

def svg_points_in_di(n,parents,points):
 """Apply only fully understood SVG affine transforms, then compare whole DI routes."""
 number=r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?'
 for node in [n,*_ancestors(n,parents)]:
  text=node.get('transform','').strip();steps=[];end=0
  for match in re.finditer(r'(matrix|translate|scale)\s*\(([^()]*)\)',text):
   if text[end:match.start()].strip(' ,\t\n\r'):return None
   value=match.group(2);nums=re.findall(number,value)
   if re.sub(number,'',value).strip(' ,\t\n\r'):return None
   values=list(map(float,nums));kind=match.group(1)
   if kind=='matrix' and len(values)==6:a,b,c,d,e,f=values
   elif kind=='translate' and len(values)in(1,2):a,b,c,d,e,f=1,0,0,1,values[0],values[1]if len(values)==2 else 0
   elif kind=='scale' and len(values)in(1,2):a,b,c,d,e,f=values[0],0,0,values[-1],0,0
   else:return None
   steps.append((a,b,c,d,e,f));end=match.end()
  if text[end:].strip(' ,\t\n\r'):return None
  for a,b,c,d,e,f in reversed(steps):points=[(a*x+c*y+e,b*x+d*y+f)for x,y in points]
 return points

def bpmn_relation_targets(root,v):
 connections=v.get('preview_bpmn_connections',v.get('bpmn_connections',{}));chosen={};reasons=[];parents={id(c):p for p in root.iter()for c in p};explicit=set();seen=set()
 def same(a,b):return len(a)==len(b) and all(abs(x-u)<.011 and abs(y-w)<.011 for (x,y),(u,w) in zip(a,b))
 for n in list(root.iter()):
  if any(local(x.tag) in ('defs','marker','clipPath','mask')for x in [n,*_ancestors(n,parents)]):continue
  marker=n.get('data-relation-id')or n.get('data-relation')or n.get('data-bpmn-id')or n.get('id');r=connections.get(marker)
  if r is None:continue
  if n.get('data-model-id') and n.get('data-model-id')!=v.get('bpmn_model_id'):continue
  shapes=[c for c in n.iter()if local(c.tag)in ('path','polyline','line')];texts=[c for c in n.iter()if local(c.tag)=='text']
  if shapes or texts:chosen[id(n)]=(r['id'],'line' if shapes else 'label');explicit.add(id(n));seen.add(r['id'])
 # Legacy previews without metadata can be bound only by unique full native-DI geometry.
 for n in list(root.iter()):
  if any(id(x)in explicit or local(x.tag)in('defs','marker','clipPath','mask')for x in [n,*_ancestors(n,parents)]):continue
  if any(x.get('data-relation-id') or x.get('data-relation') or x.get('data-bpmn-id') for x in [n,*_ancestors(n,parents)]):continue
  pts=straight_svg_points(n)
  if not pts or len(pts)<2:continue
  pts=svg_points_in_di(n,parents,pts)
  if pts is None:continue
  matches=[rid for rid,r in connections.items() if any(same(pts,route)for route in r['waypoints'])]
  if len(matches)==1:
   rid=matches[0];g=ET.Element('{'+NS+'}g');p=parents.get(id(n))
   if p is None:continue
   pos=list(p).index(n);p.remove(n);g.append(n);p.insert(pos,g);chosen[id(g)]=(rid,'line');seen.add(rid)
  elif len(matches)>1:reasons.append({'reason':'ambiguous_native_di_route','relations':matches})
 # Avoid duplicate/nested anchors; a label outside its line group stays independently usable.
 parents={id(c):p for p in root.iter()for c in p}
 for n in root.iter():
  if id(n)in chosen and any(id(x)in chosen for x in _ancestors(n,parents)):chosen.pop(id(n),None)
 for rid in connections:
  if rid not in seen:reasons.append({'relation':rid,'reason':'no_exact_svg_or_native_di_identity'})
 return chosen,{'linked_relation_instances':len(chosen),'relation_ids':sorted({rid for rid,kind in chosen.values()}),'unavailable_relations':reasons}

def _ancestors(n,parents):
 result=[];p=parents.get(id(n))
 while p is not None:result.append(p);p=parents.get(id(p))
 return result


def relation_targets(root,a,v):
 if v.get('notation')=='BPMN':return bpmn_relation_targets(root,v)
 allowed=set(v.get('relation_refs',[]));es=set(v.get('entity_refs',[]));relations={r['id']:r for r in a.get('relations',[]) if r['id'] in allowed and r.get('layer')=='architectuur' and any(ref.get('model') and v['id'].startswith(ref['model']+':') for ref in r.get('model_refs',[])) and {r['source_id'],r['target_id']}<=es};refs=collections.defaultdict(set)
 for r in relations.values():
  for ref in r.get('model_refs',[]):
   if ref.get('model') and v['id'].startswith(ref['model']+':'):refs[ref.get('relation')].add(r['id'])
 chosen={};reasons=[];seen=set();routes=[]
 if v.get('notation')!='ArchiMate' or v.get('explanatory'):return chosen,{'linked_relation_instances':0,'relation_ids':[],'unavailable_relations':[]}
 for n in root.iter():
  marker=n.get('data-relation-id') or n.get('data-relation');cid=n.get('data-label') or n.get('data-connection') or (n.get('id') if n.get('id') in v.get('connection_refs',{}) else None);conn=v.get('connection_refs',{}).get(cid);is_label=n.get('data-label') is not None
  if not marker and not cid:continue
  candidates=({marker} if marker in relations else refs.get(marker,set())) if marker else ({conn['relation']} if conn else set())
  if conn and marker and candidates!={conn['relation']}:candidates=set()
  if conn and conn['relation'] in relations:
   r=relations[conn['relation']]
   if (r['source_id'],r['target_id'])!=(conn['source_id'],conn['target_id']):candidates=set()
  candidates=set(candidates)&set(relations)
  shapes=[c for c in n.iter() if local(c.tag) in ({'rect','text'} if is_label else {'polyline','line','path'})]
  if len(candidates)!=1 or not shapes:
   reasons.append({'connection':cid,'marker':marker,'reason':'unknown_ambiguous_wrong_view_or_endpoints'});continue
  rid=next(iter(candidates));chosen[id(n)]=(rid,'label' if is_label else 'line');seen.add(cid)
  if not is_label:
   segments=[]
   for shape in shapes:
    if local(shape.tag)!='polyline':continue
    try:ps=[tuple(map(float,p.split(',')))for p in shape.get('points','').split()];segments.extend(zip(ps,ps[1:]))
    except ValueError:pass
   routes.append((n,rid,segments))
 # Never choose the upper of overlapping semantic routes. Labels stay independently available.
 def shared(a,b,c,d):
  dx,dy=b[0]-a[0],b[1]-a[1];length=(dx*dx+dy*dy)**.5
  if length<.01:return False
  if max(abs(dx*(p[1]-a[1])-dy*(p[0]-a[0]))/length for p in (c,d))>.15:return False
  t=sorted(((p[0]-a[0])*dx+(p[1]-a[1])*dy)/length for p in (c,d))
  return min(length,t[1])-max(0,t[0])>2
 for i,(n,rid,ss) in enumerate(routes):
  if any(other!=rid and any(shared(*a,*b)for a in ss for b in bs) for _,other,bs in routes[i+1:]):
   for nn,rr,bs in routes:
    if rr!=rid and any(shared(*a,*b)for a in ss for b in bs):chosen.pop(id(nn),None)
   chosen.pop(id(n),None);reasons.append({'relation':rid,'reason':'shared_route_label_only'})
 parents={id(child):parent for parent in root.iter() for child in parent}
 for n in root.iter():
  if id(n) not in chosen:continue
  parent=parents.get(id(n))
  while parent is not None:
   if id(parent) in chosen:
    if chosen[id(parent)][0]!=chosen[id(n)][0]:chosen.pop(id(parent),None)
    chosen.pop(id(n),None);break
   parent=parents.get(id(parent))
 for cid in v.get('connection_refs',{}):
  if cid not in seen:reasons.append({'connection':cid,'reason':'no_explicit_svg_connection_identity'})
 return chosen,{'linked_relation_instances':len(chosen),'relation_ids':sorted({r for r,k in chosen.values()}),'unavailable_relations':reasons}

PRESENTATION_PROPERTIES={'marker-start','marker-mid','marker-end','fill','stroke','stroke-width','stroke-dasharray','stroke-linejoin','stroke-linecap','fill-opacity','stroke-opacity','opacity','font-size','font-family','font-weight','text-anchor','dominant-baseline'}
def presentation_declarations(style):
 for declaration in style.split(';'):
  if ':' not in declaration:continue
  prop,value=declaration.split(':',1);prop=prop.strip();value=value.strip()
  if prop in PRESENTATION_PROPERTIES and not (unsafe_paint(value) or re.search(r'expression|[<>]',value,re.I)):
   yield prop,value.replace('!important','').strip()

def flatten_text_rules(root):
 # Preserve simple, SVG-local typography before dropping style nodes for CSP.
 # Do not evaluate general CSS, selectors, imports, URLs or active content.
 for style in root.iter('{'+NS+'}style'):
  for selector,declarations in re.findall(r'([^{}]+)\{([^{}]*)\}',style.text or ''):
   selectors=[x.strip() for x in selector.split(',')]
   if not selectors or not all(x in ('text','tspan') for x in selectors):continue
   for n in root.iter():
    if local(n.tag) in selectors:
     for prop,value in presentation_declarations(declarations):n.set(prop,value)

def _annotate(a,v,raw):
 if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('SVG DTD/entities rejected')
 root=ET.fromstring(raw)
 if root.tag!='{'+NS+'}svg':raise ValueError('Not an SVG root')
 flatten_text_rules(root)
 allowed=set(v.get('preview_entity_refs',v.get('entity_refs',[])) if v.get('notation')=='BPMN' else v.get('entity_refs',[]));byid={e['id']:e for e in a['elements'] if e['id'] in allowed};refs=collections.defaultdict(set)
 for e in byid.values():
  for r in e.get('model_refs',[]):
   # Catalogue view identities are formed by the builder as model_id:view_id.
   if r.get('model') and v['id'].startswith(r['model']+':'):
    refs[r['element']].add(e['id'])
 relation_nodes,relation_report=relation_targets(root,a,v)
 linked=0;unavailable=0
 for parent in root.iter():
  for child in list(parent):
   if local(child.tag) not in ALLOWED and local(child.tag)!='a':parent.remove(child)
 for n in root.iter():
  marker=n.get('data-element') or n.get('data-element-id') or n.get('data-entity')
  candidates=({marker} if marker in byid else refs.get(marker,set())) if marker else set()
  # Presentation attributes work under the app's strict style-src 'self' CSP.
  style=n.attrib.pop('style','')
  for prop,value in presentation_declarations(style):n.set(prop,value)
  # Do not let input SVG attributes drive any of the application's delegated actions.
  for k,value in list(n.attrib.items()):
   lk=local(k).lower()
   if lk.startswith(('on','data-')) or lk in ['tabindex','role'] or lk in ['href','src'] and not re.fullmatch(r'#[^\s]+',value) or unsafe_paint(value) or re.search(r'expression\s*\(',value,re.I):del n.attrib[k]
  if id(n) in relation_nodes:
   rid,kind=relation_nodes[id(n)];n.set('data-svg-relation-target',rid);n.set('data-svg-relation-kind',kind)
  if local(n.tag)=='a':n.tag='{'+NS+'}g';n.attrib.pop('href',None);n.attrib.pop('{http://www.w3.org/1999/xlink}href',None)
  if marker:
   shape=local(n.tag) in SHAPES or any(local(c.tag) in SHAPES for c in n.iter() if c is not n)
   if len(candidates)==1 and shape and local(n.tag) not in ['defs','marker','clipPath','mask']:
    n.set('data-svg-target',next(iter(candidates)));linked+=1
   else:unavailable+=1
 namespaces=ET._namespace_map.copy()
 try:
  ET.register_namespace('',NS);ET.register_namespace('xlink','http://www.w3.org/1999/xlink');svg=ET.tostring(root,encoding='unicode')
 finally:
  ET._namespace_map.clear();ET._namespace_map.update(namespaces)
 return svg,linked,unavailable,relation_report

def annotate(a,v,raw):
 return _annotate(a,v,raw)[:3]

def compile_previews(dataset,read_asset,return_files=False,chunk_limit=8_000_000):
 images={};views={};rows=[];cache={}
 for a in dataset['analyses']:
  for stand in [a]+[v['data'] for v in (a.get('versioning') or {}).get('versions',[])]:
   for v in stand['views']:
    path=v.get('preview')
    if not path or not path.endswith('.svg') or v.get('explanatory'):continue
    if path not in cache:cache[path]=read_asset(path)
    svg,linked,unavailable,relation_report=_annotate(stand,v,cache[path])
    row={'key':key(stand,v),'preview':path,'linked_nodes':linked,'unavailable_nodes':unavailable,'status':'linked' if linked else 'no_exact_node_identity','notation':v.get('notation'),**relation_report};rows.append(row)
    if not linked and not relation_report['linked_relation_instances']:continue
    image=hashlib.sha256(svg.encode()).hexdigest();images[image]=svg
    k=key(stand,v)
    if k in views:raise ValueError('Duplicate stand/view identity: '+k)
    views[k]={'image':image,'preview':path,'fingerprint':stand.get('fingerprint'),'linked_nodes':linked,'unavailable_nodes':unavailable,**relation_report}
 # Share strings between stands and protect JavaScript string literal boundaries.
 js=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True).replace('\u2028','\\u2028').replace('\u2029','\\u2029').replace('</','<\\/')
 script="" if return_files else "/* Generated read-only SVG presentation payload; original downloads unchanged. */\n(()=>{'use strict';const images="+js(images)+",views="+js(views)+";for(const v of Object.values(views)){v.svg=images[v.image];delete v.image;}window.WETS_SVG_PREVIEWS={version:1,views};})();\n"
 files=None
 if return_files:
  if not 1024<=chunk_limit<=100_000_000:raise ValueError('Unsafe SVG chunk limit')
  files={'svg-previews-data.js':"window.WETS_SVG_PREVIEWS={version:1,views:{}};\n"}
  by_image=collections.defaultdict(dict)
  for k,value in views.items():by_image[value['image']][k]=value
  def payload(batch):
   imgs={i:images[i] for i in batch};vs={k:v for i in batch for k,v in by_image[i].items()}
   return "(()=>{'use strict';const images="+js(imgs)+",views="+js(vs)+";for(const v of Object.values(views)){v.svg=images[v.image];delete v.image;}Object.assign(window.WETS_SVG_PREVIEWS.views,views);})();\n"
  batch=[];batch_size=0
  for image in sorted(images):
   single_size=len(payload([image]).encode())
   if single_size>chunk_limit:raise ValueError('One SVG preview exceeds chunk limit')
   if batch_size+single_size>chunk_limit:
    if not batch:raise ValueError('One SVG preview exceeds chunk limit')
    content=payload(batch);files['svg-previews-'+hashlib.sha256(content.encode()).hexdigest()[:24]+'.js']=content
    batch=[image];batch_size=single_size
    if len(payload(batch).encode())>chunk_limit:raise ValueError('One SVG preview exceeds chunk limit')
   else:batch.append(image);batch_size+=single_size
  if batch:
   content=payload(batch);files['svg-previews-'+hashlib.sha256(content.encode()).hexdigest()[:24]+'.js']=content
  if any(len(v.encode())>chunk_limit for v in files.values()):raise ValueError('SVG chunk exceeds limit')
 elif len(script.encode())>100_000_000:raise ValueError('SVG script exceeds source size limit')
 return (files if return_files else script),{'files':list(files) if files else ['svg-previews-data.js'],'chunk_limit':chunk_limit if files else 100_000_000,'max_source_bytes':max(len(v.encode()) for v in files.values()) if files else len(script.encode()),'status':'passed','stands':len({r['key'].split('::')[0] for r in rows}),'views':len(rows),'linked_views':len(views),'linked_relation_instances':sum(r['linked_relation_instances']for r in rows),'linked_nodes':sum(r['linked_nodes'] for r in rows),'unique_svg_strings':len(images),'payload_bytes':sum(len(v.encode()) for v in files.values()) if files else len(script.encode()),'rows':rows,'limit':'Exact explicit node and view-bound relationship metadata only; unlabeled/decorative/ambiguous nodes remain static. No name matching or current-version fallback.'}

def from_output(dataset,out,return_files=False):
 out=Path(out).resolve()
 def asset(path):
  if not re.fullmatch(r'media/[a-f0-9]{24}\.svg',path):raise ValueError('Unsafe SVG media path: '+path)
  p=out/path
  if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(out):raise ValueError('Missing/unsafe SVG: '+path)
  return p.read_bytes()
 return compile_previews(dataset,asset,return_files=return_files)
