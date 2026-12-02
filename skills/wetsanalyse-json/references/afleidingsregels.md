# Afleidingsregels

Alle regels vereisen de guardrails. Een toelatingsregel is geen opdracht om altijd
een record aan te maken. Vermeld toepasselijke regel-IDs bij claims. Inhoudelijke
details in `properties` blijven claimplichtig, ook in aanvullende beoordelingen.

| ID | Onderwerp | Afleiding en grens |
|---|---|---|
| R01 | Norm | Extraheer adressaat, modaliteit, handeling, object, rechtsgevolg, voorwaarden, uitzonderingen en termijn. Splits verschillende adressaten/uitzonderingen wanneer samenvoegen betekenis verliest. Definities en bevoegdheden zijn geen automatische uitvoeringstaken. |
| R02 | Actor en rol | Actor is wie handelt of rechten draagt; rol is de hoedanigheid. Onderscheid gemeente, college, raad en andere organen. Beoordeel actor→rol afzonderlijk op identiteit, context en bron; geen afdelings-, mandaat- of delegatieaanname. |
| R03 | Proces en handeling | Proces heeft een samenhangende aanleiding en direct resultaat; handeling is een uitvoeringsonderdeel. Splits op zelfstandig resultaat, verantwoordelijkheid, trigger of normgrens. Benoem normale en afwijkende paden. Geen proces per artikel of promotie van een handeling door alleen hernoemen. |
| R04 | Capability | Leid een duurzaam zelfstandig organisatievermogen af uit normclusters. Toets eigen resultaat, organisatiegrens, verantwoordelijkheid en vergelijkbaar abstractieniveau. Kanaal, termijn, middel, processtap of extern vermogen is geen automatisch deelvermogen. Leg eigen verantwoordelijkheid en begrensde ketenbijdrage apart vast. |
| R05 | Bedrijfsobject | Kies een zelfstandig zakelijk informatieconcept met eigen betekenis, afbakening en relevante levensloop. Beoordeel alternatieven: attribuut, toestand, rol, relatie, documentvorm of geen object. Een zelfstandig naamwoord, persoon, fysiek ding of bewijsdocument is geen automatisch BusinessObject. Bewaar attribuutdefinities en regels met eigen bewijs. |
| R06 | Dataobject | Kies een zelfstandig samenhangend gegevensgeheel voor geautomatiseerde verwerking. Onderscheid van bedrijfsobject, bericht, gegevensgroep en attribuut. Schriftelijkheid bewijst geen digitalisering. Beoordeel realisatie van bedrijfsobject en lees-/schrijftoegang afzonderlijk; onbekend datatype of verplichtheid blijft null. |
| R07 | Dienst, resultaat en product | Dienst is aangeboden gedrag met aanbieder, afnemer en betekenis. Output is direct resultaat; outcome is een onderbouwd effect; product is een expliciet gekozen bundeling. Geen dienst per taak, geen output→outcome-omtyping. Proces→capability kan direct; een dienst is geen verplichte tussenschakel. |
| R08 | Regel, eis en motivatie | Regel operationaliseert een norm; requirement beschrijft een concrete contextgebonden behoefte. Goal, driver en constraint krijgen hun eigen type- en opnameargumentatie. Geen generieke wens, technische oplossing of alle wetsprincipes automatisch als eigen organisatie-eis opnemen. |
| R09 | Event en volgorde | Event is een relevante gebeurtenis; precedes vereist een echte onderbouwde afhankelijkheid. Artikelvolgorde, schermpositie, deel→geheel en een groepslidmaatschap zijn geen tijdsvolgorde. Een analytische leesroute blijft ontwerpkeuze. |
| R10 | Begrip | Beoordeel domeinbetekenis, scope en wettelijke definities over alle geselecteerde documenten. Bewaar voorkeursterm, URI, kader, letterlijke definitie, begrijpelijke uitleg en beperkingen apart. Parafrase blijft afleiding. Geen synoniem/exacte identiteit of bredere betekenis uit woordgelijkenis; broader heeft geen cycli. Dit lokale JSON-profiel claimt geen volledige NL-SBB/SHACL-conformiteit. |
| R11 | Gegevensstroom | Beoordeel bronpartij, bestemming, gegevensinhoud, doel, grondslag, aanleiding, voorwaarden, uitzonderingen en termijn afzonderlijk. Maak onderscheid tussen wettelijke mogelijkheid, plicht en feitelijke uitwisseling. Geen berichtstandaard, systeemkoppeling of juridische bevoegdheid uit een getekende pijl; bevestig een modelmatch op identiteit en scope. |
| R12 | Tijd en privacy | Termijn vereist startmoment en relevante kalender-, verlengings-/opschortingsregels voor zover aangetroffen. Bewaar onbekende delen zichtbaar; geen bewaartermijn uit een beslistermijn. Beoordeel doelbinding, persoonsgegevens, toegang, verstrekking, bewaring, beveiliging en rolverdeling zonder automatische lokale inrichting te veronderstellen. |
| R13 | Groepering en hiërarchie | Thema, procesfamilie, SDG, onderwerp en aanleiding zijn beoordeelde leesgroepen. Verantwoord lidmaatschap en grens; geen capability- of proceshiërarchie uit alleen clustering. Een echte geheel-deelrelatie vereist inhoudelijke deeltoets en is acyclisch. |
| R14 | Modellen en leeslagen | Een modelprojectie behoudt canonieke IDs, laag, type en bewijs. Een andere modelnotatie heeft expliciete mapping en modelbeslissing nodig. Geen nieuwe juridische relatie bij renderen. JSON-graaf is geen gevalideerde ArchiMate- of BPMN-uitwisseling; ontbrekende mappings blijven lacunes. |
| R15 | Vergelijking en migratie | Vergelijk exacte eigen bron-/analysestanden. Scheid technische tekst-/veldwijziging van beoordeelde juridische en uitvoeringsimpact. Behoud herkomst, IDs, URI's, oude waarden en conflicten. Een ontbrekend register is geen lege analyse; geen versies samenvoegen op naam of nieuwste bestandsdatum. |
| R16 | Bronextractie | Bewaar oorspronkelijke bytes en geselecteerde tekst met artikel-/lidstructuur, nummering en vervallenmeldingen. Verifieer citaten tegen de eigen tekst en tekstextractie tegen de originele bron. Extractie bevestigt geen geldigheid. Verwijzingen mogen alleen naar exact gecontroleerde doelen; externe of ambigue verwijzing blijft onopgelost. |

## Canonieke relaties

Richting en eindpunttypen worden technisch getoetst aan
[`relaties.json`](../../../contracts/relaties.json). `part_of` is deel→geheel;
`assigned_to` actor→rol; `performs` actor/rol→proces/handeling;
`realizes` proces→capability/dienst, dienst→capability of dataobject→bedrijfsobject.
`supports` is een deelbijdrage en bewijst geen volledige realisatie.
`uses` is zakelijk informatiegebruik; `accesses` betreft een dataobject.
`broader` is begrip→breder begrip. `member_of` is een analytisch groepslidmaatschap.
Gebruik `associated_with` uitsluitend met eigen betekenis en bewijs, niet om
ontbrekende onderbouwing van een specifieker type te omzeilen.

## Vastlegging

Gebruik `properties` voor contextgebonden kenmerken, inclusief attributen,
normstructuur, informatiegebruik, BIV-beoordelingen, organisatietoedeling,
procesdekking, juridische impact en alternatieve objectgrenzen. Verwijzingen naar
andere domeinelementen horen in `relations`; herhaal geen tweede onafhankelijk
wijzigbare actor-/ouder-/object-ID-lijst. Groeps- en beoordelingsrecords zijn eigen
`group` respectievelijk `assessment` elementen met bewijsclaims. Een beoordeling
benoemt onderwerp, vraag, uitkomst en grenzen; een generiek 'positief' is te vaag.


## Verplichte methodeverdieping

Gebruik bij R01–R09 de [inhoudelijke toelatingstoetsen](domeinafleiding.md), bij
R06/R10–R12 [informatie en begrippen](informatie-en-begrippen.md), bij R09/R12/R15
[tijd, review en vergelijking](review-en-vergelijking.md), en bij R13/R14
[modellen en context](modellen-en-context.md). De korte regel hierboven vervangt
geen kandidaat-, objectgrens-, type-, tijd-, scope- of dekkingsbeoordeling.
