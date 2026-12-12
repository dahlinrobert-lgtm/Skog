import json
import tempfile
import unittest
from pathlib import Path

from shapely.geometry import Polygon
from scripts.study_national_harvest_geometry_normalization import study


class GeometryNormalizationStudyTests(unittest.TestCase):
    def _fixture(self):
        invalid = Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)])
        valid = Polygon([(10, 10), (11, 10), (11, 11), (10, 11), (10, 10)])
        return {"cutting_notifications": {"features": [
            {"id": "private-id", "properties": {"Secret": "private-attribute"}, "geometry": invalid.__geo_interface__},
            {"id": "valid-id", "properties": {}, "geometry": valid.__geo_interface__},
        ]}}

    def test_temporary_make_valid_is_aggregate_and_source_stays_unchanged(self):
        original = json.dumps(self._fixture())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.json"
            path.write_text(original, encoding="utf-8")
            report = study(path, expected_records=2, expected_hash="", expected_invalid=1)
            self.assertEqual(path.read_text(encoding="utf-8"), original)
        self.assertEqual(report["normalization"]["geometry_type_changed_count"], 1)
        self.assertTrue(report["normalization"]["applied_in_memory_only"])
        self.assertFalse(report["source_features_modified"])
        self.assertFalse(report["production_benchmark_unblocked"])
        serialized = json.dumps(report)
        self.assertNotIn("private-id", serialized)
        self.assertNotIn("private-attribute", serialized)
        self.assertNotIn("valid-id", serialized)

    def test_strtree_matches_normalized_full_scan_on_synthetic_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.json"
            path.write_text(json.dumps(self._fixture()), encoding="utf-8")
            report = study(path, expected_records=2, expected_hash="", expected_invalid=1)
        self.assertTrue(report["normalized_strtree_vs_full_scan"]["all_queries_match"])
        self.assertFalse(report["raw_vs_normalized_predicate_diagnostic"]["is_correctness_oracle"])

    def test_hash_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.json"
            path.write_text(json.dumps(self._fixture()), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                study(path, expected_records=2, expected_hash="0" * 64, expected_invalid=1)


    def test_all_three_observed_invalidity_classes_can_be_normalized_in_memory(self):
        from shapely.geometry import MultiPolygon

        self_intersection = Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)])
        nested_shells = MultiPolygon([
            Polygon([(10, 10), (14, 10), (14, 14), (10, 14), (10, 10)]),
            Polygon([(11, 11), (12, 11), (12, 12), (11, 12), (11, 11)]),
        ])
        hole_outside = Polygon(
            [(20, 20), (24, 20), (24, 24), (20, 24), (20, 20)],
            holes=[[(25, 25), (26, 25), (26, 26), (25, 26), (25, 25)]],
        )
        payload = {"cutting_notifications": {"features": [
            {"id": "a", "properties": {}, "geometry": g.__geo_interface__}
            for g in (self_intersection, nested_shells, hole_outside)
        ]}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.json"
            original = json.dumps(payload)
            path.write_text(original, encoding="utf-8")
            report = study(path, expected_records=3, expected_hash="", expected_invalid=3)
            self.assertEqual(path.read_text(encoding="utf-8"), original)

        self.assertEqual(report["normalization"]["invalid_reason_counts"], {
            "Hole lies outside shell": 1,
            "Nested shells": 1,
            "Self-intersection": 1,
        })
        self.assertEqual(report["normalization"]["geometry_type_changed_count"], 3)
        self.assertTrue(report["normalized_strtree_vs_full_scan"]["all_queries_match"])


if __name__ == "__main__":
    unittest.main()
