'use strict';
window.WetsFilters = (() => {
  const dimensions = ['instruments','actors','contexts'];
  const names = {instruments:'Broninstrumenten',actors:'Actoren en rollen',contexts:'Organisatie- en bestuurscontexten'};
  const copy = value => JSON.parse(JSON.stringify(value));
  function read(params, options) {
    if (!params.has('filterversie')) return copy(options.defaults);
    if (params.get('filterversie') !== options.schema_version) throw Error('Onbekende filterversie. Er is geen vervangende selectie toegepast.');
    if (params.get('filterstand') !== options.stand_id || (params.has('filterrevisie') && params.get('filterrevisie') !== options.revision)) throw Error('Deze filterkeuzes horen bij een andere analysestand of revisie. Kies opnieuw; er is geen ruimere selectie toegepast.');
    const selection = {schema_version:options.schema_version, stand_id:options.stand_id, revision:options.revision, context_reach:params.get('filterbereik') || 'direct'};
    if (!['direct','context'].includes(selection.context_reach)) throw Error('Onbekend contextbereik.');
    for (const dimension of dimensions) {
      const mode = params.get(`filter_${dimension}_mode`);
      if (!['all','selected'].includes(mode)) throw Error('Onvolledige centrale filterkeuze. Kies opnieuw.');
      selection[dimension] = {mode,ids:[...new Set(params.getAll(`filter_${dimension}`))]};
    }
    return selection;
  }
  function write(params, selection) {
    if (!selection) return;
    params.set('filterversie',selection.schema_version);
    params.set('filterstand',selection.stand_id);
    params.set('filterrevisie',selection.revision);
    params.set('filterbereik',selection.context_reach);
    for (const dimension of dimensions) {
      params.delete(`filter_${dimension}`);
      params.set(`filter_${dimension}_mode`,selection[dimension].mode);
      for (const id of selection[dimension].ids) params.append(`filter_${dimension}`,id);
    }
  }
  function summary(selection, options) {
    return dimensions.map(d => {
      const selected = selection[d];
      if (selected.mode === 'all') return `${names[d]}: alles`;
      if (!selected.ids.length) return `${names[d]}: geen`;
      if (d === 'contexts') return `${names[d]}: ${selected.ids.map(id=>options[d].find(x=>x.id===id)?.name||'niet beschikbaar').join(', ')}`;
      return `${names[d]}: ${selected.ids.length} geselecteerd`;
    }).join(' · ') + (selection.contexts.mode === 'selected' && selection.contexts.ids.length
      ? (selection.context_reach === 'context' ? ' · inclusief beoordeelde ketencontext' : ' · eigen organisatiecontext')
      : '');
  }
  function render(target, options, selection, basis, apply, openSource) {
    const draft = copy(selection), e = (tag, cls, content) => {const node=document.createElement(tag);node.className=cls||'';if(content!==undefined)node.textContent=content;return node;};
    const b = (label, action) => {const node=e('button','secondary',label);node.type='button';node.addEventListener('click',action);return node;};
    target.replaceChildren();
    const intro=e('div','pagehead');intro.append(e('h1','','Filters'),e('p','','Eén standgebonden selectie voor de inhoudelijke leesroutes. Binnen elke dimensie geldt OF; broninstrument, actor/rol en bestuurscontext worden met EN gecombineerd. Alles omvat ook records zonder geregistreerde koppeling. Geen levert geen resultaten.'));target.append(intro);
    const form=e('form','central-filter-form');
    const explanation=e('section','reading-panel');explanation.append(e('h2','','Uw selectie'),e('p','','Deze selectie ordent bestaande analyse-inhoud. Een navigeerbaar pad is geen nieuwe wettelijke toepasselijkheid, verantwoordelijkheid, lokale rolvervulling of mandaat.'),e('p','',`${options.unlinked_elements} canonieke elementen hebben geen herleidbare instrumentkoppeling. Kies alle broninstrumenten om ook deze elementen te kunnen onderzoeken.`));
    if(['instruments','contexts'].some(key=>options.defaults[key].mode==='selected'&&!options.defaults[key].ids.length))explanation.append(e('p','filter-warning','Voor deze stand ontbreekt een volledige geregistreerde standaardselectie. Er is geen ruimere vervanging toegepast. Kies bewust beschikbare instrumenten en contexten, of Alles.'));
    const basisLabel=e('label','','Bronbasis op analyse-elementen');basisLabel.htmlFor='basis-filter';const basisSelect=e('select');basisSelect.id='basis-filter';for(const [value,title] of [['','Alle geregistreerde bronbasissen'],['expliciet','Expliciet in de wet'],['impliciet','Impliciet afgeleid'],['ontwerpkeuze','Ontwerpkeuze']]){const option=e('option','',title);option.value=value;basisSelect.append(option);}basisSelect.value=basis;explanation.append(basisLabel,basisSelect);
    const reachLabel=e('label','reach-choice');const reach=e('input');reach.type='checkbox';reach.id='context-reach';reach.checked=draft.context_reach==='context';reach.addEventListener('change',()=>draft.context_reach=reach.checked?'context':'direct');reachLabel.append(reach,e('span','','Inclusief beoordeelde ketencontext'));explanation.append(reachLabel,e('p','detail-meta','De eigen organisatiecontext blijft volledig inbegrepen. Een aanvullende ketenpartner wordt geen eigen verantwoordelijkheid.'));
    const actions=e('div','filter-actions');const submit=e('button','primary','Selectie toepassen');submit.type='submit';submit.id='apply-filters';actions.append(submit,b('Herstel standaardselectie',()=>apply(copy(options.defaults),basisSelect.value)),b('Alles tonen',()=>{const all=copy(options.defaults);for(const d of dimensions)all[d]={mode:'all',ids:[]};apply(all,'');}));explanation.append(actions);form.append(explanation);
    const grid=e('div','central-filter-grid');
    for(const dimension of dimensions){
      const panel=e('section','reading-panel central-filter-card');panel.append(e('h2','',names[dimension]));const controls=e('div','filter-actions'),status=e('p','detail-meta'),list=e('div','central-filter-choices');
      const search=e('input','filter-choice-search');search.type='search';search.placeholder=`Zoek ${names[dimension].toLowerCase()}…`;search.setAttribute('aria-label',`Zoek ${names[dimension].toLowerCase()}`);
      function paint(){
        status.textContent=draft[dimension].mode==='all'?'Alles geselecteerd, ook zonder vastgelegde koppeling.':`${draft[dimension].ids.length} expliciete keuzes.`;
        list.replaceChildren();const unavailable=draft[dimension].ids.filter(id=>!options[dimension].some(item=>item.id===id));
        const items=[...options[dimension],...unavailable.map(id=>({id,name:`Niet beschikbaar: ${id}`,missing:true}))];
        for(const item of items){
          const label=e('label','central-filter-choice');label.dataset.search=item.name.toLocaleLowerCase('nl');const input=e('input');input.type='checkbox';input.value=item.id;input.checked=draft[dimension].mode==='all'||draft[dimension].ids.includes(item.id);input.setAttribute('data-dimension',dimension);
          input.addEventListener('change',()=>{const ids=draft[dimension].mode==='all'?options[dimension].map(x=>x.id):draft[dimension].ids;draft[dimension]={mode:'selected',ids:input.checked?[...new Set([...ids,item.id])]:ids.filter(id=>id!==item.id)};status.textContent=`${draft[dimension].ids.length} expliciete keuzes.`;});
          const text=e('span');text.append(e('strong','',item.name));if(item.kind)text.append(e('small','',`${item.kind==='role'?'Rol':'Actor'}${item.layer==='architectuur'?' · bestaande modelregistratie':''}`));if(item.version_date)text.append(e('small','',`Bronversie ${item.version_date} · ${item.source_status||'bronstatus niet vastgelegd'}`));if(item.description)text.append(e('small','',item.description));if(item.missing)text.append(e('small','filter-warning','Deze keuze blijft behouden en krijgt geen vervangend doel.'));label.append(input,text);list.append(label);
        }
        if(!items.length)list.append(e('p','','Niet geregistreerd in deze stand. Geen vervangende selectie.'));
        search.dispatchEvent(new Event('input'));
      }
      controls.append(b('Alles',()=>{draft[dimension]={mode:'all',ids:[]};paint();}),b('Geen',()=>{draft[dimension]={mode:'selected',ids:[]};paint();}));search.addEventListener('input',()=>{const q=search.value.toLocaleLowerCase('nl');for(const row of list.querySelectorAll('label'))row.hidden=!row.dataset.search.includes(q);});panel.append(controls,status,search,list);grid.append(panel);paint();
    }
    form.append(grid);form.addEventListener('submit',event=>{event.preventDefault();apply(draft,basisSelect.value);});target.append(form);
    for(const context of options.contexts){
      const panel=e('details','reading-panel context-evidence');panel.append(e('summary','',`Beoordeling en navigatiegrenzen: ${context.name}`),e('p','',context.description));
      for(const member of context.members){panel.append(e('p','',`${options.actors.find(x=>x.id===member.entity_id)?.name||'Geregistreerd organisatielid'}: ${member.reason}`));for(const ref of member.source_refs||[])panel.append(b(options.source_labels?.[ref]||'Bekijk vastgelegd bronbewijs',()=>openSource(ref)));}
      for(const limit of context.navigation_limits?.limits||[]){panel.append(e('p','',limit.reason));for(const ref of limit.source_refs||[])panel.append(b(options.source_labels?.[ref]||'Bekijk vastgelegd bronbewijs',()=>openSource(ref)));}target.append(panel);
    }
    target.append(e('p','detail-meta','Modellen en oorspronkelijke documenten blijven volledig. Analysebrede aandachtspunten en dekking zijn geen elementprojectie. Geopende oorspronkelijke details kunnen bewijs buiten uw selectie bevatten.'));
  }
  return Object.freeze({read,write,summary,render});
})();
