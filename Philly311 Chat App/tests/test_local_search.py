import unittest
from unittest.mock import patch
import server
import service_catalog
from local_search import LocalSearch, ambiguity
from localization import ES

class SearchTests(unittest.TestCase):
    def setUp(self):
        self.search = LocalSearch(server.FAQS, ES, mode='lexical')

    def test_catalog_has_official_reviewed_bilingual_records(self):
        self.assertEqual(len(service_catalog.FAQS),15)
        self.assertEqual(set(server.TOPICS),set(ES))
        for entry in service_catalog.FAQS:
            self.assertTrue(entry['source'].startswith('https://www.phila.gov/'))
            self.assertEqual(entry['suggest_in_chat'],entry['scope']=='311')
            self.assertEqual(len(entry['paragraphs']),len(ES[entry['id']][1]))

    def test_local_lexical_match_and_no_forced_match(self):
        self.assertEqual(self.search.decision('birth certificate copy')['topic'],'birth_certificate')
        self.assertEqual(self.search.decision('explain quantum physics')['action'],'none')
        self.assertFalse(self.search.ready)
        self.search.warm()
        self.assertFalse(self.search.ready)

    def test_ambiguity_is_context_sensitive(self):
        self.assertIn('traffic_signal',ambiguity('The light is broken'))
        self.assertFalse(ambiguity('The lamp on my block keeps blinking'))
        self.assertFalse(ambiguity('The light inside my house is broken'))

    def test_clarification_and_selection_are_bilingual(self):
        for language in ['en','es']:
            answer=server.answer('The light is broken',language=language)
            self.assertEqual(answer['topic'],'clarification')
            self.assertEqual(len(answer['clarification_choices']),3)
            self.assertFalse(answer.get('needs_address'))
            selected=server.answer('The light is broken',corrected_topic='traffic_signal',language=language)
            self.assertEqual(selected['topic'],'traffic_signal')
            self.assertTrue(selected['sources'])

    def test_retrieved_referral_and_emergency_priority(self):
        with patch.object(server,'SEARCH',self.search):
            self.assertEqual(server.answer('birth certificate copy')['topic'],'birth_certificate')
            self.assertEqual(server.answer('tree fell down and is blocking my street',corrected_topic='birth_certificate')['topic'],'tree_emergency')
            answer=server.answer('explain quantum physics')
            self.assertEqual(answer['topic'],'unknown')

    def test_weak_match_asks_rather_than_invents(self):
        with patch.object(server.SEARCH,'decision',return_value={'action':'clarify','candidates':[{'id':'hazardous_waste'}]}):
            answer=server.answer('where can I take old paint?')
            self.assertEqual(answer['topic'],'clarification')
            self.assertEqual(answer['clarification_choices'][0]['id'],'hazardous_waste')
            self.assertNotIn('needs_address',answer)

if __name__=='__main__': unittest.main()
