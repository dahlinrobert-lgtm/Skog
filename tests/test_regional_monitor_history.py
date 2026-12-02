#!/usr/bin/env python3
"""Regression tests for cumulative, immutable regional monitor history."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.completed_snapshot_store import read_completed_archives, write_completed_archive
from scripts.notification_history import build_history
from scripts.regional_monitor_history import append, restore
from scripts.snapshot_store import read_snapshot_rows


def planned_snapshot(stamp, features):
    value = {
        "checked_at": stamp,
        "area": {"latitude": 63.7, "longitude": 19.6, "radius_km": 10},
        "cutting_notifications": {
            "status": "ok",
            "url": "https://example.test/query?where=1%3D1",
            "features": features,
        },
    }
    return value


def feature(identifier):
    return {
        "type": "Feature",
        "id": identifier,
        "properties": {"OBJECTID": identifier, "Beteckn": f"case-{identifier}"},
        "geometry": {"type": "Point", "coordinates": [19.6, 63.7]},
    }


class RegionalMonitorHistoryTests(unittest.TestCase):
    def test_run_a_then_run_b_while_pr_is_open_preserves_both_chains(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            history = root / "history"
            run_a = root / "run-a"
            run_b = root / "run-b"
            run_a.mkdir()
            run_b.mkdir()

            # Run A creates the first full planned snapshot and completed checkpoint.
            (run_a / "20261202T010000Z.json").write_text(
                json.dumps(planned_snapshot("2026-12-02T01:00:00Z", [feature("A")])),
                encoding="utf-8",
            )
            completed_a = {
                "type": "FeatureCollection",
                "checked_at": "2026-12-02T01:00:00Z",
                "query_scope_sha256": "same-scope",
                "features": [feature("A")],
            }
            write_completed_archive(completed_a, run_a)

            first = append(run_a, history)
            self.assertEqual(first["copied"], 2)

            # A second Actions run restores history while the snapshot PR is still open.
            restored = restore(history, run_b)
            self.assertEqual(restored["copied"], 2)
            self.assertEqual(len(read_snapshot_rows(run_b)), 1)
            self.assertEqual(len(read_completed_archives(run_b)), 1)

            # Run B adds a new immutable planned snapshot and a completed delta.
            (run_b / "20261202T020000Z.json").write_text(
                json.dumps(planned_snapshot("2026-12-02T02:00:00Z", [feature("A"), feature("B")])),
                encoding="utf-8",
            )
            completed_b = {
                "type": "FeatureCollection",
                "checked_at": "2026-12-02T02:00:00Z",
                "query_scope_sha256": "same-scope",
                "features": [feature("A"), feature("B")],
            }
            write_completed_archive(
                completed_b, run_b, previous_collection=completed_a,
                previous_filename="completed_20261202T010000Z.geojson.gz",
                prefer_delta=True,
            )

            second = append(run_b, history)
            self.assertEqual(second["copied"], 2)
            self.assertEqual(
                {p.name for p in history.glob("*.json")},
                {"20261202T010000Z.json", "20261202T020000Z.json"},
            )
            self.assertEqual(len(read_snapshot_rows(history)), 2)
            completed_rows = read_completed_archives(history)
            self.assertEqual(len(completed_rows), 2)
            self.assertEqual(
                {item.get("id") for item in completed_rows[-1][1]["features"]},
                {"A", "B"},
            )

            # Notification history is reproducible from the cumulative saved snapshots.
            rebuilt, events = build_history(read_snapshot_rows(history))
            self.assertEqual(rebuilt["case_count"], 2)
            self.assertEqual(set(rebuilt["cases"]), {"A", "B"})
            self.assertTrue(any(event["notification_id"] == "B" for event in events))

            # Repeating the append is a no-op, not an overwrite or duplicate.
            repeated = append(run_b, history)
            self.assertEqual(repeated["copied"], 0)
            self.assertGreaterEqual(repeated["unchanged"], 4)

    def test_conflicting_existing_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, target = root / "source", root / "target"
            source.mkdir()
            target.mkdir()
            (source / "same.json").write_text(
                json.dumps(planned_snapshot("2026-12-02T01:00:00Z", [feature("A")])),
                encoding="utf-8",
            )
            (target / "same.json").write_text(
                json.dumps(planned_snapshot("2026-12-02T01:00:00Z", [feature("B")])),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(RuntimeError, "Immutable snapshot conflict"):
                append(source, target)


if __name__ == "__main__":
    unittest.main()
