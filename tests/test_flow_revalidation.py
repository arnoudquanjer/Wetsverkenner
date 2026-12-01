import copy
import unittest
import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from flow_readers import revalidation as R

class DependencyRevalidationTests(unittest.TestCase):
 def setUp(self):
  self.report={'relations':[{'match_status':'gekoppeld','target_id':'OBJ'},{'match_status':'ambigu','target_id':'CANDIDATE'}],'norm_coverage':[{'norm_id':'NORM'}],'process_coverage':[{'process_id':'PROC'}]}
  self.analysis={'analysis_id':'ANA','scope':{'reference_date':'2026-07-01'},'sources':[{'id':'SRC','quote':'Exact original quote'}],
   'elements':[{'id':i,'description':'Original '+i} for i in ['OBJ','NORM','PROC']]}
  self.cert={'analysis_id':'ANA','reference_date':'2026-07-01','dependencies':{'scope_sha256':R.semantic_hash(self.analysis['scope']),'sources_sha256':R.semantic_hash(self.analysis['sources']),
   'elements':{r['id']:R.semantic_hash(r) for r in self.analysis['elements']}}}
 def test_unrelated_additions_do_not_rewrite_or_invalidate_report_dependencies(self):
  before=copy.deepcopy(self.analysis);current=copy.deepcopy(before);current['elements'].append({'id':'NEW','kind':'data_object'})
  R.verify_dependencies(self.report,current,before,self.cert);self.assertEqual(before,self.analysis)
 def test_changed_norm_is_rejected(self):
  current=copy.deepcopy(self.analysis);current['elements'][1]['description']='Changed duty'
  with self.assertRaisesRegex(ValueError,'NORM'):R.verify_dependencies(self.report,current,self.analysis,self.cert)
 def test_changed_source_quote_is_rejected(self):
  current=copy.deepcopy(self.analysis);current['sources'][0]['quote']='Other text'
  with self.assertRaisesRegex(ValueError,'bronbewijs'):R.verify_dependencies(self.report,current,self.analysis,self.cert)
 def test_missing_dependency_in_certificate_is_rejected(self):
  del self.cert['dependencies']['elements']['OBJ']
  with self.assertRaisesRegex(ValueError,'exact alle'):R.verify_dependencies(self.report,self.analysis,self.analysis,self.cert)
 def test_modified_comparison_snapshot_is_rejected(self):
  old=copy.deepcopy(self.analysis);old['elements'][2]['description']='Other process'
  with self.assertRaisesRegex(ValueError,'PROC'):R.verify_dependencies(self.report,self.analysis,old,self.cert)
 def test_hash_mismatch_without_validated_archive_binding_is_not_accepted(self):
  self.assertFalse(R.accepts(SimpleNamespace(archive=SimpleNamespace()),{'analysis_sha256':'old'},b'{}','new'))
 def test_binding_does_not_apply_to_another_report_or_hash(self):
  archive=SimpleNamespace(validated_binding={'profile':R.PROFILE,'target_analysis_sha256':'new','original_report_analysis_sha256':'old','report_sha256':R.hashlib.sha256(b'{}').hexdigest()})
  root=SimpleNamespace(archive=archive)
  self.assertTrue(R.accepts(root,{'analysis_sha256':'old'},b'{}','new'))
  self.assertFalse(R.accepts(root,{'analysis_sha256':'old'},b'{"other":1}','new'))
  self.assertFalse(R.accepts(root,{'analysis_sha256':'old'},b'{}','another-analysis'))
 def test_sealed_publication_checks_projection_and_preserves_report(self):
  import tempfile,json,gzip,base64,hashlib
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);report={**self.report,'scope':{'analysis_sha256':'earlier'}};report_raw=json.dumps(report).encode()
   projected=json.dumps(self.analysis).encode();projection=root/'projection.json'
   projection.write_text(json.dumps({'encoding':'gzip-base64-json-v1','data':base64.b64encode(gzip.compress(projected)).decode()}))
   cert={**self.cert,'schema_version':'1.0','profile':R.PROFILE,'stand_id':'STAND','target_analysis_sha256':'current','original_report_analysis_sha256':'earlier','report_sha256':hashlib.sha256(report_raw).hexdigest(),
    'comparison_snapshot':{'dependency_projection':{'path':'projection.json','sha256':hashlib.sha256(projection.read_bytes()).hexdigest(),'decoded_sha256':hashlib.sha256(projected).hexdigest()}}}
   publication=root/'certificate.json';publication.write_text(json.dumps(cert))
   entry={'config':{'report':'report.json'},'dependency_revalidation':{'path':'certificate.json','sha256':hashlib.sha256(publication.read_bytes()).hexdigest()}}
   manifest={'analysis_id':'ANA','stand_id':'STAND','reference_date':'2026-07-01','origin':{'analysis_sha256':'current','analysis_path':'analysis.json'}}
   stored={'report.json':report_raw,'analysis.json':projected};archive=SimpleNamespace(bytes=lambda path:stored[path])
   R.prepare(archive,root,entry,manifest);self.assertEqual(stored['report.json'],report_raw)
   self.assertTrue(R.accepts(SimpleNamespace(archive=archive),report['scope'],report_raw,'current'))
   projection.write_text('{}')
   with self.assertRaisesRegex(ValueError,'projectie gewijzigd'):R.prepare(archive,root,entry,manifest)
   publication.write_text('{}')
   with self.assertRaisesRegex(ValueError,'Herbindingsbewijs gewijzigd'):R.prepare(archive,root,entry,manifest)
if __name__=='__main__':unittest.main()
