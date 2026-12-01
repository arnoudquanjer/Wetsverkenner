import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from migrate_legacy import migrate
from verify_migration import verify_repository
from migration_store import Reader
from complete_source_binaries import complete

class MigrationTests(unittest.TestCase):
 def test_selected_stand_roundtrip_and_originals_unchanged(self):
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp);v=base/'vault';dossier=v/'Wetsanalyse/Oefenwet';dossier.mkdir(parents=True)
   current=json.loads((ROOT/'tests/fixtures/fictieve-regeling/analyse.json').read_text())
   current['schema_version']='2.2'
   (dossier/'analyse.json').write_text(json.dumps(current))
   control=dossier/'Beheer/Versiebeheer';control.mkdir(parents=True)
   work=control/'Werkstanden/oefen-2026';root=work/'Bestanden';folder=root/'Wetsanalyse/Oefenwet';folder.mkdir(parents=True)
   (folder/'analyse.json').write_text(json.dumps(current,indent=2))
   (folder/'Index.md').write_text('Unieke toelichting en bronbewijs.\n')
   (folder/'Begrippen').mkdir()
   (folder/'Begrippen/begrippen.json').write_text(json.dumps({'schema_version':'1.1','concepts':[{'id':'BEGRIP-1','uri':'urn:uuid:test','definition':{'text':'Een betekenis.','basis':'impliciet'}}],'relations':[]}))
   (folder/'Invoer').mkdir();(folder/'Invoer/herhaling.json').write_text(json.dumps(current))
   (folder/'Beheer').mkdir();(folder/'Beheer/Vergelijkingsbasis.json').write_text('{"records":{"x":"hash"}}')
   revision=folder/'Beheer/Begrippen/Revisies/Voor herziening/Begrippen';revision.mkdir(parents=True)
   (revision/'begrippen.json').write_text(json.dumps({'concepts':[{'id':'OUD-1'},{'id':'OUD-2'}]}))
   binary=root/'Wetsteksten/Oefenwet/Bronnen/specificatie.xlsx';binary.parent.mkdir(parents=True);binary.write_bytes(b'PK\x03\x04test-specificatie\x00')
   registration={'id':'oefen-2026','root':root.relative_to(v).as_posix(),'analysis_path':'Wetsanalyse/Oefenwet/analyse.json','label':'Oefenwet'}
   wp=work/'Werkstand.json';wp.write_text(json.dumps(registration))
   register={'workspaces':[{'id':'oefen-2026','path':wp.relative_to(v).as_posix(),'sha256':hashlib.sha256(wp.read_bytes()).hexdigest()}],'versions':[]}
   (control/'Register.json').write_text(json.dumps(register))
   before={p.relative_to(v).as_posix():p.read_bytes() for p in v.rglob('*') if p.is_file()}
   selection={'analyses':[{'stand_id':'oefen-2026','reference_date':'2026-01-01'}]};out=base/'output'
   with contextlib.redirect_stdout(io.StringIO()):
    migrate(v,out,selection)
    complete(out,v)
    report=verify_repository(out,v)
   self.assertEqual(report['status'],'passed');self.assertEqual(len(report['stands']),1)
   self.assertEqual(report['stands'][0]['concepts'],1)
   self.assertEqual(before,{p.relative_to(v).as_posix():p.read_bytes() for p in v.rglob('*') if p.is_file()})
   r=Reader(out);catalog=json.loads((out/'catalogus.json').read_bytes());manifest=json.loads((out/catalog['analyses'][0]['path']).read_bytes());docs=json.loads((out/Path(catalog['analyses'][0]['path']).parent/'documenten.json').read_bytes())
   included={f['path'] for f in r.records(docs['files'])}
   self.assertFalse(any('/Invoer/' in p or 'Vergelijkingsbasis' in p for p in included))
   self.assertIn('Wetsteksten/Oefenwet/Bronnen/specificatie.xlsx',included)
   self.assertEqual(manifest['counts']['claims'],len(current['claims']))

if __name__=='__main__':unittest.main()
