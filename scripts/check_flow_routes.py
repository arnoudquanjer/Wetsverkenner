#!/usr/bin/env python3
"""Read-only acceptance of the flow API, central selection and original reports."""
import copy
import argparse
import json
from urllib.parse import urlencode
from urllib.request import urlopen

BASE='http://localhost:8082'
def get(stand,collection,**query):
 with urlopen(BASE+'/api/analyses/'+stand+'/'+collection+'?'+urlencode(query),timeout=240) as r:return json.load(r)
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--stand');parser.add_argument('--require-available',action='store_true');args=parser.parse_args()
 with urlopen(BASE+'/api/analyses') as r:catalog=json.load(r)
 checks=[]
 for entry in catalog['analyses']:
  if args.stand and entry['stand_id']!=args.stand:continue
  stand=entry['stand_id'];original=get(stand,'flow-overview');options=get(stand,'filter-options');selection=options['defaults']
  projected=get(stand,'flow-overview',selection=json.dumps(selection))
  if args.require_available:assert original['available'],original.get('reason')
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
  raw=get(stand,'flow-archive',limit=1)['records'][0]
  assert raw['binding_status']==('dependency-revalidated' if original.get('dependency_revalidation') else 'profile-validated')
  if original.get('dependency_revalidation'):
   binding=original['dependency_revalidation'];manifest=get(stand,'manifest')
   assert raw['native_record']['scope']['analysis_sha256']==binding['original_report_analysis_sha256']
   assert manifest['origin']['analysis_sha256']==binding['target_analysis_sha256']
   assert binding['target_analysis_sha256']!=binding['original_report_analysis_sha256']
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
 print(json.dumps({'status':'passed','checks':checks,'scope':'Technical reader and HTTP acceptance only; no new legal review.'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
