import unittest
from unittest.mock import patch

import server
from localization import ES

ARTICLE = 'https://www.phila.gov/2026-09-10-top-5-questions-people-ask-philly311/'


class TopFiveTests(unittest.TestCase):
    def test_exact_city_questions_and_sources(self):
        for question, topic in [
            ('How do I contact License and Inspections (L&I) district offices?', 'li_offices'),
            ('What day is trash and recycling collected for my home?', 'collection'),
            ('How do I get or renew a Rental License?', 'rental_license'),
            ('How do I make an appointment with the Permit and License Center?', 'permit_appointment'),
            ('How do I find my local police district?', 'police'),
        ]:
            with self.subTest(topic=topic):
                result = server.answer(question)
                self.assertEqual(result['topic'], topic)
                self.assertIn(ARTICLE, [s['url'] for s in result['sources']])
                self.assertEqual(result['reviewed'], '2026-11-27')
                self.assertEqual(bool(result.get('needs_address')), topic in {'collection', 'police'})

    def test_common_variants_precede_generic_contact_or_status(self):
        for question, topic in [
            ('L&I phone number', 'li_offices'), ('License and Inspections office hours', 'li_offices'),
            ('Who handles L&I fire code enforcement?', 'li_offices'),
            ('I need to renew my rental licence', 'rental_license'),
            ('Rental license application status', 'rental_license'),
            ('How do I book an L&I appointment?', 'permit_appointment'),
            ('Can I schedule a rental license appointment?', 'permit_appointment'),
            ('How do I use QLESS?', 'permit_appointment'),
        ]:
            with self.subTest(question=question):
                self.assertEqual(server.answer(question)['topic'], topic)

    def test_appointment_and_renewal_followups_keep_context(self):
        self.assertEqual(server.answer('How do I renew it?', previous='rental_license')['topic'], 'rental_license')
        self.assertEqual(server.answer('Can I book an appointment?', previous='li_offices')['topic'], 'permit_appointment')

    def test_spanish_topics_are_complete_and_translated(self):
        for question, topic in [
            ('¿Cómo contacto a L&I?', 'li_offices'),
            ('¿Cómo renuevo mi licencia de alquiler?', 'rental_license'),
            ('Necesito una cita en el Centro de Permisos y Licencias', 'permit_appointment'),
        ]:
            result = server.answer(question, language='es')
            self.assertEqual(result['topic'], topic)
            self.assertEqual(result['title'], ES[topic][0])
            self.assertFalse(any('Aviso de la fuente' in p for p in result['paragraphs']))

    def test_guidance_preserves_key_distinctions(self):
        offices = ' '.join(server.answer('L&I district offices')['paragraphs'])
        for detail in ['ISC', 'QOL', 'eCLIPSE', 'cannot accept applications or payments']:
            self.assertIn(detail, offices)
        rental = ' '.join(server.answer('Get a rental license')['paragraphs'])
        for detail in ['eCLIPSE', 'fees', 'documents', 'in-person']:
            self.assertIn(detail, rental)
        appointment = ' '.join(server.answer('Permit and License Center appointment')['paragraphs'])
        for detail in ['14 days', 'QLESS', '311', 'Virtual', 'in-person']:
            self.assertIn(detail, appointment)

    def test_real_fire_still_takes_priority_over_li(self):
        self.assertEqual(server.answer('There is a fire right now, should I contact L&I?')['topic'], 'emergency')

    @patch('server.ai_classify', side_effect=AssertionError('Top five should work without AI'))
    def test_new_topics_do_not_need_ai_or_an_address(self, _):
        for question in ['L&I contact', 'Get a rental license', 'QLess appointment']:
            result = server.answer(question, token='unused-invalid-token')
            self.assertFalse(result.get('needs_address'))


if __name__ == '__main__':
    unittest.main()
