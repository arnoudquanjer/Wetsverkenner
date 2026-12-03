"""Evidence-bound reading models from the selected analysis; no new derivation."""
import copy
from detail_service import selected_records
import reading_models
import event_navigation
from read_analysis import native_collection


def references(value, field):
    result = set()
    if isinstance(value, dict):
        for key, child in value.items():
            if key == field:
                result.update(child)
            else:
                result.update(references(child, field))
    elif isinstance(value, list):
        for child in value:
            result.update(references(child, field))
    return result


def load(reader, analysis, manifest, graph):
    model = graph.get('reading_models')
    if model is None:
        elements = list(reader.records(analysis['collections']['elements']))
        relations = list(reader.records(analysis['collections']['relations']))
        ids = event_navigation.subjects(elements, relations)
        claims = list(selected_records(reader, analysis['collections']['claims'], 'subject_id', ids))
        return event_navigation.build(elements, relations, claims,
            list(reader.records(analysis['collections']['sources'])), manifest, graph,
            list(reader.records(analysis['collections']['issues'])))
    # Metadata and collections are verified by the stand reader. Only canonical
    # records participate; architectural aliases cannot satisfy missing evidence.
    elements = list(reader.records(analysis['collections']['elements']))
    relations = list(reader.records(analysis['collections']['relations']))
    evidence = list(selected_records(reader, analysis['collections']['claims'], 'id', references(model, 'evidence_refs')))
    original = {'analysis_id': manifest['analysis_id'], 'scope': {'reference_date': manifest['reference_date']},
                'reading_models': model, 'elements': elements, 'relations': relations,
                'sources': [{'id': key} for key in graph['sources']], 'claims': evidence}
    reading_models.load(original)
    ids = references(model, 'record_refs') | references(model, 'event_refs') | references(model, 'process_refs')
    ids.update(row['event_id'] for row in model.get('event_coverage', []))
    relation_ids = references(model, 'entry_relation_refs') | references(model, 'relation_refs')
    source_ids = references(model, 'source_refs')
    source_labels = {}
    for source in reader.records(analysis['collections']['sources']):
        if source['id'] not in source_ids:
            continue
        parts = [graph.get('law_labels', {}).get(source.get('law_id'), source.get('law_id') or source['id'])]
        for field, label in (('article', 'artikel'), ('paragraph', 'lid'), ('item', 'onderdeel')):
            if source.get(field):
                parts.append(label + ' ' + str(source[field]))
        source_labels[source['id']] = ' · '.join(parts)
    return {'available': True, 'events_available': 'event_clusters' in model, 'model': model,
            'elements': [{k: e[k] for k in ('id', 'name', 'kind', 'basis', 'source_refs') if k in e} for e in elements if e['id'] in ids],
            'relations': [r for r in relations if r['id'] in relation_ids], 'claims': evidence,
            'source_labels': source_labels,
            'origin': {'analysis_sha256': manifest.get('origin', {}).get('analysis_sha256'), 'profile': 'embedded-reading-models-v1'}}


def load_native(folder, analysis, manifest, graph):
    return event_navigation.build(analysis['elements'], analysis['relations'], analysis['claims'],
        native_collection(folder, manifest, 'sources'), manifest, graph, analysis['issues'])


def project(data, allowed=None, unknown=None):
    """Select by own work records only; retain complete models and all evidence."""
    result = copy.copy(data)
    if not data['available']:
        return result
    elements = {e['id']: e for e in data['elements']}
    def work(model):
        refs = references(model.get('flow', []), 'record_refs')
        if 'event_refs' not in model:
            refs.update(model.get('process_refs', []))
        return {key for key in refs if elements[key]['kind'] in ('process', 'activity')}
    invalid = any((unknown or {}).values())
    matches = lambda model: not invalid and (allowed is None or bool(work(model) & allowed))
    result['visible_clusters'] = [c['id'] for c in data['model'].get('event_clusters', []) if matches(c)]
    result['visible_reviewed_events'] = [c['id'] for c in data['model'].get('reviewed_events', []) if matches(c)]
    result['visible_topics'] = [t['id'] for t in data['model']['topics'] if matches(t)]
    result['matching_work'] = sorted({e['id'] for e in data['elements'] if e['kind'] in ('process', 'activity') and not invalid and (allowed is None or e['id'] in allowed)})
    result['unavailable_choices'] = unknown or {}
    return result
