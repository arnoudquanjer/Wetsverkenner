# Dekking ten opzichte van de oorspronkelijke skills

De projectskills zijn zelfstandig en genereren uitsluitend JSON. De vergelijking
van 2 december 2026 omvat 80 oorspronkelijke instructie-/referentie-/schemabestanden
met 669 sectiekoppen. De volledige broninventaris, hashes, secties, bestemming en
open grenzen staan in [de dekkingsmatrix](../../../checks/skill-dekking.json).
Voorbeelden, generators en assets zijn geen overgenomen native automatisering.

## Uitkomst en gebruik

De oude kernsoorten van de canonieke analyse zijn in 3.0 uitdrukbaar. Dat was nog
geen behoud van alle methode-instructies: korte R-regels misten onder meer de
volledige norm-, actor/rol-, object-, requirement-, termijn- en kandidaatdekking.
Die inhoudelijke toetsen zijn nu als gerichte referenties uitgewerkt. Een
volledige opdracht heeft een expliciete methodeset en afzonderlijke uitkomsten;
geen lege categorie als bewijs dat een methode is uitgevoerd.

| Onderdeel | Aangevuld / behouden | Waar te lezen |
|---|---|---|
| Normen | Normeenheid, zes aspecten, onderzochte/onbekende/ontbrekende uitkomst, zelfstandige verwijzingsinhoud | [Domeinafleiding](domeinafleiding.md#normen-en-bewijs) |
| Ieder element | Eigen opname- en typeafweging, echte alternatieven, niet-circulair bewijs | [Domeinafleiding](domeinafleiding.md#normen-en-bewijs) |
| Actoren/rollen/taken | Identiteit vóór hoedanigheid, bestuursorganen, mandaat, verantwoordelijkheden, geen geërfd bewijs | [Domeinafleiding](domeinafleiding.md#actoren-en-rollen) |
| Processen | Eigen procesafleiding, normaal/afwijkend pad, families én thema's, geen fictieve volgorde | [Domeinafleiding](domeinafleiding.md#processen-handelingen-en-ordening) |
| Capabilities | Resultaat/zelfstandigheid/niveau, organisatiegrens, eigen deelbijdrage, geen service-transitiviteit | [Domeinafleiding](domeinafleiding.md#capabilities-en-realisatie) |
| Objecten en regels | Vijf gezichtspunten, gegevensgroepalternatief, persoons-/kwalificatie-/documentgrens, attributen/cardinaliteit | [Domeinafleiding](domeinafleiding.md#bedrijfsobjecten-attributen-en-regels) |
| Diensten/producten/events | Aanbieder/afnemer, output/outcome/product, geen taak/event-vermenging | [Domeinafleiding](domeinafleiding.md#diensten-resultaten-producten-en-events) |
| Requirements/motivatie | Vier toelatingscriteria, context/toetswijze, Goal/Driver/Principle/Constraint afzonderlijk | [Domeinafleiding](domeinafleiding.md#requirements-en-motivatie) |
| Dataobjecten | Zelfstandigheid, structuur, Access-modus, realisatierichting, geen automatische digitalisering | [Informatie](informatie-en-begrippen.md#dataobjecten) |
| Begrippen | Documentselectie, URI/betekenis, uitleg/citaat, kandidaatdekking en gecontroleerde koppelingen | [Informatie](informatie-en-begrippen.md#begrippen-en-bronselectie) |
| Stromen/standaarden | Soorten, handelingen, grenzen, wettelijke versus technische plicht, echte release-/berichtinventaris | [Informatie](informatie-en-begrippen.md#gegevenssoorten-en-stromen) |
| Tijd/overgang | Telstart, samenloop, kalender/opschorting, ketenklok, juridische werking versus voorstel | [Review](review-en-vergelijking.md#tijd-en-verwijzingen) |
| Privacy/beveiliging | Toepasselijkheid, bewijsniveaus, proportionele BIV/privacy-/incidenten- en lokale toets | [Review](review-en-vergelijking.md#privacy-beveiliging-en-lokale-uitvoering) |
| Kwaliteit/oplevering | Zes gescheiden dimensies, menselijke review, kandidaat- en methodedekking | [Review](review-en-vergelijking.md#zes-kwaliteitsdimensies) |
| Versies/impact | Exacte bronrichting, beide standen/paden, juridische versus technische impact | [Review](review-en-vergelijking.md#versies-en-impact) |
| ArchiMate/BPMN/context | Betekenis/identiteit/richting, gemeentelijke grenzen, proces-/viewdekking en know–flow | [Modellen](modellen-en-context.md) |
| Taak- en bronextractieskill | Modaliteit/decompositie, gecontroleerde matches, oorspronkelijke nummering/tekst/batchversie | Eigen SKILL.md en bovenstaande referenties |

## Bewuste uitvoerverschillen

Markdown-notities, YAML, Obsidian-wikilinks en individuele indexen worden vervangen
door gecontroleerde IDs, bronpassages, claims en documenten.json. Dat behoudt de
bedoelde herleidbaarheid zonder dezelfde bestandsvorm te leveren. Beoordeelde
losse registers komen in canonieke elementen/relaties of assessments; geen tweede
wijzigbare waarheid en geen herhaalde bron-/modelkopieën.

Oude helpers en hun PASS-signalen bewijzen geen native 3.0-compatibiliteit.
Commit, Docker, apppublicatie, wissen en formaatconversie volgen niet automatisch
uit een analyseopdracht. Deze vergelijking verandert geen bestaande analyse,
originele skill, vaultbestand of gemigreerde 3.1-bundel.

## Open technische en formele grenzen

- **B01 — Opgelost voor nieuwe analyses:** [contract 4.0](../../../contracts/CONTRACT4.md)
  ondersteunt zelfstandige model-elementen/relaties, BPMN-controlnodes, containment,
  routepunten en gecontroleerde omgekeerde mapping. De oude 3.0-grens blijft
  alleen voor ongewijzigde 3.0-bundels gelden. Geen automatische migratie.
- **B02 — Formele uitvoer:** JSON-notatie is geen AMEFF, native Archi, BPMN-XML/DI
  of SKOS/RDF-uitwisseling. Die bestanden worden hier bewust niet gegenereerd;
  formele import-/XSD-/notatieacceptatie vereist een aparte route/opdracht.
- **B03 — Begrippenstandaard:** de oorspronkelijke skill was zelf een lokaal
  NL-SBB/SKOS-profiel, niet een garantie van volledige officiële conformiteit.
  Inhoudelijke begrippencriteria blijven behouden; RDF/SHACL-controles zijn niet geleverd.
- **B04 — Deels geautomatiseerd:** bron-XML-intake, sealen, validatie, gedeelde
  bronopslag, atomaire registratie, revisiehistorie/selectie en portable export
  zijn geleverd. Oude gespecialiseerde semantische helpers zijn niet allemaal
  native overgenomen; inhoudelijke review blijft naast technische controles nodig.
- **B05 — Appweergave:** JSON-inhoud kunnen opslaan is niet hetzelfde als iedere
  nieuwe context-, kwaliteits- of know–flowbeoordeling al als eigen interface tonen.

Deze vergelijking sluit instructiehiaten op methodeniveau, maar verklaart geen
volledige formele of gedragsmatige gelijkwaardigheid. Bestands-/sectiedekking is
geen bewijs dat iedere nuance woordelijk gelijk is of dat een echte wet volledig
is geanalyseerd. De nieuwe profielen moeten bij uitvoering met bronreview worden
toegepast. Er is bij dit skillonderhoud geen wetsanalyse uitgevoerd.
