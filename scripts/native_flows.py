"""Read canonical 4.0 flow records; no legacy report conversion or inference."""
from read_analysis import native_collection
from serve_data import page_records
KINDS={'flows':'data_flow','flow-species':'data_category','flow-operations':'data_operation','flow-restrictions':'constraint','standards':'standard'}
def flow_participants(analysis):
 """Read the recorded direction and contents of each native flow."""
 names = {row['id']: row['name'] for row in analysis['elements']}
 result = {}
 for relation in analysis['relations']:
  kind = relation['type']
  source, target = relation['source_id'], relation['target_id']
  if kind in ('sends', 'receives_flow'):
   field, flow_id, linked_id = kind, target, source
  elif kind == 'carries':
   field, flow_id, linked_id = kind, source, target
  else:
   continue
  links = result.setdefault(flow_id, {}).setdefault(field, [])
  links.append({'id': linked_id, 'name': names[linked_id], 'relation_id': relation['id']})
 return result

def query(folder,manifest,analysis,collection,offset,limit,filters):
 elements=analysis['elements'];flowids={e['id'] for e in elements if e['kind'] in {'data_flow','data_category','data_operation','standard','message'}}
 def rows(key):
  if key=='flow-relations':return [r for r in analysis['relations'] if r['source_id'] in flowids or r['target_id'] in flowids]
  if key=='flow-issues':return [r for r in analysis['issues'] if r['subject_id'] in flowids]
  if key=='flow-sources':
   sourceids={s for e in elements if e['id'] in flowids for s in e['source_refs']};return [r for r in native_collection(folder,manifest,'sources') if r['id'] in sourceids]
  if key=='flow-archive':return []
  return [r for r in elements if r['kind']==KINDS[key]]
 if collection=='flow-overview':
  counts={key:len(rows(key)) for key in KINDS};selected={key:sum(1 for r in rows(key) if '_allowed' not in filters or r['id'] in filters['_allowed']) for key in KINDS};return {'stand_id':manifest['stand_id'],'available':True,'native_contract':'4.0','counts':counts,'selected_counts':selected,'routes':[]}
 records=rows(collection)
 if '_allowed' in filters and collection in KINDS:records=[r for r in records if r['id'] in filters['_allowed']]
 target={'flow-relations':'relations','flow-issues':'issues','flow-sources':'sources'}.get(collection,'elements')
 result = page_records([{**r,'_native':True,'_native_collection':target} for r in records],manifest['stand_id'],collection,offset,limit,{k:v for k,v in filters.items() if not k.startswith('_')})
 if collection == 'flows':
  participants = flow_participants(analysis)
  for row in result['records']:
   row['reading_links'] = participants.get(row['id'], {})
 return result
