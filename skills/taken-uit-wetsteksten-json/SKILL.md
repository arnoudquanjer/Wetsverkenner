---
name: taken-uit-wetsteksten-json
description: Leid wettelijke taken en subtaken met eigen actor-, object- en normbewijs af naar het gedeelde JSON-contract van dit project. Gebruik voor gerichte taakmodellering.
---

# Taken naar JSON

Afgeleid van `taken-uit-wetsteksten`. Lees de gedeelde
[wetsanalyse-skill](../wetsanalyse-json/SKILL.md), guardrails en contract. Deze
variant maakt geen taaknotities, wikilinks of diagram-/XML-bestanden.

- Lees bronversie, toepassingsbereik, definities en uitzonderingen. Identificeer
  per norm actor/rol, handeling, object, aanleiding, resultaat en modaliteit.
- Formuleer werkwoord + object. Gebruik `process` voor samenhangend gedrag met
  direct resultaat en `activity` voor handelingen; een duurzaam taakgebied is
  hoogstens een beoordeelde groep, niet automatisch capability of proces.
- Splits subtaken op afzonderlijk resultaat, verantwoordelijkheid of wettelijke
  grens. Gebruik `part_of` deel→geheel. Geen plicht uit een bevoegdheid, taak uit
  elke definitie of standaard archiverings-/controlestap zonder grondslag.
- Toets actor- en objectidentiteit en iedere relatie afzonderlijk volgens R02,
  R03, R05, R08, R09 en R12. Een oudertaak geeft subtaken geen geërfd bewijs.
- Hergebruik bestaande IDs alleen na betekenis- en scopetoets. Ontbrekende of
  ambigue koppelingen worden issues; maak geen fictieve eindpunten.
- Leg taken, hiërarchie en bewijs in `analyse.json` vast. Een gevraagde modelview
  is een expliciete JSON-projectie in `modellen.json`, volgens R14. Geen verplichte
  ArchiMate-classificatie als de taakopdracht die niet nodig heeft.
- Lever en valideer de volledige vijfbestandenbundel. Registreer taakdekking en
  resterende vragen; geen losse taakwaarheid naast de canonieke elementen.

Lees bij taakafleiding de [actor-, proces- en objecttoetsen](../wetsanalyse-json/references/domeinafleiding.md)
en de [tijd-/volgordecontrole](../wetsanalyse-json/references/review-en-vergelijking.md#tijd-en-verwijzingen).
Onderzoek ook taken van burgers/bedrijven binnen scope. Een verbod is meestal een
randvoorwaarde, geen automatisch opgedragen controletaak. Bewaar modaliteit,
beoordelingsruimte, rechtsgevolg, eventuele alternatieve actor-/objectmatches en
het bewijs van iedere decompositie. ‘Beslist over’ of ‘ontvangt’ bewijst geen
schrijftoegang. Een ArchiMate-classificatie staat los van wettelijke taakgrond;
lees vóór een viewbelofte de [modelgrenzen](../wetsanalyse-json/references/modellen-en-context.md).
