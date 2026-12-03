'use strict';
window.WetsFlowUI = (() => {
 const groups = [['flows','Stromen'],['flow-species','Gegevenssoorten'],['flow-operations','Gegevenshandelingen'],['flow-restrictions','Beperkingen'],['flow-issues','Open punten'],['flow-relations','Modelkoppelingen']];
 const titles = Object.fromEntries([...groups,['standards','Uitwisselstandaarden'],['flow-sources','Rapport- en technische bronnen'],['flow-archive','Oorspronkelijk bronrapport']]);
 const isFlow = key => Object.hasOwn(titles,key);
 const clean = value => String(value??'').replace(/\[\[([^\]]+)\]\]/g,(_,s)=>s.replaceAll('\\|','|').split('|').at(-1));
 const e = (tag, cls, value) => {const node=document.createElement(tag);node.className=cls||'';if(value!==undefined)node.textContent=clean(value);return node;};
 const button = (label, action, cls='secondary') => {const b=e('button',cls,label);b.type='button';b.addEventListener('click',action);return b;};
 function ctxlessValue(value){const d=e('details','proof-card');d.append(e('summary','','Herkomst en grenzen van de koppeling'),e('pre','',JSON.stringify(value,null,2)));return d;}
 function toolbar(root,collection,overview,navigate,route,onRoute,view,onView) {
  if(overview?.native_contract){root.append(e('p','detail-meta','Canonieke JSON-analyse · bronbewijs en onzekerheden zijn bij ieder element beschikbaar.'));const nav=e('div','flow-tabs');for(const [key,title] of [...groups,['standards','Uitwisselstandaarden'],['flow-sources','Bronnen']])nav.append(button(title,()=>navigate(key),collection===key?'primary':'secondary'));root.append(nav);return;}
  root.replaceChildren();if(!isFlow(collection))return;
  if(collection!=='standards'&&collection!=='flow-sources'&&collection!=='flow-archive'){
   const tabs=e('nav','flow-tabs');tabs.setAttribute('aria-label','Onderdelen gegevensstromen');
   for(const [key,title] of groups){const b=button(title,()=>navigate(key),collection===key?'active':'');b.setAttribute('aria-current',key===collection?'page':'false');tabs.append(b);}root.append(tabs);
  }
  if(!overview)return;
  const counts=e('p','flow-publication-count');const key=collection.startsWith('flow-')?collection.slice(5):collection;
  counts.textContent=collection==='flow-archive'?'Oorspronkelijke rapportregistratie; centrale filters zijn hier niet toegepast.':collection==='flow-sources'?'Bewaard rapportbewijs en technische documentatie; centrale filters zijn hier niet toegepast.':`${overview.selected_counts[key]??0} van ${overview.counts[key]??0} geregistreerde ${titles[collection].toLowerCase()} binnen de centrale selectie.`;root.append(counts);
  if(!overview.available){root.append(e('p','notice',overview.reason||'Geen rapport gepubliceerd in deze stand.'));if(overview.dependency_revalidation){const binding=overview.dependency_revalidation;root.append(e('h3','','Afzonderlijk gecontroleerde rapportkoppeling'),e('p','','Het oorspronkelijke rapport bewaart zijn eerdere analysehash. De koppeling aan deze stand is afzonderlijk gevalideerd op '+binding.verified_element_count+' bestaande model-, norm- en procesrecords en het volledige bronregister. De oorspronkelijke analyse en het rapport zijn niet gewijzigd.'),ctxlessValue(binding));} if(overview.original_report_available&&collection!=='flow-archive')root.append(button('Lees het bewaarde bronrapport',()=>navigate('flow-archive'),'secondary'));return;}
  if(collection==='flows'){
   const controls=e('div','flow-controls');const label=e('label','','Leesroute');label.htmlFor='flow-route';const select=e('select');select.id='flow-route';const all=e('option','','Alle geregistreerde leesroutes');all.value='';select.append(all);
   for(const r of overview.routes){const option=e('option','',r.name);option.value=r.id;select.append(option);}select.value=route;select.addEventListener('change',()=>onRoute(select.value));label.append(select);controls.append(label);
   const views=e('div','flow-view-options');views.setAttribute('aria-label','Weergave gegevensstromen');for(const [key,title] of [['cards','Kaarten'],['diagram','Leesdiagram']]){const b=button(title,()=>onView(key),view===key?'primary':'secondary');b.setAttribute('aria-pressed',String(key===view));views.append(b);}controls.append(views);root.append(controls);
  }
  const scope=e('details','flow-scope');scope.append(e('summary','','Scope, bewijs en grenzen van dit rapport'),e('p','',overview.scope_text||'Geen aanvullende scopebeschrijving vastgelegd.'),e('p','',overview.evidence_text||'De afzonderlijke bronbasis en onzekerheden blijven bepalend.'),e('p','detail-meta','Een stroomdiagram toont de geregistreerde richting, geen procesvolgorde. Een standaardregistratie bewijst geen feitelijk gebruik, aansluitplicht of lokale implementatie.'));if(overview.dependency_revalidation){const binding=overview.dependency_revalidation;scope.append(e('h3','','Afzonderlijk gecontroleerde rapportkoppeling'),e('p','','Het oorspronkelijke rapport bewaart zijn eerdere analysehash. De koppeling aan deze stand is afzonderlijk gevalideerd op '+binding.verified_element_count+' bestaande model-, norm- en procesrecords en het volledige bronregister. De oorspronkelijke analyse en het rapport zijn niet gewijzigd.'),ctxlessValue(binding));} if(overview.original_report_available&&collection!=='flow-archive')scope.append(button('Lees de oorspronkelijke rapportregistratie',()=>navigate('flow-archive'),'secondary'));root.append(scope);
 }
 function diagram(row,open) {
  const wrapper=e('button','flow-diagram');wrapper.type='button';wrapper.setAttribute('aria-label',`Open gegevensstroom ${row.name}`);wrapper.addEventListener('click',open);
  const ns='http://www.w3.org/2000/svg';const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 1000 185');svg.setAttribute('role','img');svg.setAttribute('aria-label',`${clean(row.source)} naar ${clean(row.target)}; ${clean(row.name)}. Geen procesvolgorde.`);
  function add(tag,attrs,text){const node=document.createElementNS(ns,tag);for(const [key,value]of Object.entries(attrs))node.setAttribute(key,value);if(text!==undefined)node.textContent=clean(text);svg.append(node);return node;}
  add('rect',{x:15,y:25,width:285,height:130,rx:4,fill:'#fffefa',stroke:'#9baeb9'});add('rect',{x:700,y:25,width:285,height:130,rx:4,fill:'#fffefa',stroke:'#9baeb9'});
  add('line',{x1:315,y1:97,x2:681,y2:97,stroke:'#365e7c','stroke-width':2});add('path',{d:'M 670 89 L 684 97 L 670 105',fill:'none',stroke:'#365e7c','stroke-width':2});
  function lines(value,x,y,width,max){const words=clean(value).split(/\s+/),rows=[''];for(const word of words){if((rows.at(-1)+' '+word).length>width)rows.push(word);else rows[rows.length-1]+=(rows.at(-1)?' ':'')+word;}rows.slice(0,max).forEach((line,i)=>add('text',{x,y:y+i*21,'text-anchor':'middle',fill:'#272d33','font-size':15},line+(i===max-1&&rows.length>max?'…':'')));}
  lines(row.source,157,63,29,4);lines(row.target,842,63,29,4);lines(row.name,500,40,36,2);lines(row.fields?.['Norm en status']||'Normstatus volgens eigen rapport',500,126,37,2);wrapper.append(svg);return wrapper;
 }
 function card(row,collection,open,view){
  if(collection==='flows'&&view==='diagram')return diagram(row,open);
  const card=button('',open,'record flow-record');const heading=e('div','record-head');heading.append(e('h3','',row.name||row.question||row.id),e('span','badge',collection==='standards'?(typeof row.release==='string'?row.release:row.release?.selected_release||'Release niet vastgesteld'):(row.fields?.Bewijsniveau||row.status||titles[collection])));card.append(heading);
  if(collection==='flows'){const direction=e('div','flow-endpoints');direction.append(e('div','',row.source),e('span','flow-direction','naar'),e('div','',row.target));card.append(direction);card.append(e('p','',row.fields?.['Norm en status']||row.fields?.Doel||'Norm en voorwaarden volgens eigen rapport.'));}
  else card.append(e('p','',String(row.status||row.fields?.['Vraag of conflict']||row.fields?.['Definitie en afbakening']||row.description||row.legal_analysis||'Open de vastgelegde beschrijving, koppelingen en bronbasis.').slice(0,320)));
  return card;
 }
 function detail(target,row,collection,ctx){
  target.replaceChildren();const header=e('header','element-heading');header.append(e('p','detail-breadcrumb',ctx.standLabel+' / '+(titles[collection]||'Gegevensstromen')),e('div','eyebrow',titles[collection]||'Gegevensstromen'),e('h1','',row.name||row.title||row.question||row.id),e('p','detail-meta',ctx.standLabel+' · peildatum '+ctx.date+' · '+ctx.revision+'\nOorspronkelijk rapportdetail; kan bewijs buiten de centrale selectie bevatten.'));target.append(header);
  const section=(title,value)=>{const s=e('section','detail-topic-card');s.append(e('h2','',title));if(value!==undefined&&value!==null&&value!=='')s.append(ctx.renderValue(value));target.append(s);return s;};
  const fields=(title,keys)=>{const selected=Object.fromEntries(keys.filter(k=>Object.hasOwn(row.fields||{},k)).map(k=>[k,row.fields[k]]));if(Object.keys(selected).length)section(title,selected);};
  const navigation=row._navigation||{},references=navigation.references||[],sourceLinks=navigation.sources||[];
  function referenceLinks(parent,refs){for(const ref of refs){if(ref.collection)parent.append(button(ref.name,()=>ctx.open(ref.id,ref.collection),'detail-list-button'));else if(['analyse','architectuur'].includes(ref.layer))parent.append(button(ref.name,()=>ctx.open(ref.id,'elements'),'detail-list-button'));else if(ref.model_path)parent.append(button('Open model: '+ref.name,()=>ctx.openModel(ref.model_path),'detail-list-button'));}}
  function sourceTitle(source){for(const text of Object.values(row.fields||{})){if(typeof text!=='string')continue;for(const match of text.matchAll(/\[\[([^\]|]+)\|([^\]]+)\]\]/g))if(match[1].endsWith('#source-id='+source.id))return match[2];}return source.label||'Bekijk bewaarde bron';}
  function sources(){
   const block=section(collection==='standards'?'Bronnen en onzekerheden':'Bronbewijs');
   fields('Grondslag en bewijsniveau',['Grondslag','Grondslag en bewijs','Bewijs','Bewijsniveau','Classificatie']);
   const citations=navigation.report_citations||[];
   if(!sourceLinks.length&&!citations.length)block.append(e('p','detail-meta','Geen afzonderlijke bronkoppelingen in deze leesweergave.'));
   for(const citation of citations){
    const row=e('div','flow-source-link');
    let url;
    try{url=new URL(citation.url);}catch{continue;}
    if(!['http:','https:'].includes(url.protocol)||url.username||url.password)continue;
    const link=e('a','source-chip',citation.label);
    link.href=url.href;
    link.target='_blank';
    link.rel='noopener noreferrer';
    row.append(e('span','detail-meta','Bronverwijzing uit het rapport'),link);
    if(citation.source_id)row.append(button('Bekijk bewaarde passage',()=>ctx.open(citation.source_id,'sources'),'source-chip'));
    if(citation.reviewed_passages?.length){
     const passages=e('details','reading-disclosure');
     passages.append(e('summary','',`Bewaarde passages (${citation.reviewed_passages.length})`));
     if(citation.reviewed_relation)passages.append(e('p','detail-meta',citation.reviewed_relation));
     for(const passage of citation.reviewed_passages){
      const kind=passage.kind==='quote'?'Citaat':'Parafrase';
      passages.append(button(`${kind} · ${passage.locator||passage.id}`,()=>ctx.open(passage.id,'sources'),'source-chip'));
     }
     row.append(passages);
    }
    if(citation.remaining)row.append(e('p','detail-meta',citation.remaining));
    block.append(row);
   }
   for(const source of sourceLinks){
    const row=e('div','flow-source-link');
    row.append(e('span','detail-meta',source.category),button(sourceTitle(source),()=>ctx.open(source.id,source.collection),'source-chip'));
    block.append(row);
   }
   if(collection==='standards')block.append(ctx.renderValue(row.uncertainties||row.limits||'Bronstatus en lokale toepasselijkheid volgen uitsluitend uit de eigen vastgelegde beschrijvingen.'));
  }
  if(collection==='flows'){
   fields('Doel en werking van de gegevensstroom',['Stroomsoort','Soort stroom','Doel','Aanleiding','Norm en status','Status','Voorwaarden en uitzonderingen','Bronvoorwaarden en uitzonderingen','Termijn/frequentie','Termijn / frequentie','Kanaal']);sources();
   const content=section('Wat wordt gedeeld?');referenceLinks(content,references.filter(r=>r.collection==='flow-species'));if(!references.some(r=>r.collection==='flow-species'))content.append(ctx.renderValue(row.species_ids||row.fields?.['GS-ids']||'Niet afzonderlijk vastgelegd'));
   const endpoints=e('section','flow-endpoints');for(const [title,text]of [['Bron / beschikbaarsteller',row.source],['Bestemming / raadpleger',row.target]]){const box=e('div');box.append(e('span','eyebrow',title),e('h2','',text));endpoints.append(box);if(endpoints.children.length===1)endpoints.append(e('span','flow-direction','→'));}target.append(endpoints);const d=e('details','reading-disclosure');d.append(e('summary','','Leesdiagram van deze gegevensstroom'),diagram(row,()=>{}));d.lastChild.disabled=true;target.append(d);
  }else if(collection==='standards'){
   const legal=section('Betekenis en juridische status');for(const v of [row.legal_analysis||row.description,row.status,row.legal_addressee||row.scope])if(v)legal.append(ctx.renderValue(v));
   const release=section('Beheer, release en grenzen');for(const v of [row.manager_statutory||row.manager,row.release_peildatum||row.release,row.transitions,row.exceptions])if(v)release.append(ctx.renderValue(v));
   if(release.children.length===1)release.append(e('p','','Niet afzonderlijk vastgelegd.'));
   const messages=section('Berichten en technische specificaties');if(row.messages?.length){const wrap=e('div','detail-table-scroll');wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label','Berichten en technische specificaties, horizontaal schuifbaar');const table=e('table','detail-table'),head=e('thead'),hr=e('tr'),body=e('tbody');['Naam','Code','Versie','Omschrijving','Formaat','Beschrijving'].forEach(name=>{const th=e('th','',name);th.scope='col';hr.append(th);});head.append(hr);for(const message of row.messages){const tr=e('tr');for(const v of [message.display_name||message.official_name||message.name||message.functional_display_name,message.code,message.release||row.release,message.function||message.description,message.format]){const td=e('td');td.append(ctx.renderValue(v||'Niet vastgelegd'));tr.append(td);}const td=e('td'),d=e('details','reading-disclosure');d.append(e('summary','','Berichtbeschrijving en bewijs'),ctx.renderValue(message));if(message.note_path)d.append(button('Lees berichtbeschrijving',()=>ctx.open(message.note_path,'documents'),'text-button'));td.append(d);tr.append(td);body.append(tr);}table.append(head,body);wrap.append(table);messages.append(wrap);}else messages.append(e('p','','Geen technische berichttypen vastgelegd.'));
   const objects=section('Technische Data Objects en conceptuele realisaties');const modelrefs=references.filter(r=>!r.collection);if(modelrefs.length)referenceLinks(objects,modelrefs);else objects.append(e('p','','Geen expliciet aan deze standaard gekoppelde Data Objects in deze modelstand. Berichtregistratie is niet automatisch een modelobject.'));sources();
  }else if(collection==='flow-archive'){
   section(row.binding_status==='blocked'?'Koppeling geblokkeerd':'Oorspronkelijke bronregistratie',row.description);section('Bewaarde rapporttekst',row.source_text);section('Identiteit van de oorspronkelijke bron',row.original_sha256);
  }else if(collection==='flow-sources'){
   const copy=Object.fromEntries(Object.entries(row).filter(([k])=>!['_navigation','id','name','native_record'].includes(k)));section('Bronbeschrijving en herkomst',copy);
  }else fields(collection==='flow-issues'?'Open vraag en vervolgstap':'Betekenis en afbakening',Object.keys(row.fields||{}));
  const proof=[...(row.evidence||[]),...Object.entries(row.native_record?.field_evidence||{}).map(([field,value])=>({field,...value}))];
  if(proof.length){const block=section('Bewijsuitspraken per veld');for(const claim of proof){const d=e('details','reading-disclosure');d.append(e('summary','',`${claim.field||'Vastgelegde uitspraak'} · ${claim.basis||'basis niet afzonderlijk vastgelegd'}`),ctx.renderValue(claim));for(const ref of [...(claim.source_refs||[]),...(claim.technical_source_refs||[])]){const link=navigation.source_aliases?.[ref];if(link)d.append(button(link.label||'Bekijk bronbewijs',()=>ctx.open(link.id,link.collection),'source-chip'));}block.append(d);}}
  if(navigation.matches?.length){const block=section('Verbinding met bestaande modellen');block.append(e('p','detail-meta','Semantische koppelingen uit het rapport; geen nieuwe ArchiMate-relaties. Een passende modelmatch bewijst niet de wettelijke bevoegdheid.'));for(const match of navigation.matches){const d=e('details','reading-disclosure');d.append(e('summary','',`${match.name||'Modelkoppeling'} · ${match.status||'status niet vastgelegd'}`),ctx.renderValue(match.fields));const linked=references.find(r=>r.id===match.target_id);if(linked)referenceLinks(d,[linked]);block.append(d);}}
  const related=references.filter(r=>!(collection==='flows'&&r.collection==='flow-species')&&!(collection==='standards'&&!r.collection));if(related.length){const block=section('Onzekerheden en samenhang');referenceLinks(block,related);}
  const raw=e('details','reading-disclosure detail-original');raw.append(e('summary','',row.native_record?'Oorspronkelijk JSON-record en leesweergave':'Volledige JSON-leesweergave van de bewaarde rapportvelden'),e('pre','',JSON.stringify(row,null,2)));target.append(raw,button('Download deze registratie',()=>ctx.download(row),'secondary'));
 }
 return Object.freeze({isFlow,titles,groups,toolbar,card,detail,diagram});
})();
