#!/usr/bin/env python3
"""Verify source inventory and reference integrity; never assert legal equivalence."""
import argparse,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def selected(root):
 out=[]
 for name in ('wetsanalyse','taken-uit-wetsteksten','wetten-nl-artikelen'):
  folder=root/name;out.append(folder/'SKILL.md')
  if name=='wetsanalyse':out.extend([folder/'CONTROLE.md',folder/'README.md',*sorted((folder/'references').rglob('*.md')),*sorted((folder/'references/schemas').glob('*.json'))])
 return out

def check(original=None):
 matrix=json.loads((ROOT/'checks/skill-dekking.json').read_bytes());seen=set();count=0
 for row in matrix['sources']:
  if row['source'] in seen:raise ValueError('Dubbele bron: '+row['source'])
  seen.add(row['source']);target=(ROOT/row['target']).resolve()
  if not target.is_relative_to(ROOT) or not target.is_file():raise ValueError('Ontbrekende lokale bestemming: '+row['target'])
  if original:
   relative=Path(row['source'])
   if relative.is_absolute() or '..' in relative.parts or relative.parts[0] not in ('wetsanalyse','taken-uit-wetsteksten','wetten-nl-artikelen'):raise ValueError('Ongeldig bronpad')
   trusted=(original/relative.parts[0]).resolve();path=(original/relative).resolve()
   if not path.is_relative_to(trusted):raise ValueError('Bron buiten geselecteerde skill')
   raw=path.read_bytes()
   if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Oorspronkelijke skill gewijzigd: '+row['source'])
   headings=[{'line':i,'heading':line.lstrip('#').strip()} for i,line in enumerate(raw.decode().splitlines(),1) if re.match(r'^#{1,6} ',line)]
   if headings!=[{k:r[k] for k in ('line','heading')} for r in row['sections']]:raise ValueError('Sectie-inventaris wijkt af: '+row['source'])
  count+=len(row['sections'])
 if original and seen!={str(p.relative_to(original)) for p in selected(original)}:raise ValueError('Bronbestanden ontbreken of zijn extra in matrix')
 # Check local links in maintained instruction files. URLs and original external sources are not fetched.
 for path in (ROOT/'skills').rglob('*.md'):
  for ref in re.findall(r'\]\(([^)]+)\)',path.read_text()):
   if '://' in ref or ref.startswith('#'):continue
   file=ref.split('#',1)[0];target=(path.parent/file).resolve()
   if not target.is_relative_to(ROOT) or not target.exists():raise ValueError('Gebroken skillverwijzing: '+str(path.relative_to(ROOT))+' → '+ref)
 return {'status':'passed','source_files':len(seen),'source_sections':count,'original_hashes_verified':bool(original),'limits':['Inventaris en verwijzingen, geen semantische gelijkwaardigheids- of juridische volledigheidsverklaring.']}

def main():
 p=argparse.ArgumentParser();p.add_argument('--original-skills',type=Path);args=p.parse_args()
 try:print(json.dumps(check(args.original_skills),ensure_ascii=False))
 except (ValueError,OSError,KeyError) as exc:print(json.dumps({'status':'failed','error':str(exc)},ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__':main()
