---
name: wetsanalyse-json
description: Leid brongebonden juridische domein- en procesanalyses af en leg ze uitsluitend vast in zelfstandige JSON-bundels voor Wetsverkenner. Gebruik voor nieuwe analyses en expliciet gevraagde migraties in dit project.
---

# Wetsanalyse naar JSON

Deze zelfstandige projectvariant is afgeleid van `wetsanalyse`; de oorspronkelijke
skill en uitgevoerde analyses blijven intact. Gebruik geen oude generators.

Lees vóór inhoudelijk werk [guardrails](references/guardrails.md),
[afleidingsregels](references/afleidingsregels.md) en het
[bundelcontract](../../contracts/CONTRACT4.md). Die drie bronnen onderscheiden
wat verboden/begrensd is, hoe je inhoud afleidt en hoe je die opslaat.

## Werkwijze

1. Leg opdracht, selectie, organisatiecontext, peildatum, uitvoerlocatie en
   onderzochte bronversies vast. Gebruik een nieuwe eigen revisiemap. Een
   bronontbreking blokkeert alleen uitspraken die daarvan afhangen.
2. Bewaar broninhoud, oorspronkelijke bytes en herkomst in `bronnen.json`.
   Controleer bij actuele/geldende wetgeving de officiële bron; bij analyse van
   aangeleverde historische tekst claim je geen actuele geldigheid. Neem
   noodzakelijke definities, uitzonderingen, verwijzingen en overgangsrecht mee
   of registreer het ontbreken daarvan.
3. Analyseer alleen de gevraagde methoden. Gebruik de regels R01–R16; verzin geen
   inhoud om een lege categorie te vullen. Bewaar alle soorten, begrippen,
   gegevensstromen en aanvullende beoordelingen in dezelfde `analyse.json`.
4. Onderbouw inhoudelijke velden met claims, exacte JSON Pointers, bronpassages,
   afleidingsregel en waar nodig premissen, alternatieven en onzekerheid.
   Hergebruik identiteiten; beoordeel relaties los van de eindpunten.
5. Gebruik `documenten.json` voor leesbare uitleg en `modellen.json` voor expliciet
   onderbouwde modelprojecties. Deze bestanden mogen geen nieuwe juridische
   feiten introduceren. Ook bij een gerichte methode lever je de vijf vaste
   bundelbestanden; niet uitgewerkte inhoud blijft leeg met methodebeschikbaarheid.
6. Schrijf als laatste `manifest.json` met exacte SHA-256-hashes. Valideer met
   `python3 -B scripts/validate_bundle.py <bundelmap>` vanuit de projectroot.
   Herstel technische fouten; verberg inhoudelijke lacunes niet met fictieve data.
7. Rapporteer technische controle en inhoudelijke review afzonderlijk. De
   inhoudelijke review gebeurt langs G01–G12 en relevante R-regels. Een agent mag
   eigen review als `agent` registreren, nooit namens een mens accorderen.

## Methodekeuze en verdieping

Bij een volledige wetsanalyse onderzoek je de volledige methodeset uit
[oplevering per methode](references/review-en-vergelijking.md#oplevering-per-methode).
Bij een gerichte opdracht blijven andere methoden buiten scope, behalve werkelijk
noodzakelijke bron-/betekenisafhankelijkheden. Lege categorieën worden niet gevuld
om aantallen te halen; onderzocht-geen-resultaat is een gemotiveerde uitkomst.

Lees voor de geselecteerde methoden:

- Normen, actoren/rollen, processen/ordening, capabilities, objecten/regels,
  diensten/resultaten/producten, events en motivatie:
  [domeinafleiding en toelatingstoetsen](references/domeinafleiding.md).
- Dataobjecten, begrippen, gegevenssoorten/stromen en standaarden/berichten:
  [informatie en begrippen](references/informatie-en-begrippen.md).
- Tijd, kruisverwijzingen, privacy/beveiliging, kwaliteitsdimensies en vergelijking:
  [review en vergelijking](references/review-en-vergelijking.md).
- Gevraagde modelprojecties, organisatiecontext, gemeentelijke selectie en know–flow:
  [modellen en context](references/modellen-en-context.md).

Deze referenties werken R01–R16 inhoudelijk uit; ze voegen geen nieuwe
`rule_ids` of canonieke typen toe. Volg de expliciete contractgrenzen vóór een
modelbelofte. De [dekkingsbeoordeling](references/dekking.md) onderscheidt behouden
methode-inhoud, vervangen uitvoervormen en nog open technische mogelijkheden.

## Compact registreren

Bewaar een gegeven één keer en verwijs met IDs. Kopieer geen volledige bronrecords
in ieder model, geen complete analyse in een exportmapping en geen juridische
teksten in iedere dekkings- of reviewregel. Bundel samenhangende veldwaarden in
één gestructureerde claim wanneer basis, bronnen, redenering, status en grenzen
werkelijk gelijk zijn. Splits waar die verschillen; aantallen claims zijn geen
kwaliteitsdoel. Administratieve labels, hashes en technische afgeleide tellingen
vragen geen eigen juridische claim. Een standaardzin is geen vervanging van
concrete onderbouwing. Leesbare uitleg is een projectie, geen tweede zelfstandig
bij te werken kopie van dezelfde gegevens. Gebruik bij grote gemigreerde sets de
gedeelde opslag van profiel 3.1.

## Grenzen

Nieuwe uitvoer gebruikt contract 4.0. Bestaande native 3.0 blijft leesbaar. Migratie van oude gegevens is een aparte
opdracht: inventariseer de exacte werkstand en alle registers, notities, bronnen,
modellen en beoordelingen; behoud IDs, URI's, bewijs, grenzen en originele
invoerhashes. Een onvolledige migratie blijft `draft` met open issues. Verwijder
geen oorspronkelijke inhoud en verklaar geen stilzwijgende gelijkwaardigheid.

Bij zo'n migratie gebruik je het expliciete
[migratieprofiel 3.1](../../contracts/MIGRATIEPROFIEL.md): uitsluitend de gekozen
peildatumstand, gedeelde teksten/waarden en behoud van de bestaande bewijsstatus.
Verzin geen nieuwe claims, premissen of accordering om legacy-inhoud in native
3.0 te laten passen. Nieuwe inhoudelijke analyses gebruiken 4.0; 3.1 blijft uitsluitend migratie.

Geen automatische commit, push, Docker-uitrol of externe publicatie door een
analyseopdracht. Die handelingen volgen uitsluitend uit een afzonderlijke
app-/repositoryopdracht of reeds gegeven concrete autorisatie.


## Opslaan en beheren

Gebruik de [4.0-beheerroute](../../contracts/CONTRACT4.md#vaste-beheerroute).
Bronbytes worden bij registratie inhoudsgeadresseerd gedeeld; bronidentiteit,
versie, gelding en herkomst worden niet op basis van gelijke bytes samengevoegd.
Bewaar iedere revisie afzonderlijk. Model-only elementen/controlnodes en
omgekeerde modelrichtingen krijgen eigen modelrecords en beslissingen; maak
hiervoor geen fictieve canonieke elementen. Dubbelen worden inhoudelijk op
identiteit beoordeeld, niet blind op naam of tekst verwijderd. Een nieuwe
revisie is geen automatische opdracht om eerdere standen te wijzigen.
