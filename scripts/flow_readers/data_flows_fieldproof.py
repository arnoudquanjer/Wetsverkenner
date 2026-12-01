"""Read-only projection for field-proof-json-v1; no name or numeric identity inference."""
import copy
import json
import re

GROUPS=('species','flows','operations','restrictions','issues','relations')
LABELS={'name':'Naam','definition':'Definitie en afbakening','legal_term':'Wettelijke term','composition':'Samenstelling','carrier':'Drager','classification':'Classificatie','purpose':'Doel','trigger':'Aanleiding','channel':'Kanaal','flow_type':'Soort stroom','conditions':'Voorwaarden en uitzonderingen','exceptions':'Uitzonderingen','deadlines':'Termijn / frequentie','norm':'Norm en status','norm_context':'Normcontext','limits':'Grenzen','context':'Context','action':'Handeling','meaning':'Betekenis','rule':'Regel','applies_to':'Toepassingsbereik','reasoning':'Motivering','scope':'Toepassingsbereik','question':'Concrete vraag/conflict','effect':'Effect','next_step':'Verificatie of vervolgstap','status':'Status'}

def model_revision_digest(v, folder, report_path, report, entities, checked, digest):
 """Explicit v1 additive bridge; old model proof is never rewritten or bypassed."""
 binding=report.get('model_revision_binding')
 if binding is None:return None
 if not isinstance(binding,dict) or set(binding)!={'contract','baseline_path','baseline_sha256'} or binding['contract']!='additive-data-object-links-v1':raise ValueError('Onbekende modelrevisiebinding')
 from pathlib import PurePosixPath
 rel=PurePosixPath(binding['baseline_path']);own=PurePosixPath(folder)
 if rel.is_absolute() or '..' in rel.parts or not rel.is_relative_to(own) or str(rel)==report_path:raise ValueError('Modelrevisiebasis buiten eigen analyse')
 raw=checked(str(rel))
 if digest(raw)!=binding['baseline_sha256']:raise ValueError('Modelrevisiebasis gewijzigd')
 base=json.loads(raw)
 if 'model_revision_binding' in base:raise ValueError('Gekoppelde modelrevisieketens niet toegestaan')
 if base.get('analysis_id')!=report.get('analysis_id') or base.get('reference_date')!=report.get('reference_date'):raise ValueError('Vreemde modelrevisiebasis')
 old=base.get('relations',[]);new=report.get('relations',[])
 if not old or new[:len(old)]!=old or len(new)<=len(old):raise ValueError('Bestaande rapportkoppelingen gewijzigd')
 species={r['id'] for r in base.get('species',[])}
 for row in new[len(old):]:
  e=entities.get(row.get('target_id'),{})
  if row.get('target_kind')!='data_object' or e.get('kind')!='data_object' or e.get('layer')!='analyse' or row.get('report_id') not in species or row.get('match_status')!='gekoppeld' or row.get('basis')!='ontwerpkeuze' or not row.get('scope') or not row.get('reasoning'):raise ValueError('Geen begrensde canonieke dataobjecttoevoeging')
 before=copy.deepcopy(base);after=copy.deepcopy(report)
 for obj in [before,after]:
  obj.pop('analysis_sha256',None);obj.pop('relations',None);obj.pop('model_revision_binding',None)
  if 'counts' in obj and 'relations' in obj['counts']:obj['counts']['relations']=len(old)
 if before!=after:raise ValueError('Inhoud modelgebonden register gewijzigd')
 if report.get('counts',{}).get('relations',len(new))!=len(new):raise ValueError('Onjuiste rapportkoppelingtelling')
 return binding['baseline_sha256']

def load(v,analysis,config,media,shared):
 safe,digest=shared['safe_path'],shared['digest'];path=safe(v,config['report']);raw=path.read_bytes();d=json.loads(raw);ap=analysis['folder']+'/analyse.json';ah=shared['source_identity_at'](v,ap)
 if d.get('schema_version')!='1.0' or d.get('register_type')!='aanvullend_gegevensstromenrapport' or d.get('analysis_id')!=analysis['id'] or d.get('reference_date')!=analysis['reference_date'] or d.get('analysis_sha256')!=ah or analysis['input_hashes'].get(ap)!=ah:raise ValueError('Veldbewijsregister hoort niet bij exacte analysestand/hash')
 note=safe(v,config['report_note']);inputs={str(path.relative_to(v)):digest(raw),str(note.relative_to(v)):digest(note.read_bytes())};entities={e['id']:e for e in analysis['elements']};canonical={s['id']:s for s in analysis['sources']};sources={};originals={};links=set();targets={}
 cache={}
 def checked(p):
  if p not in cache:
   q=safe(v,p);b=q.read_bytes();inputs[str(q.relative_to(v))]=digest(b);cache[p]=b
  return cache[p]
 baseline_digest=model_revision_digest(v,analysis['folder'],str(path.relative_to(v)),d,entities,checked,digest)
 for s in d.get('sources',[]):
  if not isinstance(s.get('id'),str)or s['id']in sources:raise ValueError('Dubbele/ongeldige veldbewijsbron')
  sources[s['id']]=s
  if s.get('note_path'):checked(s['note_path'])
  if s.get('local_path'):
   if digest(checked(s['local_path']))!=s.get('sha256'):raise ValueError('Veldbewijsbron gewijzigd: '+s['id'])
  if s.get('canonical_source_ref'):
   c=canonical.get(s['canonical_source_ref'])
   if not c or c['note_path']!=s.get('note_path'):raise ValueError('Veldbewijsbron heeft afwijkende canonieke identiteit')
 for category in (*GROUPS,'standards','messages','model_candidates'):
  if not isinstance(d.get(category),list):raise ValueError('Veldbewijsregistergroep ontbreekt: '+category)
  for row in d[category]:
   rid=row.get('id')
   if not isinstance(rid,str)or not rid or rid in originals:raise ValueError('Dubbele/ongeldige veldbewijsidentiteit')
   originals[rid]=row
 def proof(refs):
  out=[]
  for sid in refs:
   s=sources.get(sid)
   if not s:raise ValueError('Onbekende veldbewijsbron: '+str(sid))
   p=s.get('note_path')
   if not p:raise ValueError('Veldbewijsbron zonder eigen bronnotitie: '+sid)
   checked(p);label=s.get('title')or s.get('name')or sid;c=canonical.get(s.get('canonical_source_ref',sid));target=p+'#source-id='+sid
   if c:targets[target]=dict(kind='canonical',source_id=c['id'],label=label,note_path=p)
   else:targets[target]=dict(kind='local',label=label,note_path=p,excerpt=s.get('excerpt')or s.get('description')or label,scope_note=s.get('source_status')or s.get('source_type'))
   links.add(target);out.append('[['+target+'|'+label+']]')
  return '\n'.join(out)or'Niet afzonderlijk vastgelegd'
 def check_refs(value):
  if isinstance(value,dict):
   if isinstance(value.get('source_refs'),list):proof(value['source_refs'])
   for child in value.values():check_refs(child)
  elif isinstance(value,list):
   for child in value:check_refs(child)
 # Historical originals contain prior source aliases; validate current records and
 # current field proofs, never reinterpret or promote retained historical originals.
 for category in (*GROUPS,'standards','messages','model_candidates'):
  for row in d[category]:
   check_refs({k:x for k,x in row.items()if k!='original'})
   for field,e in row.get('field_evidence',{}).items():
    if field not in row or row[field]!=e.get('value'):raise ValueError('Veldbewijswaarde wijkt af: '+row['id']+'/'+field)
    if e.get('basis')not in('expliciet','impliciet','ontwerpkeuze'):raise ValueError('Veldbewijs mist basis')
   if row.get('note_path'):checked(row['note_path'])
 def text(x):
  if isinstance(x,str):return x
  if x is None:return 'Niet afzonderlijk vastgelegd'
  if isinstance(x,list):return '\n'.join(text(y)for y in x)
  if isinstance(x,dict):return '; '.join(k.replace('_',' ')+': '+text(y)for k,y in x.items())
  return str(x)
 def linked(eid,kind):
  e=entities.get(eid)
  if not e or e['kind']!=kind:raise ValueError('Veldbewijsmatch heeft onbekend doel/type: '+str(eid))
  checked(e['note_path']);return eid+' — [['+e['note_path']+'|'+e['name']+']]'
 species={r['id']for r in d['species']};issues={r['id']for r in d['issues']};reports={r['id']for k in GROUPS if k!='relations'for r in d[k]};groups={k:[]for k in GROUPS}
 for cat in GROUPS:
  for row in d[cat]:
   if set(row.get('species_ids',[]))-species or set(row.get('issue_ids',[]))-issues:raise ValueError('Onbekende veldbewijsgegevenssoort/onzekerheid')
   fields={LABELS[k]:text(x)for k,x in row.items()if k in LABELS and x is not None};fields['Grondslag']=proof(row.get('source_refs',[]))
   if row.get('species_ids'):fields['GS-ids']=', '.join(row['species_ids'])
   r=dict(id=row['id'],name=row.get('name')or row.get('question')or row['id'],category=cat,fields=fields,issue_ids=row.get('issue_ids',[]),native_record=row)
   if cat=='flows':
    if not row.get('species_ids')or not isinstance(row.get('source'),str)or not isinstance(row.get('destination'),str):raise ValueError('Veldbewijsstroom mist inhoud/eindpunten')
    fields.setdefault('Norm en status','Niet afzonderlijk vastgelegd');fields.update({'Bron / beschikbaarsteller':row['source'],'Bestemming / raadpleger':row['destination']});r.update(source=row['source'],target=row['destination'],species_ids=row['species_ids'])
   if cat=='relations':
    status=row.get('match_status');eid=row.get('target_id');report=row.get('report_id')
    if report not in reports or status not in('gekoppeld','ambigu','ontbreekt','nog niet gecontroleerd','kandidaat'):raise ValueError('Ongeldige veldbewijsmatch')
    target=linked(eid,row.get('target_kind'))if eid else'Niet gekoppeld'
    if status=='gekoppeld'and not eid:raise ValueError('Gekoppelde veldbewijsmatch mist doel')
    # Endpoint roles and direction are not supplied in this profile. Preserve the
    # exact stated meaning, but do not invent source/target direction for the atlas.
    fields.update({'Analyse-id':report,'Matchstatus':status,'Doelmodel-id en gecontroleerde vindplaats':target,'Semantische relatie':row.get('meaning',''),'Matchmotivering en relatieredenering':row.get('reasoning',''),'Richting':''})
    r.update(analysis_id=report,target_id=eid if status=='gekoppeld'else None,status=status,model_category=row.get('target_kind'))
   groups[cat].append(r)
 standard_ids={s['id']for s in d['standards']};messages={m['id']:m for m in d['messages']};model_links=[];message_notes={}
 for m in messages.values():
  if m.get('standard_id')not in standard_ids:raise ValueError('Bericht heeft onbekende standaard')
 for e in entities.values():
  p=e.get('properties',{});mid=p.get('report_record_id')
  if not mid or mid not in messages:continue
  if p.get('report_path')!=str(path.relative_to(v))or p.get('report_sha256') not in ({digest(raw),baseline_digest}-{None}):raise ValueError('Technisch modelrecord hoort niet bij exact register')
  if e.get('model_type')!='DataObject':continue
  sid=messages[mid]['standard_id'];p['standard_id']=sid # derived presentation identity, not source mutation
  model_links.append(dict(standard_id=sid,message_id=mid,entity_id=e['id']))
  if e.get('note_path'):checked(e['note_path']);message_notes.setdefault(mid,set()).add(e['note_path'])
 standards=[];legal=[]
 for s in d['standards']:
  row=copy.deepcopy(s);legalrefs=list(dict.fromkeys(s.get('legal_source_refs',[])+[ref for c in s.get('legal_chain',[])if isinstance(c,dict)for ref in c.get('source_refs',[])]));proof(legalrefs)
  row.update(native_record=s,status=s.get('legal_status')or s.get('status')or'Niet afzonderlijk vastgesteld',legal_analysis=s.get('description'),manager_statutory=s.get('management')or s.get('manager'),release_peildatum={'selected_release':s.get('release')or s.get('release_at_reference_date'),'reasoning':s.get('temporal_reasoning')},transitions=s.get('excluded_later_release'),uncertainties=s.get('limits')or s.get('open_items'),legal_chain=legalrefs,messages=[])
  for sid in legalrefs:
   src=sources[sid];cid=src.get('canonical_source_ref',sid)
   if cid in canonical and not any(z['key']==sid for z in legal):legal.append(dict(key=sid,canonical_source_id=cid))
  for m in messages.values():
   if m['standard_id']!=s['id']:continue
   msg=copy.deepcopy(m);msg['native_record']=m
   if not msg.get('note_path')and len(message_notes.get(m['id'],set()))==1:msg['note_path']=next(iter(message_notes[m['id']]))
   row['messages'].append(msg)
  if set(s.get('message_ids',[]))-messages.keys():raise ValueError('Standaard heeft onbekend bericht')
  standards.append(row)
 routes=[];covered=set();seen=set();flowmap={r['id']:r for r in groups['flows']}
 for route in config.get('routes',[]):
  ids=route['flow_ids']
  if not re.fullmatch('[a-z0-9-]+',route['id'])or route['id']in seen or not route.get('name')or not ids or len(ids)!=len(set(ids))or set(ids)-flowmap.keys():raise ValueError('Ongeldige veldbewijsleesroute')
  seen.add(route['id']);covered.update(ids);sheets=[]
  for i in range(0,len(ids),6):
   markup=shared['svg_sheet']([flowmap[x]for x in ids[i:i+6]],route['name'],route['id']+'-'+str(i//6));name='gegevensstromen-'+digest(markup.encode())[:24]+'.svg';media[name]=markup.encode();sheets.append(dict(markup=markup,path='media/'+name,flow_ids=ids[i:i+6]))
  routes.append(dict(id=route['id'],name=route['name'],flow_ids=ids,sheets=sheets))
 if covered!=flowmap.keys():raise ValueError('Niet alle veldbewijsstromen hebben een leesroute')
 result=dict(schema_version='1.0',report_format='field-proof-json-v1',report_path=str(note.relative_to(v)),register_path=str(path.relative_to(v)),report_name=note.stem,report_id=d['analysis_id'],reference_date=d['reference_date'],test_date=None,routes=routes,sources=[dict(code=s['id'],name=s.get('title')or s['id'],link=s.get('note_path'),description=s.get('source_status'),passages=[])for s in sources.values()],validated_links=sorted(links),source_targets=targets,scope_text=d.get('status',''),evidence_text='Bestaand veldbewijs en expliciete identiteiten; geen nieuwe juridische duiding, modelmatch of feitelijke uitvoering.',counts={k:len(x)for k,x in groups.items()},native_report=d,standards=standards,standards_register=dict(standards=standards,legal_evidence=legal,technical_evidence=[s for s in sources.values()if not s.get('canonical_source_ref')]),standards_model_links=model_links,**groups)
 result['overall']=shared['overall_diagram'](result,entities,media);return result,inputs
