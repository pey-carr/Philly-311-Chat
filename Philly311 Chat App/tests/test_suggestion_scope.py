import unittest
from unittest.mock import patch

import server


class SuggestionScopeTests(unittest.TestCase):
    def test_greeting_and_unknown_prompts_stay_with_311_in_both_languages(self):
        for question in ['Hello', 'Tell me about interstellar navigation']:
            for language in ['en', 'es']:
                with self.subTest(question=question, language=language), patch('server.ai_classify', return_value=None):
                    result = server.answer(question, language=language)
                    self.assertTrue(result['suggestions'])
                    for suggestion in result['suggestions']:
                        topic = server.classify(suggestion)
                        self.assertIn(topic, server.TOPICS)
                        self.assertTrue(server.TOPICS[topic].get('suggest_in_chat', True))

    def test_referral_suggestions_are_filtered_even_if_added_to_another_faq(self):
        entry = {**server.TOPICS['services'], 'suggestions': [
            'Where is my polling place?', 'Where can I find voter registration information?',
            'SEPTA bus route help', 'How do I pay a parking ticket?',
            'How do I pay my water bill?', 'When is my trash day?',
        ]}
        with patch.dict(server.TOPICS, {'services': entry}):
            self.assertEqual(server.answer('What services can 311 help with?')['suggestions'], ['When is my trash day?'])

    def test_requested_civic_referrals_still_work(self):
        for question, topic in [
            ('Where is my polling place?', 'polling'),
            ('How do I register to vote?', 'elections'),
            ('SEPTA bus route help', 'transit'),
            ('How do I pay a parking ticket?', 'parking'),
            ('How do I pay my water bill?', 'waterbill'),
            ('¿Dónde voto?', 'polling'),
        ]:
            with self.subTest(question=question):
                result = server.answer(question)
                self.assertEqual(result['topic'], topic)
                self.assertTrue(result['referral']['url'].startswith('https://'))
                self.assertEqual(result['answer_type'], 'official_referral')
                self.assertFalse(result.get('needs_address'))
                self.assertEqual(result['suggestions'], [])

    def test_existing_faq_suggestions_only_point_to_311_topics(self):
        for topic, entry in server.TOPICS.items():
            for question in entry.get('suggestions', []):
                with self.subTest(topic=topic, question=question):
                    target = server.classify(question)
                    self.assertIn(target, server.TOPICS)
                    self.assertTrue(server.TOPICS[target].get('suggest_in_chat', True))


if __name__ == '__main__':
    unittest.main()
