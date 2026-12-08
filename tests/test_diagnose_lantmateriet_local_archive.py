from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.diagnose_lantmateriet_local_archive import run_diagnostic, summarize_records
from scripts.match_forest_events_to_cadastral_areas import ParcelArchiveReadError
from shapely.geometry import Polygon


class LocalCadastreArchiveDiagnosticTests(unittest.TestCase):
    def test_summary_reports_geometry_and_semantic_counts_without_identifiers(self):
        geometry = Polygon([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])
        summary = summarize_records([{
            "geometry": geometry,
            "objekttyp": "fastighetsområde",
            "exclusion_class": None,
            "is_outrett": False,
            "registerenhetsreferens": "private-reference",
        }])
        self.assertEqual(summary["feature_count"], 1)
        self.assertEqual(summary["geometry_types"], {"Polygon": 1})
        self.assertEqual(summary["invalid_geometry_count"], 0)
        self.assertEqual(summary["semantic_class_counts"], {"eligible": 1})
        self.assertNotIn("private-reference", str(summary))

    def test_successful_diagnostic_checks_source_hash_and_declares_read_only_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "existing.zip"
            archive.write_bytes(b"unchanged archive bytes")
            with (
                patch("scripts.diagnose_lantmateriet_local_archive.validate_archive",
                      return_value={"status": "complete", "schema_version": "v1",
                                    "layer_count": 7, "total_layer_rows": 10,
                                    "sqlite_integrity": "ok", "outrett_relation": {}}),
                patch("scripts.diagnose_lantmateriet_local_archive.read_parcels_from_archive",
                      return_value=[]),
            ):
                result = run_diagnostic(archive, "2580")
            self.assertEqual(result["status"], "complete")
            self.assertTrue(result["archive"]["unchanged_after_run"])
            self.assertEqual(result["execution_boundary"]["network_requests"], 0)
            self.assertFalse(result["execution_boundary"]["spatial_matching_performed"])

    def test_reader_failure_reports_subphase_and_verifies_original_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "existing.zip"
            archive.write_bytes(b"unchanged archive bytes")
            with (
                patch("scripts.diagnose_lantmateriet_local_archive.validate_archive",
                      return_value={"status": "complete"}),
                patch("scripts.diagnose_lantmateriet_local_archive.read_parcels_from_archive",
                      side_effect=ParcelArchiveReadError("decode_area_geometry",
                                                         RuntimeError("private detail"))),
            ):
                result = run_diagnostic(archive, "2580")
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["phase"], "decode_area_geometry")
            self.assertEqual(result["error_type"], "RuntimeError")
            self.assertTrue(result["archive"]["unchanged_after_run"])
            self.assertNotIn("private detail", str(result))

    def test_invalid_municipality_code_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "existing.zip"
            archive.write_bytes(b"bytes")
            with self.assertRaisesRegex(ValueError, "four digits"):
                run_diagnostic(archive, "25")


if __name__ == "__main__":
    unittest.main()
