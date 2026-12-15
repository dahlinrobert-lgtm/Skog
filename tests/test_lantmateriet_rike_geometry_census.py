"""Offline synthetic geometry-header regression tests; never fetch real datasets."""
import io
import sqlite3
import zipfile
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_rike_geometry_census import audit_headers
from scripts.validate_lantmateriet_rike_zip import inspect_archive


def make_zip(members):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, contents in members:
            zf.writestr(name, contents)
    return out.getvalue()


def blob(*, srs=3006, wkb_type=6, flags=1):
    # Synthetic empty multipolygon; tests only the outer framing, not topology.
    return b"GP" + bytes([0, flags]) + struct.pack("<i", srs) + b"\x01" + struct.pack("<I", wkb_type) + struct.pack("<I", 0)


def fixture(path: Path, *, bad=None):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT)")
        db.execute("CREATE TABLE gpkg_contents (table_name TEXT, data_type TEXT, srs_id INTEGER)")
        db.execute("CREATE TABLE gpkg_geometry_columns (table_name TEXT,column_name TEXT,geometry_type_name TEXT,srs_id INTEGER)")
        for table in ("kommun", "lan", "rike"):
            db.execute(f'CREATE TABLE "{table}" (fid INTEGER PRIMARY KEY, geometri BLOB)')
            db.execute("INSERT INTO gpkg_contents VALUES (?, 'features', 3006)", (table,))
            db.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geometri', 'MULTIPOLYGON', 3006)", (table,))
            value = bad if table == "rike" and bad is not None else blob()
            db.execute(f'INSERT INTO "{table}" (geometri) VALUES (?)', (value,))


class HeaderCensusTests(unittest.TestCase):
    def with_fixture(self, callback, *, bad=None):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fixture.gpkg"
            fixture(path, bad=bad)
            return callback(path)

    def test_three_layers_are_counted_without_geometry_claim(self):
        report = self.with_fixture(audit_headers)
        self.assertEqual(report["status"], "complete_header_census")
        self.assertEqual(report["total_features"], 3)
        self.assertEqual([x["table_name"] for x in report["layers"]], ["kommun", "lan", "rike"])
        self.assertTrue(all(x["feature_count"] == 1 for x in report["layers"]))
        self.assertFalse(report["geometry_validity_checked"])
        self.assertFalse(report["land_boundary_verified"])

    def test_changed_srs_is_reported_as_anomaly(self):
        report = self.with_fixture(audit_headers, bad=blob(srs=4326))
        self.assertEqual(report["structural_anomaly_count"], 1)
        self.assertEqual(report["layers"][-1]["srs_mismatch"], 1)
        self.assertEqual(report["status"], "structural_anomalies")

    def test_wrong_wkb_type_is_reported(self):
        report = self.with_fixture(audit_headers, bad=blob(wkb_type=3))
        self.assertEqual(report["layers"][-1]["type_mismatch"], 1)

    def test_empty_geometry_flag_is_reviewed(self):
        report = self.with_fixture(audit_headers, bad=blob(flags=0x11))
        self.assertEqual(report["layers"][-1]["empty_flag"], 1)
        self.assertEqual(report["status"], "structural_anomalies")

    def test_truncated_header_is_reported(self):
        report = self.with_fixture(audit_headers, bad=b"GP")
        self.assertEqual(report["layers"][-1]["invalid_binary"], 1)

    def test_unknown_layer_fails_closed(self):
        def check(path):
            with sqlite3.connect(path) as db:
                db.execute("UPDATE gpkg_geometry_columns SET table_name='unreviewed' WHERE table_name='rike'")
            with self.assertRaisesRegex(ValueError, "layer set"):
                audit_headers(path)
        self.with_fixture(check)

    def test_missing_opt_in_preserves_existing_validator_result(self):
        def check(path):
            data = make_zip([("sample.gpkg", path.read_bytes())])
            with tempfile.TemporaryDirectory() as temp:
                zip_path = Path(temp) / "candidate.zip"
                zip_path.write_bytes(data)
                with patch("scripts.lantmateriet_rike_geometry_census.audit_headers", side_effect=AssertionError("unexpected census")):
                    report = inspect_archive(zip_path, expected_bytes=len(data))
                self.assertNotIn("geometry_census", report)
                report = inspect_archive(zip_path, expected_bytes=len(data), geometry_census=True)
                self.assertEqual(report["geometry_census"]["total_features"], 3)
        self.with_fixture(check)

    def test_null_geometry_is_not_mistaken_for_valid(self):
        def check(path):
            with sqlite3.connect(path) as db:
                db.execute("UPDATE rike SET geometri=NULL")
            report = audit_headers(path)
            self.assertEqual(report["layers"][-1]["null_geometry"], 1)
            self.assertEqual(report["status"], "structural_anomalies")
        self.with_fixture(check)


if __name__ == "__main__":
    unittest.main()
