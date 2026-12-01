import copy,json,tempfile,unittest
from pathlib import Path
from flow_readers import data_flows as f
class NativeFlowsTest(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.v=Path(self.t.name).resolve()
  self.a=dict(id='A',reference_date='2026-01-01',elements=[dict(id='E',name='Actor',kind='actor',note_path='Actor.md')],sources=[dict(id='S',note_path='Bron.md')])
  for p in ['Actor.md','Bron.md','Rapport.md']:(self.v/p).write_text('# '+p)
  self.d=dict(schema_version='1.0',analysis_id='A',reference_date='2026-01-01',gegevenssoorten=[dict(id='GS-1',name='Inhoud',definition='Afbakening',source_refs=['S'])],stromen=[dict(id='ST-1',name='Overdracht',source='Letterlijke bron',target='Letterlijke ontvanger',source_id='E',gs_refs=['GS-1'],basis='expliciet',status='normatieve overdracht; feitelijke uitvoering niet vastgesteld',conditions='Voorwaarde',uncertainty='Eigen onzekerheid',source_refs=['S'])],onzekerheden=[dict(id='ISS-1',description='Eigen open vraag')],modelmatches=[dict(id='REL-1',report_ref='ST-1',actor_refs=['E'],status='Alleen bestaande match',source_refs=['S'])],coverage_statement='Begrensde dekking',extra={'niet_verliezen':'origineel'})
  self.c=dict(schema_version='1.0',format='native-json-v1',report='Register.json',report_note='Rapport.md',routes=[dict(id='alle',name='Alle records',flow_ids=['ST-1'])])
 def load(self):
  (self.v/'Register.json').write_text(json.dumps(self.d));return f.load(self.v,self.a,self.c,{})
 def test_read_only_projection_preserves_original_meaning(self):
  before=copy.deepcopy(self.d);r,inputs=self.load();self.assertEqual(before,r['native_report']);self.assertEqual(r['flows'][0]['fields']['Norm en status'],self.d['stromen'][0]['status']);self.assertEqual(r['flows'][0]['fields']['Onzekerheid'],'Eigen onzekerheid');self.assertEqual(r['flows'][0]['source'],'Letterlijke bron');self.assertEqual(r['relations'][0]['fields']['Richting'],'E → ST-1');self.assertIn('Register.json',inputs);self.assertIn('Rapport.md',inputs);self.assertEqual(r['report_format'],'native-json-v1');self.assertEqual(before,self.d);self.assertEqual(self.load(),self.load())
 def test_binding_and_missing_references_fail_closed(self):
  original=copy.deepcopy(self.d)
  for change in [lambda d:d.update(analysis_id='Other'),lambda d:d.update(reference_date='2025-01-01'),lambda d:d['stromen'][0].update(gs_refs=['missing']),lambda d:d['stromen'][0].update(source_refs=['missing']),lambda d:d['modelmatches'][0].update(actor_refs=['missing']),lambda d:d['stromen'][0].update(basis=None),lambda d:d['stromen'].append(copy.deepcopy(d['stromen'][0]))]:
   self.d=copy.deepcopy(original);change(self.d)
   with self.assertRaises(ValueError):self.load()
 def test_incomplete_routes_and_unknown_format_refused(self):
  self.c['routes']=[]
  with self.assertRaises(ValueError):self.load()
  self.c['format']='unknown'
  with self.assertRaises(ValueError):self.load()
 def test_ambiguous_evidence_is_not_guessed(self):
  self.a['sources'].append(dict(id='S2',note_path='Bron.md'));self.d['stromen'][0]['source_refs'].append('S2')
  with self.assertRaises(ValueError):self.load()
if __name__=='__main__':unittest.main()
