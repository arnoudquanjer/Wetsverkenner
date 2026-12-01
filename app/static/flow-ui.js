'use strict';
window.WetsFlowUI = (() => {
 const groups = [['flows','Stromen'],['flow-species','Gegevenssoorten'],['flow-operations','Gegevenshandelingen'],['flow-restrictions','Beperkingen'],['flow-issues','Open punten'],['flow-relations','Modelkoppelingen']];
 const titles = Object.fromEntries([...groups,['standards','Uitwisselstandaarden'],['flow-sources','Rapport- en technische bronnen'],['flow-archive','Oorspronkelijk bronrapport']]);
 const isFlow = key => Object.hasOwn(titles,key);
 const clean = value => String(value??'').replace(/\[\[([^\]]+)\]\]/g,(_,s)=>s.replaceAll('\\|','|').split('|').at(-1));
 const e = (tag, cls, value) => {const node=document.createElement(tag);node.className=cls||'';if(value!==undefined)node.textContent=clean(value);return node;};
 const button = (label, action, cls='secondary') => {const b=e('button',cls,label);b.type='button';b.addEventListener('click',action);return b;};
 function toolbar(root,collection,overview,navigate,route,onRoute,view,onView) {
  root.replaceChildren();if(!isFlow(collection))return;
  if(collection!=='standards'&&collection!=='flow-sources'&&collection!=='flow-archive'){
   const tabs=e('nav','flow-tabs');tabs.setAttribute('aria-label','Onderdelen gegevensstromen');
   for(const [key,title] of groups){const b=button(title,()=>navigate(key),collection===key?'active':'');b.setAttribute('aria-current',key===collection?'page':'false');tabs.append(b);}root.append(tabs);
  }
  if(!overview)return;
  const counts=e('p','flow-publication-count');const key=collection.startsWith('flow-')?collection.slice(5):collection;
  counts.textContent=collection==='flow-archive'?'Oorspronkelijke rapportregistratie; centrale filters zijn hier niet toegepast.':collection==='flow-sources'?'Bewaard rapportbewijs en technische documentatie; centrale filters zijn hier niet toegepast.':`${overview.selected_counts[key]??0} van ${overview.counts[key]??0} geregistreerde ${titles[collection].toLowerCase()} binnen de centrale selectie.`;root.append(counts);
  if(!overview.available){root.append(e('p','notice',overview.reason||'Geen rapport gepubliceerd in deze stand.'));if(overview.original_report_available&&collection!=='flow-archive')root.append(button('Lees het bewaarde bronrapport',()=>navigate('flow-archive'),'secondary'));return;}
  if(collection==='flows'){
   const controls=e('div','flow-controls');const label=e('label','','Leesroute');label.htmlFor='flow-route';const select=e('select');select.id='flow-route';const all=e('option','','Alle geregistreerde leesroutes');all.value='';select.append(all);
   for(const r of overview.routes){const option=e('option','',r.name);option.value=r.id;select.append(option);}select.value=route;select.addEventListener('change',()=>onRoute(select.value));label.append(select);controls.append(label);
   const views=e('div','flow-view-options');views.setAttribute('aria-label','Weergave gegevensstromen');for(const [key,title] of [['cards','Kaarten'],['diagram','Leesdiagram']]){const b=button(title,()=>onView(key),view===key?'primary':'secondary');b.setAttribute('aria-pressed',String(key===view));views.append(b);}controls.append(views);root.append(controls);
  }
  const scope=e('details','flow-scope');scope.append(e('summary','','Scope, bewijs en grenzen van dit rapport'),e('p','',overview.scope_text||'Geen aanvullende scopebeschrijving vastgelegd.'),e('p','',overview.evidence_text||'De afzonderlijke bronbasis en onzekerheden blijven bepalend.'),e('p','detail-meta','Een stroomdiagram toont de geregistreerde richting, geen procesvolgorde. Een standaardregistratie bewijst geen feitelijk gebruik, aansluitplicht of lokale implementatie.'));if(overview.original_report_available&&collection!=='flow-archive')scope.append(button('Lees de oorspronkelijke rapportregistratie',()=>navigate('flow-archive'),'secondary'));root.append(scope);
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
  target.replaceChildren();target.append(e('div','eyebrow',titles[collection]||'Gegevensstromen'),e('h2','',row.name||row.title||row.question||row.id),e('p','detail-meta',ctx.standLabel+' · peildatum '+ctx.date+' · '+ctx.revision+'\nOorspronkelijk rapportdetail; kan bewijs buiten de centrale selectie bevatten.'));
  if(collection==='flows'){target.append(diagram(row,()=>{}));target.lastChild.disabled=true;}
  const section=(title,value)=>{if(value===undefined||value===null||value==='')return;const block=e('section','flow-detail-section');block.append(e('h3','',title),typeof value==='string'?e('p','',value):ctx.renderValue(value));target.append(block);};
  if(collection==='flow-archive'){section(row.binding_status==='blocked'?'Koppeling geblokkeerd':'Oorspronkelijke bronregistratie',row.description);section('Bewaarde rapporttekst',row.source_text);section('Identiteit van de oorspronkelijke bron',row.original_sha256);}
  if(collection==='standards'){
   section('Betekenis en juridische status',row.legal_analysis||row.description);section('Vastgelegde status',row.status);section('Toepassingsbereik en adressaat',row.legal_addressee||row.scope);section('Beheer',row.manager_statutory||row.manager);let release=row.release_peildatum||row.release;if(typeof release==='string'&&release.startsWith('{')){try{release=JSON.parse(release);}catch{}}section('Release op peildatum',release);section('Overgang en uitzonderingen',row.transitions||row.exceptions);section('Grenzen en onzekerheden',row.uncertainties||row.limits);
   const messages=e('section','flow-detail-section');messages.append(e('h3','',`Berichten en technische specificaties (${row.messages?.length||0})`));for(const message of row.messages||[]){const d=e('details','proof-card');d.append(e('summary','',message.display_name||message.official_name||message.name||message.id),ctx.renderValue(message));messages.append(d);}target.append(messages);
  }
  for(const [key,value] of Object.entries(row.fields||{}))section(key,value);
  if(collection==='flow-sources'){for(const [key,title]of [['source_type','Soort bron'],['source_status','Bronstatus'],['version','Versie'],['release','Release'],['excerpt','Bewaarde passage'],['description','Beschrijving'],['scope_note','Afbakening'],['sha256','Geregistreerde bronhash']])section(title,row[key]);}
  const navigation=row._navigation||{};
  const proof=[...(row.evidence||[]),...Object.entries(row.native_record?.field_evidence||{}).map(([field,value])=>({field,...value}))];
  if(proof.length){const block=e('section','flow-detail-section');block.append(e('h3','',`Bewijsuitspraken (${proof.length})`));for(const claim of proof){const d=e('details','proof-card');d.append(e('summary','',`${claim.field||'Vastgelegde uitspraak'} · ${claim.basis||'basis niet afzonderlijk vastgelegd'}`),ctx.renderValue(claim));for(const ref of [...(claim.source_refs||[]),...(claim.technical_source_refs||[])]){const link=navigation.source_aliases?.[ref];if(link)d.append(button(link.label||'Bekijk bronbewijs',()=>ctx.open(link.id,link.collection),'text-button'));}block.append(d);}target.append(block);}
  if(navigation.matches?.length){const block=e('section','flow-detail-section');block.append(e('h3','','Bestaande modelkoppelingen'));for(const match of navigation.matches){const d=e('details','proof-card');d.append(e('summary','',`${match.name||'Modelkoppeling'} · ${match.status||'status niet vastgelegd'}`),ctx.renderValue(match.fields));block.append(d);}target.append(block);}
  if(navigation.references?.length){const block=e('section','flow-detail-section');block.append(e('h3','','Volg de geregistreerde koppelingen'));const links=e('div','link-list');for(const ref of navigation.references){if(ref.collection)links.append(button(ref.name,()=>ctx.open(ref.id,ref.collection),''));else if(ref.layer==='analyse')links.append(button(ref.name,()=>ctx.open(ref.id,'elements'),''));else if(ref.model_path)links.append(button('Open model: '+ref.name,()=>ctx.openModel(ref.model_path),''));}block.append(links);target.append(block);}
  if(navigation.sources?.length){const block=e('section','flow-detail-section');block.append(e('h3','','Bronbewijs en technische documentatie'));for(const source of navigation.sources){const d=e('div','flow-source-link');d.append(e('span','detail-meta',source.category),button(source.label||'Bekijk bewaarde bron',()=>ctx.open(source.id,source.collection),'text-button'));block.append(d);}target.append(block);}
  const raw=e('details','proof-card');raw.append(e('summary','',row.native_record?'Oorspronkelijk JSON-record en leesweergave':'Volledige JSON-leesweergave van de bewaarde rapportvelden'),e('pre','',JSON.stringify(row,null,2)));target.append(raw,button('Download deze registratie',()=>ctx.download(row),'secondary'));
 }
 return Object.freeze({isFlow,titles,groups,toolbar,card,detail,diagram});
})();
