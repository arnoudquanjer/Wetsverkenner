/* Existing, validated reading models. Text is inert; every link uses its own ID. */
window.WetsEvents=(()=>{'use strict';
const labels={niet_vastgesteld:'Externe classificatie niet vastgesteld',extern_signaal:'Extern signaal',ketensignaal:'Ketensignaal',intern_resultaat:'Intern procesresultaat — niet als externe aanleiding opgenomen',tijdsignaal:'Tijdsignaal — niet als externe aanleiding opgenomen',samengesteld:'Samengestelde conditie',conditie:'Routevoorwaarde',buiten_procesgrens:'Buiten de gekoppelde procesgrens'};
const h=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
const button=(text,action,cls='text-button')=>{const b=h('button',cls,text);b.type='button';b.addEventListener('click',action);return b;};
const details=(title)=>{const d=h('details','event-proof');d.append(h('summary','',title));return d;};
const value=x=>typeof x==='string'?x:JSON.stringify(x,null,2);
const folded=x=>String(x||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function render(root,data,options){
 root.replaceChildren();root.classList.add('event-reading');
 const {mode,id,query,open,go,kind}=options;
 if(!data.available){root.append(h('p','empty',data.reason));return {count:0,records:[]};}
 if(mode==='events'&&!data.events_available){root.append(h('p','empty','Externe aanleidingen zijn niet beoordeeld in deze analysestand. Er worden geen clusters afgeleid uit losse gebeurtenissen.'));return {count:0,records:[]};}
 const canonical=data.projection_kind==='canonical-event-navigation-v1';
 if(data.assessment)root.append(h('p','notice',`Aanvullende conceptbeoordeling: ${data.model.event_clusters.length} externe aanleidingen uit ${data.model.event_coverage.length} beoordeelde gebeurtenissen. De huidige filters blijven gelden. Oorspronkelijke analyse en bronbewijs zijn behouden.`));
 else if(canonical)root.append(h('p','notice','Deze analyse bevat gebeurtenissen met directe proceskoppelingen. Expliciet geregistreerde externe aanleidingen en nog niet extern beoordeelde gebeurtenissen staan apart. Gekoppelde leesgroepen volgen alleen vastgelegde groepsrelaties.'));
 const model=data.model,es=new Map(data.elements.map(e=>[e.id,e])),rs=new Map(data.relations.map(r=>[r.id,r])),cs=new Map(data.claims.map(c=>[c.id,c])),work=new Set(data.matching_work),coverage=new Map((model.event_coverage||[]).map(r=>[r.event_id,r]));
 const topics=new Map(model.topics.map(t=>[t.id,t])),clusters=new Map([...(model.event_clusters||[]),...(model.reviewed_events||[])].map(c=>[c.id,c]));
 const list=mode==='events'?model.event_clusters:model.topics,visible=new Set(mode==='events'?[...data.visible_clusters,...(data.visible_reviewed_events||[])]:data.visible_topics),selected=mode==='events'?clusters.get(id):list.find(x=>x.id===id);
 const intro=details('Over aanleidingen, context en bronstand');intro.append(h('p','',`Analyse ${data.analysis_id} · peildatum ${data.reference_date} · revisie ${data.revision}`),h('p','','Extern is relatief aan het behandelend proces, niet automatisch buiten de hele overheid. De selectie gebruikt uitsluitend de eigen gekoppelde processen en handelingen. Gebeurtenissen en gedeelde kennis krijgen hierdoor geen actortoedeling.'),h('p','',canonical?'Deze leesweergave toont bestaande gebeurtenissen en directe proces- en groepskoppelingen. Aanleiding betekent geen automatische toekenning. Er is geen nieuw analyse- of BPMN-model geregistreerd.':'Onderwerpen en clusters zijn vastgelegde leesmodellen. Aanleiding betekent geen automatische toekenning. Het aanleidingsdiagram is geen BPMN-model.'));root.append(intro);
 function limits(parent,items,title='Grenzen bij dit leesmodel'){if(!items?.length)return;const d=details(title),ul=h('ul');items.forEach(x=>ul.append(h('li','',x)));d.append(ul);parent.append(d);}
 function sources(parent,refs){const line=h('div','event-links');[...new Set(refs||[])].forEach(ref=>line.append(button(data.source_labels[ref]||ref,()=>open(ref,'sources'))));parent.append(line);}
 function proof(parent,row,title='Eigen bronbewijs'){
  const claims=(row.evidence_refs||[]).map(id=>cs.get(id)),d=details(claims.length?`${title} (${claims.length} ${claims.length===1?'claim':'claims'})`:title);
  sources(d,[...(row.source_refs||[]),...claims.flatMap(c=>c.source_refs||[])]);
  claims.forEach(c=>{const item=details(`${c.id} · ${c.basis} · ${c.status}`);item.append(h('p','',`Veld: ${c.field}`));const e=es.get(c.subject_id),r=rs.get(c.subject_id);item.append(button(e?.name||r?.type||c.subject_id,()=>open(c.subject_id,r?'relations':'elements')));
   for(const [key,title] of [['value','Vastgelegde uitspraak'],['reasoning','Onderbouwing'],['uncertainty','Onzekerheid'],['alternative','Alternatief'],['rule_ids','Afleidingsregels'],['premise_claim_ids','Premisseclaims']])if(c[key]!=null){item.append(h('h4','',title),h('pre','event-value',value(c[key])));}
   sources(item,c.source_refs);d.append(item);
  });parent.append(d);
 }
 function assessment(parent,assessmentId){
  const a=data.assessment;if(!a||!assessmentId)return;const e=a.elements.find(x=>x.id===assessmentId),p=e.properties;
  const box=h('section','event-block');box.append(h('h3','','Aanvullende gebeurtenisbeoordeling'),h('p','detail-meta',`Concept · ${a.manifest.revision} · peildatum ${a.manifest.reference_date}`),h('p','',`${labels[p.classification]} · Externe aanleiding voor het gekoppelde volledige proces: ${p.external_for_process?'ja':'nee'}`),h('p','',p.conclusion),h('p','',`Alternatieve afbakening: ${p.alternative}`),h('p','notice',p.boundaries));
  if(p.followup)box.append(h('p','notice',`Open aandachtspunt: ${p.followup}`));
  const link=h('a','text-button','Open de afzonderlijke beoordeling met bronbewijs');link.href='/?'+new URLSearchParams({stand:a.manifest.stand_id,pagina:'elements',record:e.id,detail:'elements',filterversie:'1.0',filterstand:a.manifest.stand_id,filterrevisie:a.manifest.revision,filterbereik:'direct',filter_instruments_mode:'all',filter_actors_mode:'all',filter_contexts_mode:'all'});link.target='_blank';link.rel='noopener';box.append(link);
  const own=a.claims.filter(c=>c.subject_id===e.id),d=details(`Eigen beoordelingsbewijs (${own.length} claims)`);
  for(const c of own){const item=details(`${c.id} · ${c.basis} · ${c.status}`);item.append(h('p','',`Veld: ${c.field}`));for(const key of ['value','reasoning','uncertainty','alternative','rule_ids','premise_claim_ids'])if(c[key]!=null)item.append(h('h4','',key),h('pre','event-value',value(c[key])));d.append(item);}
  const refs=new Set(own.flatMap(c=>c.source_refs));for(const source of a.sources.filter(s=>refs.has(s.id))){const item=details(`Bron ${source.article||source.id} · ${source.source_status}`);item.append(h('p','',source.locator),h('pre','event-value',source.excerpt));d.append(item);}box.append(d);parent.append(box);
 }
 function record(id){const e=es.get(id),box=h('div','event-record');box.append(h('span','badge',kind(e.kind)),button(e.name,()=>open(e.id,'elements'),'event-record-link'));
  if(['process','activity'].includes(e.kind))box.append(h('small','',work.has(id)?'Passend werk binnen de selectie':'Buiten de filtercontext; getoond als oorspronkelijke context'));
  else if(e.kind==='event')box.append(h('small','',(labels[coverage.get(id)?.classification]||'Classificatie niet beschikbaar')+(coverage.get(id)?.external_for_process===true?' · extern voor dit proces':coverage.get(id)?.external_for_process===false?' · geen externe start voor dit proces':'')));
  return box;
 }
 function blocks(parent,nodes,direct){const grid=h('div','event-blocks');nodes.forEach(n=>{const card=h('article','event-block');card.append(h('h3','',n.name),h('p','',n.description));n.record_refs.forEach(id=>{card.append(record(id));if(direct)card.append(h('small','',direct.has(id)?'Direct aanleidingsdoel':'Overige werkcontext; geen eventpijl afgeleid'));});proof(card,n);grid.append(card);});parent.append(grid);}
 function flowLinks(parent,m){if(!m.flow_links.length)return;const d=details('Eigen expliciete routeverbindingen'),nodes=new Map(m.flow.map(n=>[n.id,n]));m.flow_links.forEach(l=>{const section=h('section','event-block');section.append(h('p','',`${nodes.get(l.source_id).name} → ${nodes.get(l.target_id).name}`),h('p','',l.semantics==='analytische_route'?'Analytische route — ontwerpkeuze, geen wettelijke chronologie':'Vastgelegde wettelijke volgorde'));l.relation_refs.forEach(id=>section.append(button('Open relatie '+id,()=>open(id,'relations'))));proof(section,l);d.append(section);});parent.append(d);}
 function topicCard(t){const c=h('article','event-block');c.append(button(t.name,()=>go('topics',t.id),'event-record-link'),h('p','',t.description),h('small','',canonical?'Bestaande leesgroep · expliciete proceskoppelingen':'Onderwerp · kenniscontext en routemodel'));return c;}
 const unavailable=Object.values(data.unavailable_choices||{}).flat();
 if(unavailable.length){root.append(h('p','notice','Een gevraagde filterkeuze is niet beschikbaar in deze stand. Herstel de filters; er wordt geen vervangende selectie getoond.'));return {count:0,records:[]};}
 if(id){root.append(button(mode==='events'?'← Alle externe aanleidingen':'← Alle onderwerpen',()=>go(mode,'')));
  if(!selected){root.append(h('p','empty','Het gevraagde leesmodel is niet beschikbaar in deze stand. Er wordt geen vervangend model getoond.'));return {count:0,records:[]};}
  if(!visible.has(id))root.append(h('p','notice','Dit gekozen leesmodel valt buiten de huidige filters. Het volledige oorspronkelijke model blijft hieronder zichtbaar als context, niet als passend resultaat.'));
  root.append(h('h2','',selected.name),h('p','',selected.description));if(selected.registration_kind==='unclassified')root.append(h('p','notice','Dit is een geregistreerde gebeurtenis met een behandelingsingang. Niet vastgesteld of dit een externe aanleiding is; geen externe classificatie toegevoegd.'));assessment(root,selected.assessment_id);proof(root,selected,'Oorspronkelijk bronbewijs bij dit leesmodel');
  if(mode==='events'){
   root.append(h('h2','',selected.registration_kind==='non_external'?'Oorspronkelijke proceskoppeling — geen beoordeelde externe start':'Aanleiding en behandelingsingang'));const entries=selected.entry_relation_refs.map(id=>rs.get(id)),direct=new Set(entries.map(r=>r.target_id)),diagram=h('div','event-entry-diagram');diagram.setAttribute('role','group');diagram.setAttribute('aria-label','Aanleidingen en expliciet gekoppelde behandelingsprocessen');
   entries.forEach(r=>{const line=h('div','event-entry'),arrow=h('div','event-arrow');arrow.append(h('span','','→'),button('Aanleidingsrelatie',()=>open(r.id,'relations')),h('small','','Geen automatische toekenning'));line.append(record(r.source_id),arrow,record(r.target_id));diagram.append(line);});root.append(diagram);
   blocks(root,selected.flow,direct);flowLinks(root,selected);
   root.append(h('h2','',canonical?'Gekoppelde leesgroepen':'Gekoppelde onderwerpen'),h('p','','Kenniscontext — geen procesvolgorde.'));if(!selected.topic_refs.length)root.append(h('p','empty','Geen afzonderlijke onderwerpkoppeling geregistreerd. De procesdetails en hun eigen bronbewijs blijven bereikbaar.'));const grid=h('div','event-blocks');selected.topic_refs.forEach(id=>grid.append(topicCard(topics.get(id))));root.append(grid);
  }else{
   root.append(h('h2','','Kennisboom'),h('p','',canonical?'Deze leesgroep heeft geen afzonderlijke kennisboomregistratie. Gebruik de procesdetails voor hun eigen norm- en bronkoppelingen.':'Vastgelegde kennisblokken; groepering is geen wettelijke hiërarchie.'));blocks(root,selected.know);
   root.append(h('h2','','Routemodel'),h('p','','Alleen geregistreerde routeverbindingen geven een samenhang aan. Plaatsing van werkblokken is geen procesvolgorde.'));blocks(root,selected.flow);flowLinks(root,selected);
   const related=[...clusters.values()].filter(c=>c.topic_refs.includes(selected.id));if(related.length){root.append(h('h2','',canonical?'Bijbehorende aanleidingen en gebeurtenissen':'Bijbehorende externe aanleidingen'));related.forEach(c=>root.append(button(c.name,()=>go('events',c.id))));}
  }
  limits(root,selected.limits);if(selected.original_limits)limits(root,selected.original_limits,'Oorspronkelijke leesgrenzen vóór de aanvullende beoordeling');
  const subjects=new Set([...(selected.event_refs||[]),...selected.flow.flatMap(n=>n.record_refs),...(selected.entry_relation_refs||[])]),issues=(data.issues||[]).filter(i=>subjects.has(i.subject_id));if(issues.length){const d=details(`Vastgelegde aandachtspunten (${issues.length})`);issues.forEach(i=>{d.append(h('p','',i.description),button(i.status+' · '+i.id,()=>open(i.id,'issues')));});root.append(d);}
 }else{
  const terms=folded(query).split(/\s+/).filter(Boolean),rows=list.filter(x=>visible.has(x.id)&&terms.every(t=>folded(x.name+' '+x.description).includes(t)));
  root.append(h('p','detail-meta',`${rows.length} van ${list.length} geregistreerde ${mode==='events'?(canonical?'aanleidingen en gebeurtenissen':'aanleidingsclusters'):(canonical?'leesgroepen':'onderwerpen')}`));
  for(const category of (canonical&&mode==='events'?(data.assessment?['external']:['external','unclassified']):['all'])){
  const subset=category==='all'?rows:rows.filter(x=>x.registration_kind===category);if(category!=='all')root.append(h('h2','',category==='external'?`Geregistreerde externe aanleidingen (${subset.length})`:`Nog niet extern beoordeeld (${subset.length})`));
  const grid=h('div','event-blocks');subset.forEach(x=>{const c=h('article','event-block');c.append(h('span','badge',mode==='events'?(x.registration_kind==='unclassified'?'Gebeurtenis — classificatie open':canonical?'Geregistreerde aanleiding':'Aanleidingscluster'):(canonical?'Bestaande leesgroep':'Onderwerp')),button(x.name,()=>go(mode,x.id),'event-record-link'),h('p','',x.description),h('small','',mode==='events'?`${x.event_refs.length} ${x.event_refs.length===1?'gebeurtenis':'gebeurtenissen'} · ${x.entry_relation_refs.length} ${x.entry_relation_refs.length===1?'aanleidingsrelatie':'aanleidingsrelaties'} · ${x.topic_refs.length} ${canonical?(x.topic_refs.length===1?'leesgroep':'leesgroepen'):(x.topic_refs.length===1?'onderwerp':'onderwerpen')}`:`${x.know.length} kennisblokken · ${x.flow.length} routeonderdelen`));grid.append(c);});root.append(grid);}
  if(!rows.length)root.append(h('p','empty',!list.length?(mode==='events'?'Geen bruikbare directe gebeurtenis-proceskoppelingen geregistreerd in deze stand.':'Geen afzonderlijke onderwerpen of gekoppelde leesgroepen geregistreerd in deze stand. De procesdetails blijven beschikbaar.'):'Geen leesmodellen binnen deze selectie. Pas de zoekterm of centrale filters aan.'));
 }
 if(mode==='events'){
  const d=details(`${data.assessment?'Beoordeling van alle gebeurtenissen':canonical?'Bestaande gebeurtenisregistraties':'Expliciete gebeurtenisbeoordeling'} (${model.event_coverage.length}) — volledige analysestand`);d.append(h('p','','Inclusief uitsluitingen en open beoordelingen. Interne resultaten en tijdsignalen worden niet tot externe aanleidingen gemaakt. Deze verantwoording wordt niet gefilterd.'));
  model.event_coverage.forEach(row=>{const item=h('article','event-coverage-row');item.append(record(row.event_id),h('p','',`${labels[row.classification]} · ${row.status==='aanvullend_beoordeeld'?'Aanvullend beoordeeld; concept':row.status==='onderzocht'?'Onderzocht':row.status==='bestaande_registratie'?'Bestaande registratie; eigen bewijsstatus behouden':'Onopgelost'}`),h('p','',row.reason));if(row.original_assessment){const old=details('Oorspronkelijke typering behouden');old.append(h('p','',`${labels[row.original_assessment.classification]} · ${row.original_assessment.status}`),h('p','',row.original_assessment.reason));item.append(old);}if(row.assessment_id)assessment(item,row.assessment_id);row.cluster_refs.forEach(id=>item.append(button(clusters.get(id).name,()=>go('events',id))));d.append(item);});root.append(d);
 }
 if(data.assessment){const d=details(`Aandachtspunten bij de beoordeling (${data.assessment.issues.length})`);data.assessment.issues.forEach(i=>d.append(h('p','',`${i.status} · ${i.description}`)));root.append(d);}
 limits(root,model.limits,'Algemene leesgrenzen');
 const rows=list.filter(x=>visible.has(x.id)&&folded(query).split(/\s+/).filter(Boolean).every(t=>folded(x.name+' '+x.description).includes(t)));
 return {count:id?1:rows.length,records:id?[selected]:rows};
}
return {render};})();
