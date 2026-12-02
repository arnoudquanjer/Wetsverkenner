#!/usr/bin/env python3
"""Create a draft JSON source bundle from local BWB XML; no legal inference."""
import argparse,base64,hashlib,json,re,shutil,tempfile
from datetime import datetime,timezone
from pathlib import Path
from xml.etree import ElementTree as ET
from seal_bundle import seal
from validate_bundle import read

BLOCKS={'artikel','lid','kop','al','alinea','para','lijst','li','lijstitem','table','tgroup','row','entry','bijlage','aanhef','considerans','sluiting','intitule'}
META={'meta-data','metadata','wetstechnische-informatie','juridische-gegevens'}
def local(tag):return tag.split('}')[-1]
def render(e,exclude_articles=False):
 if local(e.tag) in META or exclude_articles and local(e.tag)=='artikel':return ''
 result=e.text or ''
 for child in e:result+=render(child,exclude_articles)+(child.tail or '')
 if local(e.tag) in BLOCKS:result='\n'+result+'\n'
 elif local(e.tag) in ('nr','lidnr','label'):result+=' '
 return result

def normalize(text):return '\n'.join(' '.join(s.split()) for s in text.splitlines() if s.strip())
def extract(path,meta):
 path=Path(path);raw=path.read_bytes()
 if b'<!DOCTYPE' in raw.replace(b'\x00',b'').upper() or b'<!ENTITY' in raw.replace(b'\x00',b'').upper():raise ValueError('DTD/entities niet toegestaan')
 root=ET.fromstring(raw);sha=hashlib.sha256(raw).hexdigest();title=meta.get('title') or next((normalize(render(e)) for e in root.iter() if local(e.tag)=='intitule'),path.stem)
 info={'title':title,'document_kind':meta.get('document_kind','wetstekst'),'official_url':meta.get('official_url'),'version_date':meta.get('version_date'),'retrieved_at':meta.get('retrieved_at'),'validity_status':'unconfirmed','media_type':'application/xml','origin':str(path.resolve())}
 did=meta.get('document_id') or 'DOC-'+hashlib.sha256(json.dumps([sha,info],sort_keys=True).encode()).hexdigest()[:24]
 bwb=next((e.get('bwb-id') or e.get('bwb_id') for e in root.iter() if e.get('bwb-id') or e.get('bwb_id')),None)
 if meta.get('bwb_id') and bwb and meta['bwb_id']!=bwb:raise ValueError('BWB-ID wijkt af van bronmetadata')
 identifiers={'bwb_id':bwb or meta.get('bwb_id')}
 parents={child:parent for parent in root.iter() for child in parent}
 doc={'id':did,'identifiers':identifiers,**info,'raw_base64':base64.b64encode(raw).decode(),'raw_ref':None,'sha256':sha};articles=[]
 for i,e in enumerate((e for e in root.iter() if local(e.tag)=='artikel'),1):
  number=next((normalize(render(n)) for n in e.iter() if local(n.tag) in ('nr','artikelnummer')),None);name=next((normalize(render(n)) for n in e.iter() if local(n.tag)=='titel'),None)
  text=normalize(render(e))
  if not text:raise ValueError('Leeg artikel; geen stilzwijgende weglating')
  context=[];parent=parents.get(e)
  while parent is not None:
   heading=next((normalize(render(c)) for c in parent if local(c.tag)=='kop'),None)
   if heading:context.insert(0,heading)
   parent=parents.get(parent)
  articles.append({'context':context,'id':'ART-'+did+'-'+str(i),'document_id':did,'number':number,'title':name,'locator':'artikel '+(number or 'ongenummerd')+'; bronvolgnummer '+str(i),'text':text})
 context=normalize(render(root,True))
 if context:articles.append({'id':'CTX-'+did,'document_id':did,'number':None,'title':'Niet-artikelmateriaal en documentcontext','locator':'brondocument buiten de afzonderlijke artikelen; technische metadata uitgesloten','text':context})
 if not articles:raise ValueError('Geen leesbare broninhoud')
 return doc,articles

def create(output,metadata):
 output=Path(output)
 if output.exists():raise ValueError('Bronextractie vereist een nieuwe eigen map')
 docs=[];articles=[];seen=set()
 for source in metadata['sources']:
  doc,rows=extract(source['path'],source)
  if doc['id'] in seen:
   if doc!=next(d for d in docs if d['id']==doc['id']):raise ValueError('Ambigue document-ID')
   continue
  seen.add(doc['id']);docs.append(doc);articles.extend(rows)
 if not docs:raise ValueError('Geen bronbestanden geselecteerd')
 common={k:metadata[k] for k in ('analysis_id','stand_id','revision')};common['schema_version']='4.0'
 data={'analyse.json':{**common,'scope':{'title':metadata['title'],'reference_date':metadata.get('reference_date'),'jurisdiction':metadata.get('jurisdiction','Nederland'),'organization':metadata.get('organization'),'document_ids':[d['id'] for d in docs],'article_ids':[a['id'] for a in articles],'exclusions':['Bronextractie; geen inhoudelijke wetsanalyse of onafhankelijke actualiteitsbevestiging.']},'elements':[],'relations':[],'claims':[],'coverage':[{'article_id':a['id'],'status':'not_reviewed','reasoning':'Alleen tekst geëxtraheerd; inhoudelijke analyse nog niet uitgevoerd.','claim_refs':[]} for a in articles],'methods':[{'id':'bronnen','status':'partial','reasoning':'XML en bronbytes verwerkt; juridische geldigheid en tekstextractie vereisen bronreview.'}],'issues':[],'reviews':[],'lineage':[]},'bronnen.json':{**common,'documents':docs,'articles':articles,'passages':[]},'documenten.json':{**common,'documents':[]},'modellen.json':{**common,'models':[]}}
 output.parent.mkdir(parents=True,exist_ok=True);staging=Path(tempfile.mkdtemp(prefix='.extract-',dir=output.parent))
 try:
  for name,value in data.items():(staging/name).write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')))
  result=seal(staging,{**common,'title':metadata['title'],'reference_date':metadata.get('reference_date'),'created_at':datetime.now(timezone.utc).isoformat(),'status':'draft'})
  if output.exists():raise ValueError('Uitvoermap is inmiddels aangemaakt')
  staging.rename(output);return {**result,'source_documents':len(docs),'extracted_records':len(articles),'limits':['Bronstatus blijft onbevestigd; technische extractie is geen juridische analyse.']}
 finally:
  if staging.exists():shutil.rmtree(staging)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--metadata',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 try:print(json.dumps(create(a.output,read(a.metadata)),ensure_ascii=False,indent=2))
 except (ValueError,OSError,KeyError,ET.ParseError) as e:print(json.dumps({'status':'failed','error':str(e)},ensure_ascii=False));raise SystemExit(1)
if __name__=='__main__':main()
