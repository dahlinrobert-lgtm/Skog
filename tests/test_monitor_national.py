import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.monitor_national import (
    apply_delta, build_snapshot_manifest, canonical_hash, create_delta, fetch_nationwide_features, read_archive_rows, write_gzip_json
)


def feature(oid, status="A", x=0):
    return {
        "type": "Feature",
        "id": str(oid),
        "properties": {"OBJECTID": oid, "ArendeStatus": status},
        "geometry": {"type": "Point", "coordinates": [x, 63.7]},
    }


def snapshot(checked_at, features):
    return {
        "checked_at": checked_at,
        "scope": "Sweden",
        "cutting_notifications": {
            "status": "ok",
            "url": "https://example.test/query",
            "count": len(features),
            "features": features,
        },
    }


class NationalArchiveTests(unittest.TestCase):
    def test_national_snapshot_manifest_records_complete_scope_and_hashes(self):
        result = snapshot("2026-11-28T05:47:00Z", [feature(1), feature(2)])
        diagnostics = {
            "object_id_count": 2,
            "feature_count": 2,
            "inventory_checks": 2,
            "inventory_stable": True,
            "missing_after_retry": 0,
            "duplicate_feature_ids": 0,
            "unexpected_feature_ids": 0,
        }
        manifest = build_snapshot_manifest(
            result=result,
            diagnostics=diagnostics,
            archive_path="data/national/snapshots/20261128T054700Z.json.gz",
            archive_format="full",
            archive_bytes=1234,
            archive_sha256="a" * 64,
            latest_state_sha256=canonical_hash(result),
            change_counts={"added": 2, "updated": 0, "removed": 0},
        )
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual(manifest["scope"]["type"], "national")
        self.assertEqual(manifest["completeness"]["id_count"], 2)
        self.assertEqual(manifest["completeness"]["feature_count"], 2)
        self.assertTrue(manifest["completeness"]["inventory_stable"])
        self.assertEqual(manifest["archive_snapshot"]["sha256"], "a" * 64)
        self.assertEqual(manifest["latest_complete_state"]["storage"], "reconstructed_from_archive_chain")
        self.assertEqual(manifest["latest_complete_state"]["canonical_sha256"], canonical_hash(result))
        self.assertEqual(manifest["latest_complete_state"]["head_snapshot"], "data/national/snapshots/20261128T054700Z.json.gz")
        self.assertNotIn("features", manifest)
        self.assertEqual(manifest["archive_snapshot"]["change_counts"]["added"], 2)

    def test_national_manifest_rejects_unreconciled_inventory(self):
        result = snapshot("2026-11-28T05:47:00Z", [feature(1)])
        diagnostics = {
            "object_id_count": 2,
            "feature_count": 1,
            "inventory_checks": 2,
            "inventory_stable": True,
            "missing_after_retry": 1,
            "duplicate_feature_ids": 0,
            "unexpected_feature_ids": 0,
        }
        with self.assertRaisesRegex(RuntimeError, "Refusing to create a complete national manifest"):
            build_snapshot_manifest(
                result=result,
                diagnostics=diagnostics,
                archive_path="data/national/snapshots/20261128T054700Z.json.gz",
                archive_format="full",
                archive_bytes=1234,
                archive_sha256="a" * 64,
                latest_state_sha256=canonical_hash(result),
                change_counts={"added": 1, "updated": 0, "removed": 0},
            )

    def test_delta_round_trip_add_update_remove(self):
        first = snapshot("2026-01-01T05:00:00Z", [feature(1), feature(2)])
        second = snapshot("2026-01-02T05:00:00Z", [feature(1, status="B"), feature(3)])
        delta = create_delta(first, second, "20260101T050000Z.json.gz")
        self.assertEqual(delta["feature_delta"]["added"], ["3"])
        self.assertEqual(delta["feature_delta"]["updated"], ["1"])
        self.assertEqual(delta["feature_delta"]["removed"], ["2"])
        self.assertIn("1", delta["feature_delta"]["geometry_unchanged"])
        self.assertNotIn("geometry", delta["feature_delta"]["features"]["1"])
        rebuilt = apply_delta(first, delta)
        self.assertEqual({f["id"] for f in rebuilt["cutting_notifications"]["features"]}, {"1", "3"})
        by_id = {f["id"]: f for f in rebuilt["cutting_notifications"]["features"]}
        self.assertEqual(by_id["1"]["properties"]["ArendeStatus"], "B")
        self.assertEqual(by_id["1"]["geometry"]["coordinates"], [0, 63.7])

    def test_compressed_archive_reconstructs_delta_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first_name = "20260101T050000Z.json.gz"
            second_name = "20260102T050000Z.json.gz"
            first = snapshot("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            second = snapshot("2026-01-02T05:00:00Z", [feature(1, status="B"), feature(3)])
            write_gzip_json(directory / first_name, first)
            write_gzip_json(directory / second_name, create_delta(first, second, first_name))
            rows = read_archive_rows(directory)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[-1][1]["cutting_notifications"]["count"], 2)
            self.assertEqual({f["id"] for f in rows[-1][1]["cutting_notifications"]["features"]}, {"1", "3"})

    def test_compressed_json_is_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.json.gz"
            expected = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            write_gzip_json(path, expected)
            self.assertTrue(path.stat().st_size > 0)
            self.assertEqual(read_archive_rows(path.parent)[0][1]["checked_at"], expected["checked_at"])
    
    def test_corrupt_snapshot_fails_closed_instead_of_being_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            write_gzip_json(
                directory / "20260101T050000Z.json.gz",
                snapshot("2026-01-01T05:00:00Z", [feature(1)]),
            )
            (directory / "20260102T050000Z.json.gz").write_bytes(b"not a gzip file")

            with self.assertRaisesRegex(RuntimeError, "Cannot read archive snapshot"):
                read_archive_rows(directory)

    def test_delta_with_missing_parent_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            second = snapshot("2026-01-02T05:00:00Z", [feature(1, status="B")])
            write_gzip_json(
                directory / "20260102T050000Z.json.gz",
                create_delta(first, second, "missing-parent.json.gz"),
            )

            with self.assertRaisesRegex(RuntimeError, "missing or invalid base"):
                read_archive_rows(directory)

    def test_delta_feature_count_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first_name = "20260101T050000Z.json.gz"
            first = snapshot("2026-01-01T05:00:00Z", [feature(1)])
            second = snapshot("2026-01-02T05:00:00Z", [feature(1, status="B")])
            write_gzip_json(directory / first_name, first)
            delta = create_delta(first, second, first_name)
            delta["feature_delta"]["feature_count_after"] = 999
            write_gzip_json(directory / "20260102T050000Z.json.gz", delta)

            with self.assertRaisesRegex(RuntimeError, "feature_count_after"):
                read_archive_rows(directory)


class NationalCollectorTests(unittest.TestCase):
    @patch("scripts.monitor_national.time.sleep", return_value=None)
    @patch("scripts.monitor_national.get_json")
    def test_fetch_uses_batches_and_verifies_second_inventory(self, get_json, _sleep):
        ids = list(range(1, 252))
        get_json.side_effect = [
            {"objectIds": ids},
            {"features": [feature(value) for value in ids[:250]]},
            {"features": [feature(value) for value in ids[250:]]},
            {"objectIds": ids},
        ]

        features, diagnostics = fetch_nationwide_features()

        self.assertEqual(len(features), 251)
        self.assertEqual(diagnostics["batch_count"], 2)
        self.assertEqual(diagnostics["inventory_checks"], 2)
        self.assertTrue(diagnostics["inventory_stable"])
        self.assertEqual(diagnostics["transfer_limit_checks"], 2)
        self.assertFalse(diagnostics["transfer_limit_exceeded"])
        self.assertEqual(
            [item["requested_count"] for item in diagnostics["batch_diagnostics"]],
            [250, 1],
        )
        self.assertEqual(
            [item["returned_count"] for item in diagnostics["batch_diagnostics"]],
            [250, 1],
        )
        self.assertTrue(all(item["missing_count"] == 0 for item in diagnostics["batch_diagnostics"]))
        self.assertTrue(all(item["response_format"] == "geojson" for item in diagnostics["batch_diagnostics"]))
        self.assertEqual(get_json.call_count, 4)
        self.assertEqual(get_json.call_args_list[1].kwargs, {"use_post": True})
        self.assertEqual(get_json.call_args_list[2].kwargs, {"use_post": True})

    @patch("scripts.monitor_national.time.sleep", return_value=None)
    @patch("scripts.monitor_national.get_json")
    def test_missing_id_is_retried_individually_and_recovered(self, get_json, _sleep):
        get_json.side_effect = [
            {"objectIds": [1, 2]},
            {"features": [feature(1)]},
            {"features": []},
            {"features": [feature(2)]},
            {"objectIds": [1, 2]},
        ]

        features, diagnostics = fetch_nationwide_features()

        self.assertEqual({item["id"] for item in features}, {"1", "2"})
        self.assertEqual(diagnostics["missing_id_retry_count"], 1)
        self.assertEqual(
            diagnostics["missing_id_retry_diagnostics"],
            [{"object_id": "2", "attempts": 2, "status": "recovered"}],
        )
        self.assertEqual(get_json.call_count, 5)

    @patch("scripts.monitor_national.time.sleep", return_value=None)
    @patch("scripts.monitor_national.get_json")
    def test_unresolved_id_reports_identifier_and_last_error(self, get_json, _sleep):
        get_json.side_effect = [
            {"objectIds": [11]},
            {"features": []},
            {"features": []},
            {"features": []},
            {"features": []},
        ]

        with self.assertRaisesRegex(RuntimeError, r"11: ArcGIS returned an empty feature list"):
            fetch_nationwide_features()
        self.assertEqual(get_json.call_count, 5)

    @patch("scripts.monitor_national.time.sleep", return_value=None)
    @patch("scripts.monitor_national.get_json")
    def test_all_unresolved_ids_are_written_to_failure_diagnostics(self, get_json, _sleep):
        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "national-scan-diagnostics.json"
            get_json.side_effect = [
                {"objectIds": [11, 12]},
                {"features": []},
                {"features": []}, {"features": []}, {"features": []},
                {"features": []}, {"features": []}, {"features": []},
            ]
            with patch("scripts.monitor_national.FAILURE_DIAGNOSTICS", report_path):
                with self.assertRaisesRegex(RuntimeError, "All unresolved IDs and retry details written"):
                    fetch_nationwide_features()

            report = __import__("json").loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "partial")
            self.assertEqual(report["feature_retrieval"]["expected_count"], 2)
            self.assertEqual(report["feature_retrieval"]["fetched_count"], 0)
            self.assertEqual(report["feature_retrieval"]["unresolved_count"], 2)
            self.assertEqual(
                [item["object_id"] for item in report["feature_retrieval"]["unresolved_ids"]],
                ["11", "12"],
            )
            self.assertTrue(report["safety"]["last_known_good_data_preserved"])
            self.assertFalse(report["safety"]["snapshot_written"])
            self.assertFalse(report["safety"]["manifest_written"])
            self.assertFalse(report["safety"]["archive_changed"])

    @patch("scripts.monitor_national.get_json")
    def test_transfer_limit_response_fails_closed(self, get_json):
        get_json.side_effect = [
            {"objectIds": [1, 2]},
            {"features": [feature(1)], "exceededTransferLimit": True},
        ]

        with self.assertRaisesRegex(RuntimeError, "exceededTransferLimit=true"):
            fetch_nationwide_features()
        self.assertEqual(get_json.call_count, 2)

    @patch("scripts.monitor_national.time.sleep", return_value=None)
    @patch("scripts.monitor_national.get_json")
    def test_transfer_limit_on_individual_retry_fails_closed(self, get_json, _sleep):
        get_json.side_effect = [
            {"objectIds": [1, 2]},
            {"features": [feature(1)]},
            {"features": [], "exceededTransferLimit": "true"},
            {"features": [feature(2)]},
        ]

        with self.assertRaisesRegex(RuntimeError, "single-ID retry 2 reported exceededTransferLimit=true"):
            fetch_nationwide_features()
        self.assertEqual(get_json.call_count, 3)

    @patch("scripts.monitor_national.get_json")
    def test_duplicate_feature_ids_fail_closed(self, get_json):
        get_json.side_effect = [
            {"objectIds": [1]},
            {"features": [feature(1), feature(1)]},
        ]
        with self.assertRaisesRegex(RuntimeError, "duplicate feature IDs"):
            fetch_nationwide_features()
        self.assertEqual(get_json.call_count, 2)

    @patch("scripts.monitor_national.get_json")
    def test_source_inventory_change_during_scan_fails_closed(self, get_json):
        get_json.side_effect = [
            {"objectIds": [1]},
            {"features": [feature(1)]},
            {"objectIds": [1, 2]},
        ]
        with self.assertRaisesRegex(RuntimeError, "inventory changed during the scan"):
            fetch_nationwide_features()
        self.assertEqual(get_json.call_count, 3)

    @patch("scripts.monitor_national.get_json")
    def test_duplicate_ids_in_initial_inventory_fail_closed(self, get_json):
        get_json.return_value = {"objectIds": [1, 1]}
        with self.assertRaisesRegex(RuntimeError, "duplicate object IDs"):
            fetch_nationwide_features()
        self.assertEqual(get_json.call_count, 1)

    @patch("scripts.monitor_national.get_json")
    def test_unexpected_feature_id_fails_closed(self, get_json):
        get_json.side_effect = [
            {"objectIds": [1]},
            {"features": [feature(1), feature(2)]},
        ]
        with self.assertRaisesRegex(RuntimeError, "outside the discovered inventory"):
            fetch_nationwide_features()
        self.assertEqual(get_json.call_count, 2)


if __name__ == "__main__":
    unittest.main()
