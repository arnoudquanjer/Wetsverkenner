"""Portable contract regressions and read-only converter/reader integration.

Never bind a contract test to a user's mutable workstand or assume that its
register has a particular filename/profile. All fixtures live in TemporaryDirectory.
"""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from flow_readers import data_flows as f


class RegisterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name).resolve()
        for name in ['analyse.json','Bron.md','Actor.md','Rapport.md']:
            (self.v/name).write_text('# '+name)
        # folder must point to the exact analysis file, even in a tiny fixture.
        (self.v/'Analysis').mkdir(); (self.v/'Analysis/analyse.json').write_text('{}')
        self.a = dict(id='A',folder='Analysis',reference_date='2026-01-01',input_hashes={'Analysis/analyse.json':f.digest(b'{}')},elements=[dict(id='E',name='Actor',kind='actor',note_path='Actor.md')],sources=[dict(id='S1',note_path='Bron.md'),dict(id='S2',note_path='Bron.md',paragraph='2')])
        self.d = dict(schema_version='1.0',scope=dict(analysis_id='A',reference_date='2026-01-01',analysis_sha256=f.digest(b'{}')),species=[dict(id='GS-1',name='Inhoud',definition='Grenzen',object_key='E',source_refs=['S1','S2'])],flows=[dict(id='ST-1',name='Stroom',source='Eigen bron',destination='Eigen ontvanger',species_ids=['GS-1'],norm='Bevoegd onder voorwaarden',basis='Expliciet',uncertainties=['ON-1'])],operations=[],restrictions=[],relations=[dict(id='REL-1',report_id='ST-1',target_id='E',target_kind='actor',note_path='Actor.md',match_status='gekoppeld',direction='E → ST-1',meaning='Eigen relatie')],issues=[dict(id='ON-1',question='Open vraag',affected_ids=['ST-1'])],evidence=[dict(id='EV-1',subject_id='ST-1',field='/source',value='Eigen bron',source_refs=['S2'],status='Eigen bewijsstatus')],standards=dict(standards=[]),extra='behouden')
        self.c = dict(schema_version='1.0',format='register-json-v1',report='register.json',report_note='Rapport.md',routes=[dict(id='alle',name='Alle',flow_ids=['ST-1'])])
    def load(self):
        (self.v/'register.json').write_text(json.dumps(self.d))
        return f.load(self.v,self.a,self.c,{})
    def test_preserves_and_disambiguates_without_guessing(self):
        before=copy.deepcopy(self.d); r,_=self.load()
        self.assertEqual(r['native_report'],before); self.assertEqual(self.d,before)
        self.assertEqual(r['flows'][0]['evidence'],self.d['evidence'])
        self.assertEqual(r['relations'][0]['fields']['Richting'],'E → ST-1')
        self.assertEqual(len(r['relations']),1) # object_key never creates a match
        self.assertEqual({v['source_id'] for v in r['source_targets'].values()},{'S1','S2'})
        self.assertEqual(self.load(),self.load())
    def test_refuses_binding_identity_evidence_and_routes(self):
        original=copy.deepcopy(self.d)
        for change in [lambda d:d['scope'].update(analysis_sha256='0'*64),lambda d:d['scope'].update(analysis_id='other'),lambda d:d['scope'].update(reference_date='other'),lambda d:d['flows'][0].update(species_ids=['missing']),lambda d:d['species'][0].update(source_refs=['missing']),lambda d:d['relations'][0].update(note_path='Bron.md'),lambda d:d['relations'][0].update(target_kind='role'),lambda d:d['evidence'][0].update(value='altered'),lambda d:d['issues'][0].update(affected_ids=['missing']),lambda d:d['flows'].append(copy.deepcopy(d['flows'][0]))]:
            self.d=copy.deepcopy(original);change(self.d)
            with self.assertRaises(ValueError):self.load()
        self.d=original;self.c['routes']=[]
        with self.assertRaises(ValueError):self.load()
    def test_standard_model_links_require_explicit_candidate(self):
        self.d['standards']=dict(standards=[dict(id='STD',name='Standaard',messages=[dict(id='MSG',stream_ids=['ST-1'])])],all_data_object_candidates=[dict(id='CAND',technical_message_id='MSG')])
        self.a['elements'][0]['properties']=dict(standard_id='STD',report_candidate_id='CAND')
        r,_=self.load()
        self.assertEqual(r['standards_model_links'],[dict(standard_id='STD',message_id='MSG',entity_id='E')])
        self.a['elements'][0]['properties']['report_candidate_id']='other'
        self.assertEqual(self.load()[0]['standards_model_links'],[])
        self.a['elements'][0]['properties']=dict(standard_id='OTHER',report_candidate_id='CAND')
        with self.assertRaises(ValueError):self.load()

    def test_top_level_binding_is_not_silently_treated_as_scope_contract(self):
        # A similarly named register with top-level binding is NOT register-json-v1.
        scope = self.d.pop('scope')
        self.d.update(scope)
        with self.assertRaisesRegex(ValueError, 'exacte analysestand/hash'):
            self.load()


if __name__=='__main__':unittest.main()
