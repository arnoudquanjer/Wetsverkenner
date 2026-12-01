# Verliesbehoudende migratie: contract 3.1 / legacy-preserving-v1

Contract 3.0 beschrijft nieuwe analyses. Bestaande 2.x-analyses hebben andere
bewijsvelden en missen soms premisseverwijzingen of afleidingsregel-IDs. Profiel
3.1 bewaart die uitspraken zonder nieuwe bewijsvoering of review te verzinnen.
Gemigreerde bundels hebben daarom expliciet status `draft` en profiel
`legacy-preserving-v1`. Dit is geen nieuwe juridische accordering of volledige
native-3.0-conformiteit. De validator voor nieuwe 3.0-analyses blijft ongewijzigd.

## Selectie

Per wet wordt uitsluitend de expliciet gekozen, geregistreerde werkstand met de
gekozen peildatum opgenomen. `selectie.json` benoemt de zeven wetten: Jeugdwet
2027-01-01, Wet op de lijkbezorging 2026-01-01 en de vijf overige sociaal-domeinwetten
2026-07-01. Oudere versies, lege dossierbasissen en de overkoepelende context
worden niet gemigreerd. Er wordt nooit automatisch op bestandsdatum geselecteerd.

## Eén registratie van gedeelde gegevens

Iedere analysestand heeft vijf logische ingangen: `manifest.json`, `analyse.json`,
`bronnen.json`, `documenten.json` en `modellen.json`. Het manifest hasht de vier
payloads. De ingangen verwijzen naar begrensde JSON-recordcollecties in `objects/`.
Gedeelde teksten, veldsets, bronverzamelingen en andere waarden staan één keer in
`pool/`; verwijzingen gebruiken inhoudshashes. Gelijke namen of vergelijkbare
betekenis zijn nooit voldoende om verschillende gegevens samen te voegen.

Bewijsclaims zijn compacter opgeslagen als ID, onderwerp, veld, waarde en een
verwijzing naar gedeelde bewijscontext. Die context bewaart basis, bronrefs,
redenering, status, onzekerheid en alternatieve lezing. Alle oorspronkelijke IDs,
claimonderwerpen en veldwaarden blijven terugleesbaar. Gelijke bewijscontext is
geen bewijs dat twee verschillende uitspraken dezelfde betekenis hebben.

De technische JSON-pool gebruikt ondubbelzinnige tokens:

- `{"r":"<24 hex>"}` verwijst naar een gepoolde waarde; de index bevat de volledige
  SHA-256 en het JSON-pakketpad.
- `{"o":["<veldset-id>", ...waarden]}` is een object met een gedeelde, gesorteerde
  lijst veldnamen; JSON-objectvolgorde is geen inhoudelijke betekenis.
- `{"c":[id, subject_id, field, value, evidence, extras]}` is een bestaande claim.
- `{"s":[...tekstdelen]}` is een lange tekst. Tekstdelen worden exact samengevoegd.
- Arrays en overige primitieve waarden houden hun eigen JSON-type en volgorde.

Pakketten en indexdelen mogen aanvullend lossless worden verpakt als
`gzip-base64-json-v1` met oorspronkelijke SHA-256, ongecomprimeerde grootte en
payload. De lezer begrenst decompressie, controleert de hash en levert dezelfde
waarden terug. Ook deze fysieke bestanden zijn uitsluitend JSON. Deze verpakking
verandert geen claim of bronstatus; bronbestandsopmaak wordt alleen behouden waar
die tot de broninhoud behoort, niet bij genormaliseerde JSON-inspringing.

`json_pool.py` verzorgt codering en teruglezen. Bij een verkorte hashbotsing stopt
het script; de volledige inhoudshash wordt gecontroleerd. De toekomstige app
hoeft de fysieke opslag niet zelf te interpreteren: `migration_store.Reader`
levert de oorspronkelijke logische records en tekst terug.

## Inhoud per ingang

`analyse.json` bewaart alle oorspronkelijke canonieke collecties en scope,
begrippen/kaders en de inventaris van aanvullende registers. `bronnen.json`
bewaart passages, documentselectie en gekoppelde bronbestanden. Een bestaande
parafrase wordt geen nieuw citaat. `documenten.json` bewaart unieke notitietekst en
de bestandsinventaris. `modellen.json` bewaart bestaande modelregisters met hun
IDs, elementen, relaties, views en beslissingen.

JSON-bestanden worden semantisch behouden: inspringing en objectveldvolgorde
worden niet gekopieerd. Bron- en notitieteksten blijven exact behouden. Voor
niet-UTF-8-bronnen gebruikt de opslag lossless gzip/base64 in uitsluitend
JSON-pakketten onder `archive/`. Geen uitvoerbestand is een oude Markdown-,
SVG-, XML- of binaire kopie.

## Weggelaten herhaling

De migratie volgt geen `Invoer/`, `Tijdelijk/`, `Historie/` of `Controle/` binnen
exportmappen: deze bevatten herhaalde bronkopieën, oude revisies en bouwcontroles.
Oude native diagramrenders (SVG, ArchiMate, BPMN en XML onder Modellen), runtimecode,
logs, spreadsheet-/ZIP-uitvoer en Finder-/Python-caches zijn geen nieuwe
analyse-inhoud. `Vergelijkingsbasis.json` is een afgeleide veldhashindex voor oude
vergelijkingsruns en wordt niet naar de nieuwe leeslaag gekopieerd. Verplichte
brondocumenten worden wel altijd uit exact de geselecteerde stand opgenomen.
De concrete weggelaten paden staan in `migratie-diagnostiek.json`.

Alleen exact herhaalde waarden worden gedeeld. Unieke bron-/bewijsteksten en
verschillende modelregistraties blijven behouden. Exportmappings mogen verwijzen
naar gedeelde bestaande records, in plaats van hun inhoud telkens te dupliceren.
De oorspronkelijke vault en zijn exportbestanden blijven ongewijzigd beschikbaar.

## Behoudscontrole

Alleen het eigen `Begrippen/begrippen.json` en de eigen `Modellen/` vormen primaire
leeslagen. Eventueel behouden revisieregisters zijn uitsluitend bronarchief en
verschijnen niet als extra actuele begrippen of als afzonderlijke analysestanden.

De migrator legt de oorspronkelijke bestandshashes en groottes vast. De controle
leest die oorspronkelijke bestanden opnieuw: iedere meegenomen bron moet nog
exact dezelfde bytes hebben. De genormaliseerde JSON wordt met onafhankelijk door
Python's standaard-JSON-parser ingelezen originelen vergeleken, inclusief alle
veldwaarden, IDs en lijstvolgorden. Voor canonieke collecties, begrippen en modellen
worden ook de eigen logische recordcollecties gecontroleerd. Tekst-/bronbestanden
worden gereconstrueerd en op hun oorspronkelijke hash gecontroleerd.

Dit bewijst behoud van de geselecteerde inhoud en het bestaande bewijs, geen
nieuwe juridische juistheid, volledigheid, actualiteit of menselijke review.
Bestaande lacunes blijven zichtbaar. Een repository bevat gedeelde opslag; iedere
stand blijft logisch geïsoleerd en leent geen ontbrekende gegevens uit een andere
stand.
