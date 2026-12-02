---
name: wetten-nl-artikelen-json
description: Extraheer Nederlandse BWB-toestand-XML naar bron- en artikelrecords in JSON met behoud van tekst, herkomst en oorspronkelijke bytes. Gebruik voor broninvoer van Wetsverkenner.
---

# Wetsartikelen naar JSON

Afgeleid van `wetten-nl-artikelen`. Lees het
[contract](../../contracts/CONTRACT4.md), G01/G02/G10/G11 en R16 uit de
[guardrails](../wetsanalyse-json/references/guardrails.md) en
[afleidingsregels](../wetsanalyse-json/references/afleidingsregels.md).
Er worden geen Obsidian-notities, YAML of wikilinks aangemaakt.

1. Inventariseer aangeleverde XML en bronselectie. Verifieer documentidentiteit,
   intitule/citeertitel, BWB-ID, versie en officiële vindplaats waar beschikbaar.
   Onbekende metadata blijft null/onbevestigd; leid peildatum niet uit mtime af.
2. Parse lokaal zonder DTD/entities of externe resources. Bewaar oorspronkelijke
   bytes als base64 met SHA-256 in `bronnen.json`. Een namespace of XML-pad wordt
   niet als juridische inhoud weergegeven.
3. Maak `articles` met stabiele IDs, document-ID, nummer, titel, locator en tekst.
   Behoud artikelleden, opsommingen, nadrukbetekenis, bijlagen en vervallenmeldingen.
   De platte tekst mag opmaak normaliseren, geen woorden/nummering weglaten.
   Behoud relevant niet-artikelmateriaal als afzonderlijk brononderdeel.
4. Maak `passages` voor geselecteerde tekstfragmenten; `excerpt` moet exact in de
   eigen artikeltekst voorkomen. Neem bij ambiguïteit voldoende context op.
   Een verwijzing wordt geen bewezen verwijzingsrelatie zonder gecontroleerd doel.
5. Vergelijk aantallen én tekstbehoud met de bron. Registreer extractiegrenzen en
   ontbrekende onderdelen als issues. Een XML-parser bewijst geen actualiteit.
6. Lever de vijf bestanden met `scope` en methode `bronnen`. Inhoudelijke
   analysecollecties blijven leeg: bronextractie voert geen juridische afleiding
   uit. Vul review niet automatisch in. Valideer de bundel.

Gebruik voor nieuwe bronformaten een geteste extractor; pas de oude
Markdown-generator niet toe. Gebruik de geteste projectintake `scripts/extract_sources.py --metadata PAD --output NIEUWE_MAP`
vanuit de projectroot. Die levert een draft 4.0-bronbundel met oorspronkelijke
bytes, artikelstructuur en niet-artikelcontext; bronstatus blijft onbevestigd.
Controleer tekstbehoud apart vóór juridische afleiding.

Behoud officiële intitule/citeertitel, BWB-ID, originele artikelnummering (ook
ongenummerd), lid/onderdeel en relevante hiërarchische titels in de bronrecords.
Los interne en kruiswetverwijzingen uitsluitend op tegen gecontroleerde documenten
uit de gekozen versie-/batchscope; een niet-aangeleverde of ambigue doeltekst
blijft expliciet onopgelost, zonder dummyartikel. Vergelijk tekst én aantallen;
correcte parseruitvoer of nul gebroken verwijzingen bewijst geen juridische dekking.
