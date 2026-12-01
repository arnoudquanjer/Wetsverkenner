"""Behavioral contract tests using an explicitly fictional law."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from validate_bundle import FILES, read, validate
from seal_bundle import seal


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / 'bundle'
        shutil.copytree(ROOT / 'tests/fixtures/fictieve-regeling', self.folder)

    def write(self, name, data):
        (self.folder / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    def change(self, name, fn, rehash=True):
        data = read(self.folder / name)
        fn(data)
        self.write(name, data)
        if rehash:
            self.hash_manifest()

    def hash_manifest(self):
        m = read(self.folder / 'manifest.json')
        m['files'] = {name: hashlib.sha256((self.folder / name).read_bytes()).hexdigest() for name in FILES}
        self.write('manifest.json', m)

    def reject(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            validate(self.folder)

    def test_valid_fixture_and_no_writes(self):
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        self.assertEqual(validate(self.folder)['status'], 'passed')
        self.assertEqual(validate(self.folder), validate(self.folder))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    def test_hash_tampering(self):
        self.change('analyse.json', lambda a: a.update(revision='r2'), rehash=False)
        self.reject('Hash wijkt af')

    def test_cross_revision(self):
        self.change('bronnen.json', lambda a: a.update(revision='r2'))
        self.reject('Verkeerde stand/revisie')

    def test_reject_legacy_contract(self):
        self.change('analyse.json', lambda a: a.update(schema_version='2.2'))
        self.reject('verkeerde vaste waarde')

    def test_unknown_top_level_key(self):
        self.change('analyse.json', lambda a: a.update(hidden_sidecar='elsewhere'))
        self.reject('onbekende velden')

    def test_missing_claim_for_new_property(self):
        self.change('analyse.json', lambda a: a['elements'][0].update(description='Andere uitspraak'))
        self.reject('Claimwaarde wijkt af')

    def test_missing_field_evidence(self):
        self.change('analyse.json', lambda a: a.update(claims=a['claims'][1:]))
        self.reject('mist claim')

    def test_pointer_must_exist(self):
        self.change('analyse.json', lambda a: a['claims'][0].update(field='/niet-bestaand'))
        self.reject('Claimpointer bestaat niet')

    def test_bool_is_not_number(self):
        def mutate(a):
            a['elements'][0]['properties']['deadline']['duration'] = True
        self.change('analyse.json', mutate)
        self.reject('Claimwaarde wijkt af')

    def test_duplicate_ids(self):
        self.change('analyse.json', lambda a: a['elements'].append(copy.deepcopy(a['elements'][0])))
        self.reject('Dubbele record-ID')

    def test_missing_source(self):
        self.change('analyse.json', lambda a: a['claims'][0].update(source_refs=['SRC-onbekend']))
        self.reject('ontbrekende verwijzingen')

    def test_explicit_claim_requires_source(self):
        self.change('analyse.json', lambda a: a['claims'][0].update(source_refs=[]))
        self.reject('Bronbewijs ontbreekt')

    def test_implicit_claim_requires_premises(self):
        self.change('analyse.json', lambda a: a['claims'][3].update(basis='impliciet'))
        self.reject('mist premissen')

    def test_implicit_claim_with_real_premise(self):
        self.change('analyse.json', lambda a: a['claims'][3].update(
            basis='impliciet', premise_claim_ids=['CLM-demo-1'],
            uncertainty='De precieze procesgrens is niet voorgeschreven.',
            alternative='Een afzonderlijke beslisactiviteit is ook denkbaar.'))
        self.assertEqual(validate(self.folder)['status'], 'passed')

    def test_premise_cycles(self):
        def mutate(a):
            a['claims'][0]['premise_claim_ids'] = ['CLM-demo-2']
            a['claims'][1]['premise_claim_ids'] = ['CLM-demo-1']
        self.change('analyse.json', mutate)
        self.reject('Cyclus in premisseclaims')

    def test_quote_must_be_in_own_article(self):
        self.change('bronnen.json', lambda b: b['passages'][0].update(excerpt='Een verzonnen citaat.'))
        self.reject('Citaat ontbreekt')

    def test_source_bytes_hash(self):
        self.change('bronnen.json', lambda b: b['documents'][0].update(sha256='0' * 64))
        self.reject('Bronhash wijkt af')

    def test_base64(self):
        self.change('bronnen.json', lambda b: b['documents'][0].update(raw_base64='%%%'))
        self.reject('Ongeldige base64')

    def test_evidence_not_from_other_scope(self):
        self.change('analyse.json', lambda a: a['scope'].update(article_ids=[]))
        self.reject('Bewijs buiten geselecteerde artikelen')

    def test_coverage_exact_selection(self):
        self.change('analyse.json', lambda a: a.update(coverage=[]))
        self.reject('Artikeldekking')

    def test_relation_direction(self):
        def mutate(a):
            r = a['relations'][0]
            r['source_id'], r['target_id'] = r['target_id'], r['source_id']
            for c in a['claims']:
                if c['subject_id'] == r['id'] and c['field'] in ('/source_id', '/target_id'):
                    c['value'] = r[c['field'][1:]]
        self.change('analyse.json', mutate)
        self.reject('Verkeerde relatierichting')

    def test_hierarchy_cycle(self):
        def mutate(a):
            a['elements'].append(dict(a['elements'][1], id='PROC-demo-2'))
            a['relations'] = [dict(a['relations'][0], id='REL-1', source_id='PROC-demo-1', target_id='PROC-demo-2', type='part_of'),
                              dict(a['relations'][0], id='REL-2', source_id='PROC-demo-2', target_id='PROC-demo-1', type='part_of')]
        self.change('analyse.json', mutate)
        self.reject('Cyclus in part_of')

    def test_reviewed_cannot_be_set_without_review(self):
        self.change('manifest.json', lambda m: m.update(status='reviewed'))
        self.reject('Reviewed vereist')

    def test_reviewed_draft_claims_still_rejected(self):
        def mutate(a):
            a['reviews'] = [{'criterion_id': c, 'status': 'passed', 'reviewer': 'Testagent',
                'reviewer_kind': 'agent', 'reviewed_at': '2026-12-01T10:00:00Z',
                'finding': 'Fictieve review voor een negatieve test.'}
                for c in ['G%02d' % i for i in range(1, 13)] + ['R01', 'R03']]
        self.change('analyse.json', mutate)
        self.change('manifest.json', lambda m: m.update(status='reviewed'))
        self.reject('Reviewed bevat concept')

    def test_dangling_model_target(self):
        self.change('modellen.json', lambda m: m['models'][0]['nodes'][0].update(element_id='ONBEKEND'))
        self.reject('ontbrekende verwijzingen')

    def test_model_direction(self):
        self.change('modellen.json', lambda m: m['models'][0]['edges'][0].update(source_node_id='n2', target_node_id='n1'))
        self.reject('canonieke richting')

    def test_archimate_type_cannot_be_invented_without_model_claim(self):
        self.change('modellen.json', lambda m: m['models'][0]['nodes'][0].update(model_type='BusinessProcess'))
        self.reject('R14-modelkeuze')

    def test_reading_document_source(self):
        self.change('documenten.json', lambda d: d['documents'][0]['sections'][0].update(source_refs=['NIET-BESTAAND']))
        self.reject('ontbrekende verwijzingen')

    def test_non_json_sidecar(self):
        (self.folder / 'extra.md').write_text('Geen sidecar toegestaan')
        self.reject('precies vijf')

    def test_duplicate_json_keys(self):
        (self.folder / 'analyse.json').write_text('{"revision":"r1","revision":"r2"}')
        self.reject('Dubbele JSON-sleutel')

    def test_nonfinite_json(self):
        (self.folder / 'analyse.json').write_text('{"revision": 1e999}')
        self.reject('Niet-eindig JSON-getal')

    def test_bad_date(self):
        self.change('manifest.json', lambda m: m.update(created_at='gisteren'))
        self.reject('Ongeldige datum/tijd')

    def test_payload_symlink(self):
        target = self.folder / 'bronnen.json'
        target.unlink()
        target.symlink_to(ROOT / 'tests/fixtures/fictieve-regeling/bronnen.json')
        self.reject('Onveilig/ontbrekend bestand')

    def test_seal_refuses_overwrite(self):
        before = (self.folder / 'manifest.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'nog geen manifest'):
            seal(self.folder, {})
        self.assertEqual(before, (self.folder / 'manifest.json').read_bytes())

    def test_seal_and_validation_failure_cleanup(self):
        metadata = read(self.folder / 'manifest.json')
        metadata.pop('files')
        (self.folder / 'manifest.json').unlink()
        self.assertEqual(seal(self.folder, metadata)['status'], 'passed')
        (self.folder / 'manifest.json').unlink()
        a = read(self.folder / 'analyse.json'); a['revision'] = 'r2'; self.write('analyse.json', a)
        with self.assertRaisesRegex(ValueError, 'Verkeerde stand/revisie'):
            seal(self.folder, metadata)
        self.assertFalse((self.folder / 'manifest.json').exists())

    def test_cli_emits_json_and_nonzero_on_failure(self):
        self.change('analyse.json', lambda a: a.update(revision='r2'), rehash=False)
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/validate_bundle.py'), str(self.folder)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)['status'], 'failed')
        self.assertEqual(result.stderr, '')

    def test_source_extraction_without_legal_analysis(self):
        def mutate(a):
            a.update(elements=[], relations=[], claims=[], reviews=[])
            a['coverage'][0].update(status='not_reviewed', claim_refs=[])
            a['methods'] = [{'id': 'bronnen', 'status': 'reviewed',
                             'reasoning': 'Alleen bronextractie, geen inhoudelijke afleiding.'}]
        self.change('analyse.json', mutate)
        self.change('documenten.json', lambda d: d.update(documents=[]))
        self.change('modellen.json', lambda m: m.update(models=[]))
        self.assertEqual(validate(self.folder)['counts']['elements'], 0)

    def test_unknown_profile_field_requires_issue(self):
        def mutate(a):
            a['elements'][1]['properties']['trigger'] = None
            a['claims'][5]['value'] = copy.deepcopy(a['elements'][1]['properties'])
        self.change('analyse.json', mutate)
        self.reject('Onbekend typekenmerk mist open issue')

    def test_unknown_profile_field_with_issue_is_valid_draft(self):
        def mutate(a):
            a['elements'][1]['properties']['trigger'] = None
            a['claims'][5]['value'] = copy.deepcopy(a['elements'][1]['properties'])
            a['issues'].append({'id': 'ISS-onbekende-trigger', 'subject_id': 'PROC-demo-1',
                'category': 'onbekend', 'description': 'De aanleiding is nog niet onderzocht.',
                'source_refs': [], 'status': 'open', 'resolution': None})
        self.change('analyse.json', mutate)
        self.assertEqual(validate(self.folder)['bundle_status'], 'draft')

    def test_concepts_integrate_without_sidecar_and_keep_uri(self):
        def mutate(a):
            scheme = dict(a['elements'][1], id='SCHEME-demo', kind='concept_scheme',
                name='Oefenkader', description='Kader voor het fictieve voorbeeld.',
                properties={'uri': 'urn:uuid:bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'scope': 'Fictieve oefentekst'})
            concept = dict(scheme, id='CONCEPT-demo', kind='concept', name='Aanvraag',
                properties={'uri': 'urn:uuid:aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
                    'preferred_label': 'Aanvraag', 'definition': 'Een fictief verzoek om een beslissing.',
                    'explanation': 'Het gaat om een oefenvoorbeeld.', 'scope': 'Fictieve oefentekst',
                    'literal_definition': ''})
            relation = dict(a['relations'][0], id='REL-kader', source_id='CONCEPT-demo',
                            target_id='SCHEME-demo', type='groups_concept', meaning='Begrip hoort bij het oefenkader.')
            a['elements'].extend([scheme, concept]); a['relations'].append(relation)
            for subject, fields in [(scheme, ['name','description','properties']),
                                    (concept, ['name','description','properties']),
                                    (relation, ['source_id','target_id','type','meaning'])]:
                for field in fields:
                    a['claims'].append(dict(a['claims'][3], id='CLM-extra-' + str(len(a['claims'])),
                        subject_id=subject['id'], field='/' + field, value=subject[field], rule_ids=['R10']))
        self.change('analyse.json', mutate)
        before = read(self.folder / 'analyse.json')['elements'][-1]['properties']['uri']
        self.assertEqual(validate(self.folder)['counts']['elements'], 4)
        self.assertEqual(read(self.folder / 'analyse.json')['elements'][-1]['properties']['uri'], before)

    def test_valid_review_remains_agent_review(self):
        def mutate(a):
            for claim in a['claims']:
                claim['status'] = 'tekstgecontroleerd'
            for issue in a['issues']:
                issue.update(status='resolved', resolution='Uitsluitend als fictief testvoorbeeld beoordeeld.')
            a['reviews'] = [{'criterion_id': c, 'status': 'passed', 'reviewer': 'Testagent',
                'reviewer_kind': 'agent', 'reviewed_at': '2026-12-01T10:00:00Z',
                'finding': 'Fictieve technische test, geen echte juridische accordering.'}
                for c in ['G%02d' % i for i in range(1, 13)] + ['R01', 'R03']]
        self.change('analyse.json', mutate)
        self.change('manifest.json', lambda m: m.update(status='reviewed'))
        self.assertEqual(validate(self.folder)['bundle_status'], 'reviewed')
        self.assertTrue(all(r['reviewer_kind'] == 'agent' for r in read(self.folder / 'analyse.json')['reviews']))


if __name__ == '__main__':
    unittest.main()
