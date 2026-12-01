"""Organization navigation is bounded, evidence-linked and independent of law names."""
import copy,unittest
import organization_context as O

class OrganizationTests(unittest.TestCase):
 def setUp(self):
  self.els={};self.rs=[]
  for id,kind in [('A','actor'),('B','actor'),('R','role'),('P','process'),('OTHER','process'),('OBJ','business_object'),('OBJ2','business_object'),('N','legal_norm'),('RULE','rule'),('CAP','capability'),('REQ','requirement'),('GOAL','goal'),('DRIVER','driver'),('EVENT','event'),('SERVICE','service'),('ACT','activity'),('F','function')]:
   self.els[id]={'id':id,'name':id,'kind':kind,'basis':'expliciet','layer':'analyse','claims':[{'id':'C-'+id,'subject_id':id,'field':'/name','source_refs':['SRC']}],'decisions':[]}
  self.profile={'schema_version':'1.0','analysis_id':'example','policy':O.POLICY,'organizations':[{'id':'hospital','name':'Ziekenhuis','description':'Getoetste navigatie-indeling','review_status':'beoordeeld','members':[{'entity_ref':{'element_id':'A'},'reason':'Bestaande actor als organisatiecontext.','evidence_refs':['C-A'],'source_refs':['SRC']}]}]}
 def rel(self,s,t,typ,id=None,**extra):
  self.rs.append({'id':id or str(len(self.rs)),'source_id':s,'target_id':t,'type':typ,'layer':'analyse','basis':'expliciet',**extra})
 def derive(self):return O.derive(self.profile,'example',self.els,self.rs,{'SRC':{}},set(self.els),{('M','MA'):'A'})[0]
 def core(self):self.rel('A','R','assigned_to');self.rel('R','P','performs')
 def test_direct_actor_role_behavior(self):
  self.core();e=self.derive()['entries'];self.assertEqual({k for k,v in e.items() if v['level']=='direct'},{'A','R','P'});self.assertEqual([s['to_id'] for s in e['P']['path']],['R','P'])
 def test_norm_is_terminal_not_bridge(self):
  self.core();self.rel('N','P','grounds');self.rel('N','OTHER','grounds');e=self.derive()['entries'];self.assertEqual(e['N']['level'],'context');self.assertNotIn('OTHER',e)
 def test_shared_role_never_merges_actors(self):
  self.core();self.rel('B','R','assigned_to');self.assertNotIn('B',self.derive()['entries'])
 def test_shared_object_not_all_processes(self):
  self.core();self.rel('P','OBJ','uses');self.rel('OTHER','OBJ','uses');self.assertNotIn('OTHER',self.derive()['entries'])
 def test_rule_is_terminal(self):
  self.core();self.rel('P','OBJ','uses');self.rel('RULE','OBJ','concerns');self.rel('RULE','OBJ2','concerns');e=self.derive()['entries'];self.assertIn('RULE',e);self.assertNotIn('OBJ2',e)
 def test_typed_context_includes_events_capabilities_requirements_motivation(self):
  self.core();self.rel('EVENT','P','triggers');self.rel('P','CAP','supports');self.rel('P','REQ','Realization',layer='architectuur',basis='ontwerpkeuze');self.rel('REQ','GOAL','Influence',layer='architectuur');self.rel('DRIVER','GOAL','Influence',layer='architectuur');e=self.derive()['entries'];self.assertTrue({'EVENT','CAP','REQ','GOAL','DRIVER'}<=set(e));self.assertTrue(e['DRIVER']['includes_design']);self.assertEqual(e['DRIVER']['context_depth'],3)
 def test_role_design_preserved(self):
  self.els['A']['basis']='ontwerpkeuze';self.core();self.assertTrue(self.derive()['entries']['P']['includes_design'])
 def test_chain_partner_is_not_organization_member(self):
  self.core();self.rel('P','SERVICE','realizes');self.rel('B','SERVICE','provides');g=self.derive();self.assertEqual(g['entries']['B']['level'],'context');self.assertEqual([m['entity_id'] for m in g['members']],['A'])
 def test_no_name_inference(self):
  self.els['B']['name']='Gemeentelijke afdeling met onbekende aansluiting';self.assertNotIn('B',self.derive()['entries'])
 def test_cycles_and_determinism(self):
  self.core();self.rel('P','F','Association',layer='architectuur');self.rel('F','P','Association',layer='architectuur');a=self.derive();self.rs.reverse();self.assertEqual(a,self.derive());self.assertTrue(all(len(x['path'])<=5 for x in a['entries'].values()))
 def test_unknown_references_and_evidence_rejected(self):
  original=copy.deepcopy(self.profile)
  for ref in [{'element_id':'UNKNOWN'},{'element_id':'UNKNOWN','model_id':'M'},{'element_id':'N'}]:
   self.profile=copy.deepcopy(original);self.profile['organizations'][0]['members'][0]['entity_ref']=ref
   with self.assertRaises(ValueError):self.derive()
  self.profile=copy.deepcopy(original);self.profile['organizations'][0]['members'][0]['evidence_refs']=['C-B']
  with self.assertRaises(ValueError):self.derive()
 def test_policy_scope_review_and_duplicates_fail_closed(self):
  for key,value in [('schema_version','99'),('analysis_id','other'),('policy','anything')]:
   original=copy.deepcopy(self.profile);self.profile[key]=value
   with self.assertRaises(ValueError):self.derive()
   self.profile=original
  self.profile['organizations'][0]['review_status']='concept'
  with self.assertRaises(ValueError):self.derive()
 def test_model_alias_resolved(self):
  self.profile['organizations'][0]['members'][0]['entity_ref']={'model_id':'M','element_id':'MA'};self.assertIn('A',self.derive()['entries'])
 def test_absence_is_not_irrelevance(self):
  g=self.derive();self.assertEqual(g['counts']['not_established'],len(self.els)-1);self.assertNotIn('irrelevant',g['counts'])
 def test_service_capability_is_terminal_without_other_provider_leak(self):
  for typ in ['supports','realizes','Realization','associated_with','Association']:
   with self.subTest(typ=typ):
    self.rs=[];self.rel('A','SERVICE','provides');self.rel('SERVICE','CAP',typ,basis='ontwerpkeuze');self.rel('OTHER','CAP',typ);self.rel('B','SERVICE','provides');self.rel('CAP','GOAL','Influence')
    g=self.derive();e=g['entries'];self.assertEqual(g['policy'],O.DERIVED_POLICY);self.assertEqual(g['membership_policy'],O.POLICY)
    self.assertEqual(e['CAP']['level'],'context');self.assertTrue(e['CAP']['includes_design']);self.assertEqual([s['to_id'] for s in e['CAP']['path']],['SERVICE','CAP']);self.assertNotIn('OTHER',e);self.assertNotIn('GOAL',e)
    self.assertEqual([m['entity_id'] for m in g['members']],['A'])
 def test_reverse_capability_service_does_not_expand(self):
  self.rel('A','SERVICE','provides');self.rel('CAP','SERVICE','supports');self.assertNotIn('CAP',self.derive()['entries'])
 def test_unlinked_capability_not_inferred_from_name(self):
  self.els['CAP']['name']='Gemeentelijk vermogen';self.rel('A','SERVICE','provides');self.assertNotIn('CAP',self.derive()['entries'])
 def test_own_content_is_default_scope_without_relabeling_involvement(self):
  self.core();self.rel('P','OBJ','uses');self.rel('OBJ','REQ','Association');self.rel('N','REQ','grounds');self.rel('RULE','OBJ','concerns')
  e=self.derive()['entries']
  for key in ['OBJ','REQ','N','RULE']:
   self.assertTrue(e[key]['own_scope'],key);self.assertEqual(e[key]['level'],'context');self.assertEqual(e[key]['scope_category'],'own_context')
 def test_own_service_requirement_is_typed_content(self):
  self.rel('A','SERVICE','provides');self.rel('SERVICE','REQ','Association');e=self.derive()['entries']
  self.assertTrue(e['REQ']['own_scope']);self.assertEqual(e['REQ']['path'][-1]['from_id'],'SERVICE')
 def test_external_provider_and_work_do_not_become_own_context(self):
  self.core();self.rel('P','SERVICE','realizes');self.rel('B','SERVICE','provides');self.rel('OTHER','SERVICE','realizes');self.rel('SERVICE','OBJ','Access');self.rel('OTHER','OBJ2','uses')
  e=self.derive()['entries']
  for key in ['SERVICE','B','OTHER','OBJ']:
   self.assertIn(key,e);self.assertFalse(e[key]['own_scope'],key);self.assertEqual(e[key]['scope_category'],'chain_partner')
  self.assertNotIn('OBJ2',e)
 def test_external_managed_information_is_not_own_via_process_use(self):
  for typ in ['manages','owns','maintains','responsible_for','Assignment']:
   with self.subTest(typ=typ):
    self.rs=[];self.core();self.rel('P','OBJ','uses');self.rel('B','OBJ',typ);self.rel('OBJ','REQ','Association')
    e=self.derive()['entries'];self.assertFalse(e['OBJ']['own_scope']);self.assertFalse(e['REQ']['own_scope']);self.assertNotIn('B',e)
 def test_received_service_is_chain_not_own(self):
  self.rel('A','SERVICE','receives');self.rel('SERVICE','REQ','Association');e=self.derive()['entries']
  self.assertEqual(e['SERVICE']['level'],'direct');self.assertFalse(e['SERVICE']['own_scope']);self.assertFalse(e['REQ']['own_scope'])
 def test_svb_named_external_provider_is_not_an_own_process_anchor(self):
  self.els['B']['name']='Sociale verzekeringsbank'
  self.core();self.rel('P','SERVICE','realizes');self.rel('B','SERVICE','provides');self.rel('B','OTHER','performs');self.rel('OTHER','SERVICE','realizes');self.rel('OTHER','OBJ2','uses')
  e=self.derive()['entries'];self.assertFalse(e['B']['own_scope']);self.assertFalse(e['OTHER']['own_scope']);self.assertNotIn('OBJ2',e)
 def test_unassigned_work_via_function_is_not_own(self):
  self.core();self.rel('P','F','Association');self.rel('F','OTHER','Association');e=self.derive()['entries']
  self.assertFalse(e['F']['own_scope']);self.assertFalse(e['OTHER']['own_scope'])
 def test_own_counts_partition_navigation_and_preserve_input_identities(self):
  self.core();self.rel('P','OBJ','uses');self.rel('B','P','receives')
  for e in self.els.values():e.update(uri='urn:test:'+e['id'],source_refs=['SRC'])
  before=copy.deepcopy((self.profile,self.els,self.rs));g=self.derive()
  self.assertEqual(before,(self.profile,self.els,self.rs));self.assertEqual(g['counts']['own_scope']+g['counts']['chain_partner'],len(g['entries']))
  for key,e in g['entries'].items():
   cursor=e['member_id']
   for step in e['path']:
    self.assertEqual(step['from_id'],cursor);r=next(r for r in self.rs if r['id']==step['relation_id']);self.assertEqual({step['from_id'],step['to_id']},{r['source_id'],r['target_id']});cursor=step['to_id']
   self.assertEqual(cursor,key)
 def test_mixed_explicit_performers_keep_own_process_and_requirements(self):
  self.core();self.rel('B','P','performs');self.rel('P','REQ','Association')
  e=self.derive()['entries'];self.assertTrue(e['P']['own_scope']);self.assertTrue(e['REQ']['own_scope']);self.assertEqual(e['P']['level'],'direct')
 def test_mixed_actor_role_assignments_preserve_own_positive_involvement(self):
  for own,external in [('A','B'),('R','B'),('A','R')]:
   for typ in ['performs','provides','Assignment']:
    with self.subTest(own=own,external=external,typ=typ):
     self.rs=[]
     if own=='R':self.rel('A','R','assigned_to')
     self.rel(own,'SERVICE',typ);self.rel(external,'SERVICE',typ);self.rel('SERVICE','REQ','Association')
     e=self.derive()['entries'];self.assertTrue(e['SERVICE']['own_scope']);self.assertTrue(e['REQ']['own_scope'])
 def test_receiving_is_not_positive_assignment_against_external_performer(self):
  self.rel('A','SERVICE','receives');self.rel('B','SERVICE','provides');self.rel('SERVICE','REQ','Association')
  e=self.derive()['entries'];self.assertFalse(e['SERVICE']['own_scope']);self.assertFalse(e['REQ']['own_scope'])
 def test_explicit_own_management_survives_shared_management_but_not_use_alone(self):
  self.core();self.rel('P','OBJ','uses');self.rel('B','OBJ','manages');self.rel('OBJ','REQ','Association')
  e=self.derive()['entries'];self.assertFalse(e['OBJ']['own_scope']);self.assertFalse(e['REQ']['own_scope'])
  self.rel('R','OBJ','manages');e=self.derive()['entries'];self.assertTrue(e['OBJ']['own_scope']);self.assertTrue(e['REQ']['own_scope'])
 def test_input_preserved(self):
  self.core();before=copy.deepcopy((self.profile,self.els,self.rs));self.derive();self.assertEqual(before,(self.profile,self.els,self.rs))

if __name__=='__main__':unittest.main()
