"""Fictional contract tests: model-only IDs, mappings, evidence and immutable storage."""
import copy,json,sys,tempfile,shutil,hashlib,unittest
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from validate_bundle import validate,FILES
from seal_bundle import seal
from register_bundle import register,export,select,verify,revisions
from source_store import source_bytes

def decision(identity,subject,field,value):
 return {'id':identity,'subject_id':subject,'field':field,'value':value,'basis':'ontwerpkeuze','source_refs':['SRC-demo-1'],'premise_claim_ids':[],'premise_decision_ids':[],'rule_ids':['R14'],'reasoning':'Fictieve modelkeuze voor contracttest; geen aanvullende wettelijke verplichting.','status':'concept','uncertainty':None,'alternative':None}

def model(notation='ArchiMate'):
 return {'id':'M','name':'Fictief model','notation':notation,'notation_version':'3.2' if notation=='ArchiMate' else '2.0','purpose':'Alleen contractgedrag testen','elements':[],'relations':[],'decisions':[],'views':[],'issues':[]}
def element(m,identity,kind,canonical=None):
 e={'id':identity,'model_type':kind,'name':identity,'documentation':'Fictieve representatie','properties':{},'analysis_element_id':canonical,'analysis_refs':[],'source_refs':['SRC-demo-1'],'decision_refs':[]};m['elements'].append(e);return e
def relation(m,identity,kind,a,b,canonical=None,direction='independent'):
 e={'id':identity,'model_type':kind,'name':kind,'source_id':a,'target_id':b,'properties':{},'analysis_relation_id':canonical,'mapping_direction':direction,'analysis_refs':[],'source_refs':['SRC-demo-1'],'decision_refs':[]};m['relations'].append(e);return e
def evidence(m):
 m['decisions']=[]
 for e in m['elements']+m['relations']:
  e['decision_refs']=[]
  for field,value in e.items():
   if field in ('id','source_refs','decision_refs'):continue
   d=decision('D-'+e['id']+'-'+field,e['id'],'/'+field,copy.deepcopy(value));e['decision_refs'].append(d['id']);m['decisions'].append(d)
 return m

class Contract4Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.bundle=self.root/'input';shutil.copytree(ROOT/'tests/fixtures/fictieve-regeling',self.bundle)
  for name in ('manifest.json',*FILES):
   data=json.loads((self.bundle/name).read_bytes());data['schema_version']='4.0'
   if name=='bronnen.json':
    for d in data['documents']:d['raw_ref']=None
   if name=='modellen.json':data['models']=[]
   (self.bundle/name).write_text(json.dumps(data))
  self.reseal()
 def reseal(self):
  m=json.loads((self.bundle/'manifest.json').read_bytes());(self.bundle/'manifest.json').unlink();m.pop('files');return seal(self.bundle,m)
 def setmodels(self,models):
  p=self.bundle/'modellen.json';data=json.loads((p).read_bytes());data['models']=models;p.write_text(json.dumps(data));return self.reseal()
 def test_model_only_architecture_is_not_canonical_actor(self):
  m=model();element(m,'APP','ApplicationComponent');element(m,'NODE','Node');relation(m,'R','Serving','APP','NODE');self.setmodels([evidence(m)]);self.assertEqual(validate(self.bundle)['schema_version'],'4.0')
  a=json.loads((self.bundle/'analyse.json').read_bytes());self.assertNotIn('APP',{x['id'] for x in a['elements']})
 def test_native_archimate_preview_preserves_types_and_layer_colors(self):
  from native_models import frame
  m=model();element(m,'APP','ApplicationComponent');element(m,'REQ','Requirement');m['views']=[{'id':'V','name':'ArchiMate-proef','purpose':'Notatie controleren','nodes':[{'id':'n1','model_element_id':'APP','parent_node_id':None,'bounds':{'x':10,'y':10,'width':120,'height':70}},{'id':'n2','model_element_id':'REQ','parent_node_id':None,'bounds':{'x':200,'y':20,'width':120,'height':70}}],'edges':[]}];self.setmodels([evidence(m)])
  result=frame(self.bundle,json.loads((self.bundle/'manifest.json').read_bytes()),'["M","V"]');tree=json.dumps(result['scene']['tree']);self.assertIn('#c7e9f2',tree);self.assertIn('#e5d7ed',tree);self.assertEqual(result['scene']['notation_icons'],2)
 def test_bpmn_gateway_without_invented_canonical_element(self):
  m=model('BPMN');element(m,'T','task','PROC-demo-1');element(m,'G','parallelGateway');relation(m,'F','sequenceFlow','T','G');m['views']=[{'id':'V','name':'Proef','purpose':'Controlnodes tonen','nodes':[{'id':'n1','model_element_id':'T','parent_node_id':None,'bounds':{'x':10,'y':10,'width':120,'height':70}},{'id':'n2','model_element_id':'G','parent_node_id':None,'bounds':{'x':200,'y':20,'width':50,'height':50}}],'edges':[{'id':'e','model_relation_id':'F','source_node_id':'n1','target_node_id':'n2','waypoints':[{'x':130,'y':45},{'x':200,'y':45}]}]}];self.setmodels([evidence(m)])
  m['views'][0]['edges'][0]['target_node_id']='n1'
  with self.assertRaisesRegex(ValueError,'Viewconnection'):self.setmodels([m])
 def test_reversed_mapping_checked_against_exact_canonical_endpoints(self):
  m=model();element(m,'A','BusinessProcess','PROC-demo-1');element(m,'B','Constraint','NORM-demo-1');relation(m,'R','Association','A','B','REL-demo-1','reversed');self.setmodels([evidence(m)])
  m['relations'][0]['mapping_direction']='same';evidence(m)
  with self.assertRaisesRegex(ValueError,'eindpunten'):self.setmodels([m])
 def test_missing_decision_and_changed_claim_value_rejected(self):
  m=model();element(m,'A','ApplicationComponent');evidence(m);m['decisions'][0]['value']='wrong'
  with self.assertRaisesRegex(ValueError,'waarde'):self.setmodels([m])
 def test_dangling_model_endpoint_rejected(self):
  m=model();element(m,'A','ApplicationComponent');relation(m,'R','Serving','A','MISSING');evidence(m)
  with self.assertRaisesRegex(ValueError,'verwijzingen'):self.setmodels([m])
 def test_model_premise_cycle_rejected(self):
  m=model();element(m,'A','ApplicationComponent');evidence(m);a,b=m['decisions'][:2];a['premise_decision_ids']=[b['id']];b['premise_decision_ids']=[a['id']]
  with self.assertRaisesRegex(ValueError,'Cyclus'):self.setmodels([m])
 def test_registered_native_models_and_filter_options_are_readable(self):
  from serve_data import query_records
  m=model('BPMN');element(m,'T','task','PROC-demo-1');element(m,'G','parallelGateway');relation(m,'F','sequenceFlow','T','G');m['views']=[{'id':'V','name':'Proefview','purpose':'Controlnodes tonen','nodes':[{'id':'n1','model_element_id':'T','parent_node_id':None,'bounds':{'x':10,'y':10,'width':120,'height':70}},{'id':'n2','model_element_id':'G','parent_node_id':None,'bounds':{'x':200,'y':20,'width':50,'height':50}}],'edges':[{'id':'e','model_relation_id':'F','source_node_id':'n1','target_node_id':'n2','waypoints':[{'x':130,'y':45},{'x':200,'y':45}]}]}];self.setmodels([evidence(m)]);repo=self.root/'repository';entry=register(repo,self.bundle)['entry'];stand=entry['stand_id']
  options=query_records(repo,stand,'filter-options',0,1);self.assertEqual(options['defaults']['contexts']['mode'],'all');self.assertEqual(options['instruments'][0]['id'],'LAW-demo')
  views=query_records(repo,stand,'model-views',0,10);self.assertEqual(views['total'],1)
  frame=query_records(repo,stand,'model-views',0,1,{'id':views['records'][0]['id']})['records'][0]
  self.assertEqual(frame['element_count'],2);self.assertEqual(frame['scene']['profile'],'inert-svg-primitives-v1')
  key=json.dumps(['M','elements','G'],separators=(',',':'));record=query_records(repo,stand,'model-records',0,1,{'id':key})['records'][0];self.assertEqual(record['record']['model_type'],'parallelGateway');self.assertEqual(record['references'],[])
  self.assertEqual(query_records(repo,stand,'flow-overview',0,1)['native_contract'],'4.0')
  self.assertEqual(query_records(repo,stand,'flows',0,10)['records'],[])
 def test_registration_exposes_all_open_issues_without_changing_draft(self):
  from serve_data import query_records
  p=self.bundle/'analyse.json';a=json.loads(p.read_bytes())
  a['issues'].append({'id':'ISS-registration-test','subject_id':None,'category':'broncontrole','description':'Open bronvraag moet zichtbaar blijven.','source_refs':['SRC-demo-1'],'status':'open','resolution':None})
  p.write_text(json.dumps(a));self.reseal()
  repo=self.root/'repository';entry=register(repo,self.bundle)['entry'];stand=entry['stand_id']
  issues=query_records(repo,stand,'issues',0,100)
  self.assertGreater(entry['counts']['issues'],0)
  self.assertEqual(entry['counts']['issues'],issues['total'])
  self.assertEqual(issues['records'],a['issues'])
  self.assertEqual(query_records(repo,stand,'manifest',0,1)['status'],'draft')
 def test_failed_registration_rolls_back_new_revision_and_can_retry(self):
  repo=self.root/'repository'
  with patch('register_bundle.atomic',side_effect=OSError('disk full')):
   with self.assertRaises(OSError):register(repo,self.bundle)
  self.assertEqual(list((repo/'analyses').glob('native4-*')),[])
  self.assertEqual(register(repo,self.bundle)['status'],'registered')
 def test_partial_source_write_never_publishes_invalid_hash_object(self):
  from source_store import store
  repo=self.root/'repository'
  with patch('source_store.os.fsync',side_effect=OSError('disk full')):
   with self.assertRaises(OSError):store(repo,b'original bytes')
  self.assertEqual(list((repo/'blobs/sources').glob('*/*.json')),[])
  ref=store(repo,b'original bytes');self.assertEqual(ref['bytes'],14)
 def test_boundary_event_cannot_attach_to_gateway_or_itself(self):
  for target in ['G','B']:
   m=model('BPMN');element(m,'G','parallelGateway');b=element(m,'B','boundaryEvent');b['properties']['attached_to']=target
   with self.assertRaisesRegex(ValueError,'activiteit'):self.setmodels([evidence(m)])
   # Failed sealing removes its own manifest; restore metadata for the next trial.
   if not (self.bundle/'manifest.json').exists():
    old=json.loads((ROOT/'tests/fixtures/fictieve-regeling/manifest.json').read_bytes());old['schema_version']='4.0';(self.bundle/'manifest.json').write_text(json.dumps(old))
 def test_duplicate_revision_never_overwrites_and_sources_are_shared(self):
  repo=self.root/'repository';first=register(repo,self.bundle);original={p.name:p.read_bytes() for p in (repo/first['entry']['path']).parent.iterdir()}
  with self.assertRaisesRegex(ValueError,'al geregistreerd'):register(repo,self.bundle)
  m=json.loads((self.bundle/'manifest.json').read_bytes());m['revision']='r2';(self.bundle/'manifest.json').write_text(json.dumps(m))
  for name in FILES:
   data=json.loads((self.bundle/name).read_bytes());data['revision']='r2';(self.bundle/name).write_text(json.dumps(data))
  self.reseal()
  with self.assertRaisesRegex(ValueError,'select-revision'):register(repo,self.bundle)
  second=register(repo,self.bundle,True);self.assertEqual(first['entry'],second['preserved_prior_revision']);self.assertEqual(original,{p.name:p.read_bytes() for p in (repo/first['entry']['path']).parent.iterdir()})
  self.assertEqual(len(list((repo/'blobs/sources').glob('*/*.json'))),1)
  self.assertEqual(len(revisions(repo)['revisions']),2);self.assertEqual(verify(repo)['status'],'passed')
  self.assertEqual(select(repo,first['entry']['stand_id'],'r1')['status'],'selected');self.assertEqual(revisions(repo)['selected'][0]['revision'],'r1')
  out=self.root/'portable';export(repo,first['entry']['stand_id'],'r1',out);self.assertEqual(validate(out)['schema_version'],'4.0')
  document=json.loads((out/'bronnen.json').read_bytes())['documents'][0];self.assertEqual(hashlib.sha256(source_bytes(document,out)).hexdigest(),document['sha256'])
if __name__=='__main__':unittest.main()
