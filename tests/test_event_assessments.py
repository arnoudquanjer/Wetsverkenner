"""A supplementary review must never rewrite or silently widen its source stand."""
import copy
import json
import tempfile
from pathlib import Path
import unittest
import test_event_service as fixtures
import event_assessments as A
import event_service as E


class AssessmentChecks(unittest.TestCase):
    def setUp(self):
        case=fixtures.CanonicalEventNavigation();case.setUp()
        self.data=case.result();self.original=case.a
        self.hash='a'*64
        self.manifest=dict(case.manifest,stand_id='stand',revision='r1',origin={'analysis_sha256':'b'*64})
        binding={k:self.manifest[k] for k in ('analysis_id','stand_id','revision','reference_date')}
        binding.update(manifest_sha256=self.hash,analysis_sha256='b'*64,event_id='EV',process_id='P',trigger_id='R')
        self.props=dict(assessment_profile=A.PROFILE,source_binding=binding,classification='extern_signaal',external_for_process=True,conclusion='Brongebonden beoordeling',boundaries='Concept',alternative='Andere procesgrens',followup=None)
        self.review=dict(original=copy.deepcopy(self.original),target_manifest=copy.deepcopy(self.manifest),manifest=dict(case.manifest,stand_id='review',revision='review1',status='draft'),manifest_sha256='c'*64,sources=[],analysis=dict(elements=[dict(id='ASSESS',kind='assessment',properties=self.props)],claims=[dict(id='NEW',subject_id='ASSESS',field='/properties',value=copy.deepcopy(self.props),status='tekstgecontroleerd')],issues=[dict(id='ISS',status='open')],reviews=[]))
    def result(self):return A.apply(self.data,self.review,self.manifest,self.hash)
    def sync(self):self.review['analysis']['claims'][0]['value']=copy.deepcopy(self.props)
    def test_external_projection_preserves_original_and_review_evidence(self):
        before=copy.deepcopy(self.data);r=self.result()
        self.assertEqual(self.data,before)
        for key in ('elements','relations','claims','issues'):self.assertEqual(r[key],before[key])
        self.assertEqual(r['assessment']['claims'],self.review['analysis']['claims'])
        self.assertEqual(r['assessment']['issues'],self.review['analysis']['issues'])
        self.assertEqual(r['model']['event_clusters'][0]['registration_kind'],'external')
        self.assertEqual(r['model']['event_coverage'][0]['original_assessment']['classification'],'niet_vastgesteld')
    def test_negative_chain_review_is_not_promoted_by_classification_label(self):
        self.props.update(classification='ketensignaal',external_for_process=False);self.sync();r=self.result()
        self.assertEqual(r['model']['event_clusters'],[])
        self.assertEqual(len(r['model']['reviewed_events']),1)
        self.assertEqual(r['model']['event_coverage'][0]['cluster_refs'],['@event:EV'])
    def test_bool_must_be_boolean_and_internal_never_external(self):
        for update in ({'external_for_process':'true'},{'classification':'tijdsignaal'},{'classification':'intern_resultaat'},{'classification':'unknown'}):
            self.setUp();self.props.update(update);self.sync()
            with self.assertRaises(ValueError):self.result()
    def test_missing_duplicate_or_unknown_event_fails_closed(self):
        for variant in ('missing','duplicate','unknown'):
            self.setUp();es=self.review['analysis']['elements']
            if variant=='missing':es.clear()
            elif variant=='duplicate':es.append(copy.deepcopy(es[0]))
            else:self.props['source_binding']['event_id']='wrong';self.sync()
            with self.assertRaises(ValueError):self.result()
    def test_wrong_revision_manifest_date_or_process_rejected(self):
        for field in ('revision','manifest_sha256','analysis_sha256','process_id','trigger_id','reference_date'):
            self.setUp();self.props['source_binding'][field]='wrong';self.sync()
            with self.assertRaises(ValueError):self.result()
        self.setUp();self.review['manifest']['reference_date']='other'
        with self.assertRaises(ValueError):self.result()
    def test_changed_original_record_or_claim_rejected(self):
        self.review['original']['elements'][0]['name']='changed'
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.review['original']['claims'][0]['value']='changed'
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.review['original']['scope']['reference_date']='other'
        with self.assertRaises(ValueError):self.result()
    def test_missing_or_unresolved_review_proof_rejected(self):
        self.review['analysis']['claims']=[]
        with self.assertRaises(ValueError):self.result()
        self.setUp();self.review['analysis']['claims'][0]['status']='onopgelost'
        with self.assertRaises(ValueError):self.result()
    def test_filters_use_original_work_and_keep_full_review(self):
        data=self.result()
        for allowed in (set(),{'EV'}):self.assertEqual(E.project(data,allowed)['visible_clusters'],[])
        self.assertEqual(E.project(data,{'P'})['visible_clusters'],['@event:EV'])
        self.assertEqual(E.project(data,{'P'},{'contexts':['unknown']})['visible_clusters'],[])
        self.assertEqual(E.project(data,set())['assessment'],data['assessment'])
    def test_publication_is_exact_and_changes_cache_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.assertEqual(A.binding(root,self.hash),(None,None))
            p=root/'publications/event-assessments-v1'/f'{self.hash}.json';p.parent.mkdir(parents=True)
            v={'profile':A.PUBLICATION,'target_manifest_sha256':self.hash}
            p.write_text(json.dumps(v));_,first=A.binding(root,self.hash)
            v['assessment']={'revision':'next'};p.write_text(json.dumps(v));_,second=A.binding(root,self.hash)
            self.assertNotEqual(first,second)
            v['target_manifest_sha256']='bad';p.write_text(json.dumps(v))
            with self.assertRaises(ValueError):A.binding(root,self.hash)
            with self.assertRaises(ValueError):A.binding(root,'../../bad')


if __name__=='__main__':unittest.main()
