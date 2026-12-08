from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import closures
import server

NOW = datetime(2026, 11, 24, 15, tzinfo=timezone.utc)


def ms(value):
    return datetime.fromisoformat(value).timestamp() * 1000


def feature(number="2026-TEST", segment=1, **changes):
    attributes = {"OBJECTID": segment, "SEG_ID": segment, "PermitNumber": number,
        "OccupancyType": "Full Street Closure", "PermitType": "Construction",
        "Purpose": "Test work", "Status": "Current",
        "EffectiveDate": ms("2026-11-24T00:00:00-05:00"),
        "ExpirationDate": ms("2026-11-24T23:59:00-05:00"),
        "PermitURL": "https://stsweb.phila.gov/permit.pdf"}
    attributes.update(changes)
    return {"attributes": attributes, "geometry": {"paths": [[[-75.164, 39.953], [-75.163, 39.953]]]}}


class Feed:
    def __init__(self, records=None, unavailable=False, metadata_unavailable=False, names_unavailable=False):
        self.records = records or []
        self.unavailable = unavailable
        self.metadata_unavailable = metadata_unavailable
        self.names_unavailable = names_unavailable
        self.calls = []

    def __call__(self, url, params):
        self.calls.append((url, params))
        if url == closures.LAYER + "/query":
            if self.unavailable:
                raise TimeoutError()
            return {"features": self.records}
        if url == closures.LAYER:
            if self.metadata_unavailable:
                raise TimeoutError()
            return {"editingInfo": {"dataLastEditDate": ms("2026-11-24T09:00:00-05:00")}}
        if url == closures.STREETS + "/query":
            if self.names_unavailable:
                raise TimeoutError()
            return {"features": [{"attributes": {"seg_id": n, "stname": f"TEST STREET {n}", "l_f_add": 100, "l_t_add": 198}} for n in (1, 2)]}
        raise AssertionError(url)


def lookup(feed, **kwargs):
    return closures.lookup(feed, -75.1634, 39.9533, now=NOW, **kwargs)


class ClosureTests(unittest.TestCase):
    def test_quarter_mile_and_local_day_are_sent_to_city_query(self):
        feed = Feed([feature()])
        result = lookup(feed)
        query = feed.calls[0][1]
        self.assertEqual(query["distance"], 402.336)
        self.assertEqual(query["units"], "esriSRUnit_Meter")
        self.assertIn("2026-11-24 05:00:00", query["where"])
        self.assertIn("2026-11-25 05:00:00", query["where"])
        self.assertEqual(result["matched_count"], 1)
        self.assertEqual(result["records"][0]["streets"], ["TEST STREET 1 · 100–198"])

    def test_same_permit_on_multiple_segments_is_grouped(self):
        result = lookup(Feed([feature(), feature(segment=2)]))
        self.assertEqual(result["matched_count"], 1)
        self.assertEqual(len(result["records"][0]["streets"]), 2)

    def test_expired_cancelled_and_future_records_do_not_match_today(self):
        result = lookup(Feed([
            feature("old", ExpirationDate=ms("2026-11-23T23:59:00-05:00")),
            feature("future", EffectiveDate=ms("2026-11-25T00:00:00-05:00")),
            feature("cancelled", Status="Cancelled"),
        ]))
        self.assertEqual(result["matched_count"], 0)

    def test_incomplete_dates_are_separate_from_matched_permits(self):
        result = lookup(Feed([feature(EffectiveDate=None)]))
        self.assertEqual(result["matched_count"], 0)
        self.assertEqual(result["undated_count"], 1)
        self.assertFalse(result["undated"][0]["dates_verified"])

    def test_sidewalks_require_explicit_inclusion(self):
        feed = Feed([feature(OccupancyType="Sidewalk Closure")])
        self.assertEqual(lookup(feed)["matched_count"], 0)
        self.assertEqual(lookup(feed, include_sidewalks=True)["matched_count"], 1)

    def test_outage_is_not_an_empty_success(self):
        result = lookup(Feed(unavailable=True))
        self.assertEqual(result["status"], "unavailable")
        self.assertNotIn("matched_count", result)

    def test_metadata_or_names_failure_does_not_hide_valid_permits(self):
        result = lookup(Feed([feature()], metadata_unavailable=True, names_unavailable=True))
        self.assertEqual(result["matched_count"], 1)
        self.assertIsNone(result["source_updated_at"])
        self.assertTrue(result["street_names_unavailable"])
        self.assertIn("name unavailable", result["records"][0]["streets"][0])

    def test_refetching_uses_new_records_instead_of_caching_old_results(self):
        feed = Feed([feature()])
        self.assertEqual(lookup(feed)["matched_count"], 1)
        feed.records = []
        self.assertEqual(lookup(feed)["matched_count"], 0)

    def test_pagination_and_truncation_are_visible(self):
        def get(url, params):
            if url.endswith("/query") and url.startswith(closures.LAYER):
                return {"features": [feature(str(params["resultOffset"]))], "exceededTransferLimit": True}
            return {"features": []}
        result = lookup(get)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["matched_count"], closures.MAX_RECORDS // closures.PAGE_SIZE)

    def test_time_zone_and_dst_for_selected_dates(self):
        _, _, start, end = closures.date_window(start="2026-11-01", end="2026-11-01", now=NOW)
        self.assertEqual((end - start).total_seconds(), 25 * 3600)

    def test_invalid_and_reversed_ranges_are_rejected(self):
        for start, end in [("bad", "2026-11-24"), ("2026-11-25", "2026-11-24"), ("2026-01-01", "2026-12-31")]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                closures.date_window(start=start, end=end, now=NOW)

    def test_supported_date_phrases(self):
        self.assertEqual(closures.date_window("tomorrow", now=NOW)[0].isoformat(), "2026-11-25")
        self.assertEqual(closures.date_window("this week", now=NOW)[1].isoformat(), "2026-11-30")
        self.assertEqual(closures.date_window("on 2026-11-28", now=NOW)[0].isoformat(), "2026-11-28")

    def test_untrusted_permit_links_are_not_rendered(self):
        for url in ["javascript:alert(1)", "https://unrelated.example/", "https://stsweb.phila.gov.attacker.example/", "https://[invalid"]:
            self.assertIsNone(closures.permit_url(url))

    @patch("server.get_json", side_effect=AssertionError("No network without address"))
    def test_question_without_address_requests_confirmation(self, _):
        result = server.answer("Are there road closures near me?")
        self.assertTrue(result["needs_address"])
        self.assertNotIn("closures", result)

    def test_closure_phrases_do_not_route_to_case_status_or_holidays(self):
        for question in ["road closures today", "Is my street closed?", "Any closures near me?", "Road closure status", "Street closures on a holiday", "Are roads closed tomorrow?"]:
            self.assertEqual(server.classify(question), "closures")
        self.assertEqual(server.classify("What about tomorrow?", "closures"), "closures")

    def test_endpoint_uses_signed_coordinates_and_reports_no_matches_honestly(self):
        token = server.sign({"kind": "location", "label": "CITY HALL TEST", "x": -75.1634, "y": 39.9533})
        with patch("server.get_json", Feed()):
            result = server.answer("road closures", token, closure_start="2026-11-24", closure_end="2026-11-24")
        self.assertEqual(result["closures"]["status"], "ok")
        self.assertIn("does not establish", result["paragraphs"][0])
        self.assertEqual(result["location"], "CITY HALL TEST")


if __name__ == "__main__":
    unittest.main()
