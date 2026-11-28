import unittest
from unittest.mock import Mock

from scripts.diagnose_planned_harvest_feature_batches import (
    deterministic_sample,
    fetch_sample,
    run_diagnostic,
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


    def test_two_complete_feature_passes_match(self):
        session = Mock()
        session.headers = {}
        metadata = {"currentVersion": 11.1, "objectIdField": "OBJECTID", "maxRecordCount": 2000,
                    "advancedQueryCapabilities": {"supportsPagination": True, "supportsOrderBy": True}}
        session.get.side_effect = [
            Mock(raise_for_status=lambda: None, json=lambda: metadata),
            Mock(raise_for_status=lambda: None, json=lambda: {"count": 3}),
            Mock(raise_for_status=lambda: None, json=lambda: {"objectIds": [1, 2, 3]}),
            Mock(raise_for_status=lambda: None, json=lambda: {"objectIds": [1, 2, 3]}),
            Mock(raise_for_status=lambda: None, json=lambda: {"count": 3}),
        ]
        session.post.side_effect = [
            Mock(raise_for_status=lambda: None, json=lambda: {"features": [feature(1), feature(2), feature(3)]}),
            Mock(raise_for_status=lambda: None, json=lambda: {"features": [feature(1), feature(2), feature(3)]}),
        ]
        report = run_diagnostic(sample_size=3, batch_size=3, session=session)
        self.assertEqual(report["status"], "complete")
        self.assertTrue(all(report["checks"].values()))
        self.assertEqual(report["method"]["first_pass_sha256"], report["method"]["second_pass_sha256"])

    def test_changed_feature_between_passes_is_inconsistent(self):
        session = Mock()
        session.headers = {}
        metadata = {"currentVersion": 11.1, "objectIdField": "OBJECTID", "maxRecordCount": 2000,
                    "advancedQueryCapabilities": {"supportsPagination": True, "supportsOrderBy": True}}
        session.get.side_effect = [
            Mock(raise_for_status=lambda: None, json=lambda: metadata),
            Mock(raise_for_status=lambda: None, json=lambda: {"count": 2}),
            Mock(raise_for_status=lambda: None, json=lambda: {"objectIds": [1, 2]}),
            Mock(raise_for_status=lambda: None, json=lambda: {"objectIds": [1, 2]}),
            Mock(raise_for_status=lambda: None, json=lambda: {"count": 2}),
        ]
        session.post.side_effect = [
            Mock(raise_for_status=lambda: None, json=lambda: {"features": [feature(1, "A"), feature(2, "A")]}),
            Mock(raise_for_status=lambda: None, json=lambda: {"features": [feature(1, "B"), feature(2, "A")]}),
        ]
        report = run_diagnostic(sample_size=2, batch_size=2, session=session)
        self.assertEqual(report["status"], "inconsistent")
        self.assertFalse(report["checks"]["two_feature_passes_identical"])

if __name__ == "__main__":
    unittest.main()
