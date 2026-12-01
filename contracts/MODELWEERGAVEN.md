# Oorspronkelijke modelweergaven

Dit presentatieprofiel staat naast analysecontract 3.1. Het wijzigt geen analyse,
bronbewijs of modelrelatie. Opslag: uitsluitend Wetsanalyse/publications.

`scripts/model_publications.json` bindt iedere stand aan een indexpad, indexhash
en manifesthash. De index controleert ook analyse-ID, revisie en oorspronkelijke
analysehash. Iedere gewone view verwijst naar de oorspronkelijke modelhash,
view-ID, leden en bronpreviewhash. Bestaande publicatie-exportbindings behouden
hun eigen volledige controle van XML, mapping, bronbewijs en geselecteerde stand.
Een ontbrekende view krijgt geen diagram dat de lezer zelf afleidt.

Een scène heeft profiel `inert-svg-primitives-v1`, een eindige positieve viewBox
en een tekenboom. Een knoop is `[tag, attributen, tekst, kinderen, staarttekst,
doel]`. Alleen expliciet toegestane SVG-tekenprimitieven en lokale markers zijn
toegestaan; geen scripts, HTML, handlers, externe paints of externe verwijzingen.
De opslag gebruikt een `gzip-base64-json-v1` JSON-envelop met SHA-256 van zowel
het opgeslagen bestand als de gedecodeerde JSON en de gedecodeerde bytegrootte.
De API levert de gedecodeerde JSON, geen actieve bron-SVG.

Posities, lijnen, labels en bestaande relatietekens blijven behouden. Voor
ArchiMate voegt de presentatielaag typesymbolen toe binnen de bestaande grenzen,
uitsluitend op grond van het geregistreerde `model_type` of een expliciet
gevalideerde exportbinding. BPMN houdt de oorspronkelijke notatie; een native
BPMN-ID heeft voorrang op een aanvullende canonieke analyseverwijzing.

Doorklikdoelen zijn exact: native element/relatie binnen model én view, of een
bestaande expliciete exportbinding. Ambigue of onbekende doelen blijven statisch.
Een native detailidentiteit bevat modelpad, recordsoort en native ID. Bronbewijs,
modelkeuzes en expliciete analyseverwijzingen worden ongewijzigd gelezen.

De expliciet geselecteerde exportbindings worden bewaard in
`publications/model-scenes-v1/export-bindings.json` in Wetsanalyse. De compiler
gebruikt dat register standaard; `--export-bindings PAD` vervangt het expliciet.
Een ontbrekend expliciet opgegeven register blokkeert de bouw. Daarmee blijven
Wmo- en SUWI-exportviews ook bij een volgende herbouw geselecteerd.
