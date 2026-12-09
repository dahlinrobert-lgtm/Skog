import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.prepare_national_harvest_event_pilot import prepare_events


class PrepareNationalHarvestEventsTests(unittest.TestCase):
    def test_rejects_municipality_outside_bounded_pilot(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                prepare_events(temp, municipalities=("2580", "0180"))

    def test_rejects_duplicate_or_empty_municipality_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                prepare_events(temp, municipalities=())
            with self.assertRaises(ValueError):
                prepare_events(temp, municipalities=("2580", "2580"))

    def test_requires_complete_archive_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch(
                "scripts.prepare_national_harvest_event_pilot.audit_archive",
                return_value={"status": "failed", "manifest_integrity": {"status": "failed"}},
            ):
                with self.assertRaises(RuntimeError):
                    prepare_events(temp)

    def test_selects_only_two_municipalities_and_allowlisted_properties(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "snapshots").mkdir()
            (root / "latest-manifest.json").write_text(json.dumps({
                "snapshot_id": "test-head",
                "captured_at_utc": "2026-12-02T18:07:27Z",
                "archive_snapshot": {"path": "data/national/snapshots/head.json.gz"},
                "latest_complete_state": {"canonical_sha256": "abc"},
            }), encoding="utf-8")
            features = [
                {"id": "1", "properties": {"Kommunnr": 2580, "Beteckn": "A", "Avvdatum": "2024-06-01", "secret": "drop"},
                 "geometry": {"type": "Polygon", "coordinates": []}},
                {"id": "2", "properties": {"Kommunnr": "2582", "Beteckn": "B"},
                 "geometry": {"type": "MultiPolygon", "coordinates": []}},
                {"id": "3", "properties": {"Kommunnr": 2480, "Beteckn": "C"},
                 "geometry": {"type": "Polygon", "coordinates": []}},
            ]
            state = {"cutting_notifications": {"features": features}}
            with patch(
                "scripts.prepare_national_harvest_event_pilot.audit_archive",
                return_value={"status": "ok", "manifest_integrity": {"status": "ok"},
                              "latest_state_sha256": "abc", "feature_count_latest": 3},
            ), patch(
                "scripts.prepare_national_harvest_event_pilot.read_archive_rows",
                return_value=[("head.json.gz", state)],
            ):
                result = prepare_events(root)
            self.assertEqual(result["selected_polygon_counts"], {"2580": 1, "2582": 1})
            self.assertEqual(result["event_count"], 2)
            self.assertNotIn("secret", result["geojson"]["features"][0]["properties"])
            self.assertEqual(result["geojson"]["features"][0]["properties"]["Avvdatum"], "2024-06-01")
            self.assertFalse(result["archive_modified"])
            self.assertEqual(result["azure_writes"], 0)

    def test_fails_closed_when_one_municipality_has_no_polygon(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "snapshots").mkdir()
            (root / "latest-manifest.json").write_text(json.dumps({
                "archive_snapshot": {"path": "data/national/snapshots/head.json.gz"},
                "latest_complete_state": {"canonical_sha256": "abc"},
            }), encoding="utf-8")
            state = {"cutting_notifications": {"features": [
                {"id": "1", "properties": {"Kommunnr": 2580},
                 "geometry": {"type": "Polygon", "coordinates": []}},
            ]}}
            with patch(
                "scripts.prepare_national_harvest_event_pilot.audit_archive",
                return_value={"status": "ok", "manifest_integrity": {"status": "ok"},
                              "latest_state_sha256": "abc", "feature_count_latest": 1},
            ), patch(
                "scripts.prepare_national_harvest_event_pilot.read_archive_rows",
                return_value=[("head.json.gz", state)],
            ):
                with self.assertRaises(RuntimeError):
                    prepare_events(root)


if __name__ == "__main__":
    unittest.main()
