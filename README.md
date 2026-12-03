# Wetsverkenner

Aanvullende gebeurtenisbeoordelingen kunnen via een expliciete publicatiebinding
in Wetsanalyse worden getoond bij de oorspronkelijke analyse. Het profiel
`event-assessment-binding-v1` verwijst naar de exacte oorspronkelijke manifest-
en analysehash en naar één geregistreerde native 4.0-beoordelingsrevisie. De
classificaties blijven in die beoordelingsbundel; de app slaat geen analysegegevens
op. Alle oorspronkelijke claims, de eigen reviewclaims en open aandachtspunten
blijven afzonderlijk leesbaar. De bestaande procesfilters blijven gelden.

Een lokale, alleen-lezen applicatie voor wetsanalyses. De interface leest via HTTP
uit de afzonderlijke [Wetsanalyse-service](https://github.com/arnoudquanjer/Wetsanalyse).
De oorspronkelijke skills en uitgevoerde Obsidian-analyses blijven ongewijzigd.

## Lokaal starten

Vereist: Docker Desktop met Compose en de aparte Wetsanalyse-repository naast deze
repository. Start eerst de gegevensservice en daarna de verkenner:

```sh
docker compose -f ../Wetsanalyse/compose.yaml up -d --build
docker compose up -d --build
```

Open [Wetsverkenner](http://localhost:8082). De gegevensservice blijft afzonderlijk
bereikbaar op [poort 8083](http://localhost:8083/health). Beide containers delen
uitsluitend het Docker-netwerk `wetsanalyse_default`. De verkenner heeft geen
data- of vaultmounts; zijn image bevat alleen `app/`. Beide poorten zijn gebonden
aan 127.0.0.1. Stop de verkenner met `docker compose down`; dit stopt Wetsanalyse
niet.

Zonder Docker: `PORT=8082 WETSANALYSE_URL=http://localhost:8083 python3 -B app/server.py`.
Er zijn geen Python- of JavaScript-pakketten nodig buiten de standaardbibliotheek.

## Applicatie

- Zeven geselecteerde analysestanden met peildatum, revisie en conceptstatus.
- Een vraaggericht startscherm in de opzet van de oorspronkelijke Wetsverkenner,
  met horizontale navigatie, lichte leesvlakken en perspectiefkeuze.
- Zes inhoudelijke ingangen: Diensten en Procesresultaten, Bedrijfsvoering,
  Actoren en Rollen, Informatievoorziening, Beleidsdoelstellingen en Normenkader.
- Aanvullende leesroutes voor alle elementen, begrippen, relaties, bronnen,
  documenten, modellen, aandachtspunten, dekking en bewijsclaims.
- Centrale selectie op broninstrumenten, actoren/rollen en organisatie- en
  bestuurscontexten, plus bestaande elementbronbasis. Binnen een dimensie geldt
  OF; dimensies worden met EN gecombineerd. Alles en Geen zijn verschillende keuzes.
- Eigen organisatiecontext en optionele beoordeelde ketencontext volgen de
  oorspronkelijke begrensde navigatie en expliciete stopregels. Ze stellen geen
  nieuwe verantwoordelijkheid vast. De gebruikte herkomst staat in
  [filter-reader-origin.json](contracts/filter-reader-origin.json).
- De zeven oude standaardselecties zijn exact op analyse-ID en stand-ID gebonden;
  hun configuratie staat uitsluitend in Wetsanalyse. URL-keuzes bevatten stand,
  revisie en filterversie. Onbekende IDs blijven behouden; er is geen vervangende
  selectie of historische standalias.
- Zoeken binnen de gekozen leesroute, filteren op elementsoort en paginering.
- Detailvensters met eigenschappen, bestaande afleidingsverantwoording,
  onzekerheden, bronpassages en expliciete relaties via IDs.
- Visuele selectie van expliciete relaties en bestaande modelregistraties
  (maximaal 24 elementen; geen nieuwe juridische relaties of formele modelvalidatie).
- JSON-download van een registratie of de huidige selectiepagina, inclusief stand
  en revisie. Een selectiedownload is geen volledige analyse-export.
- Responsieve interface, toetsenbordbediening en veilige tekstweergave.

De grote gedeelde JSON-index en standgebonden filterindex worden bij het eerste
inhoudelijke verzoek geladen; dat kan ongeveer een minuut duren. Zoeken in grote bewijsclaimcollecties kan
langer duren. De service houdt maximaal zes veelgebruikte leescollecties en twee filtergrafen
in een herbouwbare geheugencache; de analysebestanden blijven onveranderd.
Modelpreviews zijn begrensde leesweergaven. AMEFF/BPMN-XML-export, juridische
bewerking en vergelijking met niet-geselecteerde historische standen zijn geen
onderdeel van deze versie.

## Servicecontract

De verkenner gebruikt uitsluitend GET-verzoeken via zijn vaste same-origin proxy.
`WETSANALYSE_URL` bepaalt de serververbinding; bezoekers kunnen geen andere
upstream kiezen. Een onbereikbare service geeft een foutmelding en een nieuwe
laadpoging, zonder terugval op lokale analysekopieën.

De Wetsanalyse-API biedt `/api/analyses`, `/health` en
`/api/analyses/{stand_id}/{collection}`. Collecties accepteren `offset`, `limit`
(1–100), `q`, `kind`, `kinds` (kommalijst), `basis`, `id` en `subject` (expliciet relatie-eindpunt/claimonderwerp).
`filter-options` levert de eigen instrumenten, actoren/rollen, beoordeelde
organisatiecontexten, bronlinks, navigatiegrenzen en standaardkeuzes. Het optionele
queryargument `selection` bevat JSON met schema_version 1.0, stand_id, revision,
context_reach (direct/context) en instruments/actors/contexts, elk met mode
(all/selected) en ids. Verkeerde stand, revisie of versie wordt afgewezen vóór
het opbouwen van een filterindex.

`summary` levert brongetrouwe aantallen per canonieke soort en bronbasis binnen
de selectie. Modeltypen worden niet tot canonieke soorten hernoemd; handelingen
verschijnen niet als bedrijfsprocessen. `manifest` levert de standmetadata; `models?id=...` levert de bestaande
elementen/relaties/views van dat model. Alle vier payloadhashes en identiteiten
worden per verzoek gecontroleerd. De service leest native contract 4.0, het eerdere 3.0 en migratieprofiel 3.1.
Nieuwe 4.0-revisies worden via het register zichtbaar zonder Docker-herbouw.
Herstart alleen bij wijzigingen aan de bestaande gedeelde legacy-pool.

De gezaghebbende servicecode en Docker-inrichting staan in Wetsanalyse. Kopieën
van migratie-/leeshulpmiddelen in `scripts/` ondersteunen de projectskills en
tests; de verkennercontainer voert ze niet uit.

## Ontwikkeling en publicatie

`python3 -B -m unittest discover -s tests -v`, `node --check app/static/app.js`,
`node --check app/static/selection.js` en `node tests/test_filter_url.cjs`.
Live: `python3 -B scripts/check_central_filters.py`.
GitHub Actions voert de Python-tests, JavaScript-syntaxcontrole en Docker-build
uit bij een push of pull request. Een GitHub-push bouwt niet automatisch een
container op je Mac; lokale updates verlopen met `git pull --ff-only` gevolgd door
`docker compose up -d --build`.


## Projectskills

| Skill | Gebruik |
|---|---|
| [wetsanalyse-json](skills/wetsanalyse-json/SKILL.md) | Brongebonden juridische analyse, inclusief begrippen, processen, capabilities, objecten, gegevensstromen en beoordelingen. |
| [taken-uit-wetsteksten-json](skills/taken-uit-wetsteksten-json/SKILL.md) | Gerichte taak- en subtaakafleiding met dezelfde registratie. |
| [wetten-nl-artikelen-json](skills/wetten-nl-artikelen-json/SKILL.md) | Lokale XML-bronintake met oorspronkelijke bytes, artikelen en documentcontext. |
| [wetsverkenner-json](skills/wetsverkenner-json/SKILL.md) | Alleen-lezen validatie en ontsluiting van bundels; geen juridische afleiding. |

`AGENTS.md` routeert projectwerk naar deze bestanden. De mappen staan bewust in
`skills/`; ze zijn niet globaal geïnstalleerd en wijzigen de oorspronkelijke
skillregistratie niet. Een concrete opdracht kan naar het betreffende `SKILL.md`
verwijzen. Herkomst en hashes van de vier oorspronkelijke ingangen staan in
[herkomst.json](contracts/herkomst.json).

## Inhoudelijke afspraken

- [Guardrails G01–G12](skills/wetsanalyse-json/references/guardrails.md): grenzen,
  acceptatiecriteria en eerlijke reviewstatus.
- [Afleidingsregels R01–R16](skills/wetsanalyse-json/references/afleidingsregels.md):
  inhoudelijke criteria per analysemethode.
- [Contract 4.0](contracts/CONTRACT4.md): vijf JSON-bestanden, zelfstandige modellen,
  expliciet bronbewijs en onveranderbare revisies. [3.0](contracts/CONTRACT.md) blijft leesbaar.

Per analyse/stand/revisie bevat een zelfstandige map `manifest.json`,
`analyse.json`, `bronnen.json`, `documenten.json` en `modellen.json`. Begrippen,
gegevensstromen en beoordelingen horen nu bij de elementen in `analyse.json`.
Bronbytes staan eenmaal in gedeelde JSON-blobs; portable bundels bevatten ze inline.
Tekst, artikelstructuur en herkomst blijven apart leesbaar.
Diagrammen worden uitsluitend door de applicatie uit bestaande JSON opgebouwd. Analyseopdrachten
maken geen Markdown, YAML, Turtle, SVG of XML-uitvoer. De Markdownbestanden in
dit project zijn skill- en ontwikkelinstructies.

## Controleren

Alleen Python 3.9+ en de standaardbibliotheek zijn nodig:

```sh
python3 -B scripts/validate_bundle.py tests/fixtures/fictieve-regeling
python3 -B -m unittest discover -s tests -v
```

De voorbeeldbundel is fictief en heeft status `draft`. Hij is geen wetsanalyse.
Een controle schrijft niets naar de bundel en geeft een JSON-resultaat en exitcode.

Nieuwe bundel afronden nadat de vier payloads zijn geschreven:

```sh
python3 -B scripts/seal_bundle.py /absoluut/pad/naar/nieuwe-revisie \
  --metadata /absoluut/pad/buiten-de-bundel/metadata.json
```

De metadata heeft de manifestvelden behalve `files`; zie het manifest van de
fixture. Het script vult hashes in, weigert een bestaand manifest en controleert
de bundel. Het werkt geen bestaande revisie bij en repareert geen brongegevens.

Contract 3.0 is nog niet leesbaar door de oude Wetsverkenner. Voor de gevraagde
migratie zijn `migrate_legacy.py`, een gedeelde JSON-pool en een onafhankelijke
behoudscontrole toegevoegd. Het expliciete [migratieprofiel 3.1](contracts/MIGRATIEPROFIEL.md)
bewaart oudere bewijsvelden en de gekozen peildatumstand zonder nieuwe juridische
claims te verzinnen. De aparte lokale repository staat in de naastliggende map
`../Wetsanalyse/` en heeft een eigen Docker-gegevensservice. Analysegegevens worden
niet in de Wetsverkenner-image opgenomen. De vervangende verkennerapplicatie leest uitsluitend deze gegevensservice.
Schema-/referentiecontrole bewijst geen juridische juistheid, volledigheid,
actualiteit, volledige bronextractie of menselijke accordering.


## Bereik van de centrale selectie

Elementen en samenvatting gebruiken dezelfde geselecteerde IDs. Relaties vereisen
twee zichtbare eindpunten; claims volgen hun geselecteerde element of relatie.
Bronpassages volgen de instrumentselectie. Begrippen volgen hun eigen bronrefs en
bestaande concept-elementkoppelingen; ontbreken zulke koppelingen, dan worden ze
niet op naam aan een context toegevoegd. Modellen, originele documenten en
analysebrede aandachtspunten/dekking blijven volledig en worden als zodanig gelabeld.
Oorspronkelijke details worden op ID geopend en behouden ook bewijs buiten de
huidige selectie. Downloads leggen de toegepaste selectie vast.

De nieuwe leeslaag hergebruikt de oorspronkelijke organization_context.py en
organization_limits.py byte-identiek. Actorselectie volgt de oorspronkelijke
begrensde tweestapsnavigatie. Instrumentkoppelingen gebruiken eigen bronrefs,
bewijsclaims en uitsluitend de bestaande eenstapsnormgrondslag. Bestaande
ArchiMate-representaties worden alleen via de oude expliciete identiteitsregels
in de navigatie betrokken; canonieke soorten en juridische relaties wijzigen niet.
De bewijsveldprojectie controleert pool-/objecthashes en leest alleen benodigde
claimvelden; volledige claimwaarden worden daarvoor niet uitgevouwen.


## Gegevensstromen en uitwisselstandaarden

De leesroutes **Gegevensstromen** en **Uitwisselstandaarden** lezen via Wetsanalyse
de bestaande rapporten uit het JSON-archief van de gekozen stand. Er worden geen
nieuwe juridische conclusies of standaardtoepasselijkheden afgeleid. Kaarten,
leesdiagrammen, rapportonderdelen en detailvensters behouden voorwaarden,
onzekerheden, veldbewijs, modelmatches en bronverwijzingen. Een leesdiagram toont
afzonderlijke geregistreerde uitwisselingen, geen procesvolgorde.

De expliciete profielen markdown-v1, native-json-v1, scope-json-v1 en register-json-v1
gebruiken de overgenomen oorspronkelijke lezers. De Wetsanalyse-service bewaart
eventuele aanvullende publicatiekeuzes in `scripts/flow_publications.json`; deze
bevatten exacte stand-/analyse-identiteiten. Er is geen detectie op bestandsnaam of
automatische keuze van een andere analyse. Analysebundels blijven ongewijzigd.

Centrale bron-, actor- en contextfilters gebruiken eigen bewijs en bestaande
expliciete modelkoppelingen. Technische bronregistraties en het volledige originele
rapport zijn afzonderlijk en ongefilterd leesbaar. Een technisch document is geen
juridisch verplichtingsbewijs. Ontbrekende standaardregistraties betekenen niet
dat er geen standaard bestaat.

Alle zeven geselecteerde standen hebben een geaccepteerd rapport. Wmo bevat vijf
standaardregistraties; SUWI bevat 243 stromen en acht standaarden. Het SUWI-rapport
bewaart een oudere volledige analysehash. Een afzonderlijk, hashgebonden bewijs in
de Wetsanalyse-map `publications/suwi-2026-07-01` valideert de koppeling aan de
huidige geselecteerde stand: scope, alle 1.601 bronrecords en alle 375 gebruikte
normen, processen en modeldoelen zijn exact gelijk aan een bewaarde export.
De oorspronkelijke cd1a-analysebytes zijn niet teruggevonden; volledige gelijkheid
met die eerdere versie wordt niet geclaimd. Latere wijzigingen in capabilities en
dataobjecten veranderen de volledige analysehash. De herbinding wijzigt geen analyse,
rapportveld, modelmatch, juridische status of bronbewijs. De interface toont de
herkomst en grenzen. Iedere gewijzigde afhankelijkheid of identiteit blokkeert de
koppeling opnieuw. Het oude blokkaderapport in `checks` blijft historisch bewijs.

Migratieprofiel 3.1 bewaart JSON-waarden en de geregistreerde oorspronkelijke
SHA/omvang, maar niet de oorspronkelijke witruimte of sleutelvolgorde. De
archiefadapter controleert gepoolde inhoud en gebruikt expliciet de geregistreerde
oorspronkelijke identiteit. Hij claimt geen herberekening van ontbrekende
oorspronkelijke JSON-opmaakbytes. Tekst en binaire bronbytes worden wel exact
gereconstrueerd en gecontroleerd. Zie `contracts/flow-reader-origin.json` en
`checks/original-flow-reader-gates.json`. Presentatievelden met geserialiseerde
JSON kunnen een andere sleutelvolgorde tonen; alle inhoudelijke waarden blijven
gelijk. De leeslaag maakt geen actieve bron-SVG beschikbaar.


## Detailschermen

De detaillezer volgt de oorspronkelijke Wetsverkenner: een breed zijpaneel met
Vorige, onderdelen, soort en bewijsbasis, leeswijzer en de tabbladen Overzicht,
Relaties, Bronnen en Modellen. Proces- en dienstkenmerken, wettelijke toelichting,
afleiding, normstructuur, objectkenmerken, termijnen en bewijsuitspraken staan in
leeskaarten en tabellen. De oorspronkelijke `element-reading.js` is ongewijzigd
overgenomen; de herkomst staat in `contracts/detail-reader-origin.json`.

Doorklikken bewaart het vorige detail, tabblad en de scrollpositie. Detail-ID en
tabblad staan in de URL binnen de geselecteerde analysestand. Bronnen tonen wet,
artikel, lid, het exacte citaat en de eigen bronstatus. Rapportdetails gebruiken
de oorspronkelijke indeling voor gegevensstromen en uitwisselstandaarden, met
een berichtentabel, modelkoppelingen, bronbewijs en onzekerheden.

De aparte `details`-route leest uitsluitend exacte IDs en bestaande relaties.
Volledige claims en modelbeslissingen worden op de eigen subject-ID opgehaald;
bronrecords volgen hun expliciete bronrefs. De lezer controleert collectie- en
poolhashes en vouwt andere claimwaarden niet uit. Modellen volgen de bestaande
gecontroleerde representatie-identiteiten. Details behouden ook bewijs buiten
de centrale selectie en wijzigen geen analysegegevens.

Modelviews lezen de aparte, hashgebonden JSON-publicatie van Wetsanalyse. De
weergave behoudt de oorspronkelijke posities, teksten, routes en relatietekens.
ArchiMate gebruikt rechthoeken met herkenbare typesymbolen; BPMN behoudt zijn
originele events, taken, gateways, pools, lanes en stroomtekens. Types volgen
uitsluitend de bestaande modelregistratie. De symbolen zijn gecontroleerd aan de
hand van de Archi 5.11-notatie en de [ArchiMate-uitleg van The Open Group](https://archimate-community.pages.opengroup.org/workgroups/archimate-101/).
De diagrammen zijn te vergroten, te verschuiven en via geregistreerde IDs te
openen. Modelviews hebben hun eigen volledige scope, los van centrale filters.
De oorspronkelijke bestanden worden niet als actieve SVG/XML ingeladen; een
begrensde JSON-tekenboom wordt met veilige DOM-elementen weergegeven.

Voor SUWI zijn 243 bestaande ArchiMate-exportviews apart gepubliceerd. Het
model.json bevat zelf geen views; de presentatie gebruikt daarom de expliciet
gecontroleerde exportbinding aan dezelfde analysestand. Oudere viewregisters
met afwijkende analysehash worden niet automatisch gekoppeld.

Bij het laden van bron-, actor- en bestuurscontextregistraties toont de app een
percentage en voortgangsbalk. De service meldt afgeronde indexdelen en laadfasen;
het percentage is geen tijdschatting. De statusroute gebruikt een afzonderlijke
kleine lock, zodat voortgang zichtbaar blijft tijdens de dure gegevensinlezing.
De app toont pas 100% wanneer registratieopties én manifest zijn ontvangen.


## Nieuwe analyses beheren

Nieuwe analyses schrijven **4.0**. De vaste route staat in [CONTRACT4.md](contracts/CONTRACT4.md):
bronintake → analyse/review → sealen → valideren → registreren. Alle gegevens staan
in de aparte Wetsanalyse-repository; de applicatie houdt uitsluitend een leesverbinding.

```sh
python3 -B scripts/register_bundle.py list ../Wetsanalyse
python3 -B scripts/register_bundle.py register ../Wetsanalyse /absoluut/pad/naar/nieuwe-bundel
python3 -B scripts/register_bundle.py verify ../Wetsanalyse
```

Een volgende revisie vraagt expliciet `--select-revision`; bestaande revisies worden
nooit overschreven. `select` kiest een bewaarde revisie, `export` levert een zelfstandige
JSON-bundel. Identieke oorspronkelijke bronbytes worden één keer opgeslagen; juridische
claims, herkomstmetadata en onzekerheden behouden hun eigen identiteit. Publicatie in Git
is een afzonderlijke beheerhandeling. Bestaande analyses worden niet automatisch gemigreerd.

De [dekkingsvergelijking](skills/wetsanalyse-json/references/dekking.md) beschrijft de
uitgebreide analysecriteria en resterende formele grenzen. De inventariscontrole
`python3 -B scripts/check_skill_coverage.py` controleert verwijzingen en broninventaris,
geen juridische volledigheid. Een fictieve model-/beheerproef staat in
[contract4-review.json](checks/contract4-review.json).


## Externe aanleidingen

Onder **Bedrijfsvoering → Externe aanleidingen** leest de applicatie de bestaande
`reading_models` uit de metadata van de geselecteerde gemigreerde analyse.
`GET /api/analyses/{stand_id}/reading-models` levert de gecontroleerde clusters,
onderwerpen, gebeurtenisbeoordeling, eigen werkrecords, triggerrelaties en claims.
De leeslaag controleert het oorspronkelijke versie-1.0-profiel, de analyse en
peildatum, exacte claimwaarden, bronnen, relatierichting en volledige expliciete
dekking. Ongeldige koppelingen blokkeren. Bij ontbrekende leesmodelregistratie gebruikt de
service de begrensde canonieke leesroute hieronder, zonder een nieuw analysemodel
als bestaande registratie voor te stellen.

De centrale selectie werkt op de eigen gekoppelde processen/handelingen, met EN
op hetzelfde werkrecord tussen de dimensies. Gebeurtenissen en kennisblokken
leveren geen actor- of organisatiebetrokkenheid op. Het volledige gekozen model,
ook buiten de filters, behoudt zijn bronbewijs en krijgt zo nodig een contextmelding.
Interne resultaten, tijdsignalen en onopgeloste beoordelingen blijven zichtbaar in
de volledige gebeurtenisverantwoording, zonder nieuwe externe aanleidingen af te leiden.
Onderwerplinks openen de bestaande kennisblokken, routeonderdelen en terugverwijzingen.
De diagrammen zijn leesmodellen, geen nieuwe BPMN- of ArchiMate-modellen.

Er worden geen analysebestanden aangepast of naar de verkenner-image gekopieerd.
De zelfstandige projectkopie `scripts/reading_models.py` en het schema zijn afgeleid
van de oorspronkelijke leesmodelcontroles; de service heeft geen runtimeverbinding
met de Obsidian-vault of de oorspronkelijke skills.


Ook analyses zonder `reading_models` worden ondersteund (native 3.0/4.0 en
migratieprofiel 3.1). `event_navigation.py` projecteert uitsluitend bestaande
`event → triggers → process/activity` en `process/activity → member_of → group`.
Er is geen transitieve graafsluiting, namenmatch of groepslidmaatschap via kennis
of gebeurtenissen. De eigen canonieke records, claims en aandachtspunten blijven
beschikbaar; de presentatie gebruikt aparte IDs en wordt niet naar de bundel
teruggeschreven. Groepen blijven leesgroepen, geen nieuw afgeleide onderwerpen.

Alleen expliciete, door eigen claims gedekte classificatievelden worden als
extern getoond: `event_type: "externe aanleiding"`,
`event_kind: "externe_bekendmaking"` of het eigen `classification`-profiel.
Ontbrekende of tegenstrijdige externe classificatie verschijnt apart onder
**Nog niet extern beoordeeld**. Interne resultaten en tijdsignalen blijven in de
verantwoording. Ontbrekend of onopgelost bewijs wordt niet als geldige koppeling
gepresenteerd; er worden geen aanvullende juridische classificaties afgeleid.
