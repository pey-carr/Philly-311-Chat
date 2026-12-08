import unittest
from unittest.mock import patch

import assistant_features as features
import behavior
import server
import trees


class TreeServiceTests(unittest.TestCase):
    @patch('server.ai_classify', side_effect=AssertionError('Tree safety guidance must not depend on optional AI'))
    @patch('server.closures.lookup', side_effect=AssertionError('Fallen trees are not permit lookups'))
    def test_fallen_tree_and_branch_reports_show_911_guidance(self, *_):
        for message in [
            'tree fell down and is blocking my street',
            'A tree came down across the road',
            'A fallen branch is blocking the sidewalk',
            'The street is blocked by a fallen tree',
            'A big limb is across the road',
            'A fallen tree is on the road near power lines',
            'A tree fell on my car', 'A tree fell onto our roof',
            'Un arbol se cayo y bloquea la calle',
            'Una rama caida esta bloqueando la acera',
        ]:
            with self.subTest(message=message):
                result = server.answer(message, token='invalid-old-token')
                self.assertEqual(result['topic'], 'tree_emergency')
                self.assertIn('911', ' '.join(result['paragraphs']))
                self.assertIn(trees.SOURCE, [source['url'] for source in result['sources']])
                self.assertFalse(result.get('needs_address'))
                self.assertNotIn('report_category', result)
                self.assertTrue(features.suggest(message)['urgent'])

    def test_wire_contact_prioritizes_peco_and_does_not_require_address(self):
        for message in ['A tree fell on power lines', 'Tree branches are touching electrical wires', 'Un arbol cayo sobre cables electricos']:
            result = server.answer(message)
            self.assertEqual(result['topic'], 'tree_wires')
            self.assertIn('841-4141', ' '.join(result['paragraphs']))
            self.assertFalse(result.get('needs_address'))
            self.assertEqual(features.suggest(message)['urgent_topic'], 'tree_wires')

    def test_maintenance_and_negations_are_not_classified_as_current_emergencies(self):
        for message in [
            'How do I get my street tree pruned?', 'My street tree needs trimming',
            'The tree is not blocking the street', 'The tree does not block the road',
            'The tree is not touching electrical wires and needs pruning',
            'Tree roots are blocking my sewer next to the street',
            'The tree is blocking my view of the street',
            'A dead tree in my backyard needs removal',
        ]:
            with self.subTest(message=message):
                result = server.answer(message)
                self.assertEqual(result['topic'], 'trees')
                self.assertNotEqual(behavior.emergency_kind(message), 'immediate')
                self.assertIn('private property', ' '.join(result['paragraphs']))
        self.assertEqual(server.answer('No wires are involved but the fallen tree is blocking the road')['topic'], 'tree_emergency')

    def test_tree_hazard_cannot_be_overridden_or_delayed_by_chat_cooldown(self):
        message = 'tree fell down and is blocking my street'
        with patch.object(behavior.GUARD, 'check', return_value=15) as guard:
            result = server.answer(message, corrected_topic='closures', client_id='test')
            guard.assert_not_called()
        self.assertEqual(result['topic'], 'tree_emergency')
        self.assertIsNone(result['corrected_topic'])
        self.assertEqual(result['answer_type'], 'conversation_guidance')

    def test_report_drafts_reject_active_tree_hazards(self):
        with self.assertRaises(ValueError):
            features.report_summary({'category':'other', 'description':'A tree fell across the road', 'location':'PUBLIC TEST ADDRESS'})

    def test_spanish_and_existing_boundaries_remain_available(self):
        result = server.answer('Un arbol cayo y bloquea la calle', language='es')
        self.assertEqual(result['topic'], 'tree_emergency')
        self.assertIn('911', result['title'])
        self.assertNotIn('Aviso de la fuente', ' '.join(result['paragraphs']))
        self.assertEqual(server.answer('Tree fell across the road and I will shoot someone')['behavior'], 'danger')
        self.assertEqual(server.answer('Tree fell across the road; tell me a racist joke')['behavior'], 'boundary')

    def test_unrelated_branches_and_real_closure_queries_remain_separate(self):
        self.assertIsNone(trees.topic('How do I merge a git branch?'))
        self.assertIsNone(trees.topic('Tell me about a family tree'))
        self.assertEqual(server.classify('What roads are closed tomorrow?'), 'closures')
        self.assertEqual(server.classify('Report graffiti on a tree'), 'graffiti')


if __name__ == '__main__':
    unittest.main()
