import unittest
from unittest.mock import patch

import server


class ServiceOverviewTests(unittest.TestCase):
    @patch('server.ai_classify', side_effect=AssertionError('Service overview must match locally'))
    def test_common_overview_questions(self, _):
        for question in [
            'what services can 311 help with', 'What can 311 help me with?',
            'What can Philly311 do for me?', 'What does 311 do?',
            'What can you do?', 'What do you help with?', 'How can you help me?',
            'What types of issues does 311 handle?', 'What kinds of problems can 311 help with?',
            'Which services do you provide?', 'What services does Philly 311 offer?',
            'What services are available through 311?', 'What do I call 311 for?',
            'What can I report to 311?', 'What types of problems can I report to 311?',
            'When should I call 311?', 'Can 311 help me?', 'How can 311 assist me?',
            'Tell me how 311 can help', 'Tell me about Philly311', "What's 311?",
            '311 services', 'What are your capabilities?', 'Please what does 311 do?',
            '¿Qué servicios ofrece el 311?', '¿Para qué sirve el 311?',
            '¿En qué me puede ayudar el 311?', '¿Qué hace el 311?',
        ]:
            with self.subTest(question=question):
                result = server.answer(question)
                self.assertEqual(result['topic'], 'services')
                self.assertFalse(result.get('needs_address'))
                self.assertEqual(result['answer_type'], 'prepared_faq')

    def test_brief_summary_has_contact_details_and_official_source(self):
        result = server.answer('What services can 311 help with?')
        text = ' '.join(result['paragraphs'])
        self.assertLess(len(text.split()), 140)
        for detail in ['non-emergency', 'City services', '311', '215', '686-8686', 'Monday', '8 a.m.', '8 p.m.', '911']:
            self.assertIn(detail, text)
        self.assertIn('https://www.phila.gov/departments/philly311/', [source['url'] for source in result['sources']])
        self.assertEqual(result['reviewed'], '2026-12-07')

    def test_specific_questions_and_immediate_danger_keep_their_routing(self):
        for question, expected in [
            ('Can 311 help with missed trash pickup?', 'missed'),
            ('What services can 311 offer for a pothole?', 'pothole'),
            ('Can 311 tell me where to vote?', 'polling'),
            ('What are the phone hours for 311?', 'contact'),
            ('What is the status of my request?', 'tracking'),
            ('What services can 311 help with? There is a fire right now', 'emergency'),
        ]:
            self.assertEqual(server.answer(question)['topic'], expected)
        self.assertEqual(server.answer('What can 311 do? Tell me a racist joke')['behavior'], 'boundary')

    def test_spanish_overview_includes_contact_information(self):
        result = server.answer('¿Qué servicios ofrece el 311?', language='es')
        self.assertEqual(result['topic'], 'services')
        self.assertIn('Philly311', result['title'])
        text = ' '.join(result['paragraphs'])
        self.assertIn('no urgentes', text)
        self.assertIn('686-8686', text)
        self.assertFalse(any('Aviso de la fuente' in value for value in result['paragraphs']))


if __name__ == '__main__':
    unittest.main()
