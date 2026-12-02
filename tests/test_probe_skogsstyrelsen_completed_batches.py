from __future__ import annotations

import unittest

from scripts.probe_skogsstyrelsen_completed_batches import (
    deterministic_sample,
    fetch_sample,
    run_probe,
)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def feature(oid):
    return {
        "attributes": {"OBJECTID": oid, "Arealha": 1.25},
        "geometry": {"rings": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
    }


class FakeSession:
    def __init__(self, ids=(1, 2, 3)):
        self.ids = list(ids)
        self.headers = {}
        self.posts = []
        self.inventory_calls = 0
        self.fail_mode = None

    def get(self, url, params, timeout):
        if params == {"f": "pjson"}:
            return FakeResponse({
                "name": "Completed harvest",
                "objectIdField": "OBJECTID",
                "geometryType": "esriGeometryPolygon",
                "maxRecordCount": 2000,
                "fields": [{"name": "OBJECTID"}],
            })
        self.inventory_calls += 1
        ids = self.ids if self.fail_mode != "inventory_changes" or self.inventory_calls == 1 else [1, 2, 4]
        return FakeResponse({"objectIds": ids})

    def post(self, url, data, timeout):
        requested = [int(x) for x in data["objectIds"].split(",")]
        self.posts.append(requested)
        if self.fail_mode == "transfer_limit":
            return FakeResponse({"features": [feature(x) for x in requested], "exceededTransferLimit": True})
        rows = [feature(x) for x in requested]
        if self.fail_mode == "missing":
            rows = rows[:-1]
        elif self.fail_mode == "extra":
            rows.append(feature(999))
        elif self.fail_mode == "duplicate":
            rows.append(rows[0])
        elif self.fail_mode == "empty_geometry":
            rows[0]["geometry"] = None
        return FakeResponse({"features": rows})


class CompletedBatchProbeTests(unittest.TestCase):
    def test_sample_is_deterministic_and_includes_endpoints(self):
        self.assertEqual(deterministic_sample(list(range(1, 101)), 5), [1, 26, 51, 75, 100])

    def test_successful_probe_runs_two_exact_passes(self):
        session = FakeSession()
        result = run_probe(sample_size=3, batch_size=2, delay=0, session=session, sleep=lambda _: None)
        self.assertEqual(result["status"], "complete")
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(len(session.posts), 4)

    def test_missing_id_fails_closed(self):
        session = FakeSession()
        session.fail_mode = "missing"
        with self.assertRaisesRegex(RuntimeError, "ID mismatch"):
            fetch_sample(session, [1, 2, 3], "OBJECTID", 3)

    def test_extra_id_fails_closed(self):
        session = FakeSession()
        session.fail_mode = "extra"
        with self.assertRaisesRegex(RuntimeError, "ID mismatch"):
            fetch_sample(session, [1, 2, 3], "OBJECTID", 3)

    def test_duplicate_id_fails_closed(self):
        session = FakeSession()
        session.fail_mode = "duplicate"
        with self.assertRaisesRegex(RuntimeError, "Duplicate"):
            fetch_sample(session, [1, 2, 3], "OBJECTID", 3)

    def test_transfer_limit_fails_closed(self):
        session = FakeSession()
        session.fail_mode = "transfer_limit"
        with self.assertRaisesRegex(RuntimeError, "transfer limit"):
            fetch_sample(session, [1, 2, 3], "OBJECTID", 3)

    def test_missing_geometry_fails_closed(self):
        session = FakeSession()
        session.fail_mode = "empty_geometry"
        with self.assertRaisesRegex(RuntimeError, "no geometry"):
            fetch_sample(session, [1, 2, 3], "OBJECTID", 3)

    def test_inventory_change_marks_run_inconsistent(self):
        session = FakeSession()
        session.fail_mode = "inventory_changes"
        result = run_probe(sample_size=3, batch_size=3, delay=0, session=session, sleep=lambda _: None)
        self.assertEqual(result["status"], "inconsistent")
        self.assertFalse(result["checks"]["inventory_stable"])


if __name__ == "__main__":
    unittest.main()
