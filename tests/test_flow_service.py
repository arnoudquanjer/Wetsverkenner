import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import flow_service as F
from flow_readers.archive import Archive,source_identity,source_size
from migration_store import Store,Reader,digest

class ArchiveFlowTests(unittest.TestCase):
 def test_json_identity_is_recorded_not_a_claim_of_original_formatting_bytes(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'source.json';raw=b'{ "value":  3 }\n';p.write_bytes(raw)
   store=Store(root/'out');recipe={'path':'source.json',**store.archive_file(p)};store.finish()
   archive=Archive(Reader(root/'out'),[recipe]);restored=archive.root()/'source.json';value=restored.read_bytes()
   self.assertEqual(json.loads(value),{'value':3});self.assertNotEqual(bytes(value),raw)
   self.assertEqual(source_identity(value),digest(raw));self.assertNotEqual(digest(value),digest(raw))
   self.assertEqual(source_size(value),len(raw))
   self.assertEqual(archive.used['source.json']['verification'],'semantic-json-and-recorded-original-identity')
   with self.assertRaises(ValueError):archive.root()/'../other'
 def test_text_source_bytes_are_verified_and_originals_unchanged(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'source.md';raw='# Bron\nGeëvalueerd.'.encode();p.write_bytes(raw)
   store=Store(root/'out');recipe={'path':'source.md',**store.archive_file(p)};store.finish()
   archive=Archive(Reader(root/'out'),[recipe]);self.assertEqual((archive.root()/'source.md').read_bytes(),raw)
   self.assertEqual(p.read_bytes(),raw)

class FlowProjectionTests(unittest.TestCase):
 def setUp(self):
  self.graph={'sources':{'S':'LAW'},'source_labels':{'S':'Artikel 1'},'elements':{},'aliases':{}}
  self.data={'available':True,'flows':[{'id':'F','name':'Exact flow','fields':{'Grondslag':'[[source|Article]]'},'native_record':{}}],
    'species':[],'operations':[],'restrictions':[],'issues':[],'relations':[{'id':'R','analysis_id':'F','target_id':'P','status':'gekoppeld'}],
    'source_targets':{'source':{'kind':'canonical','source_id':'S'}},'routes':[{'id':'route','name':'Existing route','flow_ids':['F']}],
    'standards':[{'id':'STD','name':'Example','legal_chain':['legal'],'messages':[{'id':'M','flow_refs':['F']}]}],
    'standards_register':{'legal_evidence':[{'key':'legal','canonical_source_id':'S'}]},'flow_sources':[]}
  self.selection={'instruments':{'mode':'selected','ids':['LAW']},'actors':{'mode':'all','ids':[]},'contexts':{'mode':'selected','ids':['C']}}
 def test_explicit_flow_and_message_links_support_context(self):
  result=F.projection(self.data,self.graph,self.selection,{'P'})
  self.assertEqual(result['flows'],self.data['flows']);self.assertEqual(result['standards'],self.data['standards'])
 def test_matching_name_without_a_registered_relation_is_not_context(self):
  self.data['relations']=[];self.data['flows'][0]['name']='P'
  result=F.projection(self.data,self.graph,self.selection,{'P'})
  self.assertEqual(result['flows'],[]);self.assertEqual(result['standards'],[])
 def test_technical_references_cannot_substitute_a_legal_chain(self):
  self.data['standards'][0].update(legal_chain=[],source_refs=['S'])
  self.assertEqual(F.projection(self.data,self.graph,self.selection,{'P'})['standards'],[])
 def test_candidate_match_does_not_establish_a_context_link(self):
  self.data['relations'][0]['status']='kandidaat'
  self.assertEqual(F.projection(self.data,self.graph,self.selection,{'P'})['flows'],[])
 def test_records_and_conditions_are_not_changed_by_projection(self):
  self.data['flows'][0]['native_record']['conditions']='Only under the exact original condition'
  original=copy.deepcopy(self.data);result=F.projection(self.data,self.graph,self.selection,{'P'})
  self.assertEqual(self.data,original);self.assertEqual(result['flows'][0]['native_record'],original['flows'][0]['native_record'])
 def test_empty_instrument_selection_never_falls_back_to_all(self):
  self.selection['instruments']['ids']=[]
  self.assertEqual(F.projection(self.data,self.graph,self.selection,{'P'})['flows'],[])
 def test_technical_identity_collision_is_not_legal_evidence(self):
  data={**self.data,'flow_sources':[{'id':'S','title':'Technical document'}]}
  row={'id':'STD','name':'Standard','source_refs':['S'],'messages':[],'legal_chain':[]}
  enriched=F.enrich(row,'standards',data,self.graph,{})
  self.assertEqual(enriched['_navigation']['sources'][0]['collection'],'flow-sources')
 def test_explicit_technical_message_references_stay_separate(self):
  data={**self.data,'flow_sources':[{'id':'TECH','title':'Message specification'}]}
  row={'id':'STD','name':'Standard','messages':[{'id':'M','technical_source_refs':['TECH']}],'legal_chain':[]}
  enriched=F.enrich(row,'standards',data,self.graph,{})
  self.assertEqual(enriched['_navigation']['sources'][0]['collection'],'flow-sources')
  self.assertEqual(row['messages'][0]['technical_source_refs'],['TECH'])
if __name__=='__main__':unittest.main()
