"""Fictional date-comparison tests: evidence gates and exact revision binding."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import change_overview as overview

class ChangeOverviewTests(unittest.TestCase):
 def setUp(self):
  self.entry={'sha256':'a'*64,'stand_id':'fiction','revision':'r2'}
  self.manifest={'reference_date':'2027-01-01','status':'draft'}
  meta={'assessment_profile':overview.PROFILE,'section':'metadata','target_manifest_sha256':'a'*64,'target_stand_id':'fiction','target_revision':'r2','from_date':'2026-12-31','to_date':'2027-01-01','knowledge_date':'2026-12-03'}
  row={'assessment_profile':overview.PROFILE,'section':'confirmed','effective_date':'2027-01-01','evidence_groups':{'before':['S1'],'after':['S2'],'timing':['S3']}}
  self.analysis={'elements':[{'id':'META','kind':'assessment','properties':meta,'source_refs':[]},{'id':'ROW','kind':'assessment','properties':row,'source_refs':['S1','S2','S3']}],'claims':[],'issues':[{'id':'OPEN'}]}
  self.sources={'documents':[{'id':'D','title':'Fictieve bron','official_url':'https://example.invalid','validity_status':'unconfirmed'}],'articles':[{'id':'A','document_id':'D','locator':'artikel 1'}],'passages':[{'id':s,'article_id':'A','excerpt':s+' exact citaat'} for s in ['S1','S2','S3']]}
  self.claims()
 def claims(self):
  self.analysis['claims']=[{'subject_id':e['id'],'field':'/properties','value':copy.deepcopy(e['properties'])} for e in self.analysis['elements']]
 def project(self):return overview.project(self.analysis,self.sources,self.manifest,self.entry,{})
 def test_separate_rubrics_keep_exact_evidence_and_uncertainty(self):
  for key in ['conditional','proposals','not_new']:
   self.analysis['elements'].append({'id':key,'kind':'assessment','source_refs':['S1'],'properties':{'assessment_profile':overview.PROFILE,'section':key,'effective_date':None}})
  self.claims();result=self.project()
  self.assertEqual(result['counts']['confirmed'],1);self.assertEqual(result['counts']['proposals'],1)
  self.assertEqual(result['records'][0]['sources'][0]['quote'],'S1 exact citaat')
  self.assertEqual(result['records'][0]['sources'][0]['source_status'],'unconfirmed')
  self.assertEqual(result['issues'],self.analysis['issues']);self.assertEqual(result['manifest']['status'],'draft')
 def test_no_before_after_or_timing_cannot_be_confirmed(self):
  for key in ['before','after','timing']:
   saved=copy.deepcopy(self.analysis);self.analysis['elements'][1]['properties']['evidence_groups'][key]=[];self.claims()
   with self.assertRaisesRegex(ValueError,'oude/nieuwe'):self.project()
   self.analysis=saved
 def test_expected_date_is_not_confirmation_for_another_date(self):
  self.analysis['elements'][1]['properties']['effective_date']='2027-07-01';self.claims()
  with self.assertRaisesRegex(ValueError,'ingangsbron'):self.project()
 def test_changed_revision_or_missing_claim_is_rejected(self):
  self.entry['revision']='r3'
  with self.assertRaisesRegex(ValueError,'bronanalyse'):self.project()
  self.entry['revision']='r2';self.analysis['claims'].pop()
  with self.assertRaisesRegex(ValueError,'veldbewijs'):self.project()
 def test_reverse_dates_and_unbound_evidence_rejected(self):
  self.analysis['elements'][0]['properties']['from_date']='2027-01-02';self.claims()
  with self.assertRaisesRegex(ValueError,'richting'):self.project()
  self.analysis['elements'][0]['properties']['from_date']='2026-12-31';self.analysis['elements'][1]['properties']['evidence_groups']['before']=['OTHER'];self.claims()
  with self.assertRaisesRegex(ValueError,'buiten eigen bronnen'):self.project()
 def test_missing_publication_does_not_fall_back_to_another_law(self):
  with tempfile.TemporaryDirectory() as tmp:
   result=overview.load(Path(tmp),self.entry,{'analyses':[]})
   self.assertFalse(result['available']);self.assertEqual(result['records'],[])
 def test_wrong_publication_hash_fails_closed(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);folder=root/'publications/date-changes-v1';folder.mkdir(parents=True)
   (folder/('a'*64+'.json')).write_text(json.dumps({'profile':overview.PUBLICATION,'target_manifest_sha256':'b'*64}))
   with self.assertRaisesRegex(ValueError,'analyserevisie'):overview.load(root,self.entry,{'analyses':[]})

if __name__=='__main__':unittest.main()
