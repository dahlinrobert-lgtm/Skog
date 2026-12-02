from __future__ import annotations

import unittest

from scripts.probe_skogsstyrelsen_national_ids import (
    LAYERS,
    fetch_layer,
    normalize_ids,
    run_probe,
    summarize_ids,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.calls = []

    def get(self, url, params, timeout, headers):
        self.calls.append((url, params, timeout, headers))
        return FakeResponse(self.payloads.pop(0))


class NationalIdProbeTests(unittest.TestCase):
    def test_summary_is_order_independent_and_hashes_sorted_ids(self):
        a = summarize_ids([8, 2, 5])
        b = summarize_ids([5, 8, 2])
        self.assertEqual(a["status"], "complete")
        self.assertEqual(a["count"], 3)
        self.assertEqual(a["sorted_ids_sha256"], b["sorted_ids_sha256"])

    def test_duplicate_ids_fail_closed(self):
        result = summarize_ids([1, 2, 2])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["duplicate_count"], 1)

    def test_invalid_id_is_rejected(self):
        with self.assertRaises(RuntimeError):
            normalize_ids([1, "x"])

    def test_layer_query_is_read_only_id_inventory(self):
        session = FakeSession([{"objectIds": [3, 1, 2]}])
        result = fetch_layer(session, "test", "https://example.test/query")
        params = session.calls[0][1]
        self.assertEqual(result["count"], 3)
        self.assertEqual(params["where"], "1=1")
        self.assertEqual(params["returnIdsOnly"], "true")
        self.assertEqual(params["returnGeometry"], "false")
        self.assertEqual(params["f"], "json")

    def test_missing_object_ids_is_not_treated_as_empty_inventory(self):
        session = FakeSession([{}])
        with self.assertRaises(RuntimeError):
            fetch_layer(session, "test", "https://example.test/query")

    def test_transfer_limit_fails_closed(self):
        session = FakeSession([{"objectIds": [1], "exceededTransferLimit": True}])
        with self.assertRaises(RuntimeError):
            fetch_layer(session, "test", "https://example.test/query")

    def test_probe_reports_partial_if_any_layer_fails(self):
        # Layer order is completed_harvest, samrad_points, samrad_lines, samrad_areas.
        # Fail the third layer so the assertion below names samrad_lines.
        session = FakeSession([
            {"objectIds": [1]},
            {"objectIds": [2]},
            {"error": {"message": "service unavailable"}},
            {"objectIds": [7, 8]},
        ])
        result = run_probe(session)
        self.assertEqual(len(LAYERS), 4)
        self.assertEqual(result["status"], "partial")
        self.assertIn("samrad_lines", result["failures"])
        self.assertEqual(len(result["layers"]), 3)


if __name__ == "__main__":
    unittest.main()
