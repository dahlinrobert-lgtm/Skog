import unittest
from unittest.mock import Mock

from scripts.diagnose_planned_harvest_feature_batches import (
    deterministic_sample,
    fetch_sample,
)


def feature(oid, status="A"):
    return {
        "type": "Feature",
        "id": oid,
        "properties": {"OBJECTID": oid, "ArendeStatus": status},
        "geometry": {"type": "Point", "coordinates": [19.0, 63.0]},
    }


class FeatureBatchDiagnosticTests(unittest.TestCase):
    def test_sample_is_evenly_spaced_and_includes_endpoints(self):
        ids = list(range(1, 1001))
        sample = deterministic_sample(ids, 5)
        self.assertEqual(sample[0], 1)
        self.assertEqual(sample[-1], 1000)
        self.assertEqual(len(sample), 5)
        self.assertEqual(len(sample), len(set(sample)))

    def test_sample_returns_all_ids_when_inventory_is_small(self):
        self.assertEqual(deterministic_sample([2, 4, 6], 400), [2, 4, 6])

    def test_sample_rejects_invalid_size(self):
        with self.assertRaises(ValueError):
            deterministic_sample([1, 2], 1)

    def test_feature_batches_are_complete_and_ordered(self):
        session = Mock()
        def post(url, data, timeout):
            requested = [int(value) for value in data["objectIds"].split(",")]
            return Mock(
                raise_for_status=lambda: None,
                json=lambda: {"features": [feature(value) for value in reversed(requested)]},
            )
        session.post.side_effect = post
        ids = list(range(1, 206))
        rows, diagnostics = fetch_sample(session, ids, 100)
        self.assertEqual([row["id"] for row in rows], ids)
        self.assertEqual(diagnostics, {"batch_count": 3, "feature_count": 205, "unique_id_count": 205})
        self.assertEqual(session.post.call_count, 3)

    def test_missing_id_fails_closed(self):
        session = Mock()
        session.post.return_value = Mock(
            raise_for_status=lambda: None,
            json=lambda: {"features": [feature(1)]},
        )
        with self.assertRaisesRegex(RuntimeError, "Batch ID mismatch"):
            fetch_sample(session, [1, 2], 100)

    def test_transfer_limit_fails_closed(self):
        session = Mock()
        session.post.return_value = Mock(
            raise_for_status=lambda: None,
            json=lambda: {"features": [feature(1)], "exceededTransferLimit": True},
        )
        with self.assertRaisesRegex(RuntimeError, "exceeded the transfer limit"):
            fetch_sample(session, [1], 100)

    def test_duplicate_ids_fail_closed(self):
        session = Mock()
        session.post.return_value = Mock(
            raise_for_status=lambda: None,
            json=lambda: {"features": [feature(1), feature(1)]},
        )
        with self.assertRaisesRegex(RuntimeError, "Duplicate OBJECTID"):
            fetch_sample(session, [1], 100)


if __name__ == "__main__":
    unittest.main()
