import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from json_pool import Pool, PoolReader, StreamEncoder, compact
from migration_store import Store, Reader
from compact_packs import compact as compact_packages

class JsonPoolTests(unittest.TestCase):
 def test_roundtrip_reserved_keys_and_claim_evidence(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Pool(tmp)
   claim={'id':'CLM-1','subject_id':'E-1','field':'/name','value':'A','basis':'expliciet','source_refs':['S-1'],'reasoning':'Een lange redenering. '*20,'status':'concept','uncertainty':None,'alternative':None}
   value={'r':'literal','o':{'s':'literal'},'c':[True,False,None,1,1.2],'claims':[claim,dict(claim,id='CLM-2')]}
   token=p.encode(value);p.finish();self.assertEqual(PoolReader(tmp).decode(token),value)
   self.assertGreater(p.shared_values,0)
 def test_stream_and_stdlib_agree(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'input.json'
   value={'unicode':'geëscaleerd 😀','escaped':'a\\b\n"c','big':'x'*1500000,'numbers':[1,-1,1.5,1e99],'nested':[{'x':1},[]]}
   path.write_text(json.dumps(value,ensure_ascii=False))
   p=Pool(tmp);token=StreamEncoder(path,p).run();p.finish()
   self.assertEqual(compact(PoolReader(tmp).decode(token)),compact(json.loads(path.read_text())))
   reader=PoolReader(tmp)
   self.assertTrue(reader.compare(token,value))
   self.assertFalse(reader.compare(token,dict(value,numbers=[True,-1,1.5,1e99])))
 def test_duplicate_keys_are_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'input.json';path.write_text('{"a":1,"a":2}')
   with self.assertRaises(ValueError):StreamEncoder(path,Pool(tmp)).run()
 def test_source_json_normalization_preserves_all_values(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=root/'source.json';original={'a':[1,2],'evidence':{'basis':'impliciet','uncertainty':'Onbekend'}}
   source.write_text(json.dumps(original,indent=10));s=Store(root/'out');recipe=s.archive_file(source);ref=s.obj(original);s.finish();r=Reader(root/'out')
   self.assertEqual(r.file_json(recipe),original);self.assertEqual(r.obj(ref),original)
 def test_changed_pool_content_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Pool(tmp);token=p.encode({'long':'x'*100});p.finish();r=PoolReader(tmp)
   entry=next(iter(r.entries.values()));path=Path(tmp)/entry['pack'];path.write_text('{}')
   with self.assertRaisesRegex(ValueError,'pakkethash'):r.decode(token)
 def test_compressed_packages_preserve_values(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Pool(tmp);original={'text':'Bronbewijs met voorwaarden. '*10000,'nested':{'status':'concept'}};token=p.encode(original);p.finish()
   stats=compact_packages(tmp)
   self.assertLess(stats['after_bytes'],stats['before_bytes'])
   self.assertEqual(PoolReader(tmp).decode(token),original)
   self.assertTrue(PoolReader(tmp).compare(token,original))
 def test_cached_comparison_rejects_different_original_values(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Pool(tmp);values=[{'id':str(i),'value':i} for i in range(100)];token=p.encode(values);p.finish();r=PoolReader(tmp)
   self.assertTrue(r.compare(token,values))
   changed=[dict(x) for x in values];changed[-1]['value']=True
   self.assertFalse(r.compare(token,changed))
if __name__=='__main__':unittest.main()
