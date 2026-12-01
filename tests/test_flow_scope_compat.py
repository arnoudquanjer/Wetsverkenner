"""Scope projection regressions: no legal inference, identity or source fallback."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from flow_readers import data_flows as f


class ScopeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.v = Path(self.tmp.name).resolve(); (self.v/'Analysis').mkdir()
        for name in ['Bron.md','Actor.md','Object.md','Rapport.md','Message.md']:
            (self.v/name).write_text('# '+name)
        (self.v/'Analysis/analyse.json').write_text('{}')
        self.a = dict(id='A', folder='Analysis', reference_date='2026-01-01',
            input_hashes={'Analysis/analyse.json':f.digest(b'{}')}, elements=[
                dict(id='E',name='Actor',kind='role',note_path='Actor.md'),
                dict(id='B',name='Object',kind='business_object',note_path='Object.md'),
                dict(id='DO',name='Bericht',kind='data_object',model_type='DataObject',note_path='Message.md',
                     properties=dict(specification_evidence=dict(message_id='MSG',standard_id='STD')))],
            sources=[dict(id='S1',note_path='Bron.md'),dict(id='S2',note_path='Bron.md',paragraph='2')])
        self.d = dict(schema_version='1.0',analysis_id='A',reference_date='2026-01-01',analysis_sha256=f.digest(b'{}'),
            gegevenssoorten=[dict(id='GS-1',name='Inhoud',definition='Grenzen',source_refs=['S1','S2'])],
            stromen=[dict(id='ST-1',name='Stroom',source='Eigen bron',target='Eigen ontvanger',source_id='E',gs_refs=['GS-1'],status='Bevoegd onder voorwaarden',basis='impliciet',conditions='Eigen voorwaarde',norm_conditions=[dict(exceptions=['Niet altijd'])],on_refs=['ON-1'])],
            gegevenshandelingen=[dict(id='GH-1',name='Handeling',basis='expliciet')],beperkingen=[dict(id='NB-1',name='Beperking',basis='expliciet')],
            onzekerheden=[dict(id='ON-1',question='Open vraag',affected_record_ids=['ST-1'])],
            modelmatches=[dict(id='REL-1',report_ref='ST-1',analysis_element_id='E',modelcategory='bedrijfsrol',source_id='E',target_id='ST-1',status='gekoppeld',basis='impliciet',meaning='Eigen relatie')],
            standaarden=[dict(id='STD',name='Standaard',status='Voorwaardelijk',management='Eigen beheer',legal_chain='Eigen keten',source_refs=['S2'])],
            berichten=[dict(id='MSG',name='Bericht',standard_id='STD',flow_refs=['ST-1'],function='Eigen functie')],modelkandidaten=[],technical_sources=[],extra='behouden')
        self.c = dict(schema_version='1.0',format='scope-json-v1',report='register.json',report_note='Rapport.md',routes=[dict(id='alle',name='Alle',flow_ids=['ST-1'])])
    def load(self):
        (self.v/'register.json').write_text(json.dumps(self.d))
        return f.load(self.v,self.a,self.c,{})
    def test_exact_preservation_and_fragment_identity(self):
        a,d=copy.deepcopy(self.a),copy.deepcopy(self.d);r,_=self.load()
        self.assertEqual(a,self.a); self.assertEqual(d,self.d); self.assertEqual(r['native_report'],d)
        self.assertEqual(r['flows'][0]['native_record'],d['stromen'][0])
        self.assertEqual(r['flows'][0]['fields']['Norm en status'],d['stromen'][0]['status'])
        self.assertEqual(r['flows'][0]['fields']['Bewijsniveau'],'impliciet')
        self.assertEqual({x['source_id'] for x in r['source_targets'].values()},{'S1','S2'})
        self.assertEqual(r['relations'][0]['fields']['Richting'],'E → ST-1')
        self.assertEqual(r['standards'][0]['messages'][0]['note_path'],'Message.md')
        self.assertEqual(r['standards_model_links'],[dict(standard_id='STD',message_id='MSG',entity_id='DO')])
        self.assertEqual(self.load(),self.load())
    def test_all_report_categories_have_explicit_matches(self):
        for report in ['GS-1','GH-1','NB-1']:
            m=self.d['modelmatches'][0];m.update(report_ref=report,source_id=report,target_id='B',analysis_element_id='B',modelcategory='bedrijfsobject')
            self.assertEqual(self.load()[0]['relations'][0]['analysis_id'],report)
    def test_explicit_data_object_match(self):
        m=self.d['modelmatches'][0];m.update(analysis_element_id='DO',modelcategory='dataobject',source_id='ST-1',target_id='DO')
        self.assertEqual(self.load()[0]['relations'][0]['target_id'],'DO')
        m['modelcategory']='bedrijfsobject'
        with self.assertRaises(ValueError):self.load()
    def test_candidate_not_promoted(self):
        self.d['modelmatches'][0]['status']='kandidaat'
        self.assertIsNone(self.load()[0]['relations'][0]['target_id'])
        m=self.d['modelmatches'][0];m.update(status='ontbreekt',analysis_element_id=None,source_id='ST-1',target_id=None)
        self.assertIsNone(self.load()[0]['relations'][0]['target_id'])
    def test_missing_message_mapping_not_guessed(self):
        self.a['elements'][2]['properties']={}
        r,_=self.load();self.assertNotIn('note_path',r['standards'][0]['messages'][0])
        self.assertEqual(r['standards_model_links'],[])
    def test_rejects_bad_bindings_and_references(self):
        original=copy.deepcopy(self.d)
        changes=[lambda d:d.update(analysis_sha256='0'*64), lambda d:d.update(analysis_id='other'),
            lambda d:d.update(reference_date='other'),lambda d:d['stromen'][0].update(gs_refs=['missing']),
            lambda d:d['gegevenssoorten'][0].update(source_refs=['missing']),
            lambda d:d['modelmatches'][0].update(analysis_element_id='missing'),
            lambda d:d['modelmatches'][0].update(modelcategory='event'),
            lambda d:d['modelmatches'][0].update(target_id='B'),
            lambda d:d['modelmatches'][0].update(status='zeker'),
            lambda d:d['berichten'][0].update(standard_id='missing'),
            lambda d:d['stromen'][0].update(on_refs=['missing']),
            lambda d:d['stromen'].append(copy.deepcopy(d['stromen'][0]))]
        for change in changes:
            self.d=copy.deepcopy(original);change(self.d)
            with self.assertRaises(ValueError):self.load()
        self.d=original;self.c['routes']=[]
        with self.assertRaises(ValueError):self.load()
    def test_technical_hash_and_nested_proof(self):
        (self.v/'tech.txt').write_text('exact')
        self.d['technical_sources']=[dict(id='TECH',local_path='tech.txt',sha256=f.digest(b'exact'))]
        self.load();(self.v/'tech.txt').write_text('changed')
        with self.assertRaises(ValueError):self.load()
        self.d['technical_sources']=[];self.d['stromen'][0]['proof']=dict(source=dict(source_refs=['missing']))
        with self.assertRaises(ValueError):self.load()


if __name__=='__main__':unittest.main()
