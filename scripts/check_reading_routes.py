#!/usr/bin/env python3
"""Verify live reading-route filters against registered canonical kinds."""
import json
from urllib.parse import urlencode
from urllib.request import urlopen

DOMAINS={'services':['service','product','output','outcome'],
         'processes':['process','capability','function'],
         'people':['actor','role'],
         'information':['business_object','data_object','representation','contract'],
         'goals':['driver','goal'],
         'safeguards':['requirement','constraint','legal_norm','rule']}
base='http://localhost:8082/api/analyses/jeugdwet-2027-01-01/'
def get(collection,**query):
 with urlopen(base+collection+'?'+urlencode(query),timeout=180) as r:return json.load(r)
summary=get('summary')
assert sum(summary['kinds'].values())==summary['total']==3562
checks=[]
for route,kinds in DOMAINS.items():
 result=get('elements',kinds=','.join(kinds),limit=1)
 expected=sum(summary['kinds'].get(k,0) for k in kinds)
 assert result['total']==expected
 assert all(r['kind'] in kinds for r in result['records'])
 checks.append({'route':route,'count':expected,'passed':True})
explicit=get('summary',basis='expliciet')
assert explicit['total']==summary['bases']['expliciet']
result=get('elements',kinds=','.join(DOMAINS['safeguards']),basis='expliciet',limit=30)
assert all(r['basis']=='expliciet' and r['kind'] in DOMAINS['safeguards'] for r in result['records'])
print(json.dumps({'status':'passed','stand_id':summary['stand_id'],'routes':checks,'explicit_selection_total':explicit['total'],'source_data_modified':False},ensure_ascii=False,indent=2))
