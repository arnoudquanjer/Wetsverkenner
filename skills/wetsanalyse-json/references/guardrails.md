# Guardrails: grenzen en acceptatiecriteria

Dit zijn inhoudelijke criteria, geen lijst die door een succesvolle parser
automatisch is afgevinkt. Registreer een concrete bevinding bij iedere uitgevoerde
review; niet uitgevoerd is `not_reviewed`. Bij een overtreding herstel je de
afhankelijke uitspraak of registreer je de onzekerheid; verzin geen bewijs.

| ID | Grens | Acceptatiecriterium |
|---|---|---|
| G01 | Bronidentiteit en tijd | Iedere passage hoort bij één benoemde documentversie met herkomst, inhoud en hash. Peildatum, bronversiedatum, raadpleegmoment en analyserevisie blijven afzonderlijk. Onbevestigde geldigheid wordt zichtbaar gehouden. |
| G02 | Onderzochte scope | Benoem onderzochte artikelen, documentselectie, organisatiegrens en uitsluitingen. Registreer dekking per geselecteerd artikel, inclusief geen relevant resultaat en onopgelost. Deelonderzoek is geen volledige wetsanalyse. |
| G03 | Bewijs per uitspraak | Inhoudelijke veldwaarden hebben passende claims; citaat en parafrase zijn gescheiden. Pointer en waarde kloppen exact. Een bronverwijzing alleen bewijst de conclusie niet. |
| G04 | Bewijsbasis | Expliciet is rechtstreeks tekstgedragen; impliciet noemt bron, premissen, redenering, onzekerheid en alternatieve lezing; ontwerpkeuze noemt doel en motivering. Status tekstgecontroleerd is geen juridische accordering. |
| G05 | Modaliteit en begrenzing | Behoud plicht, bevoegdheid, recht, verbod, adressaat, voorwaarden, uitzonderingen en overgangsrecht. Geen plicht uit 'kan'; geen bevoegdheid of mandaat uit feitelijke betrokkenheid. |
| G06 | Ontbrekende kennis | `null` is onbekend, een lege collectie is alleen onderzocht leeg als de methodebeoordeling dat bevestigt. Niet onderzocht, geen uitkomst, onopgelost en niet van toepassing zijn verschillende toestanden. Lacunes blijven zichtbaar. |
| G07 | Identiteit en typen | Stabiele IDs en URI's; onderscheid actor/rol, proces/handeling, begrip/bedrijfsobject/dataobject, direct resultaat/effect. Naamovereenkomst, gezamenlijke bron en nabijheid in een diagram bewijzen geen identiteit of relatie. |
| G08 | Afzonderlijk relatiebewijs | Richting, betekenis, type, cardinaliteit en toegangssoort zijn eigen uitspraken. Geen transitieve realisatie, geërfde uitvoering, automatische organisatiebetrokkenheid of volgorde uit hiërarchie. |
| G09 | Norm versus inrichting | Geen standaard registratiestap, archiefplicht, afdeling, systeem, interne termijn, RACI of ketenbevoegdheid toevoegen zonder bron of herkenbare ontwerpkeuze. Technische toegang is geen juridische verwerkingsgrondslag. |
| G10 | Versie- en bronbehoud | Wijzig geen originele skills, vault, beschermde referenties of snapshots. Iedere uitvoer is een nieuwe zelfstandige revisie. Geen fallback op een andere stand; migratie houdt alle ontbrekende onderdelen en conflicten bij. |
| G11 | JSON-uitvoer en gesloten bundel | Alleen vijf vaste UTF-8-JSON-bestanden; alle gebruikte IDs bestaan binnen dezelfde bundel. Bronbytes en bewijs blijven beschikbaar. Geen externe runtime-afhankelijkheden of verborgen sidecars voor inhoud. |
| G12 | Eerlijke oplevering | Techniek, inhoudelijke review, actualiteit en menselijke accordering afzonderlijk rapporteren. Geen kwaliteits-/volledigheidspercentage uit aantallen. Geen fictieve reviewer of testuitslag; issues mogen blijven bestaan. |

Blokkeer een als geschikt voor gebruik aangeboden bundel bij ongeldige hashes,
verkeerde bronversie, onopgeloste referenties, verzonnen citaten of verzwegen
bewijsconflicten. Een expliciete draft mag beperkte onderzochte inhoud bevatten,
maar geen technisch ongeldige gegevens. `reviewed` vereist een geregistreerde
passende inhoudelijke review van alle guardrails en toegepaste afleidingsregels;
het betekent niet dat de gehele wet is onderzocht of dat menselijk is geaccordeerd.
