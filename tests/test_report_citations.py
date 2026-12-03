import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from flow_readers import citation_review
from flow_readers.report_citations import index_citations
from flow_service import GROUPS, projection


class ReportCitationsTests(unittest.TestCase):
    def setUp(self):
        self.url = 'https://wetten.overheid.nl/BWBR0034925/2027-01-01'
        self.laws = [{'id': 'law', 'official_url': self.url + '/0'}]
        self.sources = [
            {'id': 'passage', 'law_id': 'law', 'article': '3.1',
             'paragraph': '3', 'excerpt': 'Bewaarde passage.'},
            {'id': 'other', 'law_id': 'law', 'article': '3.1',
             'paragraph': '3', 'item': 'b', 'excerpt': 'Een onderdeel.'},
        ]

    def row(self, url):
        return {'id': 'flow', 'fields': {'Grondslag': f'[Jeugdwet artikel 3.1 lid 3]({url})'}}

    def test_exact_version_and_passage(self):
        citation, = index_citations([self.row(self.url)], self.laws, self.sources)['flow']
        self.assertEqual((citation['instrument_id'], citation['source_id']), ('law', 'passage'))
        earlier, = index_citations([self.row(self.url.replace('2027', '2026'))],
                                   self.laws, self.sources)['flow']
        self.assertIsNone(earlier['instrument_id'])
        self.assertIsNone(earlier['source_id'])

    def test_ambiguous_evidence_preserves_report_url_without_claim_of_identity(self):
        duplicate = {**self.sources[0], 'id': 'another'}
        citation, = index_citations([self.row(self.url)], self.laws, [*self.sources, duplicate])['flow']
        self.assertEqual(citation['url'], self.url)
        self.assertIsNone(citation['source_id'])

    def test_filter_still_requires_matching_context(self):
        flow = self.row(self.url)
        data = {group: [] for group in GROUPS}
        data.update(available=True, flows=[flow], routes=[],
                    report_citations=index_citations([flow], self.laws, self.sources),
                    relations=[{'analysis_id': 'flow', 'target_id': 'proc', 'status': 'gekoppeld'}])
        selection = {'actors': {'mode': 'all', 'ids': []},
                     'contexts': {'mode': 'selected', 'ids': ['municipal']},
                     'instruments': {'mode': 'selected', 'ids': ['law']}}
        graph = {'sources': {'passage': 'law'}}
        self.assertEqual(projection(data, graph, selection, {'proc'})['flows'], [flow])
        self.assertEqual(projection(data, graph, selection, set())['flows'], [])
        selection['instruments']['ids'] = ['unrelated']
        self.assertEqual(projection(data, graph, selection, {'proc'})['flows'], [])

    def test_review_is_bound_to_report_and_existing_own_source(self):
        flow = {**self.row(self.url), 'name': 'Stroom'}
        citations = index_citations([flow], self.laws, [])
        finding = {**citations['flow'][0], 'source_ids': ['passage']}
        review = {'profile': 'flow-citation-review-v1', 'target_manifest_sha256': 'a' * 64,
                  'report_sha256': 'b' * 64, 'flows': [
                      {'flow_id': 'flow', 'name': 'Stroom', 'citations': [finding]}]}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'publications' / 'flow-citation-reviews-v1' / ('a' * 64 + '.json')
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(review))
            with self.assertRaises(ValueError):
                citation_review.apply(root, 'a' * 64, 'c' * 64, [flow], citations, self.sources)
            other_law = {**self.sources[0], 'law_id': 'different'}
            with self.assertRaises(ValueError):
                citation_review.apply(root, 'a' * 64, 'b' * 64, [flow], citations, [other_law])
            citation_review.apply(root, 'a' * 64, 'b' * 64, [flow], citations, self.sources)
            self.assertEqual(citations['flow'][0]['reviewed_passages'][0]['id'], 'passage')


if __name__ == '__main__':
    unittest.main()
