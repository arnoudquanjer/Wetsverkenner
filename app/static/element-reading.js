/* Local presentation metadata only. Never derives or changes legal record content. */
(() => {
  'use strict';
  const own = (o, k) => o !== null && typeof o === 'object' && Object.hasOwn(o, k);
  const profiles = new Map([
    ['actor', ['Wie is deze partij?', 'Lees welke partij of actorcategorie in de analyse is beschreven. Een vermelding is op zichzelf geen taaktoedeling.', 'people']],
    ['role', ['Welke verantwoordelijkheid beschrijft deze rol?', 'Lees de vastgelegde verantwoordelijkheid en reikwijdte; een rol is niet automatisch een concrete organisatie.', 'people']],
    ['data_object', ['Waar gaat dit dataobject over?', 'Gestructureerde gegevens voor geautomatiseerde verwerking. Een digitale realisatie is geen nieuw bedrijfsobject of vastgestelde applicatie.', 'object']],
    ['business_object', ['Waar gaat dit informatie- of bedrijfsobject over?', 'Lees de definitie, afbakening en vastgelegde kenmerken. Een attribuut is niet automatisch een zelfstandig object.', 'object']],
    ['capability', ['Welke capability is hier beschreven?', 'Lees het doel en de reikwijdte van de beschreven capability; dit is geen bewijs van feitelijke beschikbaarheid.', 'goal']],
    ['process', ['Welke samenhangende uitvoering is beschreven?', 'Lees doel, aanleiding en grenzen. Een model of nummering bewijst geen wettelijke tijdsvolgorde.', 'process']],
    ['activity', ['Welke handeling is beschreven?', 'Lees de vastgelegde handeling en voorwaarden, met de bijbehorende bewijsbasis.', 'process']],
    ['function', ['Welke werkzaamheden zijn hier gegroepeerd?', 'Lees het groeperingscriterium en de reikwijdte; een modelgroepering is geen nieuwe wettelijke taak.', 'process']],
    ['event', ['Welke gebeurtenis is beschreven?', 'Lees de aanleiding, toestandsverandering en eventuele vastgelegde tijdsaspecten.', 'process']],
    ['service', ['Welke dienstverlening is beschreven?', 'Lees de waarde voor de afnemer en de vastgelegde toegangsvoorwaarden. De bewijsbasis begrenst de beschrijving.', 'service']],
    ['output', ['Wat is het procesresultaat?', 'Lees het vastgelegde procesresultaat (directe output). Een procesresultaat is geen bewezen maatschappelijk effect.', 'object']],
    ['outcome', ['Welk effect is beschreven?', 'Lees het beoogde of beschreven effect; de vermelding bewijst geen doelbereik.', 'goal']],
    ['product', ['Welk aanbod is beschreven?', 'Lees het vastgelegde aanbod en de grenzen ervan; een modelvoorstel creëert geen nieuwe aanspraak.', 'service']],
    ['contract', ['Welke afspraak is beschreven?', 'Lees de vastgelegde afspraak en reikwijdte, zonder daar nieuwe verplichtingen aan toe te voegen.', 'object']],
    ['representation', ['Welke weergave is beschreven?', 'Lees wat deze weergave voorstelt en binnen welke reikwijdte.', 'object']],
    ['driver', ['Welke aanleiding of drijfveer is beschreven?', 'Lees de vastgelegde aanleiding en interpretatiebasis; dit is geen zelfstandig bewijs van vastgesteld beleid.', 'goal']],
    ['goal', ['Welk doel is beschreven?', 'Lees het vastgelegde doel en de afleidingsbasis. Een afgeleid doel is geen vastgesteld beleid of bewezen resultaat.', 'goal']],
    ['requirement', ['Welke eis is beschreven?', 'Lees de eis en de vastgelegde interpretatie- en beoordelingsstatus; dit is geen nalevingsbeoordeling.', 'shield']],
    ['constraint', ['Welke begrenzing is beschreven?', 'Lees de vastgelegde beperking en bewijsbasis, met behoud van het verschil tussen wet en modelkeuze.', 'shield']],
    ['legal_norm', ['Wat houdt deze norm in?', 'Lees tot wie de norm zich richt, welke handeling zij beschrijft en welke voorwaarden en onderzoeksgrenzen zijn vastgelegd.', 'shield']],
    ['rule', ['Welke regel is beschreven?', 'Lees de vastgelegde uitspraak, voorwaarden en uitzonderingen met de eigen bronbasis.', 'shield']],
    ['architecture', ['Welke architectuurkeuze is beschreven?', 'Lees de vastgelegde ontwerpcontext en grenzen. Een architectuurkeuze is geen nieuwe wettelijke verplichting.', 'info']]
  ]);
  const fallback = ['Wat is hier beschreven?', 'Lees de oorspronkelijke beschrijving en de bijbehorende bronnen en bewijsbasis. Voor deze soort is geen specifieke leeswijzer beschikbaar.', 'info'];
  const basisTexts = new Map([
    ['expliciet', 'Expliciet: in de analyse als rechtstreeks brongebonden vastgelegd; raadpleeg de bronnen voor de precieze reikwijdte.'],
    ['impliciet', 'Impliciet: onderbouwde interpretatie op basis van bronnen en analyse, geen letterlijke wetsbepaling of automatische wettelijke verplichting.'],
    ['ontwerpkeuze', 'Ontwerpkeuze: een vastgelegde model- of inrichtingskeuze, geen letterlijke wetsbepaling of nieuwe wettelijke verplichting.']
  ]);
  const labels = new Map(Object.entries({
    name: 'Naam', meaning: 'Betekenis', datatype: 'Gegevenstype', required: 'Verplicht kenmerk', classification: 'Classificatie', reasoning: 'Motivering', judgment: 'Beoordeling', objectcriteria: 'Objectcriteria', object_criteria: 'Objectcriteria', alternative: 'Alternatief', attribute_or_group_alternative: 'Alternatief als attribuut of gegevensgroep', reviewed_at: 'Beoordelingsdatum',
    responsibility: 'Verantwoordelijkheid', actor_type: 'Soort actor', legal_name: 'Wettelijke benaming', jurisdiction: 'Werkingsgebied', actor_role: 'Rol van de actor',
    scope: 'Reikwijdte', scope_note: 'Toelichting op de reikwijdte', purpose: 'Doel', exclusions: 'Buiten de reikwijdte',
    definition: 'Definitie', definitions: 'Definities', legal_definition: 'Wettelijke definitie', working_definition: 'Werkdefinitie', aliases: 'Andere benamingen',
    attributes: 'Attributen', states: 'Toestanden', object_boundary: 'Objectafbakening', attribute_scope: 'Attribuutafbakening',
    action: 'Handeling', conditions: 'Voorwaarden', condition: 'Voorwaarde', exceptions: 'Uitzonderingen', deadlines: 'Termijnen',
    norm_addressee: 'Normadressaat', modality: 'Normmodaliteit', norm_scope: 'Reikwijdte van de norm', temporal_scope: 'Toepassing in de tijd', granularity: 'Detailniveau',
    start_condition: 'Startvoorwaarde', end_condition: 'Eindvoorwaarde', analysis_level: 'Analyseniveau', grouping_criterion: 'Groeperingscriterium',
    before_state: 'Toestand vooraf', after_state: 'Toestand achteraf', event_type: 'Soort gebeurtenis', trigger_condition: 'Aanleidende voorwaarde', occurrence_time: 'Moment van optreden', detection_time: 'Moment van signalering',
    value_to_consumer: 'Waarde voor de afnemer', access_conditions: 'Toegangsvoorwaarden', channels: 'Kanalen', fees: 'Kosten', legal_effects: 'Rechtsgevolgen', service_classification: 'Dienstclassificatie',
    effect_status: 'Status van het effect', change_description: 'Beschrijving van de verandering', affected_scope: 'Bereik van de verandering', result_character: 'Aard van het resultaat', assertion: 'Uitspraak', status: 'Status', design_status: 'Ontwerpstatus', mapping_status: 'Status van de modelkoppeling',
    compliance_status: 'Status van nalevingsonderzoek', interpretation_status: 'Interpretatiestatus', organizational_approval: 'Organisatorische vaststelling',
    inference_basis: 'Afleidingsbasis', derivation: 'Afleiding', evidence_level: 'Bewijsniveau', temporal_status: 'Tijdstatus',
    rationale: 'Motivering', uncertainty: 'Onzekerheid', uncertainties: 'Onzekerheden', assumptions: 'Aannames', limitations: 'Beperkingen', alternatives: 'Alternatieven', open_questions: 'Open vragen',
    consumer: 'Afnemer', provider: 'Aanbieder', input: 'Invoer', output: 'Uitvoer', outcome: 'Effect', format: 'Vorm', content: 'Inhoud', subject: 'Onderwerp', agreement: 'Afspraak'
  }));
  const g = (id, title, keys) => ({ id, title, keys: keys.split(' ') });
  // Explicit allowlists: unknown/raw lineage properties never enter the generic renderer.
  const identity = g('party', 'Partij en verantwoordelijkheid', 'legal_name actor_type jurisdiction actor_role responsibility');
  const scope = g('scope', 'Reikwijdte en afbakening', 'scope scope_note exclusions');
  const conditions = g('conditions', 'Voorwaarden en tijd', 'conditions condition exceptions deadlines temporal_scope');
  const interpretation = g('interpretation', 'Interpretatie en vastgelegde status', 'derivation inference_basis interpretation_status organizational_approval compliance_status mapping_status design_status evidence_level temporal_status status');
  const limits = g('limits', 'Aannames en open vragen', 'assumptions limitations uncertainty uncertainties alternatives open_questions');
  const specs = new Map([
    ['actor', [identity, scope]], ['role', [identity, scope, interpretation]],
    ['data_object', [g('definition', 'Betekenis en afbakening', 'definition legal_definition working_definition aliases'), g('object', 'Gegevensvelden en toestanden', 'attributes states'), scope]],
    ['business_object', [g('definition', 'Betekenis en afbakening', 'definition definitions legal_definition working_definition aliases object_boundary attribute_scope'), g('object', 'Kenmerken en toestanden', 'attributes states result_character'), scope]],
    ['capability', [g('purpose', 'Doel en capability', 'purpose'), scope]],
    ['process', [g('process', 'Proceskenmerken', 'purpose start_condition end_condition analysis_level actor_role input output'), conditions, scope]],
    ['activity', [g('action', 'Handeling en betrokkenheid', 'action actor_role responsibility input output'), conditions, scope]],
    ['function', [g('function', 'Groepering van werkzaamheden', 'grouping_criterion purpose actor_role responsibility'), scope, interpretation]],
    ['event', [g('event', 'Gebeurtenis en aanleiding', 'event_type trigger_condition condition'), g('change', 'Toestand en tijd', 'before_state after_state occurrence_time detection_time legal_effects'), scope]],
    ['service', [g('service', 'Dienst en afnemer', 'value_to_consumer service_classification consumer provider actor_role'), g('access', 'Toegang en rechtsgevolgen', 'access_conditions channels fees legal_effects'), scope]],
    ['output', [g('result', 'Direct resultaat', 'result_character content format'), scope]],
    ['outcome', [g('effect', 'Beschreven effect', 'outcome result_character purpose change_description affected_scope effect_status'), scope, interpretation]],
    ['product', [g('offer', 'Aanbod en inhoud', 'content consumer provider result_character'), scope, interpretation]],
    ['contract', [g('agreement', 'Afspraak en partijen', 'agreement subject actor_role responsibility'), conditions, scope]],
    ['representation', [g('representation', 'Weergave en inhoud', 'content format subject'), scope]],
    ['driver', [g('purpose', 'Aanleiding en doel', 'purpose assertion'), scope, interpretation]],
    ['goal', [g('purpose', 'Doel en beoogd effect', 'purpose assertion outcome'), scope, interpretation]],
    ['requirement', [g('requirement', 'Eis en gerichtheid', 'assertion action norm_addressee actor_role modality'), conditions, scope, interpretation]],
    ['constraint', [g('constraint', 'Begrenzing en gerichtheid', 'assertion action norm_addressee modality'), conditions, scope, interpretation]],
    ['legal_norm', [g('norm', 'Norminhoud en gerichtheid', 'norm_addressee action modality norm_scope temporal_scope granularity'), conditions, scope]],
    ['rule', [g('rule', 'Regel en gerichtheid', 'assertion norm_addressee action modality'), conditions, scope]],
    ['architecture', [g('design', 'Ontwerpcontext', 'purpose assertion responsibility actor_role'), scope, interpretation]]
  ]);
  // Compatibility: preserve the previously visible, explicitly approved generic fields.
  const additional = g('additional', 'Overige vastgelegde kenmerken', 'purpose start_condition end_condition service_classification access_conditions conditions exceptions deadlines scope_note scope exclusions result_character effect_status change_description affected_scope working_definition legal_definition attributes object_boundary attribute_scope legal_effects fees channels');
  const enumMaps = new Map([
    ['mapping_status', new Map([['modelvoorstel', 'Modelvoorstel']])],
    ['compliance_status', new Map([['niet_getoetst', 'Niet getoetst']])],
    ['interpretation_status', new Map([['afgeleide_architectuurinterpretatie', 'Afgeleide architectuurinterpretatie']])],
    ['organizational_approval', new Map([['niet_vastgesteld', 'Niet vastgesteld']])],
    ['inference_basis', new Map([['expliciet', 'Expliciet'], ['impliciet', 'Impliciet'], ['ontwerpkeuze', 'Ontwerpkeuze']])],
    ['basis', new Map([['expliciet', 'Expliciet'], ['impliciet', 'Impliciet'], ['ontwerpkeuze', 'Ontwerpkeuze']])],
    ['layer', new Map([['analyse', 'Analyse'], ['architectuur', 'Architectuur']])]
  ]);
  const tabs = new Map([
    ['summary', 'Wat houdt dit element in? Lees de beschrijving, kenmerken en vastgelegde grenzen.'],
    ['relations', 'Hoe hangt dit element samen met andere elementen? Bekijk de vastgelegde verbindingen en hun richting; dit is niet automatisch een procesvolgorde.'],
    ['sources', 'Op welke bronnen berust de beschrijving? Bekijk de gekoppelde bronpassages en hun bronstatus.'],
    ['proof', 'Welke uitspraken zijn onderbouwd? Bekijk per uitspraak de bewijsbasis, status en eigen bronnen.'],
    ['models', 'In welke modellen komt dit element voor? Bekijk de bestaande modelviews; een model is geen aanvullende wetsbepaling.']
  ]);
  function groups(e) {
    if (!e || typeof e !== 'object') return [];
    if ((e.layer === 'analyse' && ['process', 'service'].includes(e.kind) && e.basis === 'impliciet') ||
        (e.kind === 'process' && e.basis === 'ontwerpkeuze' && ['analyse', 'architectuur'].includes(e.layer))) return [];
    const p = e.properties;
    if (!p || typeof p !== 'object' || Array.isArray(p)) return [];
    const coveredNorm = own(p, 'norm_structure') && !!p.norm_structure;
    const suppressed = new Set(['derivation_considerations', ...(e.kind === 'data_object' ? ['data_object'] : []), ...(coveredNorm ? ['conditions', 'exceptions', 'deadlines', 'scope_note'] : [])]);
    const seen = new Set();
    return [...(specs.has(e.kind) ? [...specs.get(e.kind), limits] : []), additional].map(group => ({
      id: group.id, title: group.title,
      keys: group.keys.filter(key => {
        if (!own(p, key) || suppressed.has(key) || seen.has(key)) return false;
        seen.add(key); return true;
      })
    })).filter(group => group.keys.length);
  }
  function objectPropertyTable(value, key, render) {
    // Presentation only: never infer datatype/required from a name or a state.
    if (!Array.isArray(value) || !value.length) return render(value, key);
    const fields = ['name', 'datatype', 'meaning', 'required'];
    const headers = ['Naam', 'Gegevenstype', 'Betekenis', 'Verplicht kenmerk'];
    const rows = value.map(item => {
      const row = key === 'states' && typeof item === 'string' ? { name: item } : item;
      if (!row || typeof row !== 'object' || Array.isArray(row)) return `<tr><td colspan="4">${render(item, key)}</td></tr>`;
      const cells = fields.map(field => `<td data-object-field="${field}">${render(own(row, field) ? row[field] : null, field)}</td>`).join('');
      // Preserve unexpected authored fields through the existing safe renderer.
      const extra = Object.fromEntries(Object.entries(row).filter(([field]) => !fields.includes(field)));
      return `<tr>${cells}</tr>` + (Object.keys(extra).length ? `<tr class="object-property-extra"><td colspan="4">${render(extra, key)}</td></tr>` : '');
    }).join('');
    const caption = key === 'states' ? 'Toestanden — uitsluitend vastgelegde velden' : 'Kenmerken van het bedrijfsobject';
    return `<div class="object-property-table-scroll" tabindex="0" role="region" aria-label="${caption}; horizontaal schuifbaar"><table class="object-property-table" data-object-table="${key === 'states' ? 'states' : 'attributes'}"><caption class="sr">${caption}</caption><thead><tr>${headers.map(label => `<th scope="col">${label}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div>`;
  }
  function deadlineTable(value, render) {
    if (value === null || value === undefined || (Array.isArray(value) && !value.length)) return render(value, 'deadlines');
    const fields = ['start_condition', 'duration', 'suspension', 'consequence', 'calendar_rule'];
    const headers = ['Aanleiding', 'Duur', 'Opschorting', 'Gevolg', 'Kalenderregel'];
    const rows = (Array.isArray(value) ? value : [value]).map(item => {
      // Legacy prose is retained intact; never parse or invent separate legal fields.
      if (!item || typeof item !== 'object' || Array.isArray(item)) return `<tr><td colspan="5">${render(item, 'deadlines')}</td></tr>`;
      const cells = fields.map(field => `<td data-deadline-field="${field}">${render(own(item, field) ? item[field] : null, field)}</td>`).join('');
      const extra = Object.fromEntries(Object.entries(item).filter(([field]) => !fields.includes(field)));
      return `<tr>${cells}</tr>` + (Object.keys(extra).length ? `<tr class="deadline-extra"><td colspan="5">${render(extra, 'deadlines')}</td></tr>` : '');
    }).join('');
    return `<div class="object-property-table-scroll deadline-table-scroll" tabindex="0" role="region" aria-label="Termijnen; horizontaal schuifbaar"><table class="object-property-table deadline-table"><caption class="sr">Vastgelegde termijnen van het bedrijfsproces</caption><thead><tr>${headers.map(label => `<th scope="col">${label}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div>`;
  }
  window.WetsElementReading = Object.freeze({
    profile(e) { const [question, help, icon] = profiles.get(window.WetsOperationsContext?.displayKind(e) || (e && e.kind)) || fallback; return { question, help, icon }; },
    basisText(basis) { return basisTexts.get(basis) || 'Bewijsbasis onbekend of niet vastgelegd: raadpleeg de uitspraken en bronnen; er wordt geen juridische status ingevuld.'; },
    groups, objectPropertyTable, deadlineTable,
    label(key) { return labels.get(key) || (typeof key === 'string' ? key.replace(/_/g, ' ') : 'Kenmerk'); },
    enumLabel(key, value) { return typeof value === 'string' ? enumMaps.get(key)?.get(value) || null : null; },
    tabHelp(tab, _e) { return tabs.get(tab) || 'Kies een tabblad om de vastgelegde inhoud, samenhang en onderbouwing te verkennen.'; }
  });
})();
