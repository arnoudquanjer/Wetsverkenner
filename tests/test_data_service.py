import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from migration_store import digest
from serve_data import query_records
from read_analysis import records


class DataServiceTests(unittest.TestCase):
    def test_native_contract_without_legacy_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'analyses/demo'
            shutil.copytree(ROOT/'tests/fixtures/fictieve-regeling',folder)
            manifest=json.loads((folder/'manifest.json').read_bytes())
            (root/'catalogus.json').write_text(json.dumps({'analyses':[{'stand_id':manifest['stand_id'],
                'path':'analyses/demo/manifest.json','sha256':digest((folder/'manifest.json').read_bytes())}]}))
            result=query_records(root,manifest['stand_id'],'elements',0,1)
            self.assertEqual(result['total'],2)
            self.assertEqual(len(result['records']),1)
            self.assertEqual(result['records'][0]['id'],'NORM-demo-1')
            self.assertEqual(len(list(records(root,manifest['stand_id'],'sources'))),1)
            self.assertEqual(query_records(root,manifest['stand_id'],'concepts',0,20)['records'],[])
            (folder/'analyse.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'hash'):
                query_records(root,manifest['stand_id'],'elements',0,1)


if __name__=='__main__':unittest.main()
