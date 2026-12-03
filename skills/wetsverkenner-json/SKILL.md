---
name: wetsverkenner-json
description: Valideer en ontsluit zelfstandige JSON-analysebundels voor de nieuwe Wetsverkenner-applicatie. Gebruik voor de gegevensinvoer en leeslaag, zonder nieuwe juridische afleiding.
---

# JSON-invoer voor Wetsverkenner

Afgeleid van `wetsverkenner`; oude vaultbouw, interfacevoorschriften en generators
zijn geen afhankelijkheid van deze projectvariant. Lees het
[contract](../../contracts/CONTRACT.md). Analyse-inhoud blijft alleen-lezen.

1. Selecteer expliciet analyse-ID, stand-ID en revisie uit `manifest.json`.
   Controleer bestandshashes en het gehele contract met de projectvalidator.
   Lees voor gemigreerde bestaande gegevens het expliciete
   [profiel 3.1](../../contracts/MIGRATIEPROFIEL.md) met de projectlezer. Contract
   2.x zonder migratieprofiel en onbekende versies worden afgewezen met een gerichte melding;
   voer geen automatische migratie of fallback naar een andere stand uit.
2. Lees uitsluitend de vier in het manifest vastgelegde payloadbestanden.
   Gebruik `analyse.json` als enige inhoudelijke registratie, `bronnen.json` voor
   bronbewijs, `documenten.json` voor uitleg en `modellen.json` voor projecties.
   Een ontbrekende benodigde registratie is geen bewijs dat iets niet bestaat.
3. Volg IDs en expliciete relaties. Geen matching op naam, automatische
   graafsluiting, nieuwe actorcontext of juridische interpretatie tijdens lezen.
   Behoud claimbasis, onzekerheid, scope en open issues in iedere leeslaag.
   Bestaande beoordeelde `Organisatiecontext.json`-profielen mogen uitsluitend via
   de overgenomen begrensde navigatie in `central_selection.py`,
   `organization_context.py` en `organization_limits.py` worden gelezen. Controleer
   eigen analysebytes, bewijsreferenties en expliciete navigatiegrenzen. Deze
   herbouwbare navigatiesets maken geen nieuwe juridische relatie of contextlid.
   Centrale keuzes zijn aan stand én revisie gebonden; onbekende IDs blijven
   behouden. Geen en Alles zijn verschillende keuzes; ontbrekende standaardkeuzes
   krijgen geen ruimere vervanging. Bron-, actor- en contextkeuzes gelden onderling
   als EN, keuzes binnen één dimensie als OF. Modellen en oorspronkelijke details
   behouden hun eigen volledige bewijs.
4. Maak afgeleide zoek-/filter-/navigatiegegevens uitsluitend als JSON in een
   aparte uitvoerlocatie wanneer gevraagd. Houd per record de eigen revisie en
   canonieke ID vast; deze gegevens zijn herbouwbaar en geen tweede waarheid.
5. Houd `not_in_scope`, `not_reviewed`, `reviewed_no_findings`, `partial` en
   `reviewed` uiteen. Maak draft/reviewstatus zichtbaar; aantallen zijn geen
   juridische volledigheids- of actualiteitsmaat.
6. De toekomstige applicatie rendert tekst veilig en diagrammen uit de JSON-graaf.
   Gebruik geen willekeurige HTML, actieve SVG of uitvoerbare broninhoud; decodeer
   bronbytes alleen op verzoek voor download of een gecontroleerde parser.

Deze skill genereert alleen JSON-gegevens. HTML/CSS/JavaScript voor de applicatie,
Dockerconfiguratie en uitrol vallen onder een afzonderlijke ontwikkelopdracht.
Een geslaagde bundelcontrole is geen browsertest, formele modelvalidatie of
juridische review. Bestaande analyses migreren uitsluitend op expliciete opdracht.

Aanvullende bestaande gegevensstroomrapporten mogen uit het gemigreerde
`documenten.json`-archief worden gelezen via de expliciete oorspronkelijke
rapportprofielen en `flow_readers`. Controleer stand, peildatum en geregistreerde
oorspronkelijke analysehash. Houd ontbrekende/afwijkende bindingen geblokkeerd;
bied het oorspronkelijke rapport afzonderlijk aan met de foutmelding. Maak geen
nieuwe identiteit op naam. Scheid juridisch bewijs, technische specificatie en
feitelijk gebruik. Een ongefilterd archief is geen geaccepteerde actuele projectie.

Na een expliciete herstelopdracht mag een aparte, hashgebonden publicatie de
koppeling van een ongewijzigd rapport aan precies één geselecteerde stand opnieuw
valideren. Controleer het volledige bronregister, scope en alle gebruikte
norm-/proces-/modelrecords tegen een bewaarde vergelijkingssnapshot. Houd de oude
rapporthash intact, vermeld ontbrekende oorspronkelijke versies en claim geen
volledige analyse-equivalentie. Onbekende of gewijzigde afhankelijkheden blokkeren.
Bewaar dit bewijs uitsluitend in Wetsanalyse buiten de oorspronkelijke bundels.

Bij een afzonderlijke ontwikkelopdracht mogen oorspronkelijke diagrammen als
presentatiepublicatie worden toegevoegd: `original-model-scenes-v1`, gebonden aan
manifesthash, oorspronkelijke analysehash, revisie en modelhash. Bewaar deze JSON
alleen in Wetsanalyse/publications, buiten de analysebundels. Verifieer expliciete
view-/bestandsbindingen en native verbindingsidentiteit; onbekende IDs blijven
statisch. Houd geometrie, tekst, routes en bestaande relatietekens intact. Een
ArchiMate-typesymbool is uitsluitend een presentatie van het geregistreerde type;
BPMN-vormen worden niet naar ArchiMate omgezet. Gebruik uitsluitend inerte,
begrensde tekenprimitieven, zonder scripts, HTML of externe inhoud.


Nieuwe native bundels gebruiken [contract 4.0](../../contracts/CONTRACT4.md).
De service leest `registry/catalogus.json` indien aanwezig, anders de bewaarde
legacy-catalogus. Lees 3.0, gemigreerde 3.1 en 4.0 op hun eigen contract; geen
stilzwijgende upgrade. 4.0-bronrefs hebben een vaste CAS-locatie en gecontroleerde
hash/grootte; volg geen vrije paden of externe fetches. Model-only records blijven
in hun eigen modelnaamruimte en worden geen canonieke filterleden door alleen
een modelverwijzing. Iedere modelview behoudt zijn eigen richting en bewijs.

Bij een expliciete verwerkingsopdracht mag een bestaande native 4.0-beoordeling
met profiel `process-relative-event-review-v1` als aanvullende leeslaag op een
ongewijzigde analyse worden toegepast. `publications/event-assessments-v1/` in
Wetsanalyse bevat uitsluitend de exacte manifestbinding, geen gekopieerde
classificaties. Controleer beide revisies, alle reviewclaims en bronbytes, de
volledige oorspronkelijke analysesnapshot en de eigen event→procesrelatie.
Een ontbrekende, afwijkende of dubbele beoordeling blokkeert de koppeling.
Lees `external_for_process` als afzonderlijk beoordeelde uitkomst; een label
ketensignaal of samengesteld bewijst op zichzelf geen externe processtart.
Behoud de oorspronkelijke records en claims naast het eigen beoordelingsbewijs.
Toon conceptstatus, alternatieve procesgrenzen, uitsluitingen en open issues.
Filters blijven uitsluitend de oorspronkelijke eigen werkrecords gebruiken.
