import json,sys,tempfile,threading,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from load_progress import RegistryProgress
from json_pool import Pool,PoolReader
from migration_store import digest
import serve_data

class LoadProgressTests(unittest.TestCase):
 def test_status_isolated_by_manifest_hash_and_cache_eviction(self):
  p=RegistryProgress();p.update(('root','revision-one'),70,'Context controleren')
  self.assertEqual(p.snapshot(('root','revision-two'))['percent'],0)
  self.assertEqual(p.snapshot(('root','revision-one'))['percent'],70)
  self.assertEqual(p.snapshot(('root','revision-one'),cached=True)['percent'],100)
  p.update(('root','revision-one'),100,'Klaar')
  self.assertEqual(p.snapshot(('root','revision-one'))['percent'],0)
 def test_status_does_not_acquire_expensive_graph_lock(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);folder=root/'analyses/demo';folder.mkdir(parents=True)
   manifest={'schema_version':'3.0','stand_id':'demo','revision':'one'};(folder/'manifest.json').write_text(json.dumps(manifest));entry={'stand_id':manifest['stand_id'],'path':'analyses/demo/manifest.json','sha256':digest((folder/'manifest.json').read_bytes())}
   (root/'catalogus.json').write_text(json.dumps({'analyses':[entry]}));key=(str(root),entry['sha256']);serve_data.LOAD_PROGRESS.update(key,55,'Bronregistraties lezen');result=[]
   with serve_data.LOCK:
    t=threading.Thread(target=lambda:result.append(serve_data.query_records(root,manifest['stand_id'],'load-progress',0,1)));t.start();t.join(1)
    self.assertFalse(t.is_alive(),'Status must remain available while graph loads')
   self.assertEqual(result[0]['percent'],55);self.assertEqual(result[0]['revision'],manifest['revision'])
 def test_pool_progress_counts_only_verified_index_parts(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);pool=Pool(root);value={'evidence':'Original evidence '*100};token=pool.encode(value);pool.finish();events=[]
   reader=PoolReader(root,progress=lambda done,total:events.append((done,total)))
   self.assertEqual(reader.decode(token),value)
   index=json.loads((root/'pool/index.json').read_bytes());total=sum(len(refs) for refs in index['index_parts'].values());self.assertEqual(events,[(n,total) for n in range(1,total+1)])
   first=next(iter(index['index_parts'].values()))[0];(root/first['path']).write_bytes(b'{}');events=[]
   with self.assertRaises(ValueError):PoolReader(root,progress=lambda done,total:events.append((done,total)))
   self.assertEqual(events,[])
if __name__=='__main__':unittest.main()
