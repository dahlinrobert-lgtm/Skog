import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import requests

from scripts.probe_sentinel_stac_queryables import (
    COLLECTIONS,
    ROOT,
    allowed_url,
    collect,
    retry_delay,
    schema_properties,
)


class QueryablesDiagnosticTests(unittest.TestCase):
    def response(self, status=200, payload=None, headers=None):
        response = Mock()
        response.status_code = status
        response.headers = headers or {}
        response.is_redirect = 300 <= status < 400
        response.json.return_value = payload if payload is not None else {"ok": True}
        return response

    def test_only_fixed_metadata_endpoints_are_allowed(self):
        self.assertTrue(allowed_url(ROOT))
        for collection in COLLECTIONS:
            self.assertTrue(allowed_url(f"{ROOT}/collections/{collection}"))
            self.assertTrue(allowed_url(f"{ROOT}/collections/{collection}/queryables"))
        self.assertFalse(allowed_url(f"{ROOT}/search"))
        self.assertFalse(allowed_url(f"{ROOT}/collections/sentinel-2-l2a/items"))
        self.assertFalse(allowed_url("https://example.com/v1"))
        self.assertFalse(allowed_url(f"{ROOT}/collections/sentinel-2-l2a/queryables?x=1"))

    def test_schema_properties_supports_standard_and_defs_shapes(self):
        self.assertEqual(schema_properties({"properties": {"grid:code": {"type": "string"}}}), {"grid:code": {"type": "string"}})
        wrapped = {"$defs": {"queryables": {"properties": {"datetime": {"type": "string"}}}}}
        self.assertIn("datetime", schema_properties(wrapped))

    def test_collection_fields_are_reported_independently(self):
        session = Mock()
        payloads = {
            ROOT: {"conformsTo": []},
            f"{ROOT}/collections/sentinel-2-l1c": {"id": "sentinel-2-l1c"},
            f"{ROOT}/collections/sentinel-2-l1c/queryables": {"properties": {"grid:code": {}, "datetime": {}}},
            f"{ROOT}/collections/sentinel-2-l2a": {"id": "sentinel-2-l2a"},
            f"{ROOT}/collections/sentinel-2-l2a/queryables": {"properties": {"s2:mgrs_tile": {}}},
        }
        session.get.side_effect = lambda url, **kwargs: self.response(payload=payloads[url])
        report, _ = collect(session, sleep_fn=lambda _: None)
        self.assertEqual(report["status"], "complete")
        self.assertTrue(report["collections"]["sentinel-2-l1c"]["fields_of_interest"]["grid:code"])
        self.assertFalse(report["collections"]["sentinel-2-l1c"]["fields_of_interest"]["s2:mgrs_tile"])
        self.assertTrue(report["collections"]["sentinel-2-l2a"]["fields_of_interest"]["s2:mgrs_tile"])
        self.assertFalse(report["collections"]["sentinel-2-l2a"]["fields_of_interest"]["grid:code"])
        self.assertEqual(report["safety"]["item_search_requests"], 0)
        self.assertEqual(session.get.call_count, 5)
        for call in session.get.call_args_list:
            self.assertFalse(call.kwargs["allow_redirects"])

    def test_429_retries_respect_bounded_retry_after(self):
        session = Mock()
        session.get.side_effect = [
            self.response(429, headers={"Retry-After": "3"}),
            self.response(payload={"conformsTo": []}),
            *[self.response(payload={"ok": True}) for _ in range(4)],
        ]
        delays = []
        report, _ = collect(session, sleep_fn=delays.append)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(delays, [3.0])
        self.assertEqual(report["actual_http_request_count"], 6)
        self.assertEqual(report["requests"]["root"]["attempts"], 2)

    def test_429_retry_after_is_capped(self):
        self.assertEqual(retry_delay("9999", 1), 30.0)

    def test_timeout_produces_partial_report_and_continues(self):
        session = Mock()
        session.get.side_effect = [
            requests.Timeout("private detail must not leak"),
            *[self.response(payload={"ok": True}) for _ in range(4)],
        ]
        with tempfile.TemporaryDirectory() as tmp:
            report, _ = collect(session, output_dir=Path(tmp), sleep_fn=lambda _: None)
            saved = json.loads((Path(tmp) / "queryables-diagnostic-report.json").read_text())
            self.assertEqual(report["status"], "partial")
            self.assertEqual(saved["requests"]["root"]["error"], "timeout")
            self.assertEqual(saved["requests"]["root"]["http_status"], None)
            self.assertTrue((Path(tmp) / "sentinel-2-l1c_collection.json").exists())
            self.assertEqual(len(list(Path(tmp).glob("*.json"))), 6)

    def test_exhausted_429_is_recorded_and_remaining_endpoints_continue(self):
        session = Mock()
        session.get.side_effect = [
            self.response(429, headers={"Retry-After": "0"}),
            self.response(429, headers={"Retry-After": "0"}),
            self.response(429, headers={"Retry-After": "0"}),
            *[self.response(payload={"ok": True}) for _ in range(4)],
        ]
        report, _ = collect(session, sleep_fn=lambda _: None)
        self.assertEqual(report["status"], "partial")
        self.assertEqual(report["requests"]["root"]["error"], "http_429")
        self.assertEqual(report["requests"]["root"]["attempts"], 3)
        self.assertEqual(session.get.call_count, 7)


if __name__ == "__main__":
    unittest.main()
