"""Opt-in, evidence-bound navigation restrictions. Never creates positive scope."""
import re
VERSION='1.0'
DERIVED_POLICY='bounded-organization-context-v4-reviewed-limits'
TYPES={'assigned_to':'Assignment','performs':'Assignment','provides':'Assignment','uses':'Access','produces':'Access','accesses':'Access','associated_with':'Association','part_of':'Composition','triggers':'Triggering','precedes':'Triggering','realizes':'Realization','specializes':'Specialization'}

def compile_group(profile,group,els,relations,sources,canonical_ids,analysis_sha256,relation_aliases):
 if not isinstance(analysis_sha256,str)or not re.fullmatch('[0-9a-f]{64}',analysis_sha256)or profile.get('analysis_sha256')!=analysis_sha256:raise ValueError('Organisatiegrens hoort niet bij deze exacte analysebytes')
 spec=group.get('navigation_limits')
 if not isinstance(spec,dict)or set(spec)!={'schema_version','policy','limits'}or spec['schema_version']!=VERSION or spec['policy']!='restrict-only-reviewed-paths-v1' or not isinstance(spec['limits'],list)or not spec['limits']:raise ValueError('Onbekend of leeg navigatiegrenzencontract')
 rs={r['id']:r for r in relations};claims={};needed={ref for limit in spec['limits']if isinstance(limit,dict)for record in [limit]+limit.get('step_representations',[])for ref in record.get('evidence_refs',[])if isinstance(ref,str)}
 for row in list(els.values())+relations:
  for c in row.get('claims',[])+row.get('decisions',[]):
   if c['id']not in needed:continue
   if c['id']in claims and claims[c['id']]!=c:raise ValueError('Ambigu grensbewijs')
   claims[c['id']]=c
 compiled=[];ids=set();touched=set();represented={}
 def step(value,matchable=True):
  if not isinstance(value,dict)or set(value)!={'from_id','to_id','relation_id','forward'}or type(value['forward'])is not bool:raise ValueError('Ongeldige gerichte grensstap')
  f,t,rid=value['from_id'],value['to_id'],value['relation_id'];r=rs.get(rid)
  if f not in canonical_ids or t not in canonical_ids or not r or r.get('layer')!='analyse':raise ValueError('Grensstap mist eigen canonieke referentie')
  if (f,t)!=((r['source_id'],r['target_id'])if value['forward']else(r['target_id'],r['source_id'])):raise ValueError('Grensstap heeft verkeerde richting/eindpunten')
  if matchable:touched.add(rid)
  return(f,t,rid,value['forward'])
 for limit in spec['limits']:
  required={'id','kind','review_status','reason','evidence_refs','source_refs','step'};allowed=required|{'prefix','evidence_context','step_representations'}
  if not isinstance(limit,dict)or not required<=set(limit)or set(limit)-allowed or limit['id']in ids or not limit['id']or limit['review_status']!='beoordeeld'or not limit['reason']:raise ValueError('Onbeoordeelde/dubbele/onvolledige navigatiegrens')
  ids.add(limit['id']);kind=limit['kind'];match=step(limit['step']);prefix=tuple(step(s)for s in limit.get('prefix',[]))
  if kind=='terminal_assignment':
   if prefix or rs[match[2]]['type']!='assigned_to'or not match[3]or els[match[0]]['kind']!='actor'or els[match[1]]['kind']!='role':raise ValueError('Terminale assignment is geen eigen actor→roltoewijzing')
  elif kind=='stop_transition':
   if not prefix or len(prefix)>4 or prefix[-1][1]!=match[0]or any(a[1]!=b[0]for a,b in zip(prefix,prefix[1:])):raise ValueError('Onderbroken of lege padgrens')
  else:raise ValueError('Niet-ondersteunde grenssoort; geen verruiming toegestaan')
  context=tuple(step(s,False)for s in limit.get('evidence_context',[]))
  if context and (len(context)>3 or context[0][0]!=match[1]or any(a[1]!=b[0]for a,b in zip(context,context[1:]))):raise ValueError('Bewijscontext is geen expliciete aansluitende vervolgroute')
  subjects={x for s in prefix+(match,)+context for x in s[:3]};evidence=limit['evidence_refs'];refs=limit['source_refs']
  if not isinstance(evidence,list)or not evidence or len(set(evidence))!=len(evidence)or any(c not in claims or claims[c].get('subject_id')not in subjects for c in evidence):raise ValueError('Grensbewijs ontbreekt of hoort bij een ander onderwerp')
  supported={s for c in evidence for s in claims[c].get('source_refs',[])}
  if not isinstance(refs,list)or not refs or not set(refs)<=set(sources)or not set(refs)<=supported:raise ValueError('Grensbron niet gedragen door gekozen bewijs')
  representations=[]
  for rep in limit.get('step_representations',[]):
   fields={'relation_ref','from_id','to_id','forward','review_status','reason','evidence_refs','source_refs'}
   if not isinstance(rep,dict)or set(rep)!=fields or rep['review_status']!='beoordeeld'or not rep['reason']or type(rep['forward'])is not bool:raise ValueError('Modelgrens is niet expliciet beoordeeld')
   ref=rep['relation_ref']
   if not isinstance(ref,dict)or set(ref)!={'model_id','relation_id'}:raise ValueError('Modelgrens mist eigen model-/relatiereferentie')
   candidates=[r for r in relations if r.get('layer')=='architectuur'and any(m.get('model')==ref['model_id']and m.get('relation')==ref['relation_id']for m in r.get('model_refs',[]))]
   if len(candidates)!=1:raise ValueError('Onbekende of ambigue expliciete modelgrens')
   row=candidates[0];f,t=rep['from_id'],rep['to_id']
   if(f,t)!=match[:2]or(f,t)!=((row['source_id'],row['target_id'])if rep['forward']else(row['target_id'],row['source_id']))or row['type']not in {rs[match[2]]['type'],TYPES.get(rs[match[2]]['type'])}:raise ValueError('Modelgrens heeft andere richting/eindpunten/type')
   ev=rep['evidence_refs'];refs=rep['source_refs'];own_claims={c['id']:c for c in row.get('decisions',[])}
   if not isinstance(ev,list)or not ev or len(set(ev))!=len(ev)or any(c not in own_claims or own_claims[c].get('subject_id')!=ref['relation_id']for c in ev):raise ValueError('Modelgrens mist eigen beslissingsbewijs')
   supported={source for c in ev for source in own_claims[c].get('source_refs',[])}
   if not isinstance(refs,list)or not refs or not set(refs)<=set(sources)or not set(refs)<=supported:raise ValueError('Modelgrensbron niet door eigen bewijs gedragen')
   token=(f,t,row['id'],rep['forward'])
   if token in representations:raise ValueError('Dubbele expliciete modelgrens')
   representations.append(token);represented[row['id']]=match[2]
  compiled.append((limit,match,prefix,representations))
 # Explicit canonical analysis_refs only; endpoint/type similarity alone never creates identity.
 aliases={}
 for rid,refs in (relation_aliases or {}).items():
  refs=[ref for ref in refs if ref in rs and rs[ref].get('layer')=='analyse']
  if not set(refs)&touched:continue
  if len(set(refs))!=1:raise ValueError('Ambigue modelrepresentatie raakt een navigatiegrens')
  canon=refs[0];model=rs.get(rid);base=rs[canon]
  if not model or(model['source_id'],model['target_id'])!=(base['source_id'],base['target_id'])or model['type']not in {base['type'],TYPES.get(base['type'])}:raise ValueError('Expliciete grensrepresentatie heeft andere semantiek/eindpunten: '+str((rid,refs,model.get('type'),model.get('source_id'),model.get('target_id'),base['type'],base['source_id'],base['target_id'])))
  aliases[rid]=canon
 # A parallel model edge touching the restricted step but lacking explicit identity is ambiguous, not a bypass.
 missing=[]
 for model in relations:
  if model.get('layer')!='architectuur':continue
  for rid in touched:
   base=rs[rid]
   if(model['source_id'],model['target_id'],model['type'])==(base['source_id'],base['target_id'],TYPES.get(base['type']))and model['id']not in aliases and represented.get(model['id'])!=rid:missing.append((model['id'],rid,model.get('model_refs')))
 if missing:raise ValueError('Modelrand(en) op grens missen expliciete canonieke identiteit: '+str(missing))
 return Runtime(spec,compiled,aliases)

class Runtime:
 def __init__(self,spec,limits,aliases):self.spec=spec;self.limits=limits;self.aliases=aliases;self.allowed=None;self.states={};self.seeds=[];self.seeding=True;self.anchors=[];self.hits={}
 def canonical(self,path):return tuple((s['from_id'],s['to_id'],self.aliases.get(s['relation_id'],s['relation_id']),s['forward'])for s in path)
 def terminal(self,step):
  p=self.canonical([step])
  for limit,match,prefix,representations in self.limits:
   if limit['kind']=='terminal_assignment'and len(p)==1 and p[0]in [match]+representations:self.hits[limit['id']]=self.hits.get(limit['id'],0)+1;return limit
 def blocked(self,path):
  p=self.canonical(path)
  for limit,match,prefix,representations in self.limits:
   if limit['kind']=='stop_transition'and len(p)==len(prefix)+1 and p[:-1]==prefix and p[-1]in [match]+representations:self.hits[limit['id']]=self.hits.get(limit['id'],0)+1;return True
  return False
 def candidate(self,value,score):
  if value['entity_id']not in self.allowed:return False
  path=self.canonical(value['path']);progress=tuple(len(path)if len(path)<=len(prefix)and path==prefix[:len(path)]else -1 for limit,match,prefix,representations in self.limits if limit['kind']=='stop_transition')
  key=(value['entity_id'],value['member_id'],value['level'],value['context_depth'],value['own_scope'],progress);rank=score(value)
  if key in self.states and self.states[key]<=rank:return False
  self.states[key]=rank
  if self.seeding:self.seeds.append(value)
  return value
