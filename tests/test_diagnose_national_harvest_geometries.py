import json
import tempfile
import unittest
from pathlib import Path

from scripts.diagnose_national_harvest_geometries import diagnose


class NationalHarvestGeometryDiagnosticsTests(unittest.TestCase):
    def test_invalid_geometry_report_is_aggregate_and_does_not_leak_source_data(self):
        payload = {"cutting_notifications": {"features": [
            {"id": "secret-source-id", "properties": {"OBJECTID": 42, "Private": "secret"},
             "geometry": {"type": "Polygon", "coordinates": [[[0,0],[1,1],[1,0],[0,1],[0,0]]]}}
        ]}}
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.json"
            source.write_text(json.dumps(payload), encoding="utf-8")
            report = diagnose(source, expected_records=1, expected_hash="", expected_invalid=1)
            serialized = json.dumps(report)
        self.assertEqual(report["invalid_geometry_count"], 1)
        self.assertFalse(report["make_valid_applied"])
        self.assertFalse(report["raw_source_ids_in_report"])
        self.assertNotIn("secret-source-id", serialized)
        self.assertNotIn("secret", serialized)
        self.assertNotIn("[", report["invalid_geometries"][0]["reason_category"])

    def test_hash_mismatch_fails_closed(self):
        payload = {"cutting_notifications": {"features": []}}
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.json"
            source.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                diagnose(source, expected_records=0, expected_hash="0" * 64,
                         expected_invalid=0)


if __name__ == "__main__":
    unittest.main()
