# Wetsverkenner

Analysegegevens staan los van de verkenner: de zusterrepository is
`../Wetsanalyse/`, met een eigen Docker-service `wetsanalyse` op localhost:8083.
Neem analysegegevens niet op in deze repository of in de verkenner-image. De
verkenner gebruikt uitsluitend een leesverbinding naar die gegevensservice.
De Obsidian-vault wordt niet in Docker gemount.

Dit project bevat zelfstandige JSON-varianten van de bestaande analysevaardigheden.
Gebruik bij werk aan deze applicatie en nieuwe analysebundels de projectskills:

- `skills/wetsanalyse-json/SKILL.md`: juridische analyse en het gedeelde contract.
- `skills/taken-uit-wetsteksten-json/SKILL.md`: gerichte taakafleiding.
- `skills/wetten-nl-artikelen-json/SKILL.md`: bronverwerving en artikelextractie.
- `skills/wetsverkenner-json/SKILL.md`: gegevens voor de applicatie valideren en lezen.

De originele skills en Obsidian-vault zijn alleen-lezen invoer. De projectskills
vervangen ze niet buiten dit project. Bestaande analyses worden uitsluitend op
expliciete migratieopdracht naar een nieuwe bundel omgezet. Contract 3.0 is geen
achterwaarts compatibele hernoeming van analysecontract 2.x.

Analyse-uitvoer bestaat uitsluitend uit JSON. Skillinstructies, schemas, code en
tests zijn projectbroncode en mogen Markdown/Python gebruiken. Genereer geen
Obsidian-notities, YAML, Turtle, SVG, AMEFF, BPMN-XML of HTML als analyse-uitvoer.
De toekomstige applicatie kan diagrammen uit JSON renderen; bouw of publiceer die
app niet automatisch tijdens een analyseopdracht.

Technische controles: `python3 -B -m unittest discover -s tests -v`.
Bundelcontrole: `python3 -B scripts/validate_bundle.py /absoluut/pad/naar/bundel`.
Een technische uitslag is geen juridische volledigheids- of actualiteitsverklaring.


Nieuwe native analyses gebruiken `contracts/CONTRACT4.md` en de 4.0-schemas.
Bestaande 3.0 en gemigreerde 3.1 blijven ongewijzigd leesbaar. Beheer nieuwe
revisies via `scripts/register_bundle.py`, niet door bestaande bundels te
overschrijven. De aparte Wetsanalyse-service leest de nieuwe registry en
bronblobs alleen-lezen; ook deze gegevens horen niet in de verkenner-image.
