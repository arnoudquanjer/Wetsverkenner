import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import central_selection as C
from serve_data import page_records

class CentralSelectionTests(unittest.TestCase):
 def setUp(self):
  self.elements=[{'id':i,'kind':k,'name':i,'basis':'expliciet','source_refs':['S1']} for i,k in [('A','actor'),('B','actor'),('R','role'),('P','process'),('Q','process'),('O','business_object'),('N','legal_norm')]]
  self.relations=[{'id':'AR','source_id':'A','target_id':'R','type':'assigned_to'}, {'id':'BR','source_id':'B','target_id':'R','type':'assigned_to'}, {'id':'RP','source_id':'R','target_id':'P','type':'performs'}, {'id':'PO','source_id':'P','target_id':'O','type':'uses'}, {'id':'QO','source_id':'Q','target_id':'O','type':'uses'}, {'id':'NP','source_id':'N','target_id':'P','type':'grounds'}]
  self.profile={'schema_version':'1.0','analysis_id':'test','policy':'bounded-organization-context-v1','organizations':[{'id':'municipal','name':'Gemeentelijke context','description':'Existing reviewed group','review_status':'beoordeeld','members':[{'entity_ref':{'element_id':'A'},'reason':'Existing group','evidence_refs':['CA'],'source_refs':['S1']}]}]}
  self.claims=[{'id':'CA','subject_id':'A','source_refs':['S1']},{'id':'CP','subject_id':'P','source_refs':['S2']}]
  self.manifest={'analysis_id':'test','stand_id':'stand','revision':'r1'}
  self.graph=C.build_graph(self.elements,self.relations,[{'id':'S1','law_id':'L1'},{'id':'S2','law_id':'L2'}],iter(self.claims),[],self.profile,self.manifest)
  self.selection={'schema_version':'1.0','stand_id':'stand','revision':'r1','context_reach':'direct',**{d:{'mode':'all','ids':[]} for d in C.DIMENSIONS}}
 def test_missing_default_is_empty_not_a_broader_fallback(self):
  options=C.options(self.graph,[{'id':'L1','title':'Example'}],self.manifest)
  self.assertEqual(options['defaults']['instruments'],{'mode':'selected','ids':[]})
  self.assertEqual(options['defaults']['contexts'],{'mode':'selected','ids':[]})
 def test_registered_all_default_keeps_explicit_context_filter_available(self):
  configured = {'test@stand': {'instruments':'all', 'contexts':'all'}}
  with patch.object(Path, 'exists', return_value=True), patch.object(Path, 'read_text', return_value=json.dumps(configured)):
   selection = C.options(self.graph, [], self.manifest)['defaults']
  self.assertEqual(C.allowed_ids(self.graph, selection)[0], set(self.graph['elements']))
  selection['contexts'] = {'mode':'selected','ids':['municipal']}
  self.assertNotIn('Q', C.allowed_ids(self.graph, selection)[0])
 def test_all_and_empty_are_distinct(self):
  self.assertEqual(C.allowed_ids(self.graph,self.selection)[0],set(self.graph['elements']))
  self.selection['contexts']={'mode':'selected','ids':[]}
  self.assertFalse(C.allowed_ids(self.graph,self.selection)[0])
 def test_context_is_bounded_and_does_not_merge_shared_actor(self):
  self.selection['contexts']={'mode':'selected','ids':['municipal']}
  ids,_=C.allowed_ids(self.graph,self.selection)
  self.assertTrue({'A','R','P','O','N'}<=ids)
  self.assertFalse({'B','Q'}&ids)
 def test_actor_context_preserves_original_two_step_limit(self):
  self.selection['actors']={'mode':'selected','ids':['A']}
  ids,_=C.allowed_ids(self.graph,self.selection)
  self.assertEqual(ids,{'A','R','P'})
 def test_dimensions_and_choices_or(self):
  self.selection['actors']={'mode':'selected','ids':['A','B']}
  self.selection['instruments']={'mode':'selected','ids':['L2']}
  self.assertEqual(C.allowed_ids(self.graph,self.selection)[0],{'P'})
 def test_unknown_choices_retained_without_fallback(self):
  self.selection['contexts']={'mode':'selected','ids':['not-present']}
  before=copy.deepcopy(self.selection);ids,unknown=C.allowed_ids(self.graph,self.selection)
  self.assertFalse(ids);self.assertEqual(unknown['contexts'],['not-present']);self.assertEqual(self.selection,before)
 def test_stand_revision_and_version_fail_closed(self):
  for field,value in [('stand_id','other'),('revision','r2'),('schema_version','9')]:
   selection={**self.selection,field:value}
   with self.assertRaises(ValueError):C.normalize(selection,'stand','r1')
 def test_relations_require_both_visible_endpoints_and_proof_is_preserved(self):
  selected={'A','R','P'}
  result=page_records(self.relations,'stand','relations',0,30,{'_allowed':selected,'_central_collection':'relations','_selection':self.selection,'_unknown':{},'_graph':self.graph})
  self.assertEqual([r['id'] for r in result['records']],['AR','RP'])
  self.assertEqual(result['records'][0],self.relations[0])
 def test_input_records_unchanged(self):
  expected=copy.deepcopy((self.elements,self.relations,self.claims,self.profile))
  C.build_graph(self.elements,self.relations,[{'id':'S1','law_id':'L1'},{'id':'S2','law_id':'L2'}],iter(self.claims),[],self.profile,self.manifest)
  self.assertEqual(expected,(self.elements,self.relations,self.claims,self.profile))
 def test_instrument_evidence_uses_claim_sources_and_direct_grounds_only(self):
  self.assertIn('L2',self.graph['evidence']['P'])
  self.assertNotIn('L2',self.graph['evidence']['Q'])

class ProjectedEvidenceTests(unittest.TestCase):
 def test_claim_projection_keeps_evidence_without_decoding_value(self):
  import tempfile
  from migration_store import Store,Reader,safe
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);store=Store(root)
   row={'id':'C','subject_id':'E','field':'/value','value':'PRIVATE-VALUE-'*1000,'basis':'expliciet','source_refs':['S'],'reasoning':'kept in original','status':'onopgelost','uncertainty':None,'alternative':None}
   collection=store.records([row]);store.finish();reader=Reader(root)
   token=json.loads(safe(root,collection['parts'][0]['path']).read_bytes())
   while isinstance(token,dict) and set(token)=={'r'}:token=reader.pool.entry(token['r'])
   record=token[0]
   while isinstance(record,dict) and set(record)=={'r'}:record=reader.pool.entry(record['r'])
   blocked=record['c'][3];original=reader.pool.decode
   def guarded(value):
    if value==blocked:raise AssertionError('Claim value was expanded by filter projection')
    return original(value)
   reader.pool.decode=guarded
   fields={'id','subject_id','source_refs','status'}
   self.assertEqual(list(C.projected_records(reader,collection,fields)),[{k:row[k] for k in fields}])

if __name__=='__main__':unittest.main()
