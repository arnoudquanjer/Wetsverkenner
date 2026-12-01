import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from migration_store import Store,Reader
from detail_service import selected_records,load

class DetailServiceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.store=Store(self.root)
  self.element={'id':'E','name':'Exact element','kind':'process','basis':'impliciet','properties':{'purpose':'Only the original purpose'},'source_refs':['S']}
  self.claims=[{'id':'C','subject_id':'E','field':'/properties/purpose','value':'Only the original purpose','source_refs':['S2'],'basis':'impliciet'}, {'id':'OTHER','subject_id':'E-other','field':'/description','value':{'unrelated':'Must not be joined'},'source_refs':['S3']}]
  self.analysis={'metadata':self.store.obj({'scope':{'laws':[{'id':'LAW','source_status':'onbevestigd'}]}}),'collections':{'claims':self.store.records(self.claims),'sources':self.store.records([{'id':i,'law_id':'LAW','excerpt':'Exact quote '+i} for i in ['S','S2','S3']])}}
  self.store.finish();self.reader=Reader(self.root);(self.root/'modellen.json').write_text(json.dumps({'models':[]}))
  self.manifest={'schema_version':'3.1','stand_id':'STAND','revision':'REV'}
  self.graph={'elements':{'E':{**self.element,'layer':'analyse','claims':[{'id':'projected'}],'model_refs':[]},'N':{'id':'N','name':'Neighbor','kind':'role','layer':'analyse'}},'relations':[{'id':'R','source_id':'N','target_id':'E','type':'assignment','reasoning':'Original relation','source_refs':['S3']}],'relation_index':{}}
 def tearDown(self):self.tmp.cleanup()
 def test_selects_full_claims_only_for_exact_subject(self):
  self.assertEqual(list(selected_records(self.reader,self.analysis['collections']['claims'],'subject_id',{'E'})),[self.claims[0]])
 def test_bundle_retains_claim_values_and_own_sources_without_filtering(self):
  before=copy.deepcopy(self.graph);d=load(self.reader,self.root,self.analysis,self.manifest,self.graph,'E')
  self.assertEqual(d['claims'],[self.claims[0]]);self.assertEqual(d['record']['properties'],self.element['properties']);self.assertEqual({s['id'] for s in d['sources']},{'S','S2'})
  self.assertEqual(d['neighbors']['N']['name'],'Neighbor');self.assertEqual(d['relations'],self.graph['relations']);self.assertEqual(self.graph,before);self.assertTrue(d['unfiltered'])
 def test_wrong_identity_never_falls_back_to_matching_name(self):
  with self.assertRaises(LookupError):load(self.reader,self.root,self.analysis,self.manifest,self.graph,'Exact element')
 def test_modified_part_hash_is_rejected(self):
  ref=self.analysis['collections']['claims']['parts'][0];(self.root/ref['path']).write_text('[]')
  with self.assertRaisesRegex(ValueError,'hash'):list(selected_records(self.reader,self.analysis['collections']['claims'],'subject_id',{'E'}))
 def test_wrong_collection_count_is_rejected(self):
  descriptor={**self.analysis['collections']['claims'],'count':999}
  with self.assertRaisesRegex(ValueError,'totaal'):list(selected_records(self.reader,descriptor,'subject_id',{'E'}))
 def test_architecture_detail_preserves_native_identity_and_full_decisions(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);store=Store(root);native={'id':'ME','model_type':'DataObject','name':'Original model object','properties':{'scope':'Original scope'},'analysis_refs':[]}
   decision={'id':'D','subject_id':'ME','field':'/properties/scope','value':'Original scope','source_refs':['S'],'reasoning':'Original design reasoning'}
   model={'path':'models/model.json','metadata':store.obj({'model_id':'M','notation':'ArchiMate'}),'collections':{'elements':store.records([native]),'decisions':store.records([decision])}}
   a={'metadata':store.obj({'scope':{}}),'collections':{'claims':store.records([]),'sources':store.records([{'id':'S','excerpt':'Exact quote'}])}};store.finish()
   (root/'modellen.json').write_text(json.dumps({'models':[model]}));identity='@M:ME'
   graph={'elements':{identity:{'id':identity,'name':'Original model object','kind':'data_object','layer':'architectuur','model_refs':[{'model':'M','element':'ME'}]}},'relation_index':{},'relations':[]}
   result=load(Reader(root),root,a,self.manifest,graph,identity)
   self.assertEqual(result['record']['id'],identity);self.assertEqual(result['record']['_model_record'],native)
   self.assertEqual(result['decisions'],[decision]);self.assertEqual(result['record']['properties'],native['properties']);self.assertEqual(result['models'][0]['id'],'models/model.json')
   self.assertNotIn('properties',graph['elements'][identity])
 def test_source_detail_uses_explicit_source_namespace_and_own_law_status(self):
  graph=copy.deepcopy(self.graph);graph['elements']['S']={'id':'S','name':'Different element','kind':'actor','layer':'analyse'}
  result=load(self.reader,self.root,self.analysis,self.manifest,graph,'S','sources')
  self.assertEqual(result['record']['excerpt'],'Exact quote S');self.assertEqual(result['record_type'],'sources')
  self.assertEqual(result['laws'][0]['source_status'],'onbevestigd')
if __name__=='__main__':unittest.main()
