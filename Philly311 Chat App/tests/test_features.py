import base64
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import assistant_features as features
import server
from localization import ES


class AssistantFeatureTests(unittest.TestCase):
    def draft(self, **changes):
        return {"category": "streetlight", "location": "1400 John F Kennedy Blvd", "description": "The streetlight has been off since Monday.", "details": "Near the intersection", "observed": "2026-11-24", "photo_count": 1, **changes}

    def test_guided_suggestion_works_in_english_and_spanish(self):
        for text in ["The streetlight is out.", "El alumbrado está apagado."]:
            self.assertEqual(features.suggest(text)["category"], "streetlight")

    def test_unknown_description_is_not_assigned_a_confident_category(self):
        self.assertEqual(features.suggest("Something looks unusual here.")["category"], "other")

    def test_summary_is_a_draft_with_no_claim_of_submission(self):
        result = features.report_summary(self.draft())
        self.assertIn("NOT SUBMITTED", result["summary"])
        self.assertIn("Attach them separately", result["summary"])
        self.assertNotIn("case_id", result)
        self.assertEqual(result["official_url"], features.REPORT_URL)

    def test_spanish_report_preserves_resident_words(self):
        result = features.report_summary(self.draft(language="es", description="La farola no funciona desde el lunes."))
        self.assertIn("BORRADOR", result["summary"])
        self.assertIn("La farola no funciona desde el lunes.", result["summary"])

    def test_invalid_reports_and_emergency_descriptions_are_rejected(self):
        for changes in [{"category": "unrecognized"}, {"location": ""}, {"photo_count": 4}, {"photo_count": True}, {"description": "There is a gas leak on this block."}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                features.report_summary(self.draft(**changes))

    def test_only_fictional_numbers_return_demo_timelines(self):
        demo = features.tracking_demo("demo-1001")
        self.assertTrue(demo["demo"])
        self.assertIn("fictional", demo["notice"])
        self.assertEqual(sum(stage["current"] for stage in demo["timeline"]), 1)
        with self.assertRaises(ValueError):
            features.tracking_demo("12345678")

    def test_all_supported_topics_have_prepared_spanish_answers(self):
        self.assertEqual(set(server.TOPICS), set(ES))

    def test_spanish_questions_route_and_get_spanish_answers(self):
        for text, topic in [("¿Dónde voto?", "polling"), ("Hay un bache en mi calle", "pothole"), ("¿Cuándo recogen la basura?", "collection"), ("No recogieron la basura", "missed"), ("Necesito un intérprete", "language")]:
            with self.subTest(text=text):
                result = server.answer(text, language="es")
                self.assertEqual(result["topic"], topic)
                self.assertEqual(result["language"], "es")
                self.assertEqual(result["title"], ES[topic][0])

    def test_correct_referrals_precede_generic_case_status(self):
        for text, topic in [("What is my parking ticket status?", "parking"), ("How do I pay my water bill?", "waterbill"), ("SEPTA bus route help", "transit")]:
            result = server.answer(text)
            self.assertEqual(result["topic"], topic)
            self.assertTrue(result["referral"]["url"].startswith("https://"))

    def test_photo_never_sent_without_explicit_consent(self):
        transport = Mock()
        with self.assertRaises(ValueError):
            features.photo_category({"image": "anything"}, transport)
        transport.assert_not_called()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "test-model"})
    def test_invalid_photo_is_rejected_before_any_external_request(self):
        transport = Mock()
        with self.assertRaises(ValueError):
            features.photo_category({"consent": True, "image": "data:image/png;base64," + base64.b64encode(b"not an image").decode()}, transport)
        transport.assert_not_called()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "test-model"})
    def test_optional_photo_suggestion_requires_user_confirmation(self):
        transport = Mock(return_value={"choices": [{"message": {"content": '{"category":"pothole"}'}}]})
        image = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"test").decode()
        result = features.photo_category({"consent": True, "image": image}, transport)
        self.assertTrue(result["requires_confirmation"])
        self.assertEqual(result["category"], "pothole")
        self.assertFalse(transport.call_args.kwargs["payload"]["store"])


if __name__ == "__main__":
    unittest.main()
