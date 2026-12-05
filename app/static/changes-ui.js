/* Read-only presentation. Every statement and source comes from Wetsanalyse. */
window.WetsChanges=(()=>{
 const sections=[['confirmed','Vastgestelde veranderingen'],['conditional','Ingangsdatum of uitwerking nog te bevestigen'],['proposals','Wetsvoorstellen en ontwerpregelgeving'],['not_new','Niet nieuw op deze peildatum'],['coverage','Onderzochte scope en open vragen']];
 const make=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
 const readable=v=>Array.isArray(v)?v.join('\n\n'):typeof v==='string'?v:v==null?'Niet vastgesteld':JSON.stringify(v,null,2);
 const date=v=>v?new Intl.DateTimeFormat('nl-NL',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(v+'T00:00:00Z')):'Niet vastgesteld';
 function field(parent,title,value){if(value===undefined)return;const box=make('div','change-field');box.append(make('h4','',title),make('p','',readable(value)));parent.append(box);}
 function evidence(card,row){const details=make('details','change-evidence');details.append(make('summary','',`Bronbewijs en afweging (${row.sources.length} passages)`));
  field(details,'Afweging',row.claims.find(c=>c.field==='/properties')?.reasoning);
  for(const source of row.sources){const box=make('section','change-source');box.append(make('h4','',source.source_title),make('p','detail-meta',source.locator));
   const groups=Object.entries(row.properties.evidence_groups||{}).filter(([,refs])=>refs.includes(source.id)).map(([key])=>({before:'Oude situatie',after:'Nieuwe situatie',timing:'Tijdsbepaling'}[key]||key));
   if(groups.length)box.append(make('p','detail-meta',groups.join(' · ')));
   box.append(make('blockquote','',source.quote));
   try{const u=new URL(source.official_url);if(['https:','http:'].includes(u.protocol)){const a=make('a','','Officiële bron openen');a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';box.append(a);}}catch{}
   if(source.version_date)box.append(make('p','detail-meta',`Bewaarde bronversie ${date(source.version_date)}`));
   box.append(make('p','detail-meta',`Bronstatus: ${source.source_status==='confirmed'?'bevestigd':source.source_status==='not_applicable'?'analytische onderbouwing':'geldigheid niet integraal bevestigd'}`));details.append(box);
  }card.append(details);
 }
 function render(root,data,actions){root.replaceChildren();root.classList.add('change-reading');
  if(!data.available){root.append(make('p','empty',data.message));return;}
  const m=data.metadata,intro=make('section','change-intro');intro.append(make('h2','',`${date(m.from_date)} → ${date(m.to_date)}`),make('p','',m.conclusion),make('p','detail-meta',`Bronnenstand: ${date(m.knowledge_date)} · ${data.manifest.revision} · concept`),make('p','',m.boundaries));
  const download=make('button','secondary','Download overzicht met bronbewijs');download.type='button';download.addEventListener('click',actions.download);intro.append(download);root.append(intro);
  if(actions.openCase){const open=make('button','secondary','Bekijk de gemeentelijke stappen in de woningbouwzaak');open.type='button';open.addEventListener('click',actions.openCase);intro.append(open);}
  const controls=make('div','change-controls'),label=make('label','','Zoek een onderwerp '),search=make('input');search.type='search';search.placeholder='Bijvoorbeeld laden, visie of stikstof';label.append(search);controls.append(label);root.append(controls);const content=make('div');root.append(content);
  function draw(){content.replaceChildren();const q=search.value.toLocaleLowerCase('nl');let found=0;
   for(const [key,title] of sections){const rows=data.records.filter(r=>r.properties.section===key&&(!q||[r.name,r.description,readable(r.properties.conclusion),readable(r.properties.affected)].join(' ').toLocaleLowerCase('nl').includes(q)));if(!rows.length)continue;found+=rows.length;
    const section=make('section','change-section');section.append(make('h2','',`${title} (${rows.length})`));
    if(key==='proposals')section.append(make('p','detail-meta','Dit zijn afzonderlijke voorstelversies. Opname is geen bewijs van inwerkingtreding op 1 januari 2027; de dossierstatus en de inhoud van een versie worden apart vermeld.'));
    for(const row of rows){const p=row.properties,card=make('article','change-card');card.append(make('h3','',row.name));field(card,'In het kort',p.conclusion);const sides=make('div','change-sides');field(sides,`Op ${date(m.from_date)}`,p.before);field(sides,`Op ${date(m.to_date)}`,p.after);card.append(sides);
     field(card,'Voor wie?',p.affected);field(card,'Betekenis voor de uitvoering',p.impact);field(card,'Voorwaarden en overgangsrecht',p.conditions);field(card,'Status en begrenzing',p.boundaries);field(card,'Nog nodig',p.follow_up);evidence(card,row);section.append(card);}
    content.append(section);
   }if(!found)content.append(make('p','empty','Geen onderwerpen gevonden.'));
  }search.addEventListener('input',draw);draw();
 }
 function renderMotivation(root,data,actions){
  root.replaceChildren();root.classList.add('change-reading');
  if(!data.available){root.append(make('p','empty',data.message));return;}
  const intro=make('section','change-intro');
  intro.append(make('p','',`Peildatum ${date(data.manifest.reference_date)} · conceptaanvulling`));
  for(const item of data.scope.exclusions)intro.append(make('p','detail-meta',item));
  const openModel=make('button','secondary','Bekijk het bestaande ArchiMate-model');
  openModel.type='button';openModel.addEventListener('click',actions.openModel);intro.append(openModel);
  const download=make('button','secondary','Download doelen en drijfveren met bronbewijs');
  download.type='button';download.addEventListener('click',actions.download);intro.append(download);
  root.append(intro);
  for(const [kind,title] of [['goal','Wettelijke doelen'],['driver','Landelijke drijfveren']]){
   const section=make('section','change-section');
   section.append(make('h2','',title));
   for(const row of data.records.filter(record=>record.kind===kind)){
    const card=make('article','change-card');
    card.append(make('h3','',row.name),make('p','',row.description));
    field(card,'Afbakening',row.properties.scope);
    evidence(card,row);
    section.append(card);
   }
   root.append(section);
  }
  if(data.issues.length){
   const open=make('details','change-card');
   open.append(make('summary','','Open aandachtspunten'));
   const list=make('ul');
   for(const issue of data.issues)list.append(make('li','',issue.description));
   open.append(list);root.append(open);
  }
 }
 return {render,renderMotivation};
})();
