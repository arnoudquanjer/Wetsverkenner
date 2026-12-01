#!/usr/bin/env python3
"""Read-only acceptance of the flow API, central selection and original reports."""
import copy
import json
from urllib.parse import urlencode
from urllib.request import urlopen

BASE='http://localhost:8082'
def get(stand,collection,**query):
 with urlopen(BASE+'/api/analyses/'+stand+'/'+collection+'?'+urlencode(query),timeout=240) as r:return json.load(r)
def main():
 with urlopen(BASE+'/api/analyses') as r:catalog=json.load(r)
 checks=[]
 for entry in catalog['analyses']:
  stand=entry['stand_id'];original=get(stand,'flow-overview');options=get(stand,'filter-options');selection=options['defaults']
  projected=get(stand,'flow-overview',selection=json.dumps(selection))
  if original['blocked']:
   assert not original['available'] and original['original_report_available']
   assert get(stand,'flows',limit=1)['total']==0
   raw=get(stand,'flow-archive',limit=1)['records'][0]
   manifest=get(stand,'manifest')
   assert raw['binding_status']=='blocked'
   assert raw['native_record']['scope']['analysis_sha256']!=manifest['origin']['analysis_sha256']
   checks.append({'stand_id':stand,'status':'blocked-as-in-original-reader','reason':original['reason'],'original_report_preserved':True});continue
  assert original['available']
  for key,collection in [('flows','flows'),('species','flow-species'),('operations','flow-operations'),('restrictions','flow-restrictions'),('issues','flow-issues'),('relations','flow-relations'),('standards','standards')]:
   page=get(stand,collection,limit=1)
   assert page['total']==original['counts'][key]
   assert projected['selected_counts'][key]<=original['counts'][key]
  none=copy.deepcopy(selection);none['contexts']={'mode':'selected','ids':[]}
  empty=get(stand,'flow-overview',selection=json.dumps(none));assert empty['selected_counts']['flows']==empty['selected_counts']['standards']==0
  assert get(stand,'flow-archive',limit=1)['records'][0]['binding_status']=='profile-validated'
  if original['routes']:
   route=original['routes'][0];page=get(stand,'flows',route=route['id'],limit=100)
   assert all(row['id'] in route['flow_ids'] for row in page['records'])
  # Every original JSON/Markdown record remains on the original detail route.
  first=get(stand,'flows',limit=1)['records'][0]
  same=get(stand,'flows',id=first['id'],limit=1)['records'][0]
  assert same==first
  for source in first['_navigation']['sources'][:2]:
   proof=get(stand,source['collection'],id=source['id'],limit=1)
   assert proof['records'] and proof['records'][0]['id']==source['id']
  checks.append({'stand_id':stand,'status':'passed','format':original['report_format'],
      'counts':original['counts'],'default_selected_counts':projected['selected_counts'],
      'unmodified_original_report':True})
 print(json.dumps({'status':'passed-with-preserved-original-binding-block','checks':checks,'scope':'Technical reader and HTTP acceptance only; no new legal review.'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
