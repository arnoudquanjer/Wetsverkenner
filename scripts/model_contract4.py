"""Independent model identities, scoped decisions and explicit canonical mappings."""
from validate_bundle import index,refs,pointer,equal,acyclic,leaves,fail

ARCHIMATE=set('Resource Capability ValueStream CourseOfAction Stakeholder Driver Assessment Goal Outcome Principle Requirement Constraint Meaning Value BusinessActor BusinessRole BusinessCollaboration BusinessInterface BusinessProcess BusinessFunction BusinessInteraction BusinessEvent BusinessService BusinessObject Contract Representation Product ApplicationComponent ApplicationCollaboration ApplicationInterface ApplicationFunction ApplicationInteraction ApplicationProcess ApplicationEvent ApplicationService DataObject Node Device SystemSoftware TechnologyCollaboration TechnologyInterface Path CommunicationNetwork TechnologyFunction TechnologyProcess TechnologyInteraction TechnologyEvent TechnologyService Artifact Equipment Facility DistributionNetwork Material WorkPackage Deliverable ImplementationEvent Plateau Gap Grouping Location Junction AndJunction OrJunction'.split())
ARCHI_REL=set('Composition Aggregation Assignment Realization Serving Access Influence Triggering Flow Specialization Association'.split())
BPMN=set('process subProcess transaction adHocSubProcess callActivity task userTask serviceTask manualTask businessRuleTask scriptTask sendTask receiveTask startEvent endEvent intermediateCatchEvent intermediateThrowEvent boundaryEvent exclusiveGateway inclusiveGateway parallelGateway complexGateway eventBasedGateway participant lane dataObject dataObjectReference dataStore dataStoreReference message textAnnotation group conversation choreographyTask subConversation callConversation choreography subChoreography callChoreography'.split())
BPMN_REL=set('sequenceFlow messageFlow association dataInputAssociation dataOutputAssociation conversationLink'.split())
CONTAINERS=set('process subProcess transaction adHocSubProcess participant lane group Grouping'.split())
FLOW_NODES={x for x in BPMN if x.endswith(('Task','Event','Gateway'))}|{'task','subProcess','transaction','adHocSubProcess','callActivity'}

def validate_models(models,canonical,relations,claims,passages,scope,reviewed=False):
 seen=set();count=0
 for model in models:
  if model['id'] in seen:fail('Dubbele model-ID')
  seen.add(model['id']);local=set();elements=index(model['elements'],local,'model elements');edges=index(model['relations'],local,'model relations');subjects=elements|edges
  issues=index(model['issues'],local,'model issues');decisions=index(model['decisions'],local,'model decisions');views=index(model['views'],local,'model views');by_subject={};deps={}
  if model['notation']=='ArchiMate' and model['notation_version']!='3.2':fail('Onondersteund ArchiMate-profiel; kies 3.2')
  if model['notation']=='BPMN' and model['notation_version']!='2.0':fail('Onondersteund BPMN-profiel; kies 2.0')
  for d in decisions.values():
   refs([d['subject_id']],subjects,d['id']);refs(d['source_refs'],passages,d['id']);refs(d['premise_claim_ids'],claims,d['id']);refs(d['premise_decision_ids'],decisions,d['id'])
   if 'R14' not in d['rule_ids']:fail('Modelbeslissing mist R14: '+d['id'])
   try:value=pointer(subjects[d['subject_id']],d['field'])
   except (KeyError,IndexError,TypeError):fail('Modelbeslissingspointer ontbreekt: '+d['id'])
   if not equal(value,d['value']):fail('Modelbeslissingswaarde wijkt af: '+d['id'])
   if d['field'].startswith('/decision_refs'):fail('Beslissing mag niet zichzelf bewijzen')
   if d['basis']!='ontwerpkeuze' and not d['source_refs']:fail('Modelbeslissing mist bronbewijs')
   if d['basis']=='impliciet' and (not (d['premise_claim_ids'] or d['premise_decision_ids']) or not d['alternative'] or not d['uncertainty']):fail('Impliciete modelbeslissing mist afleiding')
   if any(passages[s]['article_id'] not in scope['article_ids'] for s in d['source_refs']):fail('Modelbewijs buiten scope')
   if d['status']=='onopgelost' and not any(i['status']=='open' and i['subject_id'] in (d['id'],d['subject_id']) for i in issues.values()):fail('Onopgeloste modelbeslissing mist issue')
   if reviewed and d['status']!='tekstgecontroleerd':fail('Reviewed bevat ongereviewde modelbeslissing')
   by_subject.setdefault(d['subject_id'],[]).append(d);deps[d['id']]=d['premise_decision_ids']
  acyclic(deps,'modelpremissen')
  for issue in issues.values():
   if issue['subject_id'] is not None:refs([issue['subject_id']],subjects|decisions|views,issue['id'])
   refs(issue['source_refs'],passages,issue['id'])
   if issue['status']=='resolved' and not issue['resolution']:fail('Modelissue mist oplossing')
   if reviewed and issue['status']=='open':fail('Reviewed bevat open modelissue')
  for e in elements.values():
   if e['model_type'] not in (ARCHIMATE if model['notation']=='ArchiMate' else BPMN):fail('Onbekend modeltype: '+e['model_type'])
   if e['analysis_element_id'] is not None:refs([e['analysis_element_id']],canonical,e['id'])
   if e['model_type']=='boundaryEvent':
    refs([e['properties'].get('attached_to')],elements,e['id'])
    target=elements[e['properties']['attached_to']]['model_type']
    if target not in {'task','subProcess','transaction','adHocSubProcess','callActivity'} and not target.endswith('Task'):fail('Boundary-event vereist een activiteit als attached_to')
  for r in edges.values():
   if r['model_type'] not in (ARCHI_REL if model['notation']=='ArchiMate' else BPMN_REL):fail('Onbekend modelrelatietype')
   refs([r['source_id'],r['target_id']] if r['source_id']!=r['target_id'] else [r['source_id']],elements,r['id'])
   if r['analysis_relation_id'] is None:
    if r['mapping_direction']!='independent':fail('Modelrichting zonder canonieke mapping')
   else:
    refs([r['analysis_relation_id']],relations,r['id']);cr=relations[r['analysis_relation_id']]
    actual=(elements[r['source_id']]['analysis_element_id'],elements[r['target_id']]['analysis_element_id']);expected=(cr['source_id'],cr['target_id'])
    if r['mapping_direction']=='reversed':expected=expected[::-1]
    elif r['mapping_direction']!='same':fail('Canonieke modelrelatie mist expliciete richting')
    if actual!=expected:fail('Modelmapping wijkt af van canonieke eindpunten/richting')
   if model['notation']=='BPMN':
    st,tt=(elements[r[k]]['model_type'] for k in ('source_id','target_id'))
    if r['model_type']=='sequenceFlow' and (st not in FLOW_NODES or tt not in FLOW_NODES or st=='endEvent' or tt in ('startEvent','boundaryEvent')):fail('Sequence flow vereist passende BPMN-flow nodes')
  for subject in subjects.values():
   refs(subject['source_refs'],passages,subject['id']);refs(subject['analysis_refs'],canonical|relations,subject['id']);refs(subject['decision_refs'],decisions,subject['id'])
   if any(passages[s]['article_id'] not in scope['article_ids'] for s in subject['source_refs']):fail('Modelbron buiten scope')
   own=by_subject.get(subject['id'],[])
   if not own or {d['id'] for d in own}!=set(subject['decision_refs']):fail('Modelrecord mist eigen beslissingen')
   for field in (['name','model_type','documentation','properties','analysis_element_id','analysis_refs'] if subject['id'] in elements else ['name','model_type','source_id','target_id','properties','analysis_relation_id','mapping_direction','analysis_refs']):
    for path in leaves(subject[field],'/'+field):
     if not any(path==d['field'] or path.startswith(d['field']+'/') for d in own):fail('Modelveld mist eigen bewijs: '+subject['id']+path)
  for view in views.values():
   nseen=set();nodes=index(view['nodes'],nseen,'view nodes');ves=index(view['edges'],nseen,'view edges');hier={}
   for n in nodes.values():
    refs([n['model_element_id']],elements,n['id'])
    if n['bounds']['width']<=0 or n['bounds']['height']<=0:fail('Niet-positieve modelafmetingen')
    if n['parent_node_id'] is not None:
     refs([n['parent_node_id']],nodes,n['id']);parent=nodes[n['parent_node_id']]
     if model['notation']=='BPMN' and elements[parent['model_element_id']]['model_type'] not in CONTAINERS:fail('Ongeldige diagramcontainer')
     hier[n['id']]=[n['parent_node_id']]
   acyclic(hier,'viewcontainment')
   def pool(n):
    while n:
     if elements[n['model_element_id']]['model_type']=='participant':return n['model_element_id']
     n=nodes.get(n['parent_node_id'])
    return None
   for e in ves.values():
    refs([e['model_relation_id']],edges,e['id']);refs([e['source_node_id'],e['target_node_id']] if e['source_node_id']!=e['target_node_id'] else [e['source_node_id']],nodes,e['id']);r=edges[e['model_relation_id']]
    if (nodes[e['source_node_id']]['model_element_id'],nodes[e['target_node_id']]['model_element_id'])!=(r['source_id'],r['target_id']):fail('Viewconnection wijkt af van modelrelatie')
    if len(e['waypoints'])<2:fail('Connection mist minimaal twee routepunten')
    a,b=pool(nodes[e['source_node_id']]),pool(nodes[e['target_node_id']])
    if model['notation']=='BPMN' and r['model_type']=='sequenceFlow' and a!=b:fail('Sequence flow kruist pools')
    if model['notation']=='BPMN' and r['model_type']=='messageFlow' and (a is None or b is None or a==b):fail('Message flow vereist verschillende pools')
   count+=1
 return count
