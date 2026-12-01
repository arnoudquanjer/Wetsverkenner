"""Synthetic regression tests: exact field proof, identities, no source writes."""
import unittest,tempfile,json,hashlib,copy
from pathlib import Path
from flow_readers import data_flows

class FieldProofTest(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.v=Path(self.tmp.name).resolve();self.folder='Wetsanalyse/Voorbeeld';self.ap=self.folder+'/analyse.json';self.rp=self.folder+'/Gegevensstromen/gegevensstromen.json';self.np=self.folder+'/Gegevensstromen/Gegevensstromen.md';self.sp=self.folder+'/Bronnen/Artikel.md';self.ep=self.folder+'/Rollen/Rol.md'
  for p in [self.ap,self.np,self.sp,self.ep]:q=self.v/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_text('{}'if p==self.ap else'# Bron\nInhoud')
  h=data_flows.digest((self.v/self.ap).read_bytes());self.a=dict(id='A',folder=self.folder,reference_date='2026-07-01',input_hashes={self.ap:h},elements=[dict(id='R',kind='role',name='Rol',note_path=self.ep)],sources=[dict(id='S',note_path=self.sp)])
  self.d=dict(schema_version='1.0',register_type='aanvullend_gegevensstromenrapport',analysis_id='A',reference_date='2026-07-01',analysis_sha256=h,species=[dict(id='GS-001',name='Informatie',source_refs=['S'],definition='Informatie.',field_evidence={'definition':dict(value='Informatie.',basis='expliciet',source_refs=['S']),'source_refs':dict(value=['S'],basis='expliciet',source_refs=['S'])})],flows=[dict(id='ST-001',name='Stroom',source='Partij A',destination='Partij B',species_ids=['GS-001'],source_refs=['S'])],operations=[],restrictions=[],issues=[],relations=[dict(id='REL-001',report_id='ST-001',target_id='R',target_kind='role',match_status='gekoppeld',source_refs=['S'])],standards=[dict(id='STD-001',name='Standaard',legal_source_refs=['S'],legal_status='kandidaat')],messages=[dict(id='BER-001',name='Bericht',standard_id='STD-001',source_refs=['S'])],model_candidates=[],sources=[dict(id='S',canonical_source_ref='S',title='Wet artikel 1',note_path=self.sp)])
  self.c=dict(schema_version='1.0',format='field-proof-json-v1',report=self.rp,report_note=self.np,routes=[dict(id='stromen',name='Stromen',flow_ids=['ST-001'])])
 def tearDown(self):self.tmp.cleanup()
 def runload(self):
  p=self.v/self.rp;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(self.d));before=p.read_bytes();r,i=data_flows.load(self.v,copy.deepcopy(self.a),self.c,{});self.assertEqual(before,p.read_bytes());return r
 def test_projection(self):
  r=self.runload();self.assertEqual(r['native_report'],self.d);self.assertEqual(r['counts']['flows'],1);self.assertEqual(r['flows'][0]['source'],'Partij A');self.assertEqual(r['relations'][0]['fields']['Richting'],'');self.assertEqual(r['standards'][0]['status'],'kandidaat');self.assertEqual(r['standards'][0]['messages'][0]['id'],'BER-001')
 def test_field_value(self):
  self.d['species'][0]['definition']='changed'
  with self.assertRaisesRegex(ValueError,'Veldbewijswaarde'):self.runload()
 def test_unknown_proof(self):
  self.d['flows'][0]['source_refs']=['unknown']
  with self.assertRaisesRegex(ValueError,'Onbekende veldbewijsbron'):self.runload()
 def test_wrong_hash(self):
  self.d['analysis_sha256']='0'*64
  with self.assertRaisesRegex(ValueError,'exacte analysestand'):self.runload()
 def test_wrong_role_type(self):
  self.d['relations'][0]['target_kind']='actor'
  with self.assertRaisesRegex(ValueError,'doel/type'):self.runload()
 def test_missing_route(self):
  self.c['routes']=[]
  with self.assertRaisesRegex(ValueError,'leesroute'):self.runload()
 def test_unknown_message_standard(self):
  self.d['messages'][0]['standard_id']='unknown'
  with self.assertRaisesRegex(ValueError,'onbekende standaard'):self.runload()
 def test_duplicate_ids(self):
  self.d['messages'][0]['id']='GS-001'
  with self.assertRaisesRegex(ValueError,'Dubbele'):self.runload()
 def test_source_file_hash(self):
  self.d['sources'].append(dict(id='TS',note_path=self.sp,local_path=self.sp,sha256='0'*64))
  with self.assertRaisesRegex(ValueError,'bron gewijzigd'):self.runload()

class ModelRevisionBindingTest(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);self.folder='Wetsanalyse/Voorbeeld';self.path=self.folder+'/Gegevensstromen/basis.json';self.old={'schema_version':'1.0','analysis_id':'A','reference_date':'2026-07-01','analysis_sha256':'old','species':[{'id':'GS'}],'messages':[{'id':'BER','name':'Exact bericht'}],'relations':[{'id':'R'}],'counts':{'relations':1}}
  p=self.root/self.path;p.parent.mkdir(parents=True);p.write_text(json.dumps(self.old));self.raw=p.read_bytes();self.new=copy.deepcopy(self.old);self.new['analysis_sha256']='new';self.new['relations'].append({'id':'N','target_id':'DO','target_kind':'data_object','report_id':'GS','match_status':'gekoppeld','basis':'ontwerpkeuze','scope':'Alleen deel','reasoning':'Zelfstandig onderzocht'});self.new['counts']['relations']=2;self.new['model_revision_binding']={'contract':'additive-data-object-links-v1','baseline_path':self.path,'baseline_sha256':hashlib.sha256(self.raw).hexdigest()};self.entities={'DO':{'kind':'data_object','layer':'analyse'}}
 def tearDown(self):self.t.cleanup()
 def check(self):
  from flow_readers.data_flows_fieldproof import model_revision_digest
  return model_revision_digest(self.root,self.folder,self.folder+'/Gegevensstromen/actueel.json',self.new,self.entities,lambda p:(self.root/p).read_bytes(),lambda b:hashlib.sha256(b).hexdigest())
 def test_exact_addition(self):
  self.assertEqual(self.check(),hashlib.sha256(self.raw).hexdigest());self.assertEqual((self.root/self.path).read_bytes(),self.raw)
 def test_absent_optional(self):
  self.new.pop('model_revision_binding');self.assertIsNone(self.check())
 def test_mutations_rejected(self):
  for change in [lambda d:d['messages'][0].update(name='Changed'),lambda d:d['species'][0].update(name='Changed'),lambda d:d['relations'][0].update(meaning='Changed'),lambda d:d['relations'][1].update(target_kind='business_object'),lambda d:d['relations'][1].update(report_id='other'),lambda d:d['relations'][1].update(basis='expliciet'),lambda d:d.update(analysis_id='other'),lambda d:d['model_revision_binding'].update(baseline_sha256='0'*64),lambda d:d['model_revision_binding'].update(baseline_path='../outside.json'),lambda d:d['counts'].update(relations=3),lambda d:d['model_revision_binding'].update(contract='unknown')]:
   original=copy.deepcopy(self.new);change(self.new)
   with self.assertRaises(ValueError):self.check()
   self.new=original
 def test_model_only_target_rejected(self):
  self.entities['DO']['layer']='model'
  with self.assertRaises(ValueError):self.check()

class ModelRevisionReaderTest(FieldProofTest):
 def setup_bridge(self):
  baseline=self.folder+'/Gegevensstromen/herkomst.json';p=self.v/baseline;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(self.d));h=data_flows.digest(p.read_bytes());self.a['elements'] += [dict(id='DO',kind='data_object',layer='analyse',name='Digitale vastlegging',note_path=self.ep),dict(id='MODEL',kind='data_object',layer='model',model_type='DataObject',name='Berichtmodel',properties=dict(report_record_id='BER-001',report_path=self.rp,report_sha256=h))];self.d['relations'].append(dict(id='REL-002',report_id='GS-001',target_id='DO',target_kind='data_object',match_status='gekoppeld',basis='ontwerpkeuze',scope='Alleen inhoud',reasoning='Onderzocht',source_refs=['S']));self.d['model_revision_binding']=dict(contract='additive-data-object-links-v1',baseline_path=baseline,baseline_sha256=h)
 def test_reader_explicit_bridge(self):
  self.setup_bridge();r=self.runload();self.assertEqual(r['standards_model_links'][0]['entity_id'],'MODEL')
 def test_reader_no_implicit_bridge(self):
  self.setup_bridge();self.d.pop('model_revision_binding')
  with self.assertRaisesRegex(ValueError,'exact register'):self.runload()
 def test_reader_message_change_blocked(self):
  self.setup_bridge();self.d['messages'][0]['name']='Veranderd'
  with self.assertRaisesRegex(ValueError,'Inhoud modelgebonden'):self.runload()

if __name__=='__main__':unittest.main()
