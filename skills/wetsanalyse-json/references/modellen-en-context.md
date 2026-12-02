# Modelprojecties, organisatiecontext en leeslagen

Lees bij R13/R14 en expliciet gevraagde modellen, contextselectie of know–flow.
Een inhoudelijk onderbouwde JSON-projectie is niet vanzelf een formeel geldig
ArchiMate-/BPMN-bestand of een reeds door de applicatie ondersteunde leeslaag.

## Canonieke betekenis en notatie

Behoud namen, IDs, juridische soorten en bronbewijs bij modelvorming of opmaak.
`activity` blijft Handeling, ook met model_type BusinessProcess; `process` blijft
Bedrijfsproces. Typewijziging vraagt inhoudelijke opdracht en nieuwe revisie,
geen cosmetische herclassificatie. Scheid opname-/typeafleiding van het canonieke
element van iedere eigen modelkeuze.

Geef iedere afwijkende node-/relatierepresentatie een eigen R14-ontwerpclaim op
het betrokken subject, met betekenis, scope, alternatieven en onzekerheid.
Een expliciete norm maakt modelnotatie niet expliciet. Een BusinessFunction
vraagt samenhangende competentie-/middelenbasis, een BusinessService aangeboden
gedrag, een Representation informatievorm en een Principle een inhoudelijk
principe; kies die niet op naam of om een lege categorie te vullen.

Lees het native contract hieronder vóór het plannen van modeluitvoer. Bewaar een
niet uitdrukbare modelbehoefte als concrete lacune; introduceer geen fictief
canoniek domeinelement, actor of norm als technische drager.

## ArchiMate-semantiek

Kies de expliciete notatieversie/opdracht; een eerder gebruikte 3.2 is een
projectprofiel, geen uitspraak over de nieuwste standaard. Toets typen en
relaties afzonderlijk aan dat profiel bij een formele modelopdracht.

- Directe proces→capability- en proces→BusinessService-realisaties staan zelfstandig.
  Een servicepad bewijst geen transitieve totale capabilityrealisatie.
- `supports` is geen ArchiMate-type; kies alleen een inhoudelijk passende mapping
  of open lacune. Geen Influence naar Capability als generieke vervanging.
- Actor→rol en actor/rol→gedrag vragen eigen Assignment-bewijs. Geen automatische
  verantwoordelijkheid vanuit deelname, bevoegdheid of een context-Association.
- Access is informatiegebruik met read/write/read_write/unspecified, geen
  eigendoms-, beheer- of autorisatiebesluit. Procesobjectgebruik mag alleen bij
  passende zakelijke informatie Access worden; Flow is overdracht tussen gedrag,
  niet tussen twee passieve dataobjecten.
- DataObject→BusinessObject en Representation→BusinessObject kunnen Realization
  krijgen na aparte inhoudelijke toets; geen automatisch gekopieerde Access.
- Requirement→Goal/Principle: Realization alleen bij passende concretisering;
  gedeeltelijke invloed of constraintcontext vraagt een andere bewezen relatie.
  Geen automatische Realization van iedere wettelijke norm of beperking.
- Geheel–deel en specialisatie vragen eigen betekenis en richting. Het diamantje
  hoort bij het geheel. Canoniek part_of (deel→geheel) en een modelrelatie met
  omgekeerde richting zijn niet zonder expliciete omzettingsondersteuning gelijk.
- Begrippen kunnen Meaning worden met onderbouwde Association; behoud URI en
  bronkader. Geen begrip overslaan omdat het vroeger in een los register stond.

Beoordeel viewdekking naast recorddekking: een bestaand Assignment-record is geen
getekende connection. Groepen, SDG's, thema's, procesfamilies en aanleidingen
blijven Grouping met werkelijk beoordeelde leden, geen capability-/taakhiërarchie.
Een verklarend kennismodel is geen inhoudelijke wetsinventaris en telt niet mee
als nieuwe normen, taken of organisaties.

## BPMN-semantiek en dekking

Scheid wettelijk minimum, noodzakelijke afleiding en gekozen uitvoering.
Sequence flow blijft binnen een pool; message flow tussen deelnemers. Actor,
rol en feitelijke deelnemer zijn niet hetzelfde. Een gateway vraagt werkelijke
branchlogica; geen exclusiviteit, volledigheid, synchronisatie of eindresultaat
uit een losse voorwaarde. Plaats timers bij het juiste juridische startmoment;
een maximale termijn is geen verplichte wachtstap. Procesfragment-einde is geen
verzonnen rechtsgevolg of afsluiting van de hele casus.

Verantwoord ieder proces binnen modelscope als eigen model, aantoonbaar elders
afgedekt, ontbrekend/onopgelost of expliciet buiten scope. Elders afgedekt vereist
exact model/node-ID plus toereikende procesgrens, niet alleen dezelfde naam,
bronpassage of analysis_ref. Controleer normale én afwijkende routes, overdrachten,
tijdregels en deelnemers. Houd wettelijke prestatie, controle-/herstelpad en
lokale keuze zichtbaar; geen automatische aanvraag/intake/registratieketen.

Een JSON-graaf met BPMN-typen is geen `.bpmn` met DI, import- of XSD-validatie.
Sla zo'n uitvoervraag niet af als ‘geleverd’ met een flowchart. Registreer de
uitvoergrens en behandel uitbreiding van contract/converter als aparte technische
werkstap. Genereer binnen deze projectskills uitsluitend JSON.

## Organisatiecontext en gemeentelijke selectie

Beoordeel eigen verantwoordelijkheid per type, normadressaat en bronvariant.
Volledige wetsinventaris en gemeentelijke deelselectie blijven onderscheiden.
College, raad en gemeente als civiele partij blijven herkenbaar. Externe
deelnemers, financiering, toezicht, ontvangen diensten of bronoverlap bewijzen
geen eigenaarschap. Houd eigen vermogen, begrensde bijdrage, externe ketencontext
en open afbakening apart. Een strikte gemeentelijke export vraagt positief eigen
verantwoordelijkheidsbewijs; ketencontext krijgt daarmee geen positieve toelating.

Gebruik voor bestaande navigatie uitsluitend expliciet beoordeelde leden,
identiteiten, richting en padgrenzen. Terminale voorwaardelijke actor–rolcontext
is geen nieuw uitbreidingsanker. Een beperkende grens creëert geen positieve
scope; alternatieve onafhankelijk onderbouwde eigen routes blijven behouden.
Een gedeelde rol, dezelfde bronwet, grafafstand of naam geeft geen lidmaatschap.
Native 3.0-contextbeoordelingen kunnen als assessments worden vastgelegd; claim
niet dat iedere assessment al door de huidige filterinterface wordt verwerkt.

Controleer bij een strengere selectie de weggevallen procesrealisaties,
object-/procescontext, Assignment-dekking en isolatie van Constraints/Meanings.
Herstel alleen verloren bewezen relaties of nieuw inhoudelijk beoordeelde
begrensde bijdragen; geen graafsluiting, generiek college-Assignment of
terugplaatsen van gemengde ketenouders om losse nodes te verbinden.

Wetsoverstijgende samenvoeging van actoren, rollen of capabilities vraagt
identiteits- en scopetoets en behoud van juridische bronvarianten. Geen gelijkheid
op naam; een gedeelde capability erft geen diensten, processen of SDG-relaties.
Kies per wet dezelfde expliciet geregistreerde stand/revisie; mtime is geen
revisievolgorde. Bestaande individuele analyses blijven intact.

## Know–flow en leesroutes

Selecteer onderwerp-, aanleiding- of taakingang en gewenst abstractieniveau.
Know omvat begrippen, criteria, rechten/plichten, objectkenmerken en bevoegdheids-
grenzen; Flow omvat aanleiding, werk, verantwoordelijkheid, input/resultaat,
routekeuze, overdracht, tijd en bewezen volgorde. Flow is niet uitsluitend een
gegevensstroom en Know niet uitsluitend een objectenlijst.

Beoordeel de taakgrens, benodigde kennis en flow afzonderlijk en verbind ze met
bestaande bewezen relaties. Kenniscriteria worden niet ieder een taak/capability;
een onderwerp of aanleiding wordt geen nieuw bedrijfsobject of wettelijke
hiërarchie. Een element kan voor beide leeslagen relevant zijn. Verantwoord
opgenomen, uitgesloten, open en niet onderzochte proces-/eventkandidaten. Twee
filters of een beschikbare figuur bewijzen geen know–flow-afleiding.

Bewaar inhoud in bestaande elementen, relaties, assessments en claims; leesbare
perspectieven in documenten.json. Een nieuw interactief leesmodel vraagt een
getest app-/leescontract. Geen ongevalideerde sidecar of tweede taakwaarheid.

## Native 4.0 en bestaande 3.0/3.1

Gebruik voor nieuwe modelinhoud [contract 4.0](../../../contracts/CONTRACT4.md).
Zelfstandige model-elementen/relaties, BPMN-controlnodes, views/containment en
omgekeerde relatiemappings worden nu expliciet opgeslagen. Canonieke inhoud en
modelbeslissingen blijven gescheiden. Het ontbreken van een canoniek equivalent
is geen reden voor een fictieve actor, norm of proces. Modelcontext is geen
juridische identiteit. Gebruik de validator voor eigen besluiten en eindpunten;
formele uitwisseling of volledige notatievalidatie blijft een aparte opdracht.

Native 3.0 had alleen canoniek gebonden nodes/edges met dezelfde eindpuntrichting.
Die oude bundels blijven leesbaar en worden niet tijdens een lees- of
skillopdracht uitgebreid. Gemigreerde 3.1 houdt de eigen oorspronkelijke
modelinventaris en weergaven. Een versie-upgrade van bestaande analyses vraagt
expliciete selectie, inhoudsbehoud en een nieuwe revisie.
