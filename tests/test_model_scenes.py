import base64,copy,gzip,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from model_readers.scene import convert
from model_readers.archimate_notation import icon
from compile_model_scenes import scene_file
from model_service import scene,SCENE_CACHE,record,record_id
from migration_store import Store,Reader

class ModelScenesTests(unittest.TestCase):
 def setUp(self):
  self.model={'model_id':'M','notation':'ArchiMate','elements':[{'id':'A','model_type':'BusinessActor'},{'id':'P','model_type':'BusinessProcess'}],'relations':[]}
  self.view={'id':'V','element_refs':['A','P'],'relation_refs':[]}
  self.raw=b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 600"><defs><marker id="arrow"><path d="M0 0L10 5L0 10Z"/></marker></defs><g data-element="A"><rect x="100" y="200" width="300" height="100"/><text x="110" y="240">Original actor</text></g><path d="M400 250L600 250" marker-end="url(#arrow)"/></svg>'
 def test_exact_geometry_labels_markers_preserved_with_type_symbol(self):
  before=copy.deepcopy(self.model);s=convert(self.raw,self.model,self.view)
  self.assertEqual(self.model,before);self.assertEqual(s['notation_icons'],1)
  actor=s['tree'][3][1];self.assertEqual(actor[5],['elements','A'])
  self.assertEqual(actor[3][0][1],{'x':'100','y':'200','width':'300','height':'100'})
  self.assertEqual(actor[3][1][2],'Original actor')
  self.assertEqual(s['tree'][3][2][1]['marker-end'],'url(#arrow)')
  self.assertIn('BusinessActor',actor[3][-1][3][0][2])
 def test_export_symbols_follow_explicit_type_binding(self):
  self.model['element_type_aliases']={'CANON':'BusinessActor'}
  s=convert(self.raw.replace(b'data-element="A"',b'data-element="CANON"'),self.model,self.view,published_targets={'CANON':'CANON'})
  self.assertEqual(s['notation_icons'],1);self.assertEqual(s['tree'][3][1][5],['canonical','CANON'])
 def test_export_unlinked_native_shape_keeps_type_symbol(self):
  s=convert(self.raw,self.model,self.view,published_targets={})
  self.assertIsNone(s['tree'][3][1][5]);self.assertEqual(s['notation_icons'],1)
 def test_bpmn_is_not_restyled_as_archimate(self):
  self.model['notation']='BPMN';s=convert(self.raw,self.model,self.view)
  self.assertEqual(s['notation_icons'],0);self.assertEqual(len(s['tree'][3][1][3]),2)
 def test_bpmn_native_identity_precedes_canonical_marker(self):
  self.model['notation']='BPMN'
  raw=self.raw.replace(b'data-element="A"',b'data-element-id="ACT-canonical" data-bpmn-id="A"')
  s=convert(raw,self.model,self.view)
  self.assertEqual(s['tree'][3][1][5],['elements','A'])
 def test_all_registered_archimate_types_have_distinct_icons(self):
  kinds='BusinessActor BusinessRole BusinessProcess BusinessService BusinessObject BusinessEvent Capability Constraint Requirement Meaning Goal Stakeholder DataObject Driver Grouping Principle Outcome Contract Product Representation'.split()
  values=[json.dumps(icon(k)) for k in kinds]
  self.assertTrue(all(icon(k) for k in kinds));self.assertEqual(len(values),len(set(values)))
 def test_unknown_id_with_identical_label_stays_static(self):
  s=convert(self.raw.replace(b'data-element="A"',b'data-element="UNKNOWN"'),self.model,self.view)
  self.assertIsNone(s['tree'][3][1][5]);self.assertEqual(s['notation_icons'],0)
 def test_active_content_and_external_paints_removed(self):
  raw=self.raw.replace(b'<defs>',b'<script>alert(1)</script><foreignObject>unsafe</foreignObject><use href="https://example.com/a"/><rect onclick="bad()" fill="url(https://example.com/x)"/><defs>')
  s=convert(raw,self.model,self.view);text=json.dumps(s)
  for bad in ['alert(1)','foreignObject','onclick','https://']:self.assertNotIn(bad,text)
 def test_dtd_and_nonfinite_dimensions_rejected(self):
  for raw in [b'<!DOCTYPE svg>'+self.raw,self.raw.replace(b'900 600',b'NaN 600')]:
   with self.assertRaises(ValueError):convert(raw,self.model,self.view)
 def test_unknown_view_membership_rejected(self):
  self.view['element_refs'].append('missing')
  with self.assertRaises(ValueError):convert(self.raw,self.model,self.view)
 def test_scene_roundtrip_and_hash_tamper_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);s=convert(self.raw,self.model,self.view);ref=scene_file(root,s)
   self.assertEqual(scene(root,ref),s)
   SCENE_CACHE.clear();(root/ref['path']).write_bytes(b'{}')
   with self.assertRaisesRegex(ValueError,'hash'):scene(root,ref)
 def test_decoded_hash_and_size_checked(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);ref=scene_file(root,convert(self.raw,self.model,self.view));ref['decoded_bytes']+=1
   SCENE_CACHE.clear()
   with self.assertRaises(ValueError):scene(root,ref)
class NativeRecordTests(unittest.TestCase):
 def test_model_namespace_preserves_exact_record_decisions_and_sources(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);store=Store(root);models=[]
   for path,name in [('one/model.json','First'),('two/model.json','Second')]:
    n={'id':'same-native-id','name':name,'model_type':'task','analysis_refs':['CANON'],'properties':{'condition':name}}
    decision={'id':'D','subject_id':'same-native-id','reasoning':name,'source_refs':['S']}
    models.append({'path':path,'original_sha256':path,'metadata':store.obj({'model_id':path,'notation':'BPMN'}),'collections':{'elements':store.records([n]),'decisions':store.records([decision])}})
   a={'collections':{'sources':store.records([{'id':'S','excerpt':'Exact original quote'}])}};store.finish()
   (root/'modellen.json').write_text(json.dumps({'models':models}));graph={'elements':{'CANON':{'name':'Canonical'}},'relation_index':{}}
   value=record(root,Reader(root),a,{},graph,record_id('two/model.json','elements','same-native-id'))
   self.assertEqual(value['record']['name'],'Second');self.assertEqual(value['decisions'][0]['reasoning'],'Second')
   self.assertEqual(value['sources'][0]['excerpt'],'Exact original quote');self.assertEqual(value['references'][0]['id'],'CANON')
   with self.assertRaises(LookupError):record(root,Reader(root),a,{},graph,record_id('two/model.json','elements','Second'))
if __name__=='__main__':unittest.main()
