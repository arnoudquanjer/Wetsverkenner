/* The Wetsanalyse service supplies the steps, choices and supporting passages. */
window.WetsDecisionCase = (() => {
 function make(tag, text, className) {
  const node = document.createElement(tag);
  if(text) node.textContent = text;
  if(className) node.className = className;
  return node;
 }
 function control(text, action, className = 'secondary') {
  const button = make('button', text, className);
  button.type = 'button';
  button.addEventListener('click', action);
  return button;
 }
 function list(items) {
  const node = make('ul');
  for(const item of items) node.append(make('li', item));
  return node;
 }
 const date = value => new Intl.DateTimeFormat('nl-NL', {dateStyle:'long', timeZone:'UTC'}).format(new Date(value));

 function evidence(row, sources) {
  const disclosure = make('details', '', 'change-evidence');
  disclosure.append(make('summary', `Bronbewijs bij deze stap (${row.source_refs.length})`));
  if(row.reasoning) disclosure.append(make('p', row.reasoning));
  for(const ref of row.source_refs) {
   const source = sources[ref];
   const box = make('section', '', 'change-source');
   box.append(make('h4', `${source.title} · ${source.locator}`));
   if(source.version) box.append(make('p', `Bewaarde bronversie ${date(source.version)}${source.status==='unconfirmed'?' · peildatumgelding niet bevestigd':''}`, 'detail-meta'));
   box.append(make('blockquote', source.excerpt));
   const url = new URL(source.url);
   if(url.protocol === 'https:') {
    const link = make('a', 'Open de officiële bron');
    link.href = url.href;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    box.append(link);
   }
   disclosure.append(box);
  }
  return disclosure;
 }

 function render(root, data, actions) {
  root.replaceChildren();
  root.classList.add('change-reading');
  if(!data.available) {
   root.append(make('p', data.message, 'empty'));
   return;
  }
  const {properties: meta} = data.case;
  const intro = make('section', '', 'change-intro');
  intro.append(make('h2', data.case.name), make('p', `Fictieve zaak · peildatum ${date(data.manifest.reference_date)} · broncontrole ${date(meta.knowledge_date)}`, 'detail-meta'),
               make('p', meta.conclusion), list(meta.detail), make('p', meta.boundaries));
  if(meta.workplan?.length) intro.append(control('Bekijk wat wijzigt op de peildatum', actions.openChanges));
  root.append(intro);

  const nodes = new Map(data.records.map(row => [row.id, row]));
  const steps = make('section', '', 'decision-case');
  const panel = make('article', '', 'change-card case-panel');
  let trail = [];
  let active = meta.start;
  steps.append(make('h2', 'Beslisboom'), panel);
  root.append(steps);

  function draw(focus = false) {
   const row = nodes.get(active);
   const p = row.properties;
   const heading = make('h3', row.name);
   heading.tabIndex = -1;
   panel.replaceChildren();
   if(trail.length) {
    const history = make('ol', '', 'case-trail');
    for(const step of trail) history.append(make('li', step.answer));
    history.setAttribute('aria-label', 'Gekozen route');
    panel.append(history);
   }
   panel.append(heading, make('p', p.question), make('p', p.conclusion), make('p', p.boundaries));
   if(p.detail.length) panel.append(list(p.detail));
   panel.append(evidence(row, data.sources));
   if(p.choices.length) {
    const answers = make('div', '', 'case-choices');
    for(const choice of p.choices) {
     const label = choice.example ? `${choice.label} · voorbeeldzaak` : choice.label;
     answers.append(control(label, () => {
      trail.push({id: active, answer: choice.label});
      active = choice.next;
      draw(true);
     }, choice.example ? 'primary' : 'secondary'));
    }
    panel.append(answers);
   }
   if(trail.length) {
    const actions = make('div', '', 'case-actions');
    actions.append(control('Vorige stap', () => {
     active = trail.pop().id;
     draw(true);
    }), control('Opnieuw beginnen', () => {
     trail = [];
     active = meta.start;
     draw(true);
    }));
    panel.append(actions);
   }
   if(focus) heading.focus();
  }
  draw();

  if(meta.workplan?.length) {
   const work = make('section', '', 'decision-case');
   work.append(make('h2', 'Wat doet de gemeente in deze zaak?'));
   for(const step of meta.workplan) {
    const card = make('article', '', 'change-card');
    card.append(make('h3', step.title), make('p', step.action),
                make('p', step.case_result, 'detail-meta'), evidence(step, data.sources));
    work.append(card);
   }
   root.append(work);
  }

  const unresolved = make('section', '', 'change-card');
  unresolved.append(make('h2', 'Nog te controleren'), list(data.issues.map(issue => issue.description)),
                    evidence(data.case, data.sources), control('Download zaak met bronbewijs', actions.download));
  root.append(unresolved);
 }
 return {render};
})();
