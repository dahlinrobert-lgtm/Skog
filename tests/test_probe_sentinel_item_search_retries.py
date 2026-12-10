import json
import unittest
from unittest.mock import patch

from scripts.probe_sentinel_item_search_retries import (
    run_item_search_retry_diagnostic,
    run_selected_diagnostics,
)


class FakeResponse:
    def __init__(self, payload, url, status=200):
        self.payload = payload
        self.url = url
        self.status_code = status
        self.headers = {"Content-Type": "application/json" if payload is not None else "text/html; charset=utf-8"}
        self.content = json.dumps(payload).encode() if payload is not None else b"<html>temporary upstream error</html>"
        self.is_redirect = status in {301, 302, 307, 308}

    def json(self):
        if self.payload is None:
            raise ValueError("not JSON")
        return self.payload


class RetrySession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.responses.pop(0)


class SentinelRetryDiagnosticTests(unittest.TestCase):
    def test_records_each_http_200_non_json_retry_without_body(self):
        client = RetrySession([
            FakeResponse(None, "https://stac.opensearch.dataspace.copernicus.eu/v1/search"),
            FakeResponse(None, "https://stac.opensearch.dataspace.copernicus.eu/v1/search"),
            FakeResponse({"type": "FeatureCollection", "features": [], "links": []},
                         "https://stac.opensearch.dataspace.copernicus.eu/v1/search"),
        ])
        result = run_item_search_retry_diagnostic(client, retry_count=3)
        self.assertEqual(result["status"], "feature_collection_returned")
        self.assertEqual(result["attempt_count"], 3)
        self.assertEqual([row["outcome"] for row in result["attempts"]],
                         ["http_200_non_json", "http_200_non_json", "json_object"])
        self.assertTrue(all("body" not in row and "content" not in row for row in result["attempts"]))

    def test_html_retry_stops_after_four_total_attempts(self):
        client = RetrySession([
            FakeResponse(None, "https://stac.opensearch.dataspace.copernicus.eu/v1/search")
            for _ in range(4)
        ])
        result = run_item_search_retry_diagnostic(client, retry_count=3)
        self.assertEqual(len(client.calls), 4)
        self.assertEqual(result["attempt_count"], 4)
        self.assertEqual(result["status"], "unresolved")

    def test_retry_diagnostic_caps_retry_count(self):
        with self.assertRaisesRegex(ValueError, "between 0 and 3"):
            run_item_search_retry_diagnostic(RetrySession([]), retry_count=4)

    def test_selected_diagnostics_requires_exactly_three_queries(self):
        with self.assertRaisesRegex(ValueError, "exactly three"):
            run_selected_diagnostics([{}, {}])

    def test_selected_diagnostics_persists_no_query_or_geometry(self):
        client = RetrySession([
            FakeResponse({"type": "FeatureCollection", "features": [], "links": []},
                         "https://stac.opensearch.dataspace.copernicus.eu/v1/search")
            for _ in range(3)
        ])
        report = run_selected_diagnostics([{"collections": ["sentinel-2-l2a"]}] * 3, client)
        self.assertEqual(len(report["diagnostics"]), 3)
        self.assertFalse(report["safety"]["event_geometries_persisted"])
        self.assertFalse(report["safety"]["event_ids_persisted"])
        self.assertFalse(report["safety"]["response_bodies_persisted"])
        self.assertNotIn("queries", report)



    def test_selected_diagnostics_requires_exactly_three_queries(self):
        with self.assertRaisesRegex(ValueError, "exactly three"):
            run_selected_diagnostics([{}, {}])

    def test_selected_diagnostics_never_persists_inputs_or_response_bodies(self):
        client = RetrySession([
            FakeResponse({"type": "FeatureCollection", "features": [], "links": []},
                         "https://stac.opensearch.dataspace.copernicus.eu/v1/search")
            for _ in range(3)
        ])
        report = run_selected_diagnostics([{"collections": ["sentinel-2-l2a"]}] * 3, client)
        self.assertEqual(len(report["diagnostics"]), 3)
        self.assertFalse(report["safety"]["event_geometries_persisted"])
        self.assertFalse(report["safety"]["event_ids_persisted"])
        self.assertFalse(report["safety"]["response_bodies_persisted"])
        self.assertNotIn("queries", report)

if __name__ == "__main__":
    unittest.main()
