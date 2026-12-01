"""Shared markdown-v1 wire contract. No alias guessing or automatic migration.

Owned by wetsanalyse; consumed unchanged by Wetsverkenner. Additional columns
and split detail tables remain supported; existing JSON profiles are separate.
"""
import re

VERSION = 'markdown-v1'
CONFIG_VERSION = '1.0'
JSON_FORMATS = ('native-json-v1', 'register-json-v1', 'scope-json-v1', 'field-proof-json-v1')
ID = re.compile(r'\b(?:REL|GS|ST|GH|NB|ON)(?:-[A-Za-z0-9]+)*-\d+\b')
HEADERS = {'GS-id':'species', 'ST-id':'flows', 'GH-id':'operations', 'NB-id':'restrictions', 'ON-id':'issues', 'REL-id':'relations'}
REQUIRED_GROUPS = ('species', 'flows', 'issues', 'relations')
FLOW_FIELDS = ('Naam', 'Bron / beschikbaarsteller', 'Bestemming / raadpleger', 'GS-ids', 'Norm en status', 'Voorwaarden en uitzonderingen', 'Grondslag', 'Bewijsniveau')
RELATION_FIELDS = ('Analyse-id', 'Matchstatus')
# Minimal structural template for NEW reports, not evidence or sample legal data.
COLUMNS = {
    'GS-id': ('Naam', 'Grondslag en bewijs', 'ON-ids'),
    'ST-id': FLOW_FIELDS,
    'GH-id': ('Handeling', 'GS-ids', 'Grondslag en bewijs'),
    'NB-id': ('Naam', 'Grondslag en bewijs'),
    'ON-id': ('Vraag of conflict', 'Geraakte ids'),
    'REL-id': ('Analyse-id', 'Doelmodel-id en gecontroleerde vindplaats', 'Matchstatus', 'Semantische relatie'),
}

def tables(text):
    lines=text.splitlines(); section=''; i=0
    while i<len(lines):
        if lines[i].startswith('#'): section=lines[i].lstrip('#').strip()
        if lines[i].startswith('|') and i+1<len(lines) and re.match(r'^\|\s*:?-',lines[i+1]):
            split=lambda line:[s.strip().replace('\\|','|').replace('<br>','\n') for s in re.split(r'(?<!\\)\|',line.strip())[1:-1]]
            headers=split(lines[i]); i+=2; rows=[]
            while i<len(lines) and lines[i].startswith('|'):
                vals=split(lines[i])
                if len(vals)!=len(headers): raise ValueError('Gegevensstromen: tabelbreedte verschilt bij '+vals[0])
                rows.append(dict(zip(headers,vals))); i+=1
            yield section,headers,rows
        else:i+=1

def checked_tables(text):
    """Fail on recognizable incompatible record headers, never reinterpret them."""
    for section, headers, rows in tables(text):
        if len(headers) != len(set(headers)):
            raise ValueError(f'{VERSION}: dubbele kolom in {section}')
        first = headers[0]
        prefix = first.split('-')[0]
        if prefix in ('GS', 'ST', 'GH', 'NB', 'ON', 'REL') and first not in HEADERS:
            raise ValueError(f'{VERSION}: incompatibele eerste kolom {first!r} in {section}; verwacht {prefix}-id; geen automatische omzetting')
        yield section, headers, rows


def validate_groups(groups):
    missing = [k for k in REQUIRED_GROUPS if not groups[k]]
    if missing:
        raise ValueError(f'{VERSION}: verplichte niet-lege tabellen ontbreken: '+', '.join(missing))
    for category, required in (('flows', FLOW_FIELDS), ('relations', RELATION_FIELDS)):
        for record in groups[category].values():
            fields = record['fields']
            needed = list(required)
            if category == 'relations' and fields.get('Matchstatus') == 'gekoppeld':
                needed.append('Doelmodel-id en gecontroleerde vindplaats')
            absent = [k for k in needed if k not in fields]
            if absent:
                raise ValueError(f"{VERSION}: {record['id']} mist kolommen: "+', '.join(absent))


def render_table(first_column, rows=()):
    """Generate exact shared columns. Empty output is NOT an accepted report."""
    rows = list(rows)
    columns = list((first_column,) + COLUMNS[first_column])
    # Keep enrichment fields: a template must not silently discard source claims.
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    def cell(value):
        return str(value).replace('\\|', '|').replace('|', '\\|').replace('\n', '<br>')
    lines = ['| '+' | '.join(columns)+' |', '| '+' | '.join('---' for _ in columns)+' |']
    for row in rows:
        lines.append('| '+' | '.join(cell(row.get(k, '')) for k in columns)+' |')
    return '\n'.join(lines)+'\n'
