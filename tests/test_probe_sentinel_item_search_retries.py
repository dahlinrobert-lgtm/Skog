import json
import unittest

from scripts.probe_sentinel_item_search_retries import run_item_search_retry_diagnostic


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

    def test_records_each_http_200_non_json_retry_without_body(self):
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
        with self.assertRaisesRegex(ValueError, "between 0 and 3"):
            run_item_search_retry_diagnostic(RetrySession([]), retry_count=4)


if __name__ == "__main__":
    unittest.main()
