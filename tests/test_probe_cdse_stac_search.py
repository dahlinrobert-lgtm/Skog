import unittest

from scripts.probe_cdse_stac_search import run_diagnostic


class FakeResponse:
    def __init__(self, payload, url, status=200, content_type="application/json"):
        import json
        self._payload = payload
        self.url = url
        self.status_code = status
        self.headers = {"Content-Type": ("text/html; charset=utf-8" if payload is None else content_type), "Server": "test"}
        self.content = json.dumps(payload).encode() if payload is not None else b"<html>blocked</html>"
        self.is_redirect = status in {301, 302, 307, 308}

    def json(self):
        if self._payload is None:
            raise ValueError("not JSON")
        return self._payload


class FakeSession:
    def __init__(self, search_payload=False):
        self.search_payload = {"type": "FeatureCollection", "features": [], "links": []} if search_payload is False else search_payload
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if url.endswith("/collections/sentinel-2-l2a"):
            return FakeResponse({"id": "sentinel-2-l2a"}, url)
        if url.endswith("/search"):
            return FakeResponse(self.search_payload, url)
        return FakeResponse({
            "id": "stac-fastapi-opensearch", "stac_version": "1.1.0",
            "links": [{"rel": "search", "href": "https://stac.opensearch.dataspace.copernicus.eu/v1/search"}],
        }, url)


class StacSearchDiagnosticTests(unittest.TestCase):
    def test_runs_post_and_get_without_following_redirects_or_persisting_payload(self):
        client = FakeSession()
        report = run_diagnostic(client)
        self.assertEqual(report["status"], "search_variant_returned_feature_collection")
        self.assertEqual([row["probe"] for row in report["probes"]], ["advertised_post", "canonical_get"])
        self.assertEqual([call[0] for call in client.calls], ["GET", "GET", "POST", "GET"])
        self.assertTrue(all(call[2]["allow_redirects"] is False for call in client.calls))
        self.assertTrue(all("assets" not in row for row in report["probes"]))
        self.assertFalse(report["safety"]["response_payloads_persisted"])

    def test_records_html_fingerprint_without_body(self):
        client = FakeSession(search_payload=None)
        report = run_diagnostic(client)
        self.assertEqual(report["status"], "search_variants_unresolved")
        for row in report["probes"]:
            self.assertEqual(row["content_type"], "text/html; charset=utf-8")
            self.assertNotIn("content", row)
            self.assertNotIn("features", row)

    def test_rejects_unapproved_advertised_search_host(self):
        class ForeignSearchSession(FakeSession):
            def request(self, method, url, **kwargs):
                self.calls.append((method, url, kwargs))
                if url.endswith("/collections/sentinel-2-l2a"):
                    return FakeResponse({"id": "sentinel-2-l2a"}, url)
                if url.endswith("/v1/"):
                    return FakeResponse({
                        "id": "catalog", "stac_version": "1.1.0",
                        "links": [{"rel": "search", "href": "https://example.invalid/search"}],
                    }, url)
                return FakeResponse({"type": "FeatureCollection", "features": []}, url)
        with self.assertRaisesRegex(RuntimeError, "outside approved"):
            run_diagnostic(ForeignSearchSession())


    def test_records_each_http_200_non_json_retry_without_body(self):
        class RetrySequenceSession:
            def __init__(self):
                self.calls = 0
            def request(self, method, url, **kwargs):
                from scripts.probe_cdse_stac_search import _response_summary
                self.calls += 1
                if self.calls < 3:
                    return FakeResponse(None, url)
                return FakeResponse({"type": "FeatureCollection", "features": [], "links": []}, url)

        from scripts.probe_cdse_stac_search import run_item_search_retry_diagnostic
        client = RetrySequenceSession()
        result = run_item_search_retry_diagnostic(client, retry_count=3)
        self.assertEqual(result["status"], "feature_collection_returned")
        self.assertEqual(result["attempt_count"], 3)
        self.assertEqual([row["outcome"] for row in result["attempts"]],
                         ["http_200_non_json", "http_200_non_json", "json_object"])
        self.assertTrue(all("body" not in row and "content" not in row for row in result["attempts"]))

    def test_retry_diagnostic_caps_retry_count(self):
        from scripts.probe_cdse_stac_search import run_item_search_retry_diagnostic
        with self.assertRaisesRegex(ValueError, "between 0 and 3"):
            run_item_search_retry_diagnostic(FakeSession(), retry_count=4)


class SentinelRetryDiagnosticTests(unittest.TestCase):
    def test_records_each_http_200_non_json_retry_without_body(self):
        from scripts.probe_cdse_stac_search import run_item_search_retry_diagnostic

        class RetrySequenceSession:
            def __init__(self):
                self.calls = 0

            def request(self, method, url, **kwargs):
                self.calls += 1
                if self.calls < 3:
                    return FakeResponse(None, url)
                return FakeResponse({"type": "FeatureCollection", "features": [], "links": []}, url)

        client = RetrySequenceSession()
        result = run_item_search_retry_diagnostic(client, retry_count=3)
        self.assertEqual(result["status"], "feature_collection_returned")
        self.assertEqual(result["attempt_count"], 3)
        self.assertEqual(
            [row["outcome"] for row in result["attempts"]],
            ["http_200_non_json", "http_200_non_json", "json_object"],
        )
        self.assertTrue(all("body" not in row and "content" not in row for row in result["attempts"]))

    def test_retry_diagnostic_caps_retry_count(self):
        from scripts.probe_cdse_stac_search import run_item_search_retry_diagnostic
        with self.assertRaisesRegex(ValueError, "between 0 and 3"):
            run_item_search_retry_diagnostic(FakeSession(), retry_count=4)


if __name__ == "__main__":
    unittest.main()
