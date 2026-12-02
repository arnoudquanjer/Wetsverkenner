# Native analysecontract 4.0

Voor nieuwe analyses en revisies. Bestaande native 3.0 en gemigreerde 3.1 blijven
ongewijzigd leesbaar; geen automatische migratie of herinterpretatie. De vijf
bestandsnamen, canonieke soorten, claims, guardrails en R01–R16 blijven behouden.
De oorspronkelijke 3.0-specificatie staat in [CONTRACT.md](CONTRACT.md); onderstaande
verschillen en `v4-*.schema.json` bepalen de nieuwe schrijfroute.

## Scheiding van inhoud en representatie

`analyse.json`: één canonieke registratie van normen, actoren/rollen, processen,
handelingen, capabilities, informatie, begrippen, stromen, standaarden en beoordelingen.
Een modelleringsbehoefte geeft geen toestemming voor een nieuw wetselement.

`modellen.json`: zelfstandige modellen met `id`, `name`, `notation`,
`notation_version`, `purpose`, `elements`, `relations`, `decisions`, `issues`, `views`.
Er zijn aparte identiteiten voor modelrecord, canoniek record en viewnode.
Element-/relatie-/beslissings-/view-/issue-IDs zijn uniek binnen één model, niet
noodzakelijk tussen modellen. Verwijzen buiten de modelnaamruimte gebeurt expliciet.

### Modelelementen

Een model-element bevat `id`, `model_type`, `name`, `documentation`, `properties`,
`analysis_element_id` (ID of null), `analysis_refs`, `source_refs`, `decision_refs`.
`analysis_element_id` is een expliciet beoordeelde representatiebinding, geen
namenmatch of impliciete juridische identiteit. `analysis_refs` zijn broncontext,
geen toestemming om records samen te voegen. Een zelfstandig ApplicationComponent,
Node, Principle of BPMN-gateway kan zonder canonieke drager bestaan. Geen fictieve
actor, norm of assessment aanmaken alleen om een diagramnode te kunnen opslaan.

### Modelrelaties en omgekeerde mapping

Een modelrelatie bevat `id`, `model_type`, `name`, `source_id`, `target_id`,
`properties`, `analysis_relation_id` (ID of null), `mapping_direction`,
`analysis_refs`, `source_refs`, `decision_refs`.

- `independent`: geen canonieke relatiemapping; eigen modelbeslissingen verplicht.
- `same`: canonieke relatie bestaat; gekoppelde elementeindpunten komen in dezelfde richting overeen.
- `reversed`: dezelfde controle in omgekeerde richting. Bijvoorbeeld canoniek
  deel→geheel tegenover ArchiMate Composition geheel→deel.

Een omgekeerde mapping wijzigt de canonieke relatie niet. Eindpunttypen, betekenis
én keuze vragen afzonderlijke inhoudelijke beoordeling. `analysis_refs` alleen
bewijzen geen directe relatiemapping. Zelf-/terugkoppelingen in modellen zijn
mogelijk waar de gekozen semantiek dat toelaat; canonieke hiërarchieregels blijven gelden.

### Beslissingen en onzekerheid

Modelbeslissingen hebben het claimpatroon met exact `subject_id`, JSON Pointer,
`value`, bewijsbasis, bronnen, redenering, status, alternatieven/onzekerheid,
`premise_claim_ids` en `premise_decision_ids`. Zij verwijzen naar hun eigen
modelrecord, niet naar een canonieke schijndrager. Ze bevatten R14 en eventuele
andere toepasselijke R-regels. Premissen blijven acyclisch en binnen hun eigen
model, of verwijzen naar canonieke claims uit dezelfde bundel. Inhoudelijke
modelvelden krijgen eigen bewijsdekking; geometrie is geen juridische claim.

Onopgeloste modelbeslissingen hebben een eigen open modelissue. Een reviewed
bundel heeft geen ongereviewde modelbeslissingen of open modelissues en bevat
ook de relevante regelreviews. Technische validatie is geen menselijke accordering.

### Views en BPMN

Views bevatten `id`, `name`, `purpose`, `nodes`, `edges`. Een node verwijst naar
`model_element_id`, heeft `parent_node_id` (of null) en absolute `bounds` met
x/y/width/height. Een edge verwijst naar `model_relation_id`, eigen bron-/doelnode
en `waypoints` met minimaal twee punten. Herhaalde weergave van één model-element
maakt geen dubbele juridische of modelidentiteit.

Containment is acyclisch. ArchiMate-viewnesting is visuele groepering; een
inhoudelijke Composition/Aggregation-relatie vraagt een eigen modelrelatie. BPMN-pools/lanes, subprocessen, events en gateways zijn
zelfstandige modelinhoud. Sequence flow kruist geen pools; message flow vraagt
verschillende deelnemers. Boundary events verwijzen met `properties.attached_to`
naar een bestaande activiteit. Voorwaarden, timers, event-definities, taaksoorten,
berichtcontext en overige getypeerde informatie staan in `properties` met bewijs.
Dit is gegevensopslag, geen uitvoerbare code of automatisch afgeleid procespad.

De technische validator kent het projectprofiel ArchiMate 3.2 en BPMN 2.0 en
controleert onder meer identiteiten, bewijs, mappings, containment, floweindpunten
en poolgrenzen. Dat is geen volledige formele metamodel-/XML-/XSD-/enginevalidatie.
Andere notatieversies worden gericht afgewezen tot hun profiel is toegevoegd.
De app rendert een veilige JSON-preview; geen actieve XML/SVG of uitvoering van expressies.

## Bronnen één keer bewaren

Een brondocument houdt dezelfde herkomst, versie, bronstatus en SHA-256 als in
3.0, plus twee exclusieve opslagvelden:

- Portable bundel: `raw_base64` bevat originele bytes; `raw_ref` is null.
- Geregistreerde bundel: `raw_base64` is null; `raw_ref` bevat `sha256` en integer `bytes`.

Een hashref verwijst uitsluitend naar het vaste repositorypad
`blobs/sources/<eerste twee hashtekens>/<hash>.json`. De JSON-envelop is
`base64-source-v1` met hash, bytegrootte en data. Geen vrije paden, URL-fetches of
fallback naar een andere bronversie. Hash en grootte worden gecontroleerd.
Meerdere wetten/revisies mogen identieke bytes delen zonder hun verschillende
herkomst-/toepasselijkheidsmetadata samen te voegen.

Bronpassages, claims en canonieke inhoud worden niet in ieder model gekopieerd.
Een model gebruikt IDs en eigen noodzakelijke beslissingen. Combineer inhoudelijke
veldclaims alleen bij werkelijk gelijke basis, bronnen en redenering; geen
kunstmatige claim-per-letter of vaste aantallen als kwaliteitsmaat.

## Vaste beheerroute

1. Werk in een nieuwe eigen map met vier 4.0-payloads en nieuw revisie-ID.
2. Schrijf als laatste het manifest met `seal_bundle.py`; valideer structuur én
   doe de inhoudelijke reviews uit de skill. Draft mag open vragen houden.
3. `register_bundle.py register REPOSITORY BUNDEL` controleert de bundel, deelt
   bronbytes, schrijft compacte JSON en publiceert een onveranderlijke revisie.
   Een bestaande stand selecteert alleen met expliciet `--select-revision` de
   nieuwe revisie. Zelfde stand/revisie opnieuw schrijven wordt geweigerd.
4. `registry/catalogus.json` bewaart geselecteerde analyses én alle revisie-ingangen.
   Eerdere bundels en de legacy `catalogus.json` blijven intact. Registraties zijn
   vergrendeld; bronblobs en catalogus worden atomisch gepubliceerd. De service
   leest het register via een readonly directorymount, zonder Docker-herbouw per analyse.
5. `register_bundle.py export REPOSITORY --stand ID --revision REV --output NIEUW_PAD`
   maakt een zelfstandige bundel met inline bronbytes; gedeelde opslag is geen
   verplichte afhankelijkheid van een portable levering.

Bestandsnamen voor revisiemappen komen uit een hash van analyse/stand/revisie;
geen onveilige gebruikerspaden. Een mislukte registratie verandert de geselecteerde
catalogus niet; nieuw aangemaakte ongepubliceerde revisies worden teruggerold.
Reeds bestaande bronblobs en revisies worden nooit overschreven of automatisch gewist.
De opslagnormalisatie verandert JSON-opmaak en manifesthashes, geen inhoudelijke
waarden of oorspronkelijke bronbytes. De invoermanifesthash blijft in de ingang staan.

Een instructie-, kandidaat-, schema- of voorbeeldproef is geen echte wetsanalyse.
Dit contractonderhoud migreert geen bestaande analyses en genereert uitsluitend
JSON-gegevens wanneer later een analyse-/registratieopdracht wordt uitgevoerd.


## Dagelijks beheer

Voer deze opdrachten uit vanuit Wetsverkenner (of gebruik de gelijknamige scripts
in Wetsanalyse met `.` als repositorypad):

```sh
python3 -B scripts/register_bundle.py list ../Wetsanalyse
python3 -B scripts/register_bundle.py verify ../Wetsanalyse
python3 -B scripts/register_bundle.py select ../Wetsanalyse --stand STAND --revision REVISIE
python3 -B scripts/register_bundle.py export ../Wetsanalyse --stand STAND --revision REVISIE --output /nieuw/uitvoerpad
```

`verify` controleert alle revisie-inganghashes en valideert alle nieuwe 4.0-bundels.
Legacy-bundels worden apart gemeld; `--include-legacy` vraagt ook hun volledige
contractcontrole (kan langer duren). Selectie verandert uitsluitend de registerwijzer
met een tijdgestempelde selectiegebeurtenis. Bewaar in Git de nieuwe revisiemappen,
`registry/` en `blobs/` samen; een losse hashref zonder bronblob is geen volledige levering.
Er is geen automatische opruiming van oude revisies of ongebruikte blobs.

## Lokale bronintake

`extract_sources.py --metadata /pad/intake.json --output /nieuw/conceptpad` maakt
een draft-bronbundel met de vijf JSON-bestanden. Voorbeeld van intake-metadata:

```json
{"analysis_id":"ANA-eigen-id","stand_id":"wet-2027-01-01","revision":"r1","title":"Naam wet","reference_date":"2027-01-01","sources":[{"path":"/lokaal/officiele-toestand.xml","title":"Naam wet","bwb_id":"BWB-identificatie","official_url":"https://officiele-bron.example/versie","version_date":"2027-01-01","retrieved_at":"2026-12-02T10:00:00Z"}]}
```

Vervang voorbeeldwaarden door vastgestelde bronmetadata; de extractor bevestigt
deze niet zelfstandig. Oorspronkelijke bytes blijven exact behouden. Artikelen,
lid-/lijsttekst, bovenliggende koppen en niet-artikelmateriaal worden apart leesbaar.
Technische XML-metadata is geen juridische artikeltekst. DTD/entities worden geweigerd.
De bronstatus blijft `unconfirmed` en dekking `not_reviewed`; bronreview en juridische
afleiding volgen apart. Er worden geen internetbronnen stilzwijgend opgehaald.
