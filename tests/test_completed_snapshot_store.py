import gzip
import json
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from scripts.completed_snapshot_store import compare_completed_latest, read_completed_archives, write_completed_archive
from scripts import snapshot_completed


def feature(oid, status="A", x=0):
    return {
        "type": "Feature",
        "id": str(oid),
        "properties": {"OBJECTID": oid, "ArendeStatus": status},
        "geometry": {"type": "Polygon", "coordinates": [[
            [x, 63.7], [x + 0.01, 63.7], [x + 0.01, 63.71],
            [x, 63.71], [x, 63.7]
        ]]},
    }


def collection(checked_at, features, scope="scope-A"):
    return {
        "type": "FeatureCollection",
        "name": "test",
        "checked_at": checked_at,
        "source": "https://example.test/layer",
        "query_scope_sha256": scope,
        "query_scope": {"radius_m": 10000},
        "features": features,
    }


class CompletedSnapshotStoreTests(unittest.TestCase):
    def test_latest_comparison_scope_change_suppresses_new_and_missing_ids(self):
        previous = {
            "query_scope_sha256": "scope-A",
            "features_by_id": {
                "old-1": {"geometry_sha256": "geom-1"},
                "old-2": {"geometry_sha256": "geom-2"},
            },
        }
        current = {"new-1": {"geometry_sha256": "geom-3"}}
        result = compare_completed_latest(previous, current, "scope-B")
        self.assertTrue(result["baseline"])
        self.assertFalse(result["comparable"])
        self.assertEqual(result["comparison_status"], "scope_changed")
        self.assertEqual(result["new_ids"], [])
        self.assertEqual(result["missing_ids"], [])
        self.assertEqual(result["changed_geometry_ids"], [])

    def test_latest_comparison_same_scope_reports_real_id_differences(self):
        previous = {
            "query_scope_sha256": "scope-A",
            "features_by_id": {
                "1": {"geometry_sha256": "old"},
                "2": {"geometry_sha256": "same"},
            },
        }
        current = {
            "1": {"geometry_sha256": "new"},
            "3": {"geometry_sha256": "added"},
        }
        result = compare_completed_latest(previous, current, "scope-A")
        self.assertFalse(result["baseline"])
        self.assertTrue(result["comparable"])
        self.assertEqual(result["comparison_status"], "comparable")
        self.assertEqual(result["new_ids"], ["3"])
        self.assertEqual(result["missing_ids"], ["2"])
        self.assertEqual(result["changed_geometry_ids"], ["1"])

    def test_latest_comparison_suppresses_identical_records_with_renumbered_objectids(self):
        previous = {
            "query_scope_sha256": "scope-A",
            "features_by_id": {
                "101": {
                    "properties": {"OBJECTID": 101, "Avvdatum": 1735689600000, "Arealha": 1.2},
                    "geometry_sha256": "same-geometry",
                },
            },
        }
        current = {
            "201": {
                "properties": {"OBJECTID": 201, "Avvdatum": 1735689600000, "Arealha": 1.2},
                "geometry_sha256": "same-geometry",
            },
        }
        result = compare_completed_latest(previous, current, "scope-A")
        self.assertEqual(result["new_ids"], [])
        self.assertEqual(result["missing_ids"], [])
        self.assertEqual(
            result["rekeyed_ids"],
            [{"previous_id": "101", "current_id": "201"}],
        )

    def test_latest_comparison_reports_real_content_change_after_id_renumbering(self):
        previous = {
            "query_scope_sha256": "scope-A",
            "features_by_id": {
                "101": {
                    "properties": {"OBJECTID": 101, "Avvdatum": 1735689600000, "Arealha": 1.2},
                    "geometry_sha256": "old-geometry",
                },
            },
        }
        current = {
            "201": {
                "properties": {"OBJECTID": 201, "Avvdatum": 1735689600000, "Arealha": 1.8},
                "geometry_sha256": "new-geometry",
            },
        }
        result = compare_completed_latest(previous, current, "scope-A")
        self.assertEqual(result["new_ids"], ["201"])
        self.assertEqual(result["missing_ids"], ["101"])
        self.assertEqual(result["rekeyed_ids"], [])

    def test_latest_comparison_unknown_scope_suppresses_differences(self):
        previous = {"features_by_id": {"old": {"geometry_sha256": "old"}}}
        result = compare_completed_latest(
            previous,
            {"new": {"geometry_sha256": "new"}},
            "scope-A",
        )
        self.assertTrue(result["baseline"])
        self.assertEqual(result["comparison_status"], "scope_unknown")
        self.assertEqual(result["new_ids"], [])
        self.assertEqual(result["missing_ids"], [])

    def test_latest_comparison_missing_feature_map_is_unavailable(self):
        previous = {"query_scope_sha256": "scope-A"}
        result = compare_completed_latest(previous, {"new": {}}, "scope-A")
        self.assertTrue(result["baseline"])
        self.assertEqual(result["comparison_status"], "previous_snapshot_incomplete")
        self.assertEqual(result["new_ids"], [])
        self.assertEqual(result["missing_ids"], [])

    def test_snapshot_completed_main_writes_scope_baseline_without_name_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            snapshots_dir = data_dir / "snapshots"
            data_dir.mkdir()
            feature_row = feature(99)
            payload = {"type": "FeatureCollection", "features": [feature_row]}
            archive_result = {
                "filename": "completed_test.geojson.gz",
                "format": "full",
                "archive_bytes": 100,
                "full_compressed_bytes": 100,
                "estimated_savings_pct": 0.0,
                "added": 1,
                "updated": 0,
                "removed": 0,
                "geometry_omitted": 0,
            }
            with (
                patch.object(snapshot_completed, "ROOT", root),
                patch.object(snapshot_completed, "DATA", data_dir),
                patch.object(snapshot_completed, "SNAPSHOTS", snapshots_dir),
                patch.object(snapshot_completed, "fetch", return_value=(payload, "https://example.test/query")),
                patch.object(snapshot_completed, "read_completed_archives", return_value=[]),
                patch.object(snapshot_completed, "write_completed_archive", return_value=archive_result),
            ):
                output = StringIO()
                with redirect_stdout(output):
                    snapshot_completed.main()

            run_result = json.loads(output.getvalue())
            latest = json.loads((data_dir / "completed_latest.json").read_text(encoding="utf-8"))
            self.assertEqual(run_result["comparison_status"], "baseline")
            self.assertTrue(run_result["baseline"])
            self.assertEqual(run_result["new_ids"], 0)
            self.assertEqual(run_result["missing_ids"], 0)
            self.assertEqual(latest["comparison_status"], "baseline")
            self.assertEqual(latest["new_ids"], [])
            self.assertEqual(latest["missing_ids"], [])

    def test_round_trip_add_update_remove_and_geometry_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            first_result = write_completed_archive(first, directory)
            self.assertEqual(first_result["format"], "full")

            second = collection(
                "2026-01-02T05:00:00Z",
                [feature(1, status="B"), feature(3, x=0.02)],
            )
            result = write_completed_archive(
                second, directory,
                previous_collection=first, previous_filename=first_result["filename"],
                prefer_delta=True,
            )
            self.assertEqual(result["format"], "delta")
            self.assertEqual(result["added"], 1)
            self.assertEqual(result["updated"], 1)
            self.assertEqual(result["removed"], 1)
            self.assertEqual(result["geometry_omitted"], 1)

            raw_path = directory / result["filename"]
            with gzip.open(raw_path, "rt", encoding="utf-8") as handle:
                raw = json.load(handle)
            self.assertIn("1", raw["feature_delta"]["geometry_unchanged"])
            self.assertNotIn("geometry", raw["feature_delta"]["features"]["1"])

            rows = read_completed_archives(directory)
            self.assertEqual(len(rows), 2)
            reconstructed = rows[-1][1]
            by_id = {item["id"]: item for item in reconstructed["features"]}
            self.assertEqual(set(by_id), {"1", "3"})
            self.assertEqual(by_id["1"]["properties"]["ArendeStatus"], "B")
            self.assertEqual(by_id["1"]["geometry"], feature(1)["geometry"])


    def test_streamed_transitions_only_yield_added_and_updated_features(self):
        from scripts.completed_snapshot_store import iter_completed_archive_transitions

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            first_result = write_completed_archive(first, directory)
            second = collection(
                "2026-01-02T05:00:00Z",
                [feature(1, status="B"), feature(3, x=0.02)],
            )
            second_result = write_completed_archive(
                second, directory,
                previous_collection=first, previous_filename=first_result["filename"],
                prefer_delta=True,
            )
            transitions = list(iter_completed_archive_transitions(directory))
            self.assertEqual(len(transitions), 2)
            self.assertFalse(transitions[0]["comparable"])  # first archive is baseline
            transition = transitions[1]
            self.assertTrue(transition["comparable"])
            self.assertEqual(transition["before_snapshot"], first_result["filename"])
            self.assertEqual(transition["after_snapshot"], second_result["filename"])
            self.assertEqual(set(transition["after_features"]), {"1", "3"})
            self.assertEqual(set(transition["before_features"]), {"1"})
            self.assertEqual(
                transition["after_features"]["1"]["geometry"],
                feature(1)["geometry"],
            )

    def test_latest_archive_stream_reconstructs_delta_chain(self):
        from scripts.completed_snapshot_store import read_latest_completed_archive

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            first_result = write_completed_archive(first, directory)
            second = collection(
                "2026-01-02T05:00:00Z",
                [feature(1, status="B"), feature(3, x=0.02)],
            )
            second_result = write_completed_archive(
                second, directory,
                previous_collection=first, previous_filename=first_result["filename"],
                prefer_delta=True,
            )
            latest = read_latest_completed_archive(directory)
            self.assertEqual(latest[0], second_result["filename"])
            by_id = {item["id"]: item for item in latest[1]["features"]}
            self.assertEqual(set(by_id), {"1", "3"})
            self.assertEqual(by_id["1"]["properties"]["ArendeStatus"], "B")

    def test_streamed_transitions_follow_declared_base_not_previous_filename(self):
        from scripts.completed_snapshot_store import iter_completed_archive_transitions

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1)], "scope-A")
            first_result = write_completed_archive(first, directory)

            # A later full archive is a separate checkpoint. The following delta
            # explicitly references the earlier checkpoint, not the preceding file.
            unrelated = collection("2026-01-02T05:00:00Z", [feature(9)], "scope-A")
            write_completed_archive(unrelated, directory)

            target = collection("2026-01-03T05:00:00Z", [feature(1, status="B")], "scope-A")
            delta = write_completed_archive(
                target, directory,
                previous_collection=first, previous_filename=first_result["filename"],
                prefer_delta=True,
            )
            transitions = list(iter_completed_archive_transitions(directory))
            match = next(item for item in transitions if item["after_snapshot"] == delta["filename"])
            self.assertTrue(match["comparable"])
            self.assertEqual(match["before_snapshot"], first_result["filename"])
            self.assertEqual(set(match["before_features"]), {"1"})
            self.assertEqual(set(match["after_features"]), {"1"})
            self.assertEqual(match["after_features"]["1"]["properties"]["ArendeStatus"], "B")

            from scripts.completed_snapshot_store import read_latest_completed_archive
            latest = read_latest_completed_archive(directory)
            self.assertEqual(latest[0], delta["filename"])
            by_id = {item["id"]: item for item in latest[1]["features"]}
            self.assertEqual(set(by_id), {"1"})
            self.assertEqual(by_id["1"]["properties"]["ArendeStatus"], "B")

    def test_latest_archive_reconstructs_only_selected_delta_chain(self):
        from scripts.completed_snapshot_store import read_latest_completed_archive

        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1), feature(2)])
            first_result = write_completed_archive(first, directory)
            second = collection("2026-01-02T05:00:00Z", [feature(1, status="B"), feature(3, x=0.02)])
            second_result = write_completed_archive(
                second, directory,
                previous_collection=first, previous_filename=first_result["filename"],
                prefer_delta=True,
            )
            # An unrelated broken delta after a valid snapshot must not force a
            # reconstruction attempt for every earlier archive or hide the valid
            # latest chain. The base chain of second_result remains authoritative.
            broken = {
                "snapshot_format": "completed-feature-delta-v1",
                "checked_at": "2026-01-03T05:00:00Z",
                "query_scope_sha256": "scope-A",
                "base_snapshot": "missing-base.geojson.gz",
                "feature_delta": {"added": [], "updated": [], "removed": [], "features": {}},
            }
            with gzip.open(directory / "completed_20260103T050000Z.geojson.gz", "wt", encoding="utf-8") as handle:
                json.dump(broken, handle)

            # A second broken late candidate must also fall back to the
            # newest reconstructable archive rather than hide the valid chain.
            broken_again = dict(broken)
            broken_again["checked_at"] = "2026-01-04T05:00:00Z"
            with gzip.open(directory / "completed_20260104T050000Z.geojson.gz", "wt", encoding="utf-8") as handle:
                json.dump(broken_again, handle)

            latest = read_latest_completed_archive(directory)
            self.assertEqual(latest[0], second_result["filename"])
            self.assertEqual({row["id"] for row in latest[1]["features"]}, {"1", "3"})

    def test_scope_change_starts_full_checkpoint_without_removals(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1), feature(2)], "scope-A")
            write_completed_archive(first, directory)
            changed_scope = collection("2026-01-02T05:00:00Z", [feature(3)], "scope-B")
            result = write_completed_archive(changed_scope, directory, previous_collection=None, previous_filename=None)
            self.assertEqual(result["format"], "full")
            self.assertEqual(result["removed"], 0)
            latest = read_completed_archives(directory)[-1][1]
            self.assertEqual(latest["query_scope_sha256"], "scope-B")
            self.assertEqual({item["id"] for item in latest["features"]}, {"3"})

    def test_same_scope_delta_still_records_real_removed_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1), feature(2)], "scope-A")
            first_result = write_completed_archive(first, directory)
            second = collection("2026-01-02T05:00:00Z", [feature(1)], "scope-A")
            result = write_completed_archive(second, directory, previous_collection=first, previous_filename=first_result["filename"], prefer_delta=True)
            self.assertEqual(result["format"], "delta")
            self.assertEqual(result["removed"], 1)
            latest = read_completed_archives(directory)[-1][1]
            self.assertEqual({item["id"] for item in latest["features"]}, {"1"})

    def test_scope_change_forces_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1)], "scope-A")
            first_result = write_completed_archive(first, directory)
            second = collection("2026-01-02T05:00:00Z", [feature(2)], "scope-B")
            result = write_completed_archive(
                second, directory,
                previous_collection=first, previous_filename=first_result["filename"],
                prefer_delta=True,
            )
            self.assertEqual(result["format"], "full")
            rows = read_completed_archives(directory)
            self.assertEqual(rows[-1][1]["features"][0]["id"], "2")

    def test_delta_with_missing_or_wrong_scope_base_is_not_reconstructed(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = collection("2026-01-01T05:00:00Z", [feature(1)], "scope-A")
            first_result = write_completed_archive(first, directory)
            second = collection("2026-01-02T05:00:00Z", [feature(1, status="B")], "scope-A")
            second_result = write_completed_archive(
                second, directory,
                previous_collection=first, previous_filename=first_result["filename"],
                prefer_delta=True,
            )
            # If the declared base goes missing, the delta must be skipped.
            (directory / first_result["filename"]).unlink()
            self.assertEqual(read_completed_archives(directory), [])


if __name__ == "__main__":
    unittest.main()
