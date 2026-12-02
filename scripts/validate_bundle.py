#!/usr/bin/env python3
"""Read-only validation of the project's fixed JSON contract; stdout is JSON."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import re
from datetime import date, datetime
from functools import lru_cache

CONTRACTS = Path(__file__).resolve().parents[1] / 'contracts'
FILES = ('analyse.json', 'bronnen.json', 'documenten.json', 'modellen.json')
KINDS_PROPERTIES = {
    'legal_norm': 'modality addressee action conditions exceptions deadline',
    'process': 'trigger direct_result conditions exceptions deadline',
    'activity': 'trigger direct_result conditions exceptions deadline',
    'capability': 'result organization_boundary independence_reasoning',
    'business_object': 'meaning boundary attributes boundary_alternatives',
    'data_object': 'processing_purpose structure boundary business_object_mapping',
    'service': 'offered_behavior provider consumer result',
    'concept': 'uri preferred_label definition explanation scope literal_definition',
    'concept_scheme': 'uri scope',
    'data_flow': 'purpose legal_basis conditions exceptions deadline',
    'assessment': 'question conclusion boundaries',
    'group': 'grouping_type scope', 'actor': 'identity_scope', 'role': 'identity_scope',
}


def fail(message):
    raise ValueError(message)


def unique_pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            fail('Dubbele JSON-sleutel: ' + k)
        result[k] = v
    return result


def read(path):
    def finite_number(value):
        number = float(value)
        if not math.isfinite(number):
            fail('Niet-eindig JSON-getal')
        return number
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_pairs,
                      parse_constant=lambda value: fail('Ongeldig JSON-getal: ' + value),
                      parse_float=finite_number)


@lru_cache(maxsize=8)
def schema_file(name):
    return read(CONTRACTS / name)


def check_time(value, label, timestamp=False):
    if value is None:
        return
    try:
        if timestamp:
            parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
            if parsed.tzinfo is None or 'T' not in value:
                fail('Tijdstip vereist tijdzone: ' + label)
        else:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
                fail('Datum vereist YYYY-MM-DD: ' + label)
            date.fromisoformat(value)
    except ValueError:
        fail('Ongeldige datum/tijd: ' + label)


def equal(a, b):
    # bool is an int subclass in Python, but JSON true is not the number 1.
    return type(a) is type(b) and (
        set(a) == set(b) and all(equal(a[k], b[k]) for k in a) if isinstance(a, dict)
        else len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
        if isinstance(a, list) else a == b)


def pointer(value, path):
    for raw in path.split('/')[1:]:
        if re.search(r'~(?![01])', raw):
            fail('Ongeldige JSON Pointer: ' + path)
        key = raw.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not re.fullmatch(r'0|[1-9][0-9]*', key):
                fail('Ongeldige array-index: ' + path)
            value = value[int(key)]
        elif isinstance(value, dict):
            value = value[key]
        else:
            fail('Pointer loopt door scalaire waarde: ' + path)
    return value


def check_schema(value, schema, location='$'):
    """Only the keywords used by our checked-in schemas, without remote lookup."""
    if '$ref' in schema:
        file, fragment = schema['$ref'].split('#', 1)
        if file not in ('common.schema.json','v4-common.schema.json'):
            fail('Onbekende schemareferentie')
        return check_schema(value, pointer(schema_file(file), fragment), location)
    if 'const' in schema and not equal(value, schema['const']):
        fail(location + ': verkeerde vaste waarde')
    if 'enum' in schema and not any(equal(value, x) for x in schema['enum']):
        fail(location + ': onbekende waarde ' + repr(value))
    types = {'object': lambda x: isinstance(x, dict), 'array': lambda x: isinstance(x, list),
             'string': lambda x: isinstance(x, str), 'null': lambda x: x is None,
             'number': lambda x: type(x) in (float, int) and math.isfinite(x)}
    if 'type' in schema:
        choices = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
        if not any(types[t](value) for t in choices):
            fail(location + ': verkeerd waardetype')
    if isinstance(value, dict):
        for key in schema.get('required', []):
            if key not in value:
                fail(location + ': ontbreekt ' + key)
        props = schema.get('properties', {})
        if schema.get('additionalProperties') is False and set(value) - set(props):
            fail(location + ': onbekende velden ' + repr(sorted(set(value) - set(props))))
        for key in value.keys() & props.keys():
            check_schema(value[key], props[key], location + '/' + key)
    elif isinstance(value, list) and 'items' in schema:
        for i, item in enumerate(value):
            check_schema(item, schema['items'], location + '/' + str(i))
    elif isinstance(value, str):
        if len(value) < schema.get('minLength', 0) or ('minLength' in schema and not value.strip()):
            fail(location + ': lege tekst')
        if 'pattern' in schema and not re.search(schema['pattern'], value):
            fail(location + ': verkeerd tekstformaat')


def index(rows, seen, label):
    result = {}
    for row in rows:
        key = row['id']
        if key in seen:
            fail('Dubbele record-ID: ' + key + ' (' + label + ')')
        seen.add(key)
        result[key] = row
    return result


def refs(values, targets, label):
    if len(values) != len(set(values)):
        fail(label + ': dubbele verwijzingen')
    if set(values) - set(targets):
        fail(label + ': ontbrekende verwijzingen ' + repr(sorted(set(values) - set(targets))))


def acyclic(graph, label):
    active, done = set(), set()

    def visit(node):
        if node in active:
            fail('Cyclus in ' + label + ': ' + node)
        if node in done:
            return
        active.add(node)
        for target in graph.get(node, []):
            visit(target)
        active.remove(node)
        done.add(node)
    for node in graph:
        visit(node)


def leaves(value, path):
    if value is None or value == [] or value == {}:
        return
    if isinstance(value, dict):
        for key, child in value.items():
            escaped = key.replace('~', '~0').replace('/', '~1')
            yield from leaves(child, path + '/' + escaped)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from leaves(child, path + '/' + str(i))
    else:
        yield path


def validate(folder,repository=None):
    folder = Path(folder)
    if folder.is_symlink() or not folder.is_dir():
        fail('Bundelmap ontbreekt of is een symlink')
    candidate={}
    manifest_path = folder / 'manifest.json'
    if manifest_path.is_file() and not manifest_path.is_symlink():
        candidate = read(manifest_path)
        if candidate.get('schema_version') == '3.1':
            check_schema(candidate, read(CONTRACTS / 'migratie-manifest.schema.json'))
            from verify_migration import validate_imported
            root = next((p for p in folder.resolve().parents if (p / 'catalogus.json').is_file() and (p / 'pool/index.json').is_file()), None)
            if root is None:
                fail('Gedeelde migratieopslag ontbreekt')
            return validate_imported(root, (folder.resolve() / 'manifest.json').relative_to(root).as_posix())
    wanted = {'manifest.json', *FILES}
    if {p.name for p in folder.iterdir()} != wanted:
        fail('Bundel vereist precies vijf vaste JSON-bestanden')
    version=candidate.get('schema_version') if manifest_path.is_file() else None
    if version not in ('3.0','4.0'):fail('Onbekende native contractversie')
    prefix='v4-' if version=='4.0' else ''
    data = {}
    for name in sorted(wanted):
        p = folder / name
        if p.is_symlink() or not p.is_file():
            fail('Onveilig/ontbrekend bestand: ' + name)
        data[name] = read(p)
        check_schema(data[name], read(CONTRACTS / (prefix+p.stem + '.schema.json')), name)
    m = data['manifest.json']
    check_time(m['reference_date'], 'peildatum')
    check_time(m['created_at'], 'aanmaakmoment', timestamp=True)
    for name in FILES:
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != m['files'][name]:
            fail('Hash wijkt af: ' + name)
        for key in ('schema_version','analysis_id', 'stand_id', 'revision'):
            if data[name][key] != m[key]:
                fail('Verkeerde stand/revisie: ' + name + '/' + key)
    a, b, d, models = [data[n] for n in FILES]
    if a['scope']['reference_date'] != m['reference_date']:
        fail('Peildatum verschilt tussen manifest en scope')
    seen = set()
    elements = index(a['elements'], seen, 'elementen')
    relations = index(a['relations'], seen, 'relaties')
    claims = index(a['claims'], seen, 'claims')
    documents = index(b['documents'], seen, 'brondocumenten')
    articles = index(b['articles'], seen, 'artikelen')
    passages = index(b['passages'], seen, 'passages')
    issues = index(a['issues'], seen, 'issues')
    subjects = elements | relations
    for doc in documents.values():
        check_time(doc['version_date'], doc['id'] + '/version_date')
        check_time(doc['retrieved_at'], doc['id'] + '/retrieved_at', timestamp=True)
        try:
            from source_store import source_bytes
            raw = source_bytes(doc,folder=folder,repository=repository)
        except (ValueError, TypeError) as exc:
            fail('Ongeldige base64: ' + doc['id'] + ': ' + str(exc))
        if hashlib.sha256(raw).hexdigest() != doc['sha256']:
            fail('Bronhash wijkt af: ' + doc['id'])
    for article in articles.values():
        refs([article['document_id']], documents, article['id'])
    for passage in passages.values():
        refs([passage['article_id']], articles, passage['id'])
        if passage['excerpt'] not in articles[passage['article_id']]['text']:
            fail('Citaat ontbreekt in eigen artikeltekst: ' + passage['id'])
    scope = a['scope']
    refs(scope['document_ids'], documents, 'documentselectie')
    refs(scope['article_ids'], articles, 'artikelselectie')
    for article_id in scope['article_ids']:
        if articles[article_id]['document_id'] not in scope['document_ids']:
            fail('Artikel buiten documentselectie: ' + article_id)
    for row in list(subjects.values()) + list(claims.values()) + list(issues.values()):
        refs(row['source_refs'], passages, row['id'])
    for row in list(subjects.values()) + list(claims.values()):
        for source in row['source_refs']:
            if passages[source]['article_id'] not in scope['article_ids']:
                fail('Bewijs buiten geselecteerde artikelen: ' + row['id'])
    rulebook = read(CONTRACTS / 'relaties.json')
    graphs = {t: {} for t in ('part_of', 'broader', 'specializes')}
    for rel in relations.values():
        refs([rel['source_id']], elements, rel['id'])
        refs([rel['target_id']], elements, rel['id'])
        if rel['source_id'] == rel['target_id']:
            fail('Zelfrelatie: ' + rel['id'])
        source, target = elements[rel['source_id']]['kind'], elements[rel['target_id']]['kind']
        if not any(('*' in p['source'] or source in p['source']) and
                   ('*' in p['target'] or target in p['target']) for p in rulebook[rel['type']]):
            fail('Verkeerde relatierichting/typen: ' + rel['id'])
        if rel['type'] in ('part_of', 'specializes') and source != target:
            fail('Geheel-deel/specialisatie tussen ongelijke soorten: ' + rel['id'])
        if rel['type'] in graphs:
            graphs[rel['type']].setdefault(rel['source_id'], []).append(rel['target_id'])
        if rel['type'] == 'accesses' and rel['properties'].get('access_type') not in (('read','write','read_write','unspecified') if version=='4.0' else ('read','write','read_write')):
            fail('Dataobjecttoegang mist access_type: ' + rel['id'])
    for label, graph in graphs.items():
        acyclic(graph, label)
    by_subject, premise_graph = {}, {}
    for claim in claims.values():
        refs([claim['subject_id']], subjects, claim['id'])
        try:
            value = pointer(subjects[claim['subject_id']], claim['field'])
        except (KeyError, IndexError, TypeError):
            fail('Claimpointer bestaat niet: ' + claim['id'])
        if not equal(value, claim['value']):
            fail('Claimwaarde wijkt af: ' + claim['id'])
        if not claim['rule_ids']:
            fail('Afleidingsregel ontbreekt: ' + claim['id'])
        if claim['basis'] != 'ontwerpkeuze' and not claim['source_refs']:
            fail('Bronbewijs ontbreekt: ' + claim['id'])
        refs(claim['premise_claim_ids'], claims, claim['id'])
        premise_graph[claim['id']] = claim['premise_claim_ids']
        if claim['basis'] == 'impliciet' and (not claim['premise_claim_ids'] or
                not (claim['uncertainty'] or '').strip() or not (claim['alternative'] or '').strip()):
            fail('Impliciete claim mist premissen/onzekerheid/alternatief: ' + claim['id'])
        if claim['status'] == 'onopgelost' and not any(
                x['status'] == 'open' and x['subject_id'] in (claim['id'], claim['subject_id']) for x in issues.values()):
            fail('Onopgeloste claim mist open issue: ' + claim['id'])
        by_subject.setdefault(claim['subject_id'], []).append(claim['field'])
    acyclic(premise_graph, 'premisseclaims')
    for subject in subjects.values():
        fields = ['name', 'description', 'properties'] if subject['id'] in elements else [
            'source_id', 'target_id', 'type', 'meaning', 'properties']
        for field in fields:
            for path in leaves(subject[field], '/' + field):
                if not any(path == p or path.startswith(p + '/') for p in by_subject.get(subject['id'], [])):
                    fail('Inhoudelijk veld mist claim: ' + subject['id'] + path)
    uris = set()
    for element in elements.values():
        props = element['properties']
        required = KINDS_PROPERTIES.get(element['kind'], '').split()
        if set(required) - set(props):
            fail('Typeprofiel mist eigenschappen: ' + element['id'] + ' ' + repr(sorted(set(required) - set(props))))
        if any(props[k] is None for k in required) and not any(
                i['status'] == 'open' and i['subject_id'] == element['id'] for i in issues.values()):
            fail('Onbekend typekenmerk mist open issue: ' + element['id'])
        if element['kind'] in ('concept', 'concept_scheme'):
            uri = props.get('uri')
            if not isinstance(uri, str) or not re.match(r'^(https?://[^/\s]+/\S*|urn:[^\s]+)$', uri) or uri in uris:
                fail('Ontbrekende/ongeldige/dubbele begrips-URI: ' + element['id'])
            uris.add(uri)
        if element['kind'] == 'concept' and not any(
                r['type'] == 'groups_concept' and r['source_id'] == element['id'] for r in relations.values()):
            fail('Begrip mist begrippenkader: ' + element['id'])
    for issue in issues.values():
        if issue['subject_id'] is not None:
            refs([issue['subject_id']], subjects | claims | documents | articles | passages, issue['id'])
        if issue['status'] == 'resolved' and not issue['resolution']:
            fail('Afgehandeld issue mist oplossing: ' + issue['id'])
    coverage = {}
    for row in a['coverage']:
        if row['article_id'] in coverage:
            fail('Dubbele artikeldekking')
        coverage[row['article_id']] = row
        refs(row['claim_refs'], claims, 'artikeldekking')
    if set(coverage) != set(scope['article_ids']):
        fail('Artikeldekking komt niet overeen met onderzoeksselectie')
    if not a['methods'] or len({x['id'] for x in a['methods']}) != len(a['methods']):
        fail('Methodebeschikbaarheid ontbreekt of is dubbel')
    review_ids = [r['criterion_id'] for r in a['reviews']]
    if len(review_ids) != len(set(review_ids)):
        fail('Dubbele reviewcriteria')
    for review in a['reviews']:
        check_time(review['reviewed_at'], 'review/' + review['criterion_id'], timestamp=True)
        if review['status'] != 'not_reviewed' and review['reviewed_at'] is None:
            fail('Uitgevoerde review mist tijdstip: ' + review['criterion_id'])
    if m['status'] == 'reviewed':
        required = {'G%02d' % i for i in range(1, 13)} | {r for c in claims.values() for r in c['rule_ids']}
        if version=='4.0':required|={r for model in models['models'] for d in model['decisions'] for r in d['rule_ids']}
        passed = {r['criterion_id'] for r in a['reviews'] if r['status'] in ('passed', 'not_applicable') and r['reviewed_at']}
        if not required <= passed or any(r['status'] == 'failed' for r in a['reviews']):
            fail('Reviewed vereist guardrail- en regelreviews')
        if any(c['status'] != 'tekstgecontroleerd' for c in claims.values()) or any(i['status'] == 'open' for i in issues.values()):
            fail('Reviewed bevat concept/onopgeloste inhoud of open issues')
        if any(x['status'] in ('unresolved', 'not_reviewed') for x in a['coverage']):
            fail('Reviewed bevat ononderzochte/onopgeloste artikelselectie')
    reading_docs = index(d['documents'], seen, 'leesdocumenten')
    for doc in reading_docs.values():
        sections = index(doc['sections'], seen, 'secties')
        for section in sections.values():
            refs(section['element_refs'], elements, section['id'])
            refs(section['claim_refs'], claims, section['id'])
            refs(section['source_refs'], passages, section['id'])
    if version=='4.0':
        from model_contract4 import validate_models
        validate_models(models['models'],elements,relations,claims,passages,scope,m['status']=='reviewed')
    else:
        model_index = index(models['models'], seen, 'modellen')
        for model in model_index.values():
            local = set()
            nodes = index(model['nodes'], local, 'modelnodes')
            edges = index(model['edges'], local, 'modeledges')
            for node in nodes.values():
                refs([node['element_id']], elements, node['id'])
                refs(node['claim_refs'], claims, node['id'])
                if not node['claim_refs'] or any(claims[c]['subject_id'] != node['element_id'] for c in node['claim_refs']):
                    fail('Modelnode mist eigen elementbewijs: ' + node['id'])
                if node['model_type'] != elements[node['element_id']]['kind'] and not any(
                        claims[c]['basis'] == 'ontwerpkeuze' and 'R14' in claims[c]['rule_ids'] for c in node['claim_refs']):
                    fail('Afwijkend modeltype mist expliciete R14-modelkeuze: ' + node['id'])
            for edge in edges.values():
                refs([edge['source_node_id']], nodes, edge['id'])
                refs([edge['target_node_id']], nodes, edge['id'])
                refs([edge['relation_id']], relations, edge['id'])
                refs(edge['claim_refs'], claims, edge['id'])
                rel = relations[edge['relation_id']]
                if not edge['claim_refs'] or any(claims[c]['subject_id'] != rel['id'] for c in edge['claim_refs']):
                    fail('Modeledge mist eigen relatiebewijs: ' + edge['id'])
                if edge['model_type'] != rel['type'] and not any(
                        claims[c]['basis'] == 'ontwerpkeuze' and 'R14' in claims[c]['rule_ids'] for c in edge['claim_refs']):
                    fail('Afwijkend modelrelatietype mist expliciete R14-modelkeuze: ' + edge['id'])
                if (nodes[edge['source_node_id']]['element_id'], nodes[edge['target_node_id']]['element_id']) != (rel['source_id'], rel['target_id']):
                    fail('Modeledge wijkt af van canonieke richting: ' + edge['id'])
    return {'status': 'passed', 'schema_version': version, 'analysis_id': m['analysis_id'],
            'stand_id': m['stand_id'], 'revision': m['revision'], 'bundle_status': m['status'],
            'counts': {'elements': len(elements), 'relations': len(relations), 'claims': len(claims),
                       'sources': len(passages), 'issues': len(issues)},
            'limits': ['Geen juridische juistheids-, volledigheids- of actualiteitscontrole.',
                       'Geen verificatie van menselijke review of volledige bronextractie.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    args = parser.parse_args()
    try:
        result = validate(args.bundle)
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
