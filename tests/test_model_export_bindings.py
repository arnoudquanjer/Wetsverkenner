"""Preserved export views must never be rebound by names or stale analysis IDs."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from model_readers import published_exports as exports
from model_readers.scene import convert

class ExportBindingTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.folder=self.root/'bundle';self.folder.mkdir();(self.folder/'Invoer').mkdir()
  original=b'{"analysis_id":"ANA","elements":[{"id":"A"},{"id":"B"}]}'
  (self.folder/'Invoer/analyse.json').write_bytes(original);sha=exports.sha(original)
  self.analysis={'id':'ANA','version_id':'STAND','analysis_sha256':sha,'elements':[{'id':'A'},{'id':'B'}],'views':[]}
  self.mapping={'profile':'archimate-omzettingsprofiel-2026-11-13','analysis_id':'ANA','inputs':[{'path':'Invoer/analyse.json','sha256':sha,'role':'analysis'}],
   'elements':[{'id':'E1','name':'Actor','type':'BusinessActor','model_type':'BusinessActor','analysis_id':'A'},{'id':'E2','name':'Service','type':'BusinessService','model_type':'BusinessService','analysis_id':'B'}],
   'relations':[{'id':'R','source':'E1','target':'E2','name':'Serving','type':'Serving'}],
   'views':[{'id':'V','name':'Original view','category':'Architectuur','element_refs':['E1','E2'],'relation_refs':['R']}]}
  xml='''<model xmlns="http://www.opengroup.org/xsd/archimate/3.0/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" identifier="M"><elements><element identifier="E1" xsi:type="BusinessActor"><name>Actor</name></element><element identifier="E2" xsi:type="BusinessService"><name>Service</name></element></elements><relationships><relationship identifier="R" source="E1" target="E2" xsi:type="Serving"/></relationships><views><diagrams><view identifier="V"><name>Original view</name><node identifier="N1" elementRef="E1" x="100" y="100" w="200" h="100"/><node identifier="N2" elementRef="E2" x="500" y="100" w="200" h="100"/><connection identifier="C" relationshipRef="R" source="N1" target="N2"><bendpoint x="400" y="150"/></connection></view></diagrams></views></model>'''
  (self.folder/'model.xml').write_text(xml)
  self.binding={'schema_version':'1.0','analysis_id':'ANA','version_id':'STAND','analysis_sha256':sha,'model_id':'M','exchange':'bundle/model.xml','exchange_sha256':exports.sha(xml.encode()),'mapping':'bundle/mapping.json'}
  self.save_mapping()
 def tearDown(self):self.tmp.cleanup()
 def save_mapping(self):
  p=self.folder/'mapping.json';p.write_text(json.dumps(self.mapping));self.binding['mapping_sha256']=exports.sha(p.read_bytes())
 def run_export(self):
  media={};result=exports.apply(self.root,self.analysis,self.binding,media);return result,media
 def test_geometry_binding_and_source_files_unchanged(self):
  before={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()};canonical=copy.deepcopy(self.analysis['elements'])
  result,media=self.run_export();self.assertEqual(result['views'],1);self.assertEqual(self.analysis['elements'],canonical)
  self.assertEqual(self.analysis['views'][0]['entity_refs'],['A','B']);self.assertEqual(before,{str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
  raw=next(v for k,v in media.items() if k.endswith('.svg'));self.assertIn(b'x="100.00"',raw);self.assertIn(b'400.00,150.00',raw);self.assertIn(b'marker-end="url(#open)"',raw)
 def test_other_analysis_or_stand_rejected(self):
  for field in ['analysis_sha256','analysis_id','version_id']:
   binding=copy.deepcopy(self.binding);binding[field]='OTHER'
   with self.assertRaises(ValueError):exports.apply(self.root,self.analysis,binding,{})
 def test_modified_archived_proof_rejected(self):
  (self.folder/'Invoer/analyse.json').write_bytes(b'changed')
  with self.assertRaisesRegex(ValueError,'archived'):self.run_export()
 def test_wrong_native_membership_rejected(self):
  self.mapping['views'][0]['element_refs']=['E1'];self.save_mapping()
  with self.assertRaisesRegex(ValueError,'membership'):self.run_export()
 def test_wrong_native_type_rejected_even_with_matching_name(self):
  self.mapping['elements'][0]['type']='BusinessRole';self.save_mapping()
  with self.assertRaisesRegex(ValueError,'identity/type/name'):self.run_export()
 def test_wrong_relation_endpoint_rejected(self):
  self.mapping['relations'][0]['source']='E2';self.save_mapping()
  with self.assertRaisesRegex(ValueError,'relation mismatch'):self.run_export()
if __name__=='__main__':unittest.main()
