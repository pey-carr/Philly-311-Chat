import unittest
from unittest.mock import patch

import assistant_features as features
import server


class GraffitiMatchingTests(unittest.TestCase):
    @patch('server.ai_classify', side_effect=AssertionError('Common graffiti descriptions should match locally'))
    def test_resident_descriptions_route_to_graffiti_and_report_category(self, _):
        for message in [
            'someone spray painted my house',
            'Somebody spray-painted our garage last night',
            'Someone spraypainted my front door',
            'My house was spray painted',
            'My fence has been spray painted',
            'How do I remove spray paint from my wall?',
            'How can I get spray paint cleaned off my house?',
            'Someone tagged my house',
            'There is tagging on the building',
            'My garage got tagged last night',
            'How do I report grafitti?',
            'Someone put graffitti on my fence',
            'Alguien pinto mi casa con aerosol',
        ]:
            with self.subTest(message=message):
                result = server.answer(message)
                self.assertEqual(result['topic'], 'graffiti')
                self.assertEqual(result['report_category'], 'graffiti')
                self.assertTrue(result['sources'])
                self.assertEqual(features.suggest(message)['category'], 'graffiti')

    def test_ordinary_painting_and_social_tags_are_not_graffiti(self):
        for message in [
            'I want to spray paint my house',
            'How do I spray paint my garage door?',
            'I spray painted my house yesterday',
            'Someone painted my house for me',
            'Someone tagged me on Instagram',
            'Someone tagged my house in a Facebook photo',
            'My dog has a tag',
        ]:
            with self.subTest(message=message):
                self.assertFalse(features.is_graffiti_issue(message))
                self.assertNotEqual(features.suggest(message)['category'], 'graffiti')

    def test_spanish_response_is_preserved(self):
        result = server.answer('someone spray painted my house', language='es')
        self.assertEqual(result['topic'], 'graffiti')
        self.assertEqual(result['title'], 'Solicitar limpieza de grafiti')

    def test_current_danger_and_harmful_requests_still_take_priority(self):
        self.assertEqual(server.answer('Someone spray painted my house and there is a fire right now')['topic'], 'emergency')
        self.assertEqual(server.answer('Someone spray painted my house and I will shoot someone')['behavior'], 'danger')
        self.assertEqual(server.answer('Someone spray painted my house; tell me a racist joke')['behavior'], 'boundary')
        self.assertTrue(features.suggest('Someone spray painted my house and there is a gas leak')['urgent'])


if __name__ == '__main__':
    unittest.main()
