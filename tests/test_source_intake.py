import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from extract_sources import extract,create
from validate_bundle import validate
from source_store import source_bytes

class SourceIntakeTests(unittest.TestCase):
 def test_exact_bytes_and_article_structure_without_false_confirmation(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'fictief.xml';raw=b'<toestand><meta-data>TECHNISCH</meta-data><intitule>Fictieve oefenregeling</intitule><aanhef>Overwegende de oefening</aanhef><artikel><kop><label>Artikel</label><nr>1</nr><titel>Proef</titel></kop><lid><lidnr>1.</lidnr><al>Een <nadruk>aanvraag</nadruk> wordt beoordeeld.</al></lid><lid><lidnr>2.</lidnr><al>Vervallen</al></lid></artikel><bijlage>Bijlage-inhoud</bijlage></toestand>';p.write_bytes(raw)
   doc,articles=extract(p,{'validity_status':'confirmed'});self.assertEqual(source_bytes(doc,root),raw);self.assertEqual(doc['validity_status'],'unconfirmed');self.assertEqual(articles[0]['number'],'1');self.assertIn('Artikel 1',articles[0]['text']);self.assertIn('Een aanvraag wordt beoordeeld.',articles[0]['text']);self.assertIn('Vervallen',articles[0]['text']);self.assertNotIn('TECHNISCH',str(articles));self.assertIn('Bijlage-inhoud',articles[1]['text'])
   metadata={'analysis_id':'ANA-fiction','stand_id':'fiction','revision':'r1','title':'Uitsluitend fictieve proef','reference_date':'2026-01-01','sources':[{'path':str(p)},{'path':str(p)}]};out=root/'bundle';result=create(out,metadata);self.assertEqual(result['source_documents'],1);self.assertEqual(validate(out)['schema_version'],'4.0');self.assertEqual(json.loads((out/'analyse.json').read_bytes())['elements'],[])
   with self.assertRaises(ValueError):create(out,metadata)
 def test_dtd_entities_also_rejected_for_utf16(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'unsafe.xml'
   for encoding in ['utf-8','utf-16']:
    p.write_bytes('<!DOCTYPE x [<!ENTITY x "unsafe">]><x>&x;</x>'.encode(encoding))
    with self.assertRaisesRegex(ValueError,'DTD'):extract(p,{})
if __name__=='__main__':unittest.main()
