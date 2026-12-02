# Informatie, begrippen, stromen en standaarden

Lees bij R05/R06/R10/R11/R12. Alle inhoud blijft in dezelfde `analyse.json`;
uitgebreide tabellen zijn projecties. Relaties hebben eigen bewijs, richting en
scope. Verwijs niet op naam en erf geen relaties via een gedeelde bron.

## Dataobjecten

Toets een logisch samenhangend gegevensgeheel voor geautomatiseerde verwerking,
met eigen doel, structuur en grens. Geen digitale tegenhanger per bedrijfsobject.
Vergelijk bestaand dataobject, attribuut, gegevensgroep, documentvorm en geen
onderbouwde digitale vastlegging. Schriftelijkheid bewijst geen automatisering.
Scheid conceptuele BusinessObject-inhoud, DataObject, Representation en Artifact.
Laat onbekende applicatiecontext, velddatatype, identificatie, versienummer,
verplichtheid en bewaarmoment onbekend. Onderbouw toestanden en privacykenmerken.

Leg een positief onderbouwde realisatie dataobject→bedrijfsobject vast; ook een
zelfstandig onderbouwd dataobject zonder passend bedrijfsobject kan bestaan met
expliciete reden. `accesses` loopt proces/handeling→dataobject, met `access_type`
read/write/read_write/unspecified. Schrijven geeft geen leesrecht; Access is geen
autorisatiebesluit. Actorcontext via performs→accesses blijft indirect. Beoordeel
geheel–deel, specialisatie, normbinding en veld-/deelmatches afzonderlijk.

## Begrippen en bronselectie

Inventariseer hoofdwet én relevante geverifieerde uitvoeringsbesluiten/regelingen
binnen de gekozen documentselectie. Een geselecteerd document zonder onderzochte
passages is niet onderzocht. Bewaar wettelijke definitie, voorkeursterm, URI,
kader, begrijpelijke uitleg, scope en letterlijk broncitaat afzonderlijk.
Behoud homoniemen, rechtscontext en voorwaarden. Vereenvoudig taal niet ten koste
van modaliteit, doelgroep, uitzondering of gelding. Een B1-controle is geen
juridische review en wordt niet namens een mens ingevuld.

Leg URI-beleid, taal, zoek-/alternatieve termen, betekenisrelaties en dekking vast.
Herbruik een URI alleen bij behouden betekenis. `broader` is acyclisch; een
redactionele alfabetische/topindeling bewijst geen juridische hiërarchie.
Concept is geen actor, object of rol door woordgelijkenis. Beoordeel iedere
begrip→elementkoppeling op betekenis en scope; registreer betekenis/soort van de
koppeling in de eigen relatieproperties, geen automatische exacte identiteit.
Een attribuutmatch benoemt de exacte drager en eigenschap; zij betekent niet de
hele inhoud van dat object. Geen `sameAs` met een wetsartikel of modelsymbool.

De oude methode gebruikte al een lokaal NL-SBB/SKOS-toepassingsprofiel. Behoud de
inhoudelijke criteria in JSON, maar claim geen officiële NL-SBB-/SHACL-conformiteit
of RDF-uitwisseling zonder afzonderlijke standaard- en uitvoercontrole. Maak in
dit project geen Turtle-bestand. Een verzoek om formele conformiteit is een
expliciete extra opdracht, geen automatisch gevolg van het woord begrippen.

## Gegevenssoorten en stromen

Onderzoek bronpartij, bestemming, richting, informatie-inhoud, doel, grondslag,
modaliteit, aanleiding, voorwaarden, uitzonderingen en termijn afzonderlijk.
Onderscheid plicht, bevoegdheid en feitelijk gebruik. Een persoon, zaak of genoemd
veld bewijst geen zelfstandig bedrijfsobject. Bewaar gegevenssoorten,
verwerkingshandelingen, stromen, beperkingen en onderzochte modelmatches met eigen
IDs. Een stream-ID of zender/ontvanger bewijst geen objectgrens.

Bij verdieping: beoordeel verzamelen, vastleggen, raadplegen, gebruiken,
verstrekken, corrigeren, bewaren en vernietigen voor zover van toepassing;
herkomst, ontvangers, beperkingen en persoonsgegevenscategorieën afzonderlijk.
Een ontvangst bewijst geen wijziging van een object. Benoem volledige inhoud
tegenover gegevensgroep of attribuut; geen onbegrensde toegang tot een dossier.
Gebruik `data_category`, `data_flow`, `data_operation`, `assessment` en de
bestaande relaties; vrije eigenschappen krijgen eigen bewijsclaims.

Maak modelmatches alleen bij expliciete identiteit, passende context/bronversie
en bewezen betekenis. Behoud onbekend, kandidaat, afgevallen en ontbrekend
apart. Brondocument, geciteerde passage en technische specificatie zijn
verschillende bewijssoorten; vul geen fictieve wet-ID of canonieke bronref in.

## Uitwisselstandaarden en berichten

Onderzoek bij gegevensstromen standaard de relevante uitwisselstandaarden en
berichten, of verantwoord onderzocht-geen-resultaat/niet-toepasselijk/open/niet-
onderzocht. Zoek officiële wettelijke aanwijzing, beheerinformatie én technische
specificatie waar nodig; de aanwezigheid op een officiële website bewijst geen
wettelijke verplichting voor alle partijen.

Leg juridische aanwijzing, voorwaardelijkheid, toepassingsbereik, beheer/vaststelling,
release, bericht-/schemaversie, publicatiedatum, gelding, overgang en uitfasering
apart vast. Kies de bij de peildatum passende release, niet automatisch de nieuwste.
Een beheertaak kan een actor/rol dragen zonder operationele stroomdeelname.

Inventariseer werkelijke berichtcodes, namen, functies, formaten, specificaties,
inhoud en onderbouwde stroomkoppelingen. Onderzoek waar aanwezig verzoek,
antwoord, retour, correctie en intrekking, maar genereer die niet als vaste set.
Niet iedere standaard is berichtgeoriënteerd. Codelijsten/regels zijn niet
vanzelf berichten; verzin geen endpoint, veld, retourcode of transportvoorziening.
Een XSD-verplicht veld is geen zelfstandige wettelijke plicht. Schemacapaciteit
bewijst geen feitelijk of rechtmatig gebruik van alle gegevensvelden.

Een bericht kan een DataObject-representatie van conceptuele inhoud krijgen na
aparte type-/afbeeldingstoets. Geen gedwongen één-op-éénrealisatie of kruisproduct
van alle velden en objecten. Een concrete XSD-file is specificatiebewijs, niet
het abstracte DataObject zelf. Houd standaard (`standard`) en bericht (`message`)
als eigen canonieke registraties. Formele berichtvalidatie vraagt echte gekozen
schema's en instanties; een geslaagde ArchiMate-controle bewijst dat niet.
