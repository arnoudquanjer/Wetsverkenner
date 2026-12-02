Nieuwe analyses gebruiken [native contract 4.0](CONTRACT4.md). Dit document blijft
de ongewijzigde betekenis van native 3.0 beschrijven. Migratie gebruikt 3.1.

# Wetsverkenner JSON-bundel 3.0

Bestaande analyses worden uitsluitend volgens het expliciete
[migratieprofiel 3.1](MIGRATIEPROFIEL.md) geïmporteerd. Dat profiel voegt gedeelde
opslag en behoud van oorspronkelijke bewijsvelden toe zonder nieuwe juridische
claims te genereren. De native 3.0-acceptatiecriteria hieronder blijven gelden
voor nieuw uitgevoerde analyses.

Dit nieuwe projectcontract integreert de eerdere losse registers. Het is geen
wijziging van de geïnstalleerde skills en geen automatische migratie van 2.x.
Een bundel is één zelfstandige analyse, stand en revisie in een nieuwe map.

## Vijf bestanden

| Bestand | Canonieke verantwoordelijkheid |
|---|---|
| `manifest.json` | Identiteit, titel, peildatum, aanmaakmoment, draft/reviewstatus en SHA-256 van de vier payloadbestanden. |
| `analyse.json` | Scope, elementen inclusief begrippen/gegevensstromen/beoordelingen, relaties, veldclaims, dekking, methodebeschikbaarheid, reviews, issues en herkomst. |
| `bronnen.json` | Brondocumenten met exacte oorspronkelijke bytes als base64, media type, hash, herkomst/versie/status; artikelen en exacte passages. |
| `documenten.json` | Leesbare uitleg in secties met tekst en gecontroleerde element-, claim- en bronverwijzingen. Geen zelfstandige juridische waarheid. |
| `modellen.json` | Views als expliciete nodes en edges met canonieke element-/relatieverwijzingen en claimverwijzingen voor de modelkeuze. Geen SVG/XML. |

Alle bestanden gebruiken `schema_version: "3.0"`, dezelfde `analysis_id`, `stand_id`
en `revision`. Ook lege documenten-/modelcollecties hebben een geldig bestand.
JSON Schema staat naast dit contract. De Python-validator ondersteunt uitsluitend
de gebruikte schemasubset en aanvullende domeincontroles, geen willekeurige schemas.
Hij gebruikt geen netwerk of extra Python-pakketten.

Schrijf payloads eerst. Maak het manifest als laatste met
`python3 -B scripts/seal_bundle.py <bundelmap> --metadata <metadata.json>`.
Metadata bevat de manifestvelden behalve `files`; bewaar het metadata-invoerbestand
buiten de bundel. Dit script weigert een bestaand manifest; een inhoudelijke
wijziging krijgt een nieuwe map/revisie. Het script voert daarna validatie uit.
Een mislukte controle laat het zojuist geschreven manifest niet achter.

`manifest.files` bevat vier vaste namen, geen absolute paden of externe URLs.
Geen recursieve zelfhash: het manifest hasht payloads; de repositorycommit bindt
de hele bundel. Een hash bewijst integriteit, geen herkomstauthenticiteit of
juridische juistheid. De bundelmap bevat uitsluitend deze vijf JSON-bestanden;
controle-uitvoer gaat naar stdout of een apart JSON-rapport buiten de bundel.

## Eén inhoudelijke registratie

Alle analyse-elementen hebben `id`, `kind`, `name`, `description`, `basis`,
`source_refs` en `properties`. De toegestane soorten staan in het analyseschema.
Begrippen zijn nu echt `concept`; hun kaders zijn `concept_scheme`. Een
`data_flow` heeft expliciete `sends`/`receives_flow`-relaties en `carries` voor de
inhoud. Geen apart gegevensstromenformaat per wet. Aanvullende beoordelingen zijn
`assessment` met onderwerp, vraag, uitkomst en grenzen in properties. BIV,
privacy-, proces- en capabilitybeoordelingen gebruiken datzelfde patroon.

Per toegepaste methode benoemen de afleidingsregels de benodigde inhoud. Er is
ruimte voor domeinvelden in `properties`; ieder niet-null inhoudelijk veld krijgt
een claim. De validator accepteert een claim op een object/array die alle
onderliggende waarden dekt; geef aparte claims waar bewijsbasis verschilt.
Vermijd onnodige duplicatie en claims voor iedere letter van een broncitaat.
Dat een claim een object afdekt bewijst niet dat ieder onderdeel inhoudelijk is
beoordeeld; dit blijft onderdeel van review G03/G04.

Minimale inhoud per relevant type (null met issue bij onbekend):

- `legal_norm`: modality, addressee, action, conditions, exceptions, deadline.
- `process`/`activity`: trigger, direct_result, conditions, exceptions, deadline.
- `capability`: result, organization_boundary, independence_reasoning.
- `business_object`: meaning, boundary, attributes, boundary_alternatives.
- `data_object`: processing_purpose, structure, boundary, business_object_mapping.
- `service`: offered_behavior, provider, consumer, result.
- `concept`: uri, preferred_label, definition, explanation, scope,
  literal_definition; koppeling aan kader via `groups_concept`.
- `concept_scheme`: uri, scope.
- `data_flow`: purpose, legal_basis, conditions, exceptions, deadline;
  bron/bestemming en gegevensinhoud via relaties, niet herhaalde ID-velden.
- `assessment`: question, conclusion, boundaries; onderwerp via `concerns`.
- `group`: grouping_type, scope; leden via `member_of`.
- `actor`/`role`: identity_scope; overige soorten krijgen relevante inhoud
  volgens R07–R12, zonder lege standaardeigenschappen te verzinnen.

Een `business_object_mapping` beschrijft de afbakeningsbeslissing; de daadwerkelijke
koppeling is `realizes`. Attributen zijn beschrijvingen binnen `properties`, geen
automatisch zelfstandige elementen. URI's blijven stabiel bij labelwijzigingen.

## Bewijs en verwijzingen

`source_refs` verwijst uitsluitend naar `bronnen.passages`. Een passage verwijst
naar één artikel, dat naar één brondocument verwijst. `excerpt` komt letterlijk
voor in de opgeslagen artikeltekst; interpretatie staat in claims, niet als
vervalst citaat. Behoud originele bronbytes en verifieer de extractie apart.

Claims verwijzen naar een element of relatie. `field` is een RFC 6901 JSON Pointer
relatief aan dat record; `value` komt type- en waardegetrouw overeen. Bewijs voor
een relatie omvat bron-ID, doel-ID, type en betekenis. Claims op administratieve
velden zoals ID zijn niet nodig. Basis op een element is de basis van de kern,
niet automatisch van alle eigenschappen.

Iedere claim heeft `rule_ids` en redenering. Expliciete en impliciete claims hebben
bronnen. Impliciete claims hebben minimaal één bestaande premisseclaim en een
concrete onzekerheids-/alternatievenafweging; de premissegraaf is acyclisch.
Zuivere ontwerpclaims mogen zonder bron, maar worden niet zo gebruikt om
wettelijke inhoud te omzeilen. Claims kunnen `concept`, `tekstgecontroleerd` of
`onopgelost` zijn. Onopgeloste inhoud is zichtbaar via issues, nooit een fictief feit.

Alle record-IDs zijn uniek binnen een bundel; modelnodes/edges hebben lokale IDs
binnen hun model. Geen externe ID-fallback. `part_of`, `specializes` en `broader`
zijn acyclisch. `part_of` en `specializes` verbinden hetzelfde kind.
Zelfrelaties zijn niet toegestaan in 3.0; een oude relatie tussen verschillende
instanties van één type vereist een expliciete gemigreerde representatie,
geen stilzwijgend verlies of automatische afwijzing van de oorspronkelijke inhoud.

De validator toetst technische referenties, claimdekking, relatievorm,
citaten, hashes en reviewregistratie. Hij bewijst geen geschikte objectgrens,
juiste juridische betekenis, complete extractie, actuele geldigheid, formele
ArchiMate/BPMN-conformiteit of menselijke accordering.

## Dekking, reviews en migratie

`scope.article_ids` is de exacte onderzoeksselectie, niet noodzakelijk alle
opgeslagen artikelen. Elk geselecteerd artikel heeft precies één dekkingsrecord.
Een methode heeft een expliciete beschikbaarheidsstatus; alleen een lege lijst
is onvoldoende. `reviewed_no_findings` betekent aantoonbaar onderzocht leeg.

Reviews benoemen G01–G12 en gebruikte R-regels met reviewer, soort, moment en
concrete bevinding. `reviewed` in het manifest vereist geslaagde/niet-toepasselijke
reviewregistraties, geen onopgeloste claims of open issues en tekstgecontroleerde
inhoudelijke claims. Een geregistreerde agentreview blijft een agentreview.
Dit is een inhoudelijk beoordeelde beperkte selectie, geen 'volledige geldende wet'.

Migratie is uitsluitend op opdracht en schrijft een nieuwe 3.1-migratiebundel. Selecteer
de echte geregistreerde werkstand; directe 2.x-bestanden kunnen leeg zijn.
Inventariseer ook aanvullende registers, Markdown, bronbestanden, modellen,
bindingshashes en vergelijkingen. Bewaar originele bestanden als bronpayloads
met media type, herkomst en hash; breng inhoud over naar canonieke records.
Leg iedere ID-/URI-/typeomzetting en ieder niet overgenomen onderdeel vast in
`lineage`, assessments en issues. Claim geen verliesvrije migratie zolang er
ontbrekende of ongecontroleerde onderdelen zijn. De actuele beheer-, bronintake- en applicatieroutes staan bij contract 4.0;
deze hulpmiddelen wijzigen een bestaande bundel niet automatisch.
