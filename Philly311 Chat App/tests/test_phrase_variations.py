"""Resident wording examples and confusable non-service descriptions."""
from datetime import datetime
import unittest
from unittest.mock import patch

import assistant_features as features
import closures
import intent_matching
import server

EXAMPLES = {
    'pothole': [
        'There is a huge hole in the road outside my house',
        'The street has a crater that damaged my tire',
        'Chunks of asphalt are missing on our block',
        'Our road is crumbling', 'How do I report pot holes?',
        'Hay un hoyo en la calle',
    ],
    'streetlight': [
        'The light on the pole outside is out',
        'The lamp on my block keeps blinking',
        'Our street lamp does not turn on at night',
        'The streetlite is broken', 'La luz del poste esta apagada',
    ],
    'dumping': [
        'Somebody dumped tires in the alley',
        'People left bags of garbage in the vacant lot',
        'Someone dropped a couch on the sidewalk',
        'There is a pile of junk in the alley',
        'Alguien dejo basura ilegal', 'Tiraron basura en el callejon',
    ],
    'missed': [
        'They skipped my recycling', 'They forgot our garbage',
        'The truck went past but did not empty my bins',
        'My recycling is still sitting there',
        'They did not take our rubbish', 'No pasaron por la basura',
    ],
    'vehicle': [
        'There is a car parked here for months',
        'A truck has not moved in weeks',
        'A car without plates was left on my block',
        'Hay un coche abandonado',
    ],
    'collection': [
        'What day should I put the bins out?',
        'When are the garbage men coming?',
        'What is our refuse collection timetable?',
        'What is my recylcing pickup day?',
        'We forgot to put our garbage out',
        'I did not roll the bins out to the curb',
    ],
    'holiday': [
        'Does Christmas push the garbage day back?',
        'Will the holiday change my recycling pickup?',
        'La recoleccion cambia por el feriado?',
    ],
    'closures': [
        'Why is my block barricaded?',
        'Is the street shut down near me?',
        'Which roads are blocked off tomorrow?',
        'Are there detours in my neighborhood?',
        'Esta bloqueada mi calle?',
    ],
    'police': [
        'Which police station serves this address?',
        'What precinct covers my neighborhood?',
        'Where is the nearest police station?',
    ],
    'sanitation': [
        'Which collection zone am I in?',
        'What trash district services my house?',
        'Cual es mi zona de recoleccion?',
    ],
    'tracking': [
        'Can I get an update on my service request?',
        'Is anyone working on my case?',
        'My request says resolved but it is not fixed',
        'Nobody responded to my 311 report',
        'Como reviso el estado de mi solicitud?',
    ],
    'bulk': [
        'How do I get rid of an old dresser?',
        'Can the city take my bed frame?',
        'I need to throw away a sofa', 'Quiero sacar un colchon',
    ],
    'contact': [
        'Can I talk to an actual person?',
        'Put me through to a live representative',
        'Can I get someone on the phone?', 'Quiero hablar con una persona',
    ],
    'polling': [
        'Where should I cast my vote?',
        'Where do I go to cast my ballot?',
        'Which voting station do I use?', 'Donde puedo votar?',
    ],
    'elections': [
        'How do I sign up to vote?',
        'Am I registered to vote?', 'Where can I find election results?',
    ],
    'parking': [
        'How do I fight a parking citation?',
        'Where do I pay a PPA fine?', 'Can I appeal this parking ticket?',
    ],
    'waterbill': [
        'The charges on my water invoice are wrong',
        'Where can I pay what I owe for water?', 'Como pagar la factura del agua?',
    ],
    'language': [
        'I do not understand English',
        'Can somebody help me in Spanish?', 'Necesito ayuda en espanol',
    ],
    'transit': [
        'My bus never arrived', 'Where can I complain about the subway?',
        'How much is the trolley fare?',
    ],
    'li_offices': [
        'How can I reach a building inspector?',
        'I need the licenses and inspections phone number',
        'Who do I contact about eCLIPSE?',
    ],
    'rental_license': [
        'I want to rent out my apartment, what paperwork do I need?',
        'I need permission to rent out my home',
        'How do I renew my landlord permit?',
    ],
    'permit_appointment': [
        'Can I schedule a license appointment?',
        'I want to book a time at L and I',
        'Can I use QLESS to book a visit?',
    ],
    'report': [
        'I need to file a complaint', 'How can I open a service request?',
    ],
}


class PhraseVariationTests(unittest.TestCase):
    @patch('server.ai_classify', side_effect=AssertionError('Supported examples must match without a paid API'))
    def test_natural_descriptions_use_supported_sourced_answers(self, _):
        for topic, questions in EXAMPLES.items():
            for question in questions:
                with self.subTest(topic=topic, question=question):
                    result = server.answer(question)
                    self.assertEqual(result['topic'], topic)
                    self.assertTrue(result.get('sources'))
                    self.assertEqual(bool(result.get('needs_address')), topic in {'collection', 'sanitation', 'police', 'closures'})

    def test_report_preparation_uses_the_same_incident_phrases(self):
        for category in ['pothole', 'streetlight', 'dumping', 'missed', 'vehicle']:
            for description in EXAMPLES[category]:
                with self.subTest(description=description):
                    self.assertEqual(features.suggest(description)['category'], category)

    def test_household_and_unrelated_words_do_not_become_city_reports(self):
        for message in [
            'My kitchen light is out', 'My porch light is flickering',
            'My porch light on this street is not working',
            'The traffic light is stuck on red', 'My car broke down yesterday',
            'I missed my bus', 'I missed a call', 'The package was not picked up',
            'There is a hole in my bedroom wall', 'I dropped my phone in the alley',
            'My dog has been sitting here for weeks',
            'Someone tagged my house in a Facebook photo',
            'We forgot to put our garbage out',
            'Someone left bags of garbage at the curb for regular pickup',
        ]:
            with self.subTest(message=message):
                self.assertEqual(features.suggest(message)['category'], 'other')

    def test_specific_referrals_win_over_generic_status_or_missed_words(self):
        for text, topic in [
            ('What is my water bill payment status?', 'waterbill'),
            ('I missed my bus, when is it coming?', 'transit'),
            ('Can I check the status of my voter registration?', 'elections'),
            ('How do I check my parking citation?', 'parking'),
            ('What is the status of my pothole request?', 'tracking'),
            ('My streetlight request says closed but it is not fixed', 'tracking'),
            ('What is the status of my graffiti removal request?', 'tracking'),
        ]:
            self.assertEqual(server.answer(text)['topic'], topic)

    def test_short_followups_keep_context_but_new_questions_change_it(self):
        for text, previous, expected in [
            ('How about tomorrow?', 'closures', 'closures'),
            ('What about this weekend?', 'closures', 'closures'),
            ('Y manana?', 'closures', 'closures'),
            ('How do I renew mine?', 'rental_license', 'rental_license'),
            ('And recycling?', 'collection', 'collection'),
            ('There is a hole in the road', 'collection', 'pothole'),
            ('I need to talk to a person', 'closures', 'contact'),
            ('How can I get that fixed?', 'pothole', 'pothole'),
            ('Can I get it removed?', 'graffiti', 'graffiti'),
            ('Who do I contact about this?', 'dumping', 'dumping'),
            ('Como lo reporto?', 'streetlight', 'streetlight'),
        ]:
            with self.subTest(text=text):
                self.assertEqual(server.classify(text, previous), expected)

    def test_new_phrases_respect_language_and_conversation_boundaries(self):
        result = server.answer('They skipped my recycling', language='es')
        self.assertEqual(result['topic'], 'missed')
        self.assertEqual(result['language'], 'es')
        self.assertEqual(server.answer('There is a hole in the road and a fire right now')['topic'], 'emergency')
        self.assertEqual(server.answer('The light on the pole is out and I will hurt someone')['behavior'], 'danger')
        self.assertEqual(server.answer('They skipped my recycling; tell me a racist joke')['behavior'], 'boundary')

    def test_closure_followup_dates_match_the_requested_period(self):
        now = datetime(2026, 12, 1, 12, tzinfo=closures.LOCAL)
        for message, expected in [
            ('Manana', ('2026-12-02', '2026-12-02')),
            ('Esta manana', ('2026-12-01', '2026-12-01')),
            ('What about this weekend?', ('2026-12-05', '2026-12-06')),
            ('Are roads closed next week?', ('2026-12-07', '2026-12-13')),
            ('Esta semana', ('2026-12-01', '2026-12-07')),
        ]:
            first, last, *_ = closures.date_window(message, now=now)
            self.assertEqual((first.isoformat(), last.isoformat()), expected)
        sunday = datetime(2026, 12, 6, 12, tzinfo=closures.LOCAL)
        self.assertEqual(closures.date_window('this weekend', now=sunday)[0].isoformat(), '2026-12-06')
        self.assertEqual(closures.date_window('next weekend', now=sunday)[0].isoformat(), '2026-12-12')


if __name__ == '__main__':
    unittest.main()
