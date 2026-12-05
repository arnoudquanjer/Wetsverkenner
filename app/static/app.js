'use strict';
const $ = s => document.querySelector(s);
const domains = {
 'my-role': ['legal_norm','rule','requirement','constraint'],
 'decision-path': ['process'],
 services: ['service','product','output','outcome'],
 processes: ['process','capability','function'],
 people: ['actor','role'],
 information: ['business_object','data_object','representation','contract'],
 goals: ['driver','goal'],
 safeguards: ['requirement','constraint','legal_norm','rule']
};
const kindLabels = {service:'Dienst',product:'Productbundel',output:'Procesresultaat',outcome:'Effect',process:'Bedrijfsproces',capability:'Capability',function:'Bedrijfsfunctie',activity:'Handeling',actor:'Actor',role:'Rol',business_object:'Bedrijfsobject',data_object:'Dataobject',representation:'Representatie',contract:'Contract',driver:'Drijfveer',goal:'Doel',requirement:'Eis',constraint:'Beperking',legal_norm:'Wettelijke norm',rule:'Regel',task:'Taak',event:'Gebeurtenis'};
const routes = [
 ...readerRoutes.map(([key,title,question])=>[key,'',title,question]),
 ['filters','⌕','Filters','Kies de bronbasis voor de inhoudelijke leesroutes.'],
 ['goals','◎','Beleidsdoelstellingen','Waarom handelen en welke richting volgen? Afgeleide doelen zijn geen vastgesteld gemeentelijk beleid.'],
 ['safeguards','◇','Normenkader','Welke normen en voorwaarden begrenzen de uitvoering? Een gemodelleerde eis is geen bewijs van naleving.'],
 ['services','▱','Diensten en Procesresultaten','Wat wordt aangeboden, aan wie en met welk resultaat? Directe prestaties blijven onderscheiden van effecten.'],
 ['processes','▦','Bedrijfsvoering','Verken het benodigde werk en de bijbehorende capabilities. Een groepering is geen voorgeschreven procesvolgorde.'],
 ['event-clusters','','Externe aanleidingen','Geregistreerde signalen en hun behandelingsingang, onderwerpen en bronbewijs.'],
 ['reading-topics','','Onderwerpen','Geregistreerde kenniscontext en routemodellen bij de externe aanleidingen.'],
 ['information','▤','Informatievoorziening','Welke informatieobjecten en documentvormen verbinden het werk?'],
 ['flows','⇄','Gegevensstromen','Volg geregistreerde informatie-uitwisseling, gegevensinhoud, voorwaarden, beperkingen en bronbewijs. Een leesdiagram is geen procesvolgorde.'],
 ['standards','▥','Uitwisselstandaarden','Vastgelegde standaarden, juridische status, technische berichttypen en release op peildatum. Registratie is geen bewijs van feitelijk gebruik.'],
 ...WetsFlowUI.groups.filter(([key])=>key!=='flows').map(([key,title])=>[key,'',title,'Onderdeel van het bestaande gegevensstromenrapport. Bronbasis, onzekerheden en matchstatus blijven behouden.']),
 ['flow-archive','','Oorspronkelijk bronrapport','Bewaard rapport zonder gevalideerde koppeling aan de huidige analyse.'],
 ['flow-sources','','Rapport- en technische bronnen','Afzonderlijk bewaard rapportbewijs en technische documentatie.'],
 ['people','♧','Actoren en Rollen','Wie is betrokken en in welke rol? Een verbinding is niet automatisch een mandaat.'],
 ['concepts','▥','Begrippen','Definities, begrenzingen en verwijzingen naar de wet.'],
 ['models','▧','Modellen','Oorspronkelijke modelviews, met bewaarde geometrie en expliciete modelkoppelingen.'],
 ['model-views','▧','Modelview','Oorspronkelijke modelweergave.'],
 ['model-records','▧','Modelonderdeel','Oorspronkelijk modelrecord en eigen onderbouwing.'],
 ['sources','≡','Bronnen','De bronbasis en vastgelegde bronpassages.'],
 ['date-changes','◷','Wat verandert er?','Verschillen tussen twee peildata, met bronbewijs en wetsvoorstellen apart.'],
 ['decision-case','','Voorbeeldzaak woningbouw','Verken de keuze tussen BOPA en wijziging van het omgevingsplan.'],
 ['documents','▤','Documenten','Bewaarde toelichtingen en analysenotities.'],
 ['elements','⊞','Alle elementen','Alle canonieke elementsoorten, inclusief taken en handelingen.'],
 ['relations','⌘','Relaties','Expliciet geregistreerde samenhang tussen elementen.'],
 ['issues','◉','Aandachtspunten','Vastgelegde vragen, onzekerheden en bevindingen.'],
 ['coverage','▧','Dekking','Geregistreerde beoordeling van de bronartikelen.'],
 ['claims','⊞','Bewijsclaims','Uitspraken met hun bronbasis en reviewstatus.']
];
const state = {catalog:[],stand:null,collection:'overview',offset:0,limit:30,q:'',kind:'',records:[],total:0,load:0,detail:0,basis:new URL(location).searchParams.get('basis')||'',role:'Algemene leesroute',readerActor:'',summary:null,selection:null,filterOptions:null,selectionRequest:0,selections:new Map(),flowOverview:null,flowRoute:'',flowView:'cards',modelMode:'views',modelNotation:''};
const fmt = n => new Intl.NumberFormat('nl-NL').format(n);
const text = v => typeof v === 'string' ? v : v == null ? '' : JSON.stringify(v,null,2);
const el = (tag, cls, value) => {const e=document.createElement(tag);if(cls)e.className=cls;if(value!==undefined)e.textContent=value;return e;};
const label = r => text(r.name || r.pref_label || r.title || (r.article?'Artikel '+r.article:null) || r.id || r.path || r.subject_id || 'Registratie');
const idOf = r => r.id || r.uri || r.path || '';
const description = r => text(r.description || r.definition?.text || r.excerpt || r.reasoning || r.body || r.message || r.value || r.type || r.status || '');
const shortTitle = a => a.title.split(' — ')[0] === 'Wlb' ? 'Wet op de lijkbezorging' : a.title.includes(' — wijzigingen per ') ? a.title.split(' — ').slice(0,2).join(' — ') : a.title.split(' — ')[0];
async function api(path,params={}) {const u=new URL(path,location.origin);Object.entries(params).forEach(([k,v])=>{if(v!==''&&v!==undefined)u.searchParams.set(k,v);});const r=await fetch(u);const d=await r.json();if(!r.ok)throw Error(d.error||'De gegevens konden niet worden geladen.');return d;}
const endpoint = c => `/api/analyses/${encodeURIComponent(state.stand.stand_id)}/${c}`;
const isOmgevingswet = () => state.stand?.stand_id==='omgevingswet-2027-01-01';
function button(name,action,cls='text-button'){const b=el('button',cls,name);b.type='button';b.addEventListener('click',action);return b;}
function showError(target,error,retry){target.replaceChildren();const e=el('div','error',error.message);if(retry)e.append(button('Opnieuw proberen',retry,'secondary'));target.append(e);}
function collectionOf(route=state.collection){return readingCollections[route] || (route==='models'&&state.modelMode==='views'?'model-views':domains[route]?'elements':route);}
function writeLocation(){const url=new URL(location);url.searchParams.set('stand',state.stand.stand_id);url.searchParams.set('pagina',state.collection);if(state.basis)url.searchParams.set('basis',state.basis);else url.searchParams.delete('basis');WetsFilters.write(url.searchParams,state.selection);history.replaceState(null,'',url);}
function populateKinds(){const select=$('#kind');select.replaceChildren();['',...(domains[state.collection]||[...Object.keys(kindLabels),'business_process','business_actor','business_role','business_service','business_event','concept','data_flow','data_type'])].forEach(k=>{const option=el('option','',kindLabels[k]||k||'Alle soorten');option.value=k;select.append(option);});}
function navigate(collection){
 if(!state.selection)return;
 if(collection!=='my-role')state.readerActor='';
 state.collection=collection;state.flowRoute='';state.offset=0;state.q='';state.kind='';populateKinds();$('#search').value='';$('#kind').value='';
 renderNavigation();$('#overview').hidden=collection!=='overview';$('#browser').hidden=['overview','filters'].includes(collection);$('#filter-page').hidden=collection!=='filters';
 $('#breadcrumb').textContent=(['event-clusters','reading-topics'].includes(collection)?'Bedrijfsvoering / ':'')+routes.find(r=>r[0]===collection)[2];$('#active-basis').textContent=state.basis?`Bronbasis: ${state.basis}`:'Bronbasis: alle registraties';
 if(state.stand)writeLocation();
 $('#active-central').textContent=WetsFilters.summary(state.selection,state.filterOptions);
 if(collection==='overview'){state.load++;renderOverview();}else if(collection==='filters'){state.load++;renderCentralFilters();}else load();
}
function renderNavigation(){const nav=$('#navigation');nav.replaceChildren();routes.filter(r=>!r[0].startsWith('flow-')&&!['event-clusters','reading-topics','model-views','model-records'].includes(r[0])&&(r[0]!=='decision-case'||isOmgevingswet())).forEach(([key,icon,title])=>{const active=state.collection===key||(key==='processes'&&['event-clusters','reading-topics'].includes(state.collection))||(key==='flows'&&state.collection.startsWith('flow-'));const b=button(title,()=>navigate(key),active?'active':'');b.setAttribute('aria-current',active?'page':'false');b.disabled=!state.selection;nav.append(b);});}
async function renderOverview(){
 const root=$('#overview');
 root.replaceChildren();
 if(!state.stand||!state.selection)return;
 const token=++state.load;
 const intro=el('section','reader-intro');
 intro.append(el('div','eyebrow','DE WET IN HOOFDLIJNEN'),el('h1','',shortTitle(state.stand)));
 const scope=el('p','detail-meta','Reikwijdte laden…');
 intro.append(scope);
 const cards=el('div','routes reader-grid');
 for(const [route,title,question] of readerRoutes){
  const card=button('',()=>route==='overview'?$('#reader-outline').scrollIntoView():navigate(route),'route');
  card.append(el('h3','',title),el('p','',question));
  cards.append(card);
 }
 const outline=el('section','reader-outline');
 outline.id='reader-outline';
 outline.append(el('h2','','Wat regelt de wet en waarom?'));
 const highlights=el('div','overview-panels');
 const purpose=el('section','reading-panel');
 const content=el('section','reading-panel');
 highlights.append(purpose,content);
 outline.append(highlights);
 const perspectives={
  Bedrijfsarchitect:['decision-path','Bekijk processen en aanleidingen'],
  Informatiearchitect:['cooperation','Bekijk samenwerking en gegevens'],
  Informatiemanager:['uncertainty','Bekijk open vragen en onderzochte bronnen'],
  'PO / FG / CISO':['safeguards','Bekijk normen en waarborgen']
 };
 if(perspectives[state.role]){
  const [route,title]=perspectives[state.role];
  intro.append(button(title,()=>navigate(route),'secondary'));
 }
 root.append(intro,cards,outline);
 readingLinks(outline,[['documents','Lees de analysetoelichting'],['sources','Bekijk bronartikelen'],['date-changes','Wat verandert er op de peildatum?'],...(isOmgevingswet()?[['decision-case','Voorbeeldzaak woningbouw: BOPA of planwijziging?']]:[])]);
 const query={basis:state.basis,selection:JSON.stringify(state.selection)};
 const getElements=(kinds,extra={})=>api(endpoint('elements'),{...query,kinds,limit:4,...extra});
 try{
  const [summary,goals,work]=await Promise.all([
   api(endpoint('summary'),query),getElements('goal,driver'),getElements('service,process',{limit:5})
  ]);
  if(token!==state.load)return;
  state.summary=summary;
  scope.textContent=summary.scope?.organization||summary.scope?.title||'Verken de inhoud van de geselecteerde analysestand.';
  let goalRows=goals.records;
  if(!goalRows.length){
   // Find an authored purpose explanation when the analysis has one as a concept.
   const concepts=await getElements('concept',{q:'doelen van de wet',limit:30});
   if(token!==state.load)return;
   goalRows=concepts.records.filter(row=>row.name==='doelen van de wet'&&typeof row.properties?.explanation==='string');
  }
  purpose.append(el('h3','','Waarom bestaat de wet?'));
  content.append(el('h3','','Wat regelt de wet?'));
  const showHighlights=(target,rows,empty)=>{
   if(!rows.length)target.append(el('p','detail-meta',empty));
   for(const row of rows){
    const sample=el('div','reader-highlight');
    sample.append(button(label(row),()=>openById(row.id,'elements'),'list-button'));
    const explanation=row.kind==='concept'?row.properties.explanation:row.description;
    if(explanation)sample.append(el('p','',explanation));
    target.append(sample);
   }
  };
  showHighlights(purpose,goalRows,'Binnen de selectie is geen afzonderlijke doelbeschrijving gevonden. De bronartikelen en toelichtingen zijn hieronder beschikbaar.');
  if(work.records.length)content.append(el('p','detail-meta','Voorbeelden uit de geregistreerde diensten en processen.'));
  showHighlights(content,work.records,'Binnen de selectie zijn geen diensten of processen gevonden.');
  content.append(button('Bekijk het normenkader',()=>navigate('safeguards'),'secondary'));
  const exclusions=summary.scope?.exclusions;
  if(Array.isArray(exclusions)&&exclusions.length){
   const limits=el('details','analysis-readiness');
   limits.append(el('summary','','Grenzen van de analyse'),renderValue(exclusions));
   outline.append(limits);
  }
 }catch(error){
  if(token!==state.load)return;
  scope.textContent='De hoofdlijnen konden niet worden geladen.';
  showError(purpose,error,renderOverview);
 }
}
function renderCentralFilters(){WetsFilters.render($('#filter-page'),state.filterOptions,state.selection,state.basis,(selection,basis)=>{state.selection=selection;state.selections.set(state.stand.stand_id,selection);state.basis=basis;navigate('overview');},ref=>openById(ref,'sources'));}
function registryLoading(id,request){
 const root=el('div','loading registry-loading'),title=el('p','','De bestaande bron-, actor- en bestuurscontextregistraties worden geladen…'),line=el('div','registry-progress-line'),percent=el('strong','','0%'),phase=el('span','','Laden voorbereiden'),bar=document.createElement('progress');bar.max=100;bar.value=0;bar.setAttribute('aria-label','Voortgang registraties laden');line.append(phase,percent);root.append(title,line,bar,el('small','','Voortgang van de laadstappen; geen schatting van de resterende tijd.'));
 let stopped=false,timer=null,current=0;const controller=new AbortController();
 const update=(value,label)=>{current=Math.max(current,Math.min(99,Math.max(0,Number(value)||0)));percent.textContent=current+'%';bar.value=current;bar.setAttribute('aria-valuetext',current+'% · '+label);phase.textContent=label;};
 async function poll(){if(stopped||request!==state.selectionRequest)return;try{const response=await fetch('/api/analyses/'+encodeURIComponent(id)+'/load-progress',{signal:controller.signal});if(response.ok){const value=await response.json();if(!stopped&&request===state.selectionRequest&&value.stand_id===id&&value.revision===state.stand.revision)update(value.percent,value.phase);}}catch(error){/* Loading itself supplies any actionable error; a missed status poll is retried. */}finally{if(!stopped&&request===state.selectionRequest)timer=setTimeout(poll,750);}}
 poll();return {root,stop(){stopped=true;clearTimeout(timer);controller.abort();},complete(){percent.textContent='100%';bar.value=100;bar.setAttribute('aria-valuetext','100% · Registraties geladen');phase.textContent='Registraties geladen';}};
}
async function selectStand(id){
 if(state.stand&&state.stand.stand_id!==id){clearDetailLocation();const url=new URL(location);for(const key of ['aanleiding','onderwerp','ops_event_cluster','ops_topic'])url.searchParams.delete(key);history.replaceState(null,'',url);}
 const request=++state.selectionRequest,route=state.collection;
 detailCurrent=null;detailHistory=[];WetsDetail.reset();state.readerActor='';state.stand=state.catalog.find(a=>a.stand_id===id);state.summary=null;state.flowOverview=null;state.selection=null;state.filterOptions=null;state.load++;state.detail++;$('#detail').close();
 $('#overview').hidden=false;$('#browser').hidden=true;$('#filter-page').hidden=true;const loading=registryLoading(id,request);$('#overview').replaceChildren(loading.root);renderNavigation();
 $('#date').textContent=new Intl.DateTimeFormat('nl-NL',{day:'2-digit',month:'2-digit',year:'numeric',timeZone:'UTC'}).format(new Date(state.stand.reference_date));$('#revision').textContent=state.stand.revision;$('#status').textContent='Conceptanalyse';
 const params=new URL(location).searchParams;
 try{
  const [options,manifest]=await Promise.all([api(endpoint('filter-options')),api(endpoint('manifest'))]);
  if(request!==state.selectionRequest)return;
  loading.complete();state.filterOptions=options;$('#status').textContent=manifest.status==='draft'?'Conceptanalyse':manifest.status;
  // URL choices apply only to their own stand. Switching stands uses that stand's own saved/default selection.
  const explicit=params.has('filterversie')&&(params.get('stand')===id||!params.has('stand'));
  state.selection=explicit?WetsFilters.read(params,options):(state.selections.get(id)||JSON.parse(JSON.stringify(options.defaults)));
  state.selections.set(id,state.selection);navigate(route==='decision-case'&&!isOmgevingswet()?'overview':route);
 }catch(error){if(request!==state.selectionRequest)return;renderNavigation();showError($('#overview'),error,()=>selectStand(id));if(state.filterOptions){$('#overview').append(button('Kies filters voor deze stand',()=>{state.selection=JSON.parse(JSON.stringify(state.filterOptions.defaults));navigate('filters');},'secondary'));}}finally{loading.stop();}
}
async function load(restoreActorFocus=false){
 $('#results').classList.remove('event-reading','change-reading');$('#search-form').hidden=false;$('.pagination').hidden=false;
 if(state.collection==='date-changes')return loadDateChanges();
 if(state.collection==='decision-case')return loadDecisionCase();
 if(state.collection==='goals'&&isOmgevingswet())return loadMotivation();
 if(['event-clusters','reading-topics'].includes(state.collection))return loadEventModels();
 const token=++state.load;const target=$('#results');const collection=collectionOf();$('#flow-tools').replaceChildren();$('#collection-title').textContent=routes.find(r=>r[0]===state.collection)[2];$('#collection-description').textContent=routes.find(r=>r[0]===state.collection)[3];$('#selection-scope').textContent=['models','model-views','documents','issues','coverage','flow-archive','flow-sources'].includes(collection)?'Oorspronkelijke of analysebrede registratie; centrale filters niet toegepast.':collection==='sources'?'Broninstrumentselectie toegepast; oorspronkelijke bronpassages worden niet op actor of context begrensd.':'Centrale selectie toegepast. Geopende oorspronkelijke details kunnen buiten deze selectie liggen.';$('#collection-eyebrow').textContent=shortTitle(state.stand).toUpperCase();$('#kind').hidden=collection!=='elements';$('#previous').disabled=true;$('#next').disabled=true;$('#download').disabled=true;$('#result-count').textContent=collection==='claims'&&state.q?'Bewijsclaims doorzoeken; dit kan bij grote analyses enkele minuten duren…':'Gegevens ophalen uit Wetsanalyse…';WetsModel.dispose?.(target);target.replaceChildren(el('div','loading','De geselecteerde JSON-registraties worden geladen…'));
 const readerRoute=state.collection;
 const filters=readingSelection();
 if(!WetsFlowUI.isFlow(collection)){
  const actorSelect=readingControls($('#flow-tools'));
  if(actorSelect&&restoreActorFocus)actorSelect.focus();
 }
 if(readerRoute==='my-role'&&!state.readerActor){
  state.records=[];state.total=0;$('#result-count').textContent='Kies een actor of rol om te beginnen.';
  $('#search-form').hidden=true;$('.pagination').hidden=true;target.replaceChildren();return;
 }
 try{const [data,flowOverview]=await Promise.all([api(endpoint(collection),{offset:state.offset,limit:state.limit,q:state.q,kind:collection==='model-views'?state.modelNotation:state.kind,kinds:domains[state.collection]?.join(','),basis:collection==='elements'?state.basis:'',selection:JSON.stringify(filters),route:readerRoute==='terms'?'terms':collection==='flows'?state.flowRoute:''}),WetsFlowUI.isFlow(collection)?api(endpoint('flow-overview'),{selection:JSON.stringify(state.selection)}):Promise.resolve(null)]);if(token!==state.load)return;state.flowOverview=flowOverview;if(WetsFlowUI.isFlow(collection))renderFlowTools();if(state.collection==='processes')renderOperationsTabs();if(state.collection==='models')WetsModel.toolbar($('#flow-tools'),state.modelMode,state.modelNotation,(mode,notation)=>{state.modelMode=mode;state.modelNotation=notation;state.offset=0;load();});state.records=data.records;state.total=data.total;target.replaceChildren();if(!data.records.length)target.append(el('div','empty',WetsFlowUI.isFlow(collection)?(data.available===false?data.reason:data.unfiltered_total?'Er zijn registraties beschikbaar, maar geen past binnen deze selectie. Dit is geen oordeel over wettelijke toepasselijkheid. Pas zo nodig de centrale filters aan.':collection==='standards'?'Geen standaardregistraties beschikbaar in dit rapport. Dit bewijst niet dat voor deze wet geen standaard bestaat.':'Geen registraties in dit rapportonderdeel.'):'Geen registraties gevonden voor deze selectie.'));data.records.forEach(r=>{if(collection==='model-views'){target.append(WetsModel.card(r,{open:openById}));return;}if(WetsFlowUI.isFlow(collection)&&!r._native){target.append(WetsFlowUI.card(r,collection,()=>openById(r.id,collection),state.flowView));return;}if(readingCollections[readerRoute]&&(readerRoute!=='cooperation'||r._native)){target.append(readerRecord(r));return;}const card=button('',()=>r._native?openById(r.id,r._native_collection):collection==='models'?openModel(r):openRecord(r,collection),'record');const head=el('div','record-head');head.append(el('h3','',label(r)),el('span','badge',text(kindLabels[r.kind]||r.kind||r.type||r.status||r.excerpt_kind||r.format||collection)));card.append(head,el('p','',description(r).slice(0,260)+(description(r).length>260?'…':'')),el('small','',r.basis?`Bronbasis: ${r.basis}`:''));target.append(card);});$('#result-count').textContent=`${fmt(data.total)} registraties${state.q?' voor “'+state.q+'”':''}`;$('#page').textContent=data.total?`${fmt(state.offset+1)}–${fmt(Math.min(state.offset+state.limit,data.total))} van ${fmt(data.total)}`:'0 resultaten';$('#previous').disabled=!state.offset;$('#next').disabled=state.offset+state.limit>=data.total;$('#download').disabled=false;if(collection==='elements'){data.records.forEach(r=>{if(r.kind&&![...$('#kind').options].some(o=>o.value===r.kind)){const o=el('option','',r.kind);o.value=r.kind;$('#kind').append(o);}});}}
 catch(e){if(token!==state.load)return;$('#result-count').textContent='Laden mislukt';showError(target,e,load);}}
function paragraph(parent,title,value){if(value===undefined||value===null||value==='')return;parent.append(el('h3','',title),renderValue(value));}
function refsOf(r){const refs=[];function visit(v){if(!v||typeof v!=='object')return;for(const [k,x] of Object.entries(v)){if(k==='source_refs'&&Array.isArray(x))x.forEach(ref=>{const id=typeof ref==='string'?ref:ref.source_id||ref.id;if(id&&!refs.includes(id))refs.push(id);});else visit(x);}}visit(r);return refs;}
const detailBundles=new Map();let detailCurrent=null,detailHistory=[];
function detailLocation(row,collection,tab='summary'){const url=new URL(location);url.searchParams.set('detail',collection);url.searchParams.set('record',String(idOf(row)));if(collection==='elements')url.searchParams.set('detailtab',tab);else url.searchParams.delete('detailtab');history.replaceState(null,'',url);}
function clearDetailLocation(){const url=new URL(location);['detail','record','detailtab'].forEach(k=>url.searchParams.delete(k));history.replaceState(null,'',url);}
function rememberDetail(){if(detailCurrent&&$('#detail').open)detailHistory.push({...detailCurrent,view:WetsDetail.snapshot(),scroll:$('#detail').scrollTop});}
function detailBundle(id,kind='elements'){const key=state.stand.stand_id+'@'+state.stand.revision+':'+kind+':'+id;if(!detailBundles.has(key)){detailBundles.set(key,api(endpoint('details'),{id,kind}).catch(e=>{detailBundles.delete(key);throw e;}));if(detailBundles.size>12)detailBundles.delete(detailBundles.keys().next().value);}return detailBundles.get(key);}
function presentRecord(row,collection,view={}){WetsModel.dispose?.($('#detail-content'));const token=++state.detail;detailCurrent={row,collection};$('#detail-back').disabled=false;if(!$('#detail').open)$('#detail').showModal();$('#detail').scrollTop=0;$('#detail-label').textContent=(kindLabels[row.kind]||WetsFlowUI.titles[collection]||routes.find(x=>x[0]===collection)?.[2]||'REGISTRATIE').toUpperCase();const ctx={standLabel:shortTitle(state.stand),date:$('#date').textContent,revision:state.stand.revision,label,collectionTitle:routes.find(x=>x[0]===collection)?.[2]||collection,kind:k=>kindLabels[k]||k||'',open:openById,openModel:path=>openById(path,'models'),download:value=>download(value,'wetsverkenner-registratie.json'),graph:makeGraph,bundle:id=>detailBundle(id,collection),isCurrent:()=>token===state.detail,onTab:tab=>detailLocation(row,collection,tab)};WetsDetail.show($('#detail-content'),row,collection,ctx,view);detailLocation(row,collection,view.tab||'summary');}
async function openById(id,collection){const sourceContext=WetsDetail.snapshot()?.bundle;rememberDetail();const token=++state.detail;if(!$('#detail').open)$('#detail').showModal();WetsModel.dispose($('#detail-content'));$('#detail-content').replaceChildren(el('div','loading','Registratie ophalen…'));try{if(['elements','relations','sources'].includes(collection)){const bundle=await detailBundle(id,collection);if(token!==state.detail)return;presentRecord(bundle.record,bundle.record_type,{bundle});}else{const data=await api(endpoint(collection),{id,limit:1});if(token!==state.detail)return;if(!data.records.length)throw Error('Deze verwijzing is niet geregistreerd in de gekozen analysestand.');presentRecord(data.records[0],collection,collection==='sources'?{bundle:sourceContext}:{});}}catch(e){if(token===state.detail)showError($('#detail-content'),e);}}
function openRecord(row,collection){rememberDetail();presentRecord(row,collection);}
function closeDetail(){WetsModel.dispose?.($('#detail-content'));state.detail++;$('#detail').close();detailCurrent=null;detailHistory=[];WetsDetail.reset();clearDetailLocation();}
function previousDetail(){if(!detailHistory.length){closeDetail();return;}const previous=detailHistory.pop();presentRecord(previous.row,previous.collection,previous.view||{});requestAnimationFrame(()=>{$('#detail').scrollTop=previous.scroll;});}
function download(value,name){const blob=new Blob([JSON.stringify({stand_id:state.stand.stand_id,revision:state.stand.revision,reference_date:state.stand.reference_date,selection:value},null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=el('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('#search-form').addEventListener('submit',e=>{e.preventDefault();state.q=$('#search').value.trim();state.kind=$('#kind').value;state.offset=0;load();});$('#reset').addEventListener('click',()=>navigate(state.collection));$('#previous').addEventListener('click',()=>{state.offset=Math.max(0,state.offset-state.limit);load();});$('#next').addEventListener('click',()=>{state.offset+=state.limit;load();});$('#analysis').addEventListener('change',e=>selectStand(e.target.value));$('#close').addEventListener('click',closeDetail);$('#detail-back').addEventListener('click',previousDetail);$('#detail').addEventListener('cancel',e=>{e.preventDefault();closeDetail();});$('#download').addEventListener('click',()=>download({collection:collectionOf(),route:state.collection,central_selection:readingSelection(),basis:state.basis,kinds:domains[state.collection]||[],q:state.q,kind:state.kind,offset:state.offset,limit:state.limit,total:state.total,records:state.records},'wetsverkenner-selectie.json'));
$('#about').addEventListener('click',()=>{detailCurrent=null;detailHistory=[];WetsDetail.reset();state.detail++;$('#detail-label').textContent='OVER DEZE GEGEVENS';const t=$('#detail-content');t.replaceChildren(el('h2','','Brongetrouw, per analysestand'),el('p','','Wetsverkenner leest via een afzonderlijke Wetsanalyse-service. Analyses, bronbestanden en bewijs blijven in die service. De verkenner maakt geen nieuwe juridische afleidingen.'),el('p','','Contract 3.0 beschrijft nieuwe analyses. Het migratieprofiel 3.1 bewaart bestaande analyses met hun oorspronkelijke uitspraken, bronbewijs, onzekerheden en status. De gemigreerde bundels hebben conceptstatus; een geslaagde technische controle is geen juridische review.'),el('p','','Aantallen en dekking geven uitsluitend geregistreerde inhoud weer. Niet onderzocht, buiten scope en beoordeeld zonder bevindingen zijn verschillende toestanden. Modelregistraties zijn bestaande modellen; deze versie maakt daar geen nieuwe projecties of formele exports van.'));$('#detail').showModal();});
async function start(){const detailParams=new URL(location).searchParams;renderNavigation();try{const catalog=await api('/api/analyses');if(!['3.0','3.1','4.0'].includes(catalog.schema_version))throw Error('Niet-ondersteund JSON-contract');state.catalog=catalog.analyses;if(!state.catalog.length)throw Error('Wetsanalyse bevat geen geselecteerde analyses.');$('#analysis').replaceChildren();state.catalog.forEach(a=>{const o=el('option','',shortTitle(a));o.value=a.stand_id;$('#analysis').append(o);});const wanted=new URL(location).searchParams.get('stand');if(wanted&&!state.catalog.some(a=>a.stand_id===wanted))throw Error('De gevraagde analysestand bestaat niet. Kies een geregistreerde stand; er is geen andere stand geladen.');const selected=state.catalog.find(a=>a.stand_id===wanted)||state.catalog[0];const requestedPage=new URL(location).searchParams.get('pagina');if(routes.some(r=>r[0]===requestedPage))state.collection=requestedPage;if(requestedPage==='processes'&&(detailParams.get('ops_tab')==='events'||detailParams.get('ops_tab')==='tasks'&&detailParams.get('ops_mode')==='events'))state.collection='event-clusters';$('#analysis').value=selected.stand_id;$('#connection').textContent='● Wetsanalyse verbonden';await selectStand(selected.stand_id);if(detailParams.has('record')&&['elements','relations','sources','concepts','models','documents','model-views','model-records',...Object.keys(WetsFlowUI.titles)].includes(detailParams.get('detail'))){await openById(detailParams.get('record'),detailParams.get('detail'));if(detailCurrent&&detailParams.get('detail')==='elements'&&['summary','relations','sources','models'].includes(detailParams.get('detailtab'))){const v=WetsDetail.snapshot();presentRecord(detailCurrent.row,'elements',{...v,tab:detailParams.get('detailtab')});}}}catch(e){$('#connection').textContent='Wetsanalyse onbereikbaar';$('#analysis').replaceChildren(el('option','','Geen analyses beschikbaar'));showError($('#overview'),e,start);}}
WetsModel.configure({scope:()=>state.stand?.stand_id+'@'+state.stand?.revision,frame:async id=>{const stand=state.stand.stand_id;const data=await api(endpoint('model-views'),{id,limit:1});if(data.stand_id!==stand||!data.records.length)throw Error('Modelview ontbreekt in deze stand');return data.records[0];},views:path=>api(endpoint('model-views'),{subject:path,limit:100})});
start();

function makeGraph(nodes,relations){return WetsModel.context(nodes,relations,{open:openById,kind:k=>kindLabels[k]||k||'Element',relation:r=>WetsDetail.relationName(r)});}
async function openModel(r){return openById(r.id,'models');}

function renderValue(value){
 if(value===null)return el('span','detail-meta','Niet ingevuld');
 if(Array.isArray(value)){if(!value.length)return el('span','detail-meta','Geen waarden geregistreerd');const list=el('ul','structured-list');value.forEach(v=>{const li=el('li');li.append(renderValue(v));list.append(li);});return list;}
 if(typeof value==='object'){const dl=el('dl','structured');const labels={classification:'Classificatie',inclusion:'Reden voor opname',text:'Toelichting',status:'Status',source_refs:'Bronverwijzingen',evidence_refs:'Bewijsverwijzingen',reasoning:'Onderbouwing',value:'Waarde',finding_status:'Bevinding',review_status:'Reviewstatus',limits:'Beperkingen',provenance:'Herkomst',considered_alternative:'Overwogen alternatief',classified_as:'Geregistreerd als',derivation:'Afleiding',legal_content:'Wettelijke inhoud',action:'Handeling',addressee:'Normadressaat',conditions:'Voorwaarden',deadlines:'Termijnen',exceptions:'Uitzonderingen',result:'Resultaat'};Object.entries(value).forEach(([k,v])=>{dl.append(el('dt','',labels[k]||k.replaceAll('_',' ')));const dd=el('dd');dd.append(renderValue(v));dl.append(dd);});return dl;}
 return el('p','',String(value));
}

$('#role').addEventListener('change',e=>{state.role=e.target.value;if(state.collection==='overview')renderOverview();});
$('#edit-filters').addEventListener('click',()=>navigate('filters'));

function renderFlowTools(){
 const collection=collectionOf();
 WetsFlowUI.toolbar($('#flow-tools'),collection,state.flowOverview,key=>navigate(key==='flows'&&state.collection==='cooperation'?'cooperation':key),state.flowRoute,route=>{state.flowRoute=route;state.offset=0;load();},state.flowView,view=>{state.flowView=view;renderFlowTools();const root=$('#results');root.replaceChildren();for(const row of state.records)root.append(WetsFlowUI.card(row,collection,()=>openById(row.id,collection),state.flowView));});
 if(state.collection==='cooperation')readingControls($('#flow-tools'));
}

function openEventPage(mode,id=''){
 const url=new URL(location);url.searchParams.delete('aanleiding');url.searchParams.delete('onderwerp');url.searchParams.delete('ops_tab');url.searchParams.delete('ops_mode');url.searchParams.delete('ops_event_cluster');
 if(id)url.searchParams.set(mode==='events'?'aanleiding':'onderwerp',id);
 history.replaceState(null,'',url);navigate(mode==='events'?'event-clusters':'reading-topics');
}
function renderOperationsTabs(){
 const tabs=el('nav','operations-tabs');tabs.setAttribute('aria-label','Bedrijfsvoering');
 for(const [route,title] of [['processes','Processen en capabilities'],['event-clusters','Externe aanleidingen'],['reading-topics','Onderwerpen']]){
  const b=button(title,()=>route==='processes'?navigate(route):openEventPage(route==='event-clusters'?'events':'topics'),state.collection===route?'primary':'secondary');b.setAttribute('aria-current',state.collection===route?'page':'false');tabs.append(b);
 }$('#flow-tools').replaceChildren(tabs);
}
async function loadEventModels(){
 const token=++state.load,stand=state.stand.stand_id,route=state.collection,mode=route==='event-clusters'?'events':'topics',params=new URL(location).searchParams,id=params.get(mode==='events'?'aanleiding':'onderwerp')||(mode==='events'?params.get('ops_event_cluster'):'')||'';
 renderOperationsTabs();$('#collection-title').textContent=mode==='events'?'Externe aanleidingen':'Onderwerpen';$('#collection-description').textContent=routes.find(r=>r[0]===route)[3];$('#collection-eyebrow').textContent='BEDRIJFSVOERING';$('#selection-scope').textContent='Centrale filters selecteren via dezelfde gekoppelde werkrecords. Geopende leesmodellen en bronbewijs blijven volledig zichtbaar. De zoekterm doorzoekt titels en omschrijvingen.';
 $('#kind').hidden=true;$('#search-form').hidden=!!id;$('.pagination').hidden=true;$('#download').disabled=true;$('#result-count').textContent='Bestaande leesmodellen en bronbewijs controleren…';$('#results').replaceChildren(el('div','loading','Aanleidingen en onderwerpkoppelingen laden…'));
 try{
  const data=await api(endpoint('reading-models'),{selection:JSON.stringify(state.selection)});if(token!==state.load||stand!==state.stand.stand_id)return;
  const result=WetsEvents.render($('#results'),data,{mode,id,query:state.q,open:openById,go:openEventPage,kind:k=>kindLabels[k]||k});state.records=result.records;state.total=result.count;
  $('#result-count').textContent=data.available?`${fmt(result.count)} ${id?'geopend leesmodel':'leesmodellen in deze weergave'}`:'Niet geregistreerd in deze stand';$('#download').disabled=false;
 }catch(error){if(token!==state.load)return;$('#result-count').textContent='Leesmodellen niet beschikbaar';showError($('#results'),error,load);}
}

async function loadDateChanges(){
 const token=++state.load,stand=state.stand.stand_id,target=$('#results');
 $('#flow-tools').replaceChildren();$('#search-form').hidden=true;$('.pagination').hidden=true;
 $('#collection-title').textContent='Wat verandert er?';$('#collection-description').textContent='Oude en nieuwe situatie naast elkaar, met onderbouwing per onderwerp.';
 $('#collection-eyebrow').textContent=shortTitle(state.stand).toUpperCase();$('#selection-scope').textContent='Datumvergelijking voor de hele geselecteerde analyse. Centrale actor-, context- en instrumentfilters zijn hier niet toegepast.';
 $('#download').disabled=true;$('#result-count').textContent='Onderbouwde vergelijking ophalen…';WetsModel.dispose?.(target);target.replaceChildren(el('div','loading','Wijzigingen en bronbewijs laden…'));
 try{const data=await api(endpoint('date-changes'));if(token!==state.load||stand!==state.stand.stand_id)return;
  WetsChanges.render(target,data,{
   download:()=>download(data,'wijzigingsoverzicht.json'),
   openCase:isOmgevingswet()?()=>navigate('decision-case'):null
  });$('#result-count').textContent=data.available?`${fmt(data.records.length)} beoordeelde onderwerpen · concept`:'Nog geen datumvergelijking';
 }catch(error){if(token===state.load)showError(target,error,loadDateChanges);}
}

async function loadDecisionCase(){
 const token=++state.load,target=$('#results');
 $('#flow-tools').replaceChildren();$('#search-form').hidden=true;$('.pagination').hidden=true;
 $('#collection-title').textContent='Voorbeeldzaak woningbouw';
 $('#collection-description').textContent='Beslisboom voor BOPA of wijziging van het omgevingsplan.';
 $('#collection-eyebrow').textContent=shortTitle(state.stand).toUpperCase();
 $('#selection-scope').textContent='De voorbeeldzaak gebruikt een eigen bronselectie.';
 $('#download').disabled=true;$('#result-count').textContent='';
 WetsModel.dispose?.(target);target.replaceChildren(el('div','loading','Voorbeeldzaak en bronbewijs laden…'));
 try{
  const data=await api(endpoint('decision-case'));if(token!==state.load)return;
  WetsDecisionCase.render(target,data,{
   download:()=>download(data,'voorbeeldzaak-woningbouw.json'),
   openChanges:()=>navigate('date-changes')
  });
 }catch(error){if(token===state.load)showError(target,error,loadDecisionCase);}
}

async function loadMotivation(){
 const token=++state.load,target=$('#results');
 $('#flow-tools').replaceChildren();$('#search-form').hidden=true;$('.pagination').hidden=true;
 $('#collection-title').textContent='Beleidsdoelstellingen';
 $('#collection-description').textContent='Wat beoogt de Omgevingswet en welke motieven liggen daaraan ten grondslag?';
 $('#collection-eyebrow').textContent=shortTitle(state.stand).toUpperCase();
 $('#selection-scope').textContent='Deze aanvulling toont landelijke wetsdoelen en drijfveren voor de hele analysestand.';
 $('#download').disabled=true;$('#result-count').textContent='';
 WetsModel.dispose?.(target);target.replaceChildren(el('div','loading','Doelen, drijfveren en bronbewijs laden…'));
 try{
  const data=await api(endpoint('motivation'));if(token!==state.load)return;
  WetsChanges.renderMotivation(target,data,{
   download:()=>download(data,'doelen-en-drijfveren-omgevingswet.json'),
   openModel:()=>openById(JSON.stringify(['MODEL-OW-ARCHIMATE-doelen','VIEW-OW-doelkader']),'model-views')
  });
 }catch(error){if(token===state.load)showError(target,error,loadMotivation);}
}
