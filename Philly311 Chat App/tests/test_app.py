import json
from pathlib import Path
import sys
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server


def match(county="42101"):
    return {"result": {"addressMatches": [{
        "matchedAddress": "1400 JOHN F KENNEDY BLVD, PHILADELPHIA, PA, 19107",
        "coordinates": {"x": -75.16341, "y": 39.95331},
        "geographies": {"Counties": [{"GEOID": county}]},
    }]}}


def location(collection=None):
    return server.sign({"kind": "location", "label": "PUBLIC TEST ADDRESS",
        "collection": collection or {"status": "ok", "updated": "2025-12-29", "attributes": {"collday": "WED", "secondary_rubbish_day": "SAT", "sandis": "2B"}},
        "police": {"status": "ok", "updated": "2020-09-17", "attributes": {"DIST_NUMC": "06"}}})


class AddressTests(unittest.TestCase):
    @patch("server.get_json", return_value=match())
    def test_match_is_not_active_until_confirmed(self, get):
        result = server.address_search("1400 John F Kennedy Blvd")
        token = result["candidates"][0]["token"]
        self.assertEqual(server.unsign(token)["kind"], "candidate")
        with self.assertRaises(server.UserError):
            server.answer("When is trash collected?", token)

    @patch("server.get_json", return_value=match("42091"))
    def test_rejects_suburban_address(self, _):
        with self.assertRaisesRegex(server.UserError, "outside Philadelphia"):
            server.address_search("123 Main St, Ambler, PA")

    @patch("server.get_json", return_value={"result": {"addressMatches": []}})
    def test_no_match_never_invents_an_address(self, _):
        with self.assertRaisesRegex(server.UserError, "couldn't match"):
            server.address_search("999999 Imaginary St")

    @patch("server.get_json", side_effect=TimeoutError)
    def test_address_outage_has_a_useful_error(self, _):
        with self.assertRaisesRegex(server.UserError, "general FAQ answers still work"):
            server.address_search("1400 John F Kennedy Blvd")

    def test_tampered_and_expired_locations_are_rejected(self):
        token = location()
        with self.assertRaises(server.UserError):
            server.unsign(token + "x")
        with patch("server.time.time", return_value=time.time() + 4000):
            with self.assertRaises(server.UserError):
                server.unsign(token)


class AnswerTests(unittest.TestCase):
    def test_polling_questions_refer_to_official_lookup_without_an_address(self):
        for question in ["Where is my polling place?", "Where do I vote?", "Which voting precinct am I in?", "What are my polling place hours?", "Can 311 tell me where to vote?", "Where do I go to vote?"]:
            with self.subTest(question=question):
                result = server.answer(question)
                self.assertEqual(result["topic"], "polling")
                self.assertEqual(result["referral"]["url"], "https://atlas.phila.gov/voting")
                self.assertNotIn("needs_address", result)
                self.assertNotIn("facts", result)

    def test_elections_status_question_does_not_route_to_311_case_tracking(self):
        result = server.answer("How do I check my voter registration status?")
        self.assertEqual(result["topic"], "elections")
        self.assertEqual(result["referral"]["url"], "https://vote.phila.gov/")

    def test_referrals_work_with_expired_or_invalid_address_context(self):
        result = server.answer("Where is my polling place?", "expired-location")
        self.assertEqual(result["topic"], "polling")

    def test_police_district_still_uses_the_police_lookup(self):
        self.assertEqual(server.answer("What is my police district?", location())["topic"], "police")

    def test_collection_without_address_requests_one(self):
        self.assertTrue(server.answer("When is my trash day?")["needs_address"])

    def test_collection_displays_both_days_from_verified_data(self):
        result = server.answer("When is my trash day?", location())
        self.assertEqual([f["value"] for f in result["facts"]], ["Wednesday", "Saturday"])
        self.assertEqual(result["location"], "PUBLIC TEST ADDRESS")
        self.assertEqual(result["data_updated"], "2025-12-29")

    def test_unknown_day_code_is_not_guessed(self):
        result = server.answer("When is my trash day?", location({"status": "ok", "attributes": {"collday": "???"}}))
        self.assertNotIn("facts", result)
        self.assertIn("can’t safely interpret", " ".join(result["paragraphs"]))

    def test_missed_pickup_is_not_treated_as_regular_schedule(self):
        for text in ["My trash was not picked up", "Recycling never came", "Report missed trash collection", "My trash wasn't picked up", "My recycling hasn't been collected"]:
            with self.subTest(text=text):
                result = server.answer(text)
                self.assertEqual(result["topic"], "missed")
                self.assertIn("7 p.m.", " ".join(result["paragraphs"]))

    def test_old_police_layer_has_explicit_date_warning(self):
        result = server.answer("What's my police district?", location())
        self.assertIn("2020-09-17", " ".join(result["paragraphs"]))

    def test_failed_boundary_never_yields_a_schedule(self):
        for status in ["unavailable", "ambiguous", "not_found"]:
            result = server.answer("When is my trash day?", location({"status": status}))
            self.assertNotIn("facts", result)
            self.assertTrue(result["sources"])

    @patch("server.get_json", return_value={"features": [{"attributes": {"collday": "MON"}}, {"attributes": {"collday": "TUE"}}]})
    def test_conflicting_boundaries_are_ambiguous(self, _):
        self.assertEqual(server.map_lookup(server.COLLECTION, -75.1, 40, "collday")["status"], "ambiguous")

    @patch.dict("os.environ", {"OPENAI_API_KEY": "", "OPENAI_MODEL": ""})
    def test_unknown_question_does_not_invent_an_answer(self):
        result = server.answer("Who won the baseball game?")
        self.assertEqual(result["topic"], "unknown")
        self.assertIn("don’t have a verified answer", result["paragraphs"][0])

    def test_emergency_routes_to_911(self):
        result = server.answer("There is a fire")
        self.assertEqual(result["topic"], "emergency")
        self.assertIn("911", result["title"])

    def test_holiday_question_does_not_invent_a_pickup_date(self):
        result = server.answer("What about Thanksgiving collection?", location())
        self.assertEqual(result["topic"], "holiday")
        self.assertNotIn("facts", result)

    def test_optional_ai_failure_falls_back(self):
        with patch.dict("os.environ", {"OPENAI_API_KEY": "test", "OPENAI_MODEL": "test"}), patch("server.get_json", side_effect=TimeoutError):
            self.assertEqual(server.answer("An unsupported subject")["topic"], "unknown")


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.http.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.thread.join()

    def test_home_and_assets_and_no_source_exposure(self):
        for route in ["/", "/app.js", "/styles.css", "/api/health"]:
            with urlopen(self.base + route) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers["Cache-Control"], "no-store")
        for route in ["/server.py", "/.env", "/../faqs.json"]:
            with self.assertRaises(HTTPError) as error:
                urlopen(self.base + route)
            self.assertEqual(error.exception.code, 404)
            error.exception.close()

    def test_chat_http_roundtrip(self):
        request = Request(self.base + "/api/chat", data=json.dumps({"message": "How do I report a pothole?"}).encode(), headers={"Content-Type": "application/json"})
        with urlopen(request) as response:
            self.assertEqual(json.load(response)["topic"], "pothole")

    def test_foreign_origin_is_rejected(self):
        request = Request(self.base + "/api/chat", data=b'{"message":"hi"}', headers={"Origin": "https://unrelated.example"})
        with self.assertRaises(HTTPError) as error:
            urlopen(request)
        self.assertEqual(error.exception.code, 403)
        error.exception.close()


if __name__ == "__main__":
    unittest.main()
