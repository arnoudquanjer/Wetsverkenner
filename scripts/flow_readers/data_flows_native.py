"""Read-only projection of explicitly configured native JSON flow registers.

No legal inference: IDs, endpoint identities, basis, status and limits come from the register.
The original records remain present; expanded match rows are presentation, not model edges.
"""
import json
import re


def load(v, analysis, config, media, shared):
    path=shared['safe_path'](v,config['report']);raw=path.read_bytes();d=json.loads(raw)
    if d.get('schema_version')!='1.0' or d.get('analysis_id')!=analysis['id'] or d.get('reference_date')!=analysis['reference_date']:
        raise ValueError('Native gegevensstromenregister hoort niet bij deze analysestand')
    note=shared['safe_path'](v,config['report_note'])
    entities={e['id']:e for e in analysis['elements']};sources={s['id']:s for s in analysis['sources']}
    inputs={str(path.relative_to(v)):shared['digest'](raw),str(note.relative_to(v)):shared['digest'](note.read_bytes())}
    links=set();source_targets={};all_ids=set()
    def linked(eid):
        if eid not in entities:raise ValueError('Onbekende native modelidentiteit: '+str(eid))
        e=entities[eid];target=e.get('note_path')
        if not target:raise ValueError('Native modelmatch mist eigen notitie')
        p=shared['safe_path'](v,target);inputs[target]=shared['digest'](p.read_bytes());links.add(target)
        return '[['+target+'|'+e['name']+']]'
    def proof(refs):
        out=[]
        for sid in refs:
            if sid not in sources:raise ValueError('Onbekende native bronidentiteit: '+str(sid))
            s=sources[sid];target=s['note_path'];p=shared['safe_path'](v,target);inputs[target]=shared['digest'](p.read_bytes());links.add(target)
            existing=source_targets.get(target)
            if existing and existing['source_id']!=sid:raise ValueError('Meerdere bronfragmenten op hetzelfde native linkdoel; expliciete fragmentondersteuning nodig')
            label=p.stem
            source_targets[target]=dict(kind='canonical',source_id=sid,label=label,note_path=target)
            out.append('[['+target+'|'+label+']]')
        return '\n'.join(out) or 'Niet afzonderlijk vastgelegd'
    def record(row,category,fields):
        rid=row['id']
        if not isinstance(rid,str) or rid in all_ids:raise ValueError('Dubbele native rapportidentiteit')
        all_ids.add(rid)
        return dict(id=rid,name=row.get('name') or row.get('description') or rid,category=category,fields=fields,issue_ids=[],native_record=row)
    species=[]
    for row in d['gegevenssoorten']:
        fields={'Naam':row['name'],'Definitie en afbakening':row['definition'],'Samenstelling':row.get('composition','Niet vastgelegd'),'Classificatie':row.get('classification','Niet vastgelegd'),'Grondslag':proof(row.get('source_refs',[]))}
        if row.get('object_id'):fields['Objectmatch']=linked(row['object_id'])
        species.append(record(row,'species',fields))
    species_ids={x['id'] for x in species};flows=[]
    for row in d['stromen']:
        if not row.get('gs_refs') or set(row['gs_refs'])-species_ids:raise ValueError('Native stroom zonder geldige gegevensinhoud')
        if row.get('basis') not in ('expliciet','impliciet','ontwerpkeuze'):raise ValueError('Native stroom mist eigen bewijsbasis')
        for key in ['source_id','target_id','object_id']:
            if row.get(key):linked(row[key])
        fields={'Naam':row['name'],'Bron / beschikbaarsteller':row['source'],'Bestemming / raadpleger':row['target'],'GS-ids':', '.join(row['gs_refs']),'Doel':row.get('purpose','Niet vastgelegd'),'Norm en status':row.get('status','Niet vastgelegd'),'Voorwaarden en uitzonderingen':row.get('conditions','Niet vastgelegd'),'Termijn / frequentie':row.get('deadline') or 'Niet vastgelegd','Kanaal':row.get('channel') or 'Niet vastgesteld','Bewijsniveau':row['basis'],'Grondslag':proof(row.get('source_refs',[])),'Onzekerheid':row.get('uncertainty') or 'Niet afzonderlijk vastgelegd'}
        f=record(row,'flows',fields);f.update(source=row['source'],target=row['target'],species_ids=row['gs_refs']);flows.append(f)
    operations=[record(r,'operations',{'Naam':r['name'],'Handeling':r.get('description','Niet vastgelegd'),'GS-ids':', '.join(r.get('gs_refs',[])),'Grondslag':proof(r.get('source_refs',[]))}) for r in d.get('gegevenshandelingen',[])]
    restrictions=[record(r,'restrictions',{'Naam':r['name'],'Beperking':r.get('description',r['name']),'Grondslag':proof(r.get('source_refs',[]))}) for r in d.get('normbeperkingen',[])]
    issues=[record(r,'issues',{'Concrete vraag/conflict':r.get('description',r.get('name','Niet vastgelegd')),'Beschikbare aanwijzingen':proof(r.get('source_refs',[]))}) for r in d.get('onzekerheden',[])]
    flowmap={f['id']:f for f in flows};relations=[]
    for m in d.get('modelmatches',[]):
        if m['report_ref'] not in flowmap:raise ValueError('Native modelmatch heeft onbekende stroom')
        f=flowmap[m['report_ref']];row=f['native_record'];targets=[('Actor/rol',x) for x in m.get('actor_refs',[])]
        if m.get('object_ref'):targets.append(('Bedrijfsobject',m['object_ref']))
        targets += [('Procescontext',x) for x in m.get('process_refs',[])]+[('Eventcontext — geen automatische trigger',x) for x in m.get('event_refs',[])]
        for i,(category,target) in enumerate(targets):
            target_link=linked(target);direction=target+' → '+f['id'] if target==row.get('source_id') else f['id']+' → '+target if target==row.get('target_id') else ''
            fields={'Analyse-id':f['id'],'Doelmodel-id en gecontroleerde vindplaats':target+' — '+target_link,'Semantische relatie':'Vastgelegde identiteit' if category in ('Actor/rol','Bedrijfsobject') else 'Context volgens register; geen nieuwe causaliteit','Richting':direction,'Matchstatus':'gekoppeld','Matchmotivering en relatieredenering':m.get('status','Niet afzonderlijk vastgelegd'),'Wettelijke grondslag':proof(m.get('source_refs',[]))}
            rid=m['id']+'-view-'+str(i+1)
            if rid in all_ids:raise ValueError('Dubbele native modelmatchweergave')
            all_ids.add(rid);relations.append(dict(id=rid,name=entities[target]['name'],category='relations',analysis_id=f['id'],target_id=target,status='gekoppeld',model_category=category,issue_ids=[],fields=fields,native_record=m))
    routes=[];covered=set();route_ids=set()
    for r in config.get('routes',[]):
        ids=r['flow_ids']
        if not re.fullmatch('[a-z0-9-]+',r['id']) or r['id'] in route_ids or not r.get('name') or not ids or len(ids)!=len(set(ids)) or set(ids)-set(flowmap):raise ValueError('Ongeldige native leesroute')
        route_ids.add(r['id']);covered.update(ids);sheets=[]
        for i in range(0,len(ids),6):
            markup=shared['svg_sheet']([flowmap[x] for x in ids[i:i+6]],r['name'],r['id']+'-'+str(i//6));name='gegevensstromen-'+shared['digest'](markup.encode())[:24]+'.svg';media[name]=markup.encode();sheets.append(dict(markup=markup,path='media/'+name,flow_ids=ids[i:i+6]))
        routes.append(dict(id=r['id'],name=r['name'],flow_ids=ids,sheets=sheets))
    if covered!=set(flowmap):raise ValueError('Niet alle native stromen hebben een leesroute')
    groups=dict(species=species,flows=flows,operations=operations,restrictions=restrictions,issues=issues,relations=relations)
    result=dict(schema_version='1.0',report_format='native-json-v1',report_path=str(note.relative_to(v)),report_name=note.stem,report_id=d['analysis_id'],reference_date=d['reference_date'],test_date=None,routes=routes,sources=[],validated_links=sorted(links),source_targets=source_targets,scope_text=d.get('coverage_statement','Geen aanvullende dekkingsclaim vastgelegd'),evidence_text='Bewijsbasis, voorwaarden en onzekerheden letterlijk uit het eigen register; geen nieuwe juridische duiding of bewezen uitvoering.',counts={k:len(x) for k,x in groups.items()},native_report=d,**groups)
    result['overall']=shared['overall_diagram'](result,entities,media)
    return result,inputs
