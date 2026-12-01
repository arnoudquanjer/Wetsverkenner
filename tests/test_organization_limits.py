import copy,unittest
import organization_context as O
import test_organization_context as fixtures
HASH='a'*64
class Limits(unittest.TestCase):
 def setUp(self):
  self.f=fixtures.OrganizationTests();self.f.setUp();self.f.core();self.f.rel('P','OBJ','uses',id='use');self.f.rel('REQ','OBJ','associated_with',id='gate');self.f.rel('REQ','OBJ2','associated_with',id='after');self.aliases={}
 def step(self,f,t,r,forward=True):return dict(from_id=f,to_id=t,relation_id=r,forward=forward)
 def terminal(self):return dict(id='l',kind='terminal_assignment',review_status='beoordeeld',reason='Conditional existing role only',evidence_refs=['C-R'],source_refs=['SRC'],step=self.step('A','R','0'))
 def stop(self):return dict(id='l',kind='stop_transition',review_status='beoordeeld',reason='Specific index origin does not establish dossier access',evidence_refs=['C-REQ'],source_refs=['SRC'],prefix=[self.step('A','R','0'),self.step('R','P','1'),self.step('P','OBJ','use')],step=self.step('OBJ','REQ','gate',False))
 def run_limit(self,limit,profile=None,actual=HASH):
  p=copy.deepcopy(profile or self.f.profile);p.update(schema_version='1.1',analysis_sha256=HASH);p['organizations'][0]['navigation_limits']=dict(schema_version='1.0',policy='restrict-only-reviewed-paths-v1',limits=[limit]);return O.derive(p,'example',self.f.els,self.f.rs,{'SRC':{}},set(self.f.els),{},analysis_sha256=actual,relation_aliases=self.aliases)[0]
 def test_terminal_no_anchor_and_independent_own_behavior(self):
  self.f.rel('A','OTHER','performs');g=self.run_limit(self.terminal());self.assertFalse(g['entries']['R']['own_scope']);self.assertEqual(g['entries']['R']['scope_category'],'conditional_context');self.assertNotIn('P',g['entries']);self.assertTrue(g['entries']['OTHER']['own_scope'])
 def test_exact_origin_stop_not_object_blacklist(self):
  g=self.run_limit(self.stop());self.assertIn('OBJ',g['entries']);self.assertNotIn('REQ',g['entries']);self.assertNotIn('OBJ2',g['entries'])
 def test_alternative_same_node_origin_survives(self):
  self.f.els['R2']={**self.f.els['R'],'id':'R2','claims':[]};self.f.rel('A','R2','assigned_to',id='alt0');self.f.rel('R2','OTHER','performs',id='alt1');self.f.rel('OTHER','OBJ','uses',id='alt2');g=self.run_limit(self.stop());self.assertIn('OBJ2',g['entries']);self.assertEqual(g['entries']['OBJ2']['path'][0]['relation_id'],'alt0');self.assertTrue(g['entries']['OBJ2']['own_scope'])
 def test_partial_service_capability_stays(self):
  self.f.rel('A','SERVICE','provides',id='service');self.f.rel('SERVICE','CAP','supports',id='contribution',properties={'contribution':'partial'});g=self.run_limit(self.stop());self.assertTrue(g['entries']['CAP']['own_scope']);self.assertEqual(g['entries']['CAP']['path'][-1]['relation_id'],'contribution')
 def test_shared_role_no_actor_merge(self):
  self.f.rel('B','R','assigned_to');g=self.run_limit(self.terminal());self.assertNotIn('B',g['entries']);self.assertNotIn('P',g['entries'])
 def test_explicit_model_assignment_no_bypass(self):
  self.f.rel('A','R','Assignment',id='@m:assignment',layer='architectuur');self.aliases['@m:assignment']=['0'];g=self.run_limit(self.terminal());self.assertNotIn('P',g['entries']);self.assertFalse(g['entries']['R']['own_scope'])
 def test_explicit_model_transition_no_bypass(self):
  self.f.rel('REQ','OBJ','Association',id='@m:gate',layer='architectuur');self.aliases['@m:gate']=['gate'];g=self.run_limit(self.stop());self.assertNotIn('OBJ2',g['entries'])
 def test_unmapped_or_ambiguous_model_boundary_fail_closed(self):
  self.f.rel('A','R','Assignment',id='@m:assignment',layer='architectuur')
  with self.assertRaises(ValueError):self.run_limit(self.terminal())
  self.aliases['@m:assignment']=['0','gate']
  with self.assertRaises(ValueError):self.run_limit(self.terminal())
 def test_separately_reviewed_model_step_is_not_identity_alias(self):
  self.f.rel('REQ','OBJ','Association',id='@m:gate',layer='architectuur',model_refs=[{'model':'m','relation':'native-gate'}],decisions=[{'id':'D-model','subject_id':'native-gate','source_refs':['SRC']}]);limit=self.stop();rep=dict(relation_ref={'model_id':'m','relation_id':'native-gate'},from_id='OBJ',to_id='REQ',forward=False,review_status='beoordeeld',reason='Own model dossier context',evidence_refs=['D-model'],source_refs=['SRC']);limit['step_representations']=[rep];g=self.run_limit(limit);self.assertNotIn('OBJ2',g['entries']);self.assertFalse(self.aliases)
  rep['forward']=True
  with self.assertRaises(ValueError):self.run_limit(limit)
  rep['forward']=False;rep['evidence_refs']=['C-REQ']
  with self.assertRaises(ValueError):self.run_limit(limit)
 def test_mapped_model_prefix_and_transition_cannot_bypass(self):
  for source,target,typ,rid,canon in [('A','R','Assignment','@m:a','0'),('R','P','Assignment','@m:p','1'),('P','OBJ','Access','@m:o','use'),('REQ','OBJ','Association','@m:g','gate')]:self.f.rel(source,target,typ,id=rid,layer='architectuur');self.aliases[rid]=[canon]
  g=self.run_limit(self.stop());self.assertNotIn('OBJ2',g['entries'])
 def test_unrelated_same_source_proof_rejected(self):
  limit=self.stop();limit['evidence_refs']=['C-CAP']
  with self.assertRaises(ValueError):self.run_limit(limit)
 def test_explicit_followon_evidence_no_new_matcher(self):
  limit=self.stop();limit['evidence_refs']=['C-OBJ2'];limit['evidence_context']=[self.step('REQ','OBJ2','after')];g=self.run_limit(limit);self.assertNotIn('OBJ2',g['entries'])
  limit['evidence_context']=[self.step('A','R','0')]
  with self.assertRaises(ValueError):self.run_limit(limit)
 def test_stale_missing_wrong_direction_and_unreviewed(self):
  with self.assertRaises(ValueError):self.run_limit(self.stop(),actual='b'*64)
  for mutate in [lambda x:x.update(review_status='open'),lambda x:x.update(kind='allow'),lambda x:x['step'].update(forward=True),lambda x:x.update(evidence_refs=['missing']),lambda x:x.update(source_refs=['unknown'])]:
   limit=self.stop();mutate(limit)
   with self.assertRaises(ValueError):self.run_limit(limit)
 def test_legacy_exact_and_restriction_only(self):
  before=copy.deepcopy(self.f.profile);expected=O._derive_v1(before,'example',self.f.els,self.f.rs,{'SRC':{}},set(self.f.els),{});self.assertEqual(O.derive(before,'example',self.f.els,self.f.rs,{'SRC':{}},set(self.f.els),{}),expected);g=self.run_limit(self.stop());self.assertLessEqual(set(g['entries']),set(expected[0]['entries']));self.assertEqual(self.f.profile,before)
if __name__=='__main__':unittest.main()
