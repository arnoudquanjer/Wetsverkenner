#!/usr/bin/env python3
"""Read-only integration check of all selected stands and central dimensions."""
import copy
import json
from urllib.request import urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode, quote
import time

BASE='http://localhost:8082'
def get(stand,collection,**query):
 path='/api/analyses/'+quote(stand,safe='')+'/'+collection
 with urlopen(BASE+path+'?'+urlencode(query),timeout=240) as r:return json.load(r)
def query(stand,selection,collection='summary',**extra):
 return get(stand,collection,selection=json.dumps(selection,separators=(',',':')),**extra)
def all_selection(options):
 result=copy.deepcopy(options['defaults'])
 for dim in ['instruments','actors','contexts']:result[dim]={'mode':'all','ids':[]}
 return result

def main():
 with urlopen(BASE+'/api/analyses') as r:catalog=json.load(r)
 checks=[]
 for entry in catalog['analyses']:
  stand=entry['stand_id'];start=time.monotonic();options=get(stand,'filter-options');defaults=options['defaults']
  assert (options['analysis_id'],options['stand_id'],options['revision'])==(entry['analysis_id'],stand,entry['revision'])
  all_rows=all_selection(options);whole=query(stand,all_rows)
  assert whole['total']==entry['counts']['elements']
  own=query(stand,defaults)
  if options['contexts'] and defaults['contexts']['ids']:assert own['total']>0
  empty=copy.deepcopy(all_rows);empty['contexts']={'mode':'selected','ids':[]}
  assert query(stand,empty)['total']==0
  unknown=copy.deepcopy(all_rows);unknown['contexts']={'mode':'selected','ids':['unavailable-context']}
  result=query(stand,unknown);assert result['total']==0 and result['unavailable_choices']['contexts']==['unavailable-context']
  if options['contexts']:
   context=copy.deepcopy(all_rows);context['contexts']={'mode':'selected','ids':[options['contexts'][0]['id']]}
   narrow=query(stand,context);context['context_reach']='context';wide=query(stand,context)
   assert narrow['total']<=wide['total']<=whole['total']
  if options['actors']:
   actor=copy.deepcopy(all_rows);actor['actors']={'mode':'selected','ids':[options['actors'][0]['id']]}
   assert query(stand,actor)['total']>=1
  if options['instruments']:
   instrument=copy.deepcopy(all_rows);instrument['instruments']={'mode':'selected','ids':[options['instruments'][0]['id']]}
   result=query(stand,instrument,'sources',limit=30)
   assert all(row['law_id']==options['instruments'][0]['id'] for row in result['records'])
  stale=copy.deepcopy(all_rows);stale['stand_id']='other-stand'
  try:query(stand,stale)
  except HTTPError as e:assert e.code==400
  else:raise AssertionError('Cross-stand filter accepted')
  checks.append({'stand_id':stand,'instruments':len(options['instruments']),'actors_and_roles':len(options['actors']),'contexts':len(options['contexts']),'all_elements':whole['total'],'default_elements':own['total'],'seconds':round(time.monotonic()-start,2),'passed':True})
 print(json.dumps({'status':'passed','checks':checks,'scope':'Stand-bound defaults, all/none, unknown ID preservation, context reach, actor/instrument selection, exact stand binding. Analysis files were read only.'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
