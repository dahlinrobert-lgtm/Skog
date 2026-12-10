import unittest

from tests.test_probe_cdse_stac_search import FakeResponse, FakeSession


class SentinelRetryDiagnosticTests(unittest.TestCase):
    def test_records_each_http_200_non_json_retry_without_body(self):
        from scripts.probe_sentinel_item_search_retries import run_item_search_retry_diagnostic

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
        from scripts.probe_sentinel_item_search_retries import run_item_search_retry_diagnostic
        with self.assertRaisesRegex(ValueError, "between 0 and 3"):
            run_item_search_retry_diagnostic(FakeSession(), retry_count=4)


if __name__ == "__main__":
    unittest.main()
