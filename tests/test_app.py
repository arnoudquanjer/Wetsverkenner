import importlib.util
import pathlib
import unittest
from unittest.mock import patch
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'app'))
from server import upstream_path
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
from serve_data import page_records

class AppTests(unittest.TestCase):
 def test_no_arbitrary_proxy(self):
  for path in ['/api/evil','/api/analyses/x/elements?url=http://other','/api/analyses/x/elements?limit=101','/api/analyses/x/elements?offset=-1']:
   with self.assertRaises(ValueError):upstream_path(path)
 def test_allowed_query(self):
  self.assertEqual(upstream_path('/api/analyses/stand/sources?id=SRC-1'),'/api/analyses/stand/sources?id=SRC-1')
 def test_exact_links_and_search(self):
  rows=[{'id':'A','kind':'task','name':'Besluit'},{'id':'AA','kind':'actor','name':'Besluit'}]
  self.assertEqual(page_records(rows,'x','elements',0,30,{'id':'A'})['records'],[rows[0]])
  self.assertEqual(page_records(rows,'x','elements',0,30,{'q':'besluit','kind':'task'})['total'],1)
 def test_explicit_relations_only(self):
  rows=[{'source_id':'A','target_id':'B'},{'source_id':'AA','target_id':'C'}]
  self.assertEqual(page_records(rows,'x','relations',0,30,{'subject':'A'})['records'],[rows[0]])
 def test_filtered_pagination(self):
  rows=[{'id':str(i),'kind':'task'} for i in range(10)]
  d=page_records(rows,'chosen','elements',4,3,{'kind':'task'})
  self.assertEqual(d['stand_id'],'chosen');self.assertEqual(d['total'],10)
  self.assertEqual([r['id'] for r in d['records']],['4','5','6'])
if __name__=='__main__':unittest.main()
