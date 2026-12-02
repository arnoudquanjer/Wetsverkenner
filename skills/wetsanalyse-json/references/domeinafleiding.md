# Domeinafleiding en toelatingstoetsen

Lees bij de gekozen methode naast R01–R09. Dit zijn inhoudelijke reviewcriteria,
geen extra `rule_ids` naast R01–R16. Bewaar afwegingen in dezelfde canonieke
records en claims; catalogi en leesbare uitleg worden daaruit afgeleid.

## Normen en bewijs

Begrens een norm op adressaat/hoedanigheid, modaliteit, zelfstandig rechtsgedrag
of rechtspositie en toepassingsbereik. Een artikel, lid, letter of waarborg is
niet automatisch één zelfstandige norm; verschillende zelfstandige gedragingen
worden evenmin tot één artikelrecord platgemaakt. Voorwaarde, uitzondering,
termijn en rechtsgevolg blijven bij hun dragende norm tenzij zij zelf zelfstandige
rechtsinhoud hebben. Lees noodzakelijke definities, delegaties, verwijzingen,
uitvoeringsregels, bijlagen en overgangsrecht. Verwijzende en inhoudelijke bron
blijven onderscheiden; de eerste bronref bepaalt geen wetsherkomst.

Onderzoek zes aspecten: adressaat, handeling, voorwaarden, uitzonderingen,
termijnen en resultaat. Gebruik `properties.norm_structure` met per aspect
`value`, `review_status`, `finding_status`, `source_refs`, `reasoning`.
`niet_onderzocht` is niet `onopgelost`: dat laatste vereist werkelijk onderzochte
passages plus een concrete resterende vraag. `niet_aangetroffen` geldt alleen
voor benoemde onderzochte bronnen, niet voor de hele wet. Niet-toepasselijkheid
vraagt een reden. Geef vastgestelde waarden exacte claims; reviewmetadata is een
methodische ontwerpkeuze. Houd verplichte compacte R01-velden hiermee consistent;
geen tegenstrijdige tweede normstructuur.

Leg bij ieder nieuw of inhoudelijk herzien element afzonderlijk vast waarom het
wordt opgenomen en waarom juist dit type past: `properties.derivation_considerations`
met `inclusion`, `classification`, `considered_alternative`, `limits`, `provenance`.
Gebruik bestaande motivering, herkenbare huidige duiding of onvoldoende
vastlegging. Geef de eigen teksten claims en verwijs voor hun basis naar andere
relevante claims van hetzelfde subject. Geen zelfbewijs, verwijzing naar de eigen
nieuwe motiveringsclaim, algemene typezin of verzonnen historische ontwerpreden.
Een werkelijk onderzocht alternatief krijgt een inhoudelijke vergelijking;
anders blijft het null. Een ArchiMate-type motiveert geen canoniek type.

## Actoren en rollen

Identificeer normadressaten, rechthebbenden, beslissers, uitvoerders,
toezichthouders én wettelijk aangewezen standaardbeheerders. Toets eerst identiteit
en hoedanigheid. Blijft de persoon dezelfde bij wijziging van leeftijd,
bevoegdheid of deelname, dan rechtvaardigt de hoedanigheid geen nieuwe
persoonsactor. Onderzoek persoonsbenamingen per wet; geen vaste lijst jeugdige,
ouder, aanvrager of vertegenwoordiger als vooraf bewezen rollen. Een uitsluitend
classificerend begrip is geen automatische rol. Een persoon kan meerdere rollen
vervullen; benoem voorwaarden, tijd en scope van iedere toewijzing.

Behoud gemeente als civiele partij, college, raad en overige organen afzonderlijk.
Mandaat, delegatie, vertegenwoordiging, vervanging, verantwoordelijkheid en
feitelijke uitvoering vereisen eigen grondslag. Een verantwoordelijkheidsmatrix
mag uit relaties worden gelezen; RACI alleen indien gevraagd, zonder juridische
bevoegdheid te wijzigen. Beoordeel actor→rol en actor/rol→proces afzonderlijk;
geen geërfde koppelingen van oudertaak naar subtaak. Een beperkte deelname of
Association bewijst geen volledige verantwoordelijkheid of Assignment.

## Processen, handelingen en ordening

Begin met aanleiding, normadressaat, modaliteit, handeling, object en direct
resultaat. Begrens het samenhangende proces en de afzonderlijke handelingen.
Beschrijf normaal pad, voorwaarden, afwijkingen, overdracht en beëindiging voor
zover onderbouwd. Een ontworpen proces heeft een eigen concrete afleiding, een
aantoonbaar toereikende bestaande afleiding of een geregistreerde lacune. Een
activiteitbeschrijving bewijst niet de grens van een volledig (deel)proces.

Onderzoek bij procesanalyse standaard procesfamilies én thematische clusters
binnen de gekozen scope. Bewaar deze als `group` met `grouping_type`, scope en
onderbouwde `member_of`-relaties. Verantwoord iedere kandidaat als opgenomen,
hergebruikt, uitgesloten, open of niet onderzocht; motiveer verschillen tussen
familie en thema. Dit zijn geen nieuwe hoofdprocessen of uitvoeringsvolgorde.
Een expliciet beperktere opdracht kan deze ordening buiten scope houden.

Leg chronologie afzonderlijk vast: voorgeschreven volgorde, noodzakelijk afgeleid,
ontworpen of onbekend/parallel. Een norm, documentvereiste of artikelvolgorde maakt
geen extra registratie-/controlestap. Geen automatische goedkeurings-, archief-
of handhavingsstap zonder eigen grond. Lees [tijd en review](review-en-vergelijking.md).

## Capabilities en realisatie

Begin bij samenhangende normclusters, gewenst resultaat en organisatiegrens, niet
bij één vermogen per artikel. Toets duurzaam eigen resultaat, zelfstandige
inrichtbaarheid/verantwoordelijkheid, overlap en vergelijkbaar abstractieniveau.
Een kanaal, termijn, processtap, technische voorziening of uitzondering is geen
automatisch deelvermogen. Ondersteunend of specialistisch betekent niet vanzelf
lager niveau. Onderscheid individuele passendheid beoordelen van structureel
beschikbaar aanbod waarborgen. Namen of hetzelfde thema bewijzen geen identiteit.

Motiveer organisatiegrens, afbakening tegenover buurvermogens en alternatieven.
Onderzoek de normadressaat: een externe plicht, burgerrecht, ontvangen dienst,
financiering of toezicht maakt een ketenvermogen niet gemeentelijk eigendom.
Een hoofd-/deelhiërarchie vereist eigen geheel–deelbewijs, blijft acyclisch en
erft geen processen, diensten, normen of SDG-relaties. Geen streefaantal of
kunstmatige paraplucapability. Bij inhoudelijke verfijning beoordeel je alle
kandidaten binnen scope en registreer je gevolgen voor iedere bestaande relatie.

Proces→capability, proces→dienst en proces/handeling→resultaat worden onafhankelijk
getoetst. Een service is geen verplichte tussenschakel. Een servicepad bewijst
niet transitief een directe procesrealisatie. `supports` is een begrensde
bijdrage; geen volledige realisatie, feitelijke uitvoering of volwassenheid.
Onderzoek ook onderbouwde productbundelrealisatie als die is gevraagd. Ontbrekende
schakels blijven lacunes; maak geen element om de figuur sluitend te maken.

## Bedrijfsobjecten, attributen en regels

Toets vóór opname vijf gezichtspunten met concrete argumenten:

1. Afzonderlijk zakelijk onderwerp en informatiebehoefte.
2. Samenhang en afhankelijkheid: volstaat een kenmerk/gegevensgroep bij een bestaand object?
3. Positieve identiteit/context, relevante relaties, beheer, gelding of levensloop.
4. Gedrag tegenover informatie-inhoud: geen passief object uit een werkwoord.
5. Minst veronderstellend alternatief en het daadwerkelijke betekenisverlies daarvan.

Een afhankelijk object mag zelfstandig zijn; een technisch ID, meerdere attributen
of autonome levenscyclus zijn geen universele voorwaarden. Een zelfstandig
naamwoord, gegevenssoort-ID, bericht, persoonskenmerk of documentnaam is geen
positieve objectgrond. Vergelijk ook een volwaardige gegevensgroep, niet alleen
een karikaturaal los veld. Verzin geen dossier, identificatieplicht of levensloop.

Onderscheid organisatie/persoon, hoedanigheid, afzonderlijke verlening/rechtspositie
en bewijsdocument. Een bewijsdocument kan wel een zelfstandig informatiegeheel
zijn; toets zakelijke inhoud en waarneembare vorm apart. Bewaar wettelijke en
werkdefinitie afzonderlijk. Attributen krijgen betekenis, domein, eenheid en
verplichtheid voor zover onderbouwd; onbekend is null, niet facultatief.
Onderbouw cardinaliteit per richting/minimum/maximum; grammatica bewijst geen
1-op-1-relatie. Leg relevante toestanden en procescontext afzonderlijk vast.

Bedrijfsregels zijn eigen `rule`-records, met voorwaarde, dragende norm,
modaliteit, uitzonderingen, aanleiding, termijn en gevolg waar relevant. Een norm
of bevoegdheid is geen automatische technische invoerblokkade. Een herstelde
objectgrens verplaatst geen Access-, resultaat- of stroomrelaties automatisch naar
het gehele dragende object: beoordeel die opnieuw met hun eigen betekenis.

## Diensten, resultaten, producten en events

Dienst: aangeboden gedrag, aanbieder, afnemer, voorwaarden en herkenbaar resultaat.
Proces is uitvoering; bedrijfsfunctie is samenhangend gedrag op competentie- of
middelenbasis, niet automatisch capability. Houd juridische uitvoerder,
aanvrager, begunstigde, ontvanger en rechthebbende uiteen. Niet iedere interne
handeling is een extern afgenomen dienst.

`output` is een direct proces-/dienstresultaat. `outcome` is een onderbouwd effect;
beoogd effect is geen aangetoond doelbereik. Een object kan resultaatdrager zijn,
maar is niet automatisch het resultaat of Product. Product is een bewust
onderbouwde bundeling met afnemer, betekenis en bijbehorende diensten/voorwaarden;
geen product per taak, document of bedrag. Toets relaties ieder afzonderlijk.

Events beschrijven gebeurtenissen/toestandsveranderingen, geen activiteiten of
regels. Onderscheid externe aanleiding, interne uitkomst, tijdsignaal en
samengestelde conditie; een criterium is niet automatisch een start-event.
Leg directe trigger en overige context afzonderlijk vast. Benoem events in een
voltooide toestand; benoem onbekende timing, herhaling of juridische werking.

## Requirements en motivatie

Onderzoek per requirement vier afzonderlijke toelatingscriteria:

1. Concrete benodigde functie/kwaliteit, herkenbaar toetsbaar zonder fictieve meetdrempel.
2. Afgebakend systeem/architectuurdeel; dit kan ook een bedrijfsproces of stelsel zijn.
3. Behoefte tegenover begrenzing: geen verkapte Constraint of dubbele kopie van een norm.
4. Inhoudelijk verdedigbare koppeling aan doel/principe en beoogde invulling, of concrete open modeldekking.

Bewaar passage→norm→behoefte→context→toetswijze, relevante alternatieven en uitkomst
per onderzochte kandidaat. Een onbekend applicatielandschap rechtvaardigt geen
fictief portaal, leverancier of technologie. Een wet is niet als geheel Constraint.
Een actor is niet automatisch Stakeholder; kostenvermoeden is geen bewezen Driver.
Goal en Driver krijgen ieder een eigen uitgebreide opname-, type- en scopeuitleg;
verzin geen target, indicator of prioriteit. Principle, Constraint, Requirement en
Goal blijven semantisch onderscheiden. Lees voor modeltypen en contractgrenzen
[modellen en context](modellen-en-context.md).
