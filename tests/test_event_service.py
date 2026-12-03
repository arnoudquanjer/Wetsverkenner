"""Preserved event semantics and fail-closed evidence/navigation checks."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import reading_models
import event_service as E


def fixture():
    elements=[dict(id=i,kind=k,name=i,description='Bestaande '+i,source_refs=['S'],properties={}) for i,k in [('P','process'),('EV','event'),('N','legal_norm')]]
    relation=dict(id='R',source_id='EV',target_id='P',type='triggers',source_refs=['S'])
    claims=[dict(id='C'+e['id'],subject_id=e['id'],field='/description',value=e['description'],basis='expliciet',source_refs=['S'],status='tekstgecontroleerd') for e in elements]
    claims.append(dict(id='CR',subject_id='R',field='/type',value='triggers',basis='expliciet',source_refs=['S'],status='tekstgecontroleerd'))
    node=lambda id,ref:dict(id=id,name=id,description='Bronhoudend blok',record_refs=[ref],evidence_refs=['C'+ref])
    topic=dict(id='T',name='Onderwerp',description='Kenniscontext',basis='ontwerpkeuze',source_refs=['S'],process_refs=['P'],know=[node('KN','N')],flow=[node('TF','P')],flow_links=[],limits=['Geen chronologie'])
    cluster=dict(id='EC',name='Aanleiding',description='Procesrelatief signaal',event_refs=['EV'],entry_relation_refs=['R'],topic_refs=['T'],source_refs=['S'],evidence_refs=['CEV','CR'],flow=[node('EF','P')],flow_links=[],limits=['Geen automatische toekenning'])
    model=dict(schema_version='1.0',analysis_id='A',reference_date='2027-01-01',topics=[topic],coverage=[dict(process_id='P',status='onderzocht',topic_refs=['T'],reason='Beoordeeld')],limits=[],event_clusters=[cluster],event_coverage=[dict(event_id='EV',classification='extern_signaal',status='onderzocht',cluster_refs=['EC'],reason='Eigen expliciete trigger')])
    return dict(analysis_id='A',scope=dict(reference_date='2027-01-01'),elements=elements,relations=[relation],claims=claims,sources=[dict(id='S')],reading_models=model)


class EventChecks(unittest.TestCase):
    def setUp(self):self.a=fixture()
    def rejected(self):self.assertTrue(reading_models.validate(self.a))
    def test_exact_model_unchanged(self):
        before=copy.deepcopy(self.a)
        self.assertEqual(reading_models.load(self.a),self.a['reading_models'])
        self.assertEqual(self.a,before)
    def test_wrong_date_or_analysis_blocked(self):
        for field in ('analysis_id','reference_date'):
            with self.subTest(field=field):
                self.a=fixture();self.a['reading_models'][field]='other';self.rejected()
    def test_changed_evidence_value_blocked(self):
        self.a['claims'][0]['value']='Different statement';self.rejected()
    def test_reversed_trigger_blocked(self):
        self.a['relations'][0].update(source_id='P',target_id='EV');self.rejected()
    def test_internal_time_or_unresolved_event_not_promoted(self):
        for classification,status in [('intern_resultaat','onderzocht'),('tijdsignaal','onderzocht'),('extern_signaal','onopgelost')]:
            with self.subTest(classification=classification,status=status):
                self.a=fixture();self.a['reading_models']['event_coverage'][0].update(classification=classification,status=status);self.rejected()
    def test_missing_claim_topic_source_or_entry_rejected(self):
        for field,value in [('evidence_refs',['missing']),('topic_refs',['missing']),('source_refs',['missing']),('entry_relation_refs',[])]:
            with self.subTest(field=field):
                self.a=fixture();self.a['reading_models']['event_clusters'][0][field]=value;self.rejected()
    def test_event_coverage_cannot_omit_canonical_event(self):
        self.a['reading_models']['event_coverage']=[];self.rejected()
    def test_no_names_as_identity(self):
        self.a['elements'][0]['id']='Other';self.rejected()
    def test_unresolved_claim_rejected(self):
        self.a['claims'][0]['status']='onopgelost';self.rejected()
    def data(self):
        return dict(available=True,model=self.a['reading_models'],elements=self.a['elements'],relations=self.a['relations'],claims=self.a['claims'])
    def test_matching_event_or_knowledge_does_not_assign_context(self):
        for ids in ({'EV'},{'N'},set()):
            self.assertEqual(E.project(self.data(),ids)['visible_clusters'],[])
        self.assertEqual(E.project(self.data(),{'P'})['visible_clusters'],['EC'])
    def test_unknown_choice_blocks_even_matching_record(self):
        result=E.project(self.data(),{'P'},{'contexts':['unknown']})
        self.assertEqual(result['visible_clusters'],[])
        self.assertEqual(result['visible_topics'],[])
    def test_filtered_models_keep_all_original_evidence(self):
        data=self.data();before=copy.deepcopy(data);result=E.project(data,set())
        for key in ('model','elements','relations','claims'):self.assertEqual(result[key],before[key])
        self.assertEqual(data,before)
    def test_canonical_empty_does_not_invent_external_events(self):
        value=E.event_navigation.build([],[],[],[],{'analysis_id':'A','reference_date':'2027-01-01','schema_version':'4.0'}, {})
        self.assertEqual(value['model']['event_clusters'],[])
        self.assertEqual(value['model']['event_coverage'],[])
    def test_loader_preserves_model_and_claims(self):
        class Reader:
            def records(_,name):return iter(self.a[name])
        self.a['sources'][0].update(law_id='LAW',article='2.3',paragraph='1',item='a–c')
        graph=dict(reading_models=self.a['reading_models'],sources={'S':'LAW'},law_labels={'LAW':'Oefenwet'})
        with patch.object(E,'selected_records',return_value=iter(self.a['claims'])):
            data=E.load(Reader(),{'collections':{k:k for k in ('elements','relations','claims','sources')}},{'analysis_id':'A','reference_date':'2027-01-01'},graph)
        self.assertEqual(data['model'],self.a['reading_models']);self.assertEqual(data['claims'],self.a['claims'])
        self.assertEqual(data['source_labels']['S'],'Oefenwet · artikel 2.3 · lid 1 · onderdeel a–c')



class CanonicalEventNavigation(unittest.TestCase):
    def setUp(self):
        self.a=fixture();self.manifest={'analysis_id':'A','reference_date':'2027-01-01','schema_version':'4.0'}
        self.a['claims'] += [dict(id='CR-'+k,subject_id='R',field='/'+k,value=v,basis='impliciet',source_refs=['S'],status='concept') for k,v in [('source_id','EV'),('target_id','P')]]
        for e in self.a['elements']:
            self.a['claims'].append(dict(id='NAME-'+e['id'],subject_id=e['id'],field='/name',value=e['name'],basis='ontwerpkeuze',source_refs=['S'],status='concept'))
    def classify(self,field,value):
        self.a['elements'][1]['properties'][field]=value
        self.a['claims'].append(dict(id='TYPE',subject_id='EV',field='/properties/'+field,value=value,basis='ontwerpkeuze',source_refs=['S'],status='concept'))
    def result(self):
        return E.event_navigation.build(self.a['elements'],self.a['relations'],self.a['claims'],self.a['sources'],self.manifest,{})
    def test_unclassified_event_is_separate_not_promoted(self):
        v=self.result();self.assertEqual(v['model']['event_clusters'][0]['registration_kind'],'unclassified')
        self.assertEqual(v['model']['event_coverage'][0]['classification'],'niet_vastgesteld')
        self.assertEqual(v['model']['topics'],[])
    def test_explicit_external_fields_retained_with_concept_evidence(self):
        self.classify('event_type','externe aanleiding');before=copy.deepcopy(self.a);v=self.result()
        self.assertEqual(v['model']['event_clusters'][0]['registration_kind'],'external')
        self.assertIn(self.a['claims'][-1],v['claims']);self.assertEqual(self.a,before)
    def test_explicit_external_publication_is_supported(self):
        self.classify('event_kind','externe_bekendmaking')
        self.assertEqual(self.result()['model']['event_coverage'][0]['classification'],'extern_signaal')
    def test_label_or_unproved_property_cannot_supply_external_classification(self):
        self.a['elements'][1]['properties']['event_type']='externe aanleiding'
        self.assertEqual(self.result()['model']['event_clusters'][0]['registration_kind'],'unclassified')
    def test_time_and_internal_are_not_external(self):
        for kind in ('tijdsignaal','intern_resultaat'):
            with self.subTest(kind=kind):
                self.setUp();self.classify('classification',kind);v=self.result()
                self.assertEqual(v['model']['event_clusters'],[])
                self.assertEqual(v['model']['event_coverage'][0]['classification'],kind)
    def test_wrong_claim_and_unknown_source_fail_closed(self):
        self.a['claims'][0]['value']='Changed'
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.a['claims'][0]['source_refs']=['other']
        with self.assertRaises(ValueError):self.result()
    def test_reversed_trigger_does_not_supply_entry(self):
        self.a['relations'][0].update(source_id='P',target_id='EV')
        self.assertEqual(self.result()['model']['event_clusters'],[])
    def test_missing_direct_target_fails(self):
        self.a['relations'][0]['target_id']='unknown'
        with self.assertRaises(ValueError):self.result()
    def test_unresolved_event_is_not_a_valid_entry(self):
        self.a['claims'][1]['status']='onopgelost'
        v=self.result();self.assertEqual(v['model']['event_clusters'],[])
        self.assertEqual(v['model']['event_coverage'][0]['status'],'onopgelost')
    def test_related_issues_are_retained(self):
        issue=dict(id='I',subject_id='P',description='Open vraag',status='open')
        v=E.event_navigation.build(self.a['elements'],self.a['relations'],self.a['claims'],self.a['sources'],self.manifest,{},[issue])
        self.assertEqual(v['issues'],[issue])
    def test_only_explicit_group_membership_supplies_topic(self):
        group=dict(id='G',kind='group',name='Procesfamilie',description='Leesgroep',properties={'grouping_type':'procesfamilie'},source_refs=[])
        rel=dict(id='MEM',type='member_of',source_id='P',target_id='G',source_refs=[])
        self.a['elements'].append(group);self.assertEqual(self.result()['model']['topics'],[])
        self.a['relations'].append(rel)
        for r in (group,rel):
            for k,v in r.items():self.a['claims'].append(dict(id=r['id']+'-'+k,subject_id=r['id'],field='/'+k,value=v,basis='ontwerpkeuze',source_refs=[],status='concept'))
        v=self.result();t=v['model']['topics'][0]
        self.assertEqual(t['canonical_group_id'],'G');self.assertEqual(t['membership_relation_refs'],['MEM'])
        self.assertEqual(t['source_refs'],[]);self.assertEqual(t['know'],[])
        self.assertEqual(v['model']['event_clusters'][0]['topic_refs'],[t['id']])

if __name__=='__main__':unittest.main()
