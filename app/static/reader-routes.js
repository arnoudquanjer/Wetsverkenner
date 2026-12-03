'use strict';

const readerRoutes = [
 ['overview', 'De wet in hoofdlijnen', 'Wat regelt deze wet en waarom?'],
 ['my-role', 'Mijn rol', 'Welke rechten, verplichtingen en bevoegdheden zijn voor mij relevant?'],
 ['decision-path', 'Van aanleiding tot besluit', 'Wat gebeurt er na een aanvraag, melding of incident?'],
 ['terms', 'Termijnen en uitzonderingen', 'Wanneer moet iets gebeuren en wanneer geldt een andere regel?'],
 ['cooperation', 'Samenwerking en gegevens', 'Wie heeft welke informatie van wie nodig?'],
 ['uncertainty', 'Wat is nog onzeker?', 'Welke conclusies vragen aanvullende bronnen of beoordeling?']
];

const readingCollections = {
 'my-role': 'elements',
 'decision-path': 'elements',
 terms: 'elements',
 cooperation: 'flows',
 uncertainty: 'issues'
};

function readingLinks(parent, links) {
 const nav = el('nav', 'operations-tabs');
 nav.setAttribute('aria-label', 'Verdieping bij deze leesroute');
 for (const [route, title] of links) nav.append(button(title, () => navigate(route), 'secondary'));
 parent.append(nav);
}

function readingSelection() {
 if (state.collection !== 'my-role' || !state.readerActor) return state.selection;
 return {...state.selection, actors: {mode: 'selected', ids: [state.readerActor]}};
}

function readingControls(parent) {
 switch (state.collection) {
 case 'my-role': {
  const box = el('div', 'reader-picker');
  const label = el('label', '', 'Kies een actor of rol');
  const select = el('select');
  const first = el('option', '', 'Selecteer een actor of rol…');
  first.value = '';
  select.append(first);
  const central = state.selection.actors;
  const actors = state.filterOptions.actors.filter(a => central.mode === 'all' || central.ids.includes(a.id));
  const names = new Map();
  for (const actor of actors) names.set(actor.name, (names.get(actor.name) || 0) + 1);
  for (const actor of actors.slice().sort((a,b) => a.name.localeCompare(b.name, 'nl'))) {
   const context = actor.kind === 'role' ? 'rol' : 'actor';
   const option = el('option', '', `${actor.name} · ${context}${names.get(actor.name)>1?' · '+actor.id:''}`);
   option.value = actor.id;
   select.append(option);
  }
  select.value = state.readerActor || '';
  select.addEventListener('change', () => {
   state.readerActor = select.value;
   state.offset = 0;
   load(select);
  });
  label.append(select);
  box.append(label);
  if (state.readerActor) box.append(button('Bekijk de gekozen actor of rol', () => openById(state.readerActor,'elements')));
  box.append(el('p', 'detail-meta', actors.length
   ? 'De lijst toont normen en regels die via de geregistreerde relaties bij deze actor of rol aansluiten. Open het bronbewijs om te beoordelen of een norm op uw situatie van toepassing is.'
   : 'Binnen de centrale actorselectie zijn geen rollen of actoren beschikbaar.'));
  parent.append(box);
  readingLinks(parent, [['people', 'Alle actoren en rollen'], ['safeguards', 'Normenkader']]);
  return select;
 }
 case 'decision-path':
  readingLinks(parent, [['event-clusters', 'Kies een externe aanleiding'], ['reading-topics', 'Verken per onderwerp'], ['models', 'Procesmodellen']]);
  break;
 case 'cooperation':
  readingLinks(parent, [['people', 'Actoren en rollen'], ['information', 'Informatieobjecten'], ['standards', 'Uitwisselstandaarden']]);
  break;
 case 'uncertainty':
  readingLinks(parent, [['coverage', 'Onderzochte bronartikelen'], ['date-changes', 'Onzekerheden rond de peildatum'], ['sources', 'Bronnen']]);
  break;
 }
}

function readerRecord(row) {
 const route = state.collection;
 const card = el('article', 'reader-record');
 const heading = el('h3', '', route === 'uncertainty' ? ({
  broncontrole: 'Broncontrole', peildatum_onbevestigd: 'Peildatum onbevestigd'
 }[row.category] || row.category?.replaceAll('_', ' ') || 'Aandachtspunt') : label(row));
 card.append(heading);
 const meta = [kindLabels[row.kind] || row.kind, row.basis, row.status].filter(Boolean).join(' · ');
 if (meta) card.append(el('p', 'detail-meta', meta));
 const ctx = {open: openById};
 const properties = row.properties || {};
 const field = (title, value, key) => {
  if (value == null || value === '' || (Array.isArray(value) && !value.length)) return;
  card.append(el('h4', '', title), WetsDetail.value(value, ctx, key));
 };
 const fieldGroup = (title, values, key) => {
  for (const [i,value] of (values || []).entries()) field(i === 0 ? title : 'Aanvullende registratie', value, key);
 };
 if (route === 'terms') {
  fieldGroup('Termijn of tijdsbepaling', row.reading_terms?.deadlines, 'deadlines');
  fieldGroup('Uitzondering', row.reading_terms?.exceptions);
  field('Voorwaarden', properties.conditions);
 } else {
  field(route === 'uncertainty' ? 'Open vraag of bevinding' : 'Omschrijving', row.description);
  if (route === 'decision-path') {
   field('Aanleiding', properties.start_condition ?? properties.trigger);
   field('Direct resultaat', properties.direct_result ?? properties.end_condition);
   field('Termijn', properties.deadlines ?? properties.deadline, 'deadlines');
  }
  if (route === 'cooperation') {
   for (const [key,title] of [['sends','Verstrekker'],['receives_flow','Ontvanger'],['carries','Gegevensinhoud']]) {
    const links = el('div', 'sourcechips');
    for (const item of row.reading_links?.[key] || []) {
     links.append(button(item.name, () => openById(item.id,'elements'), 'source-chip'),
      button('Relatiebewijs', () => openById(item.relation_id,'relations'), 'text-button'));
    }
    if (!links.children.length) links.append(el('span','detail-meta','Geen afzonderlijke relatie geregistreerd'));
    card.append(el('h4','',title),links);
   }
   field('Doel', properties.purpose);
   field('Voorwaarden', properties.conditions);
   field('Uitzonderingen', properties.exceptions);
  }
  if (route === 'my-role') {
   field('Recht, plicht of bevoegdheid', properties.modality);
   field('Normadressaat', properties.addressee ?? properties.norm_addressee);
   field('Voorwaarden', properties.conditions);
  }
  if (route === 'uncertainty') field('Vastgelegde oplossing', row.resolution);
 }
 const refs = refsOf(row);
 if (refs.length) field('Bronpassages', refs, 'source_refs');
 const issue = route === 'uncertainty';
 card.append(button(issue ? 'Open aandachtspunt' : 'Bekijk registratie en onderbouwing',
  () => issue ? openRecord(row, 'issues') : openById(row.id, 'elements'), 'secondary'));
 return card;
}
