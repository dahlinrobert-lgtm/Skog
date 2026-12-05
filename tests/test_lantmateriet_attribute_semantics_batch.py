"""Synthetic tests for the manifest-verified attribute audit batch."""
import csv
import hashlib
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.audit_lantmateriet_attribute_semantics_batch import audit_batch


LAYERS = (
    "registerenhetsomradesyta",
    "registerenhetsomradespunkt",
    "registerenhetsomradeslinje",
)
COLUMNS = """
fid INTEGER PRIMARY KEY,
objektidentitet TEXT,
registerenhetsreferens TEXT,
objekttyp TEXT,
etikett TEXT,
kommunkod TEXT,
kommunnamn TEXT,
trakt TEXT,
block TEXT,
enhet INTEGER,
omradesnummer INTEGER
"""


class AttributeSemanticsBatchTests(unittest.TestCase):
    def _package(self, folder: Path, code: str, reference: str = "ref-1") -> tuple[Path, Path]:
        gpkg = folder / f"fastighetsindelning_kn{code}.gpkg"
        connection = sqlite3.connect(gpkg)
        for layer in LAYERS:
            extra = ", samjelittera TEXT" if layer == "registerenhetsomradesyta" else ""
            connection.execute(f'CREATE TABLE "{layer}" ({COLUMNS}{extra})')
        connection.execute("""
            INSERT INTO registerenhetsomradesyta
            VALUES (1, 'area-1', ?, 'fastighetsområde', '1:1', '2580',
                    'LULEÅ', 'TEST', '1', 1, 1, NULL)
        """, (reference,))
        connection.execute("""
            INSERT INTO registerenhetsomradespunkt
            VALUES (1, 'point-1', ?, 'fastighetsområde', '(1:1)', '2580',
                    'LULEÅ', 'TEST', '1', 1, 1)
        """, (reference,))
        connection.execute("""
            INSERT INTO registerenhetsomradeslinje
            VALUES (1, 'line-1', ?, 'samfällighetsområde', 's:1>1', '2580',
                    'LULEÅ', 'TEST', 'S', 1, 1)
        """, (reference,))
        connection.execute("""
            CREATE TABLE outrettomradesinformation (
                fid INTEGER PRIMARY KEY, omradesreferens TEXT, lanskod TEXT,
                kommunkod TEXT, trakt TEXT, lopnummer INTEGER, typ TEXT,
                registerenhetsomradesytaid INTEGER
            )
        """)
        connection.commit()
        connection.close()

        archive = folder / f"fastighetsindelning_kn{code}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
            zipped.write(gpkg, gpkg.name)
        return archive, gpkg

    def _manifest(self, folder: Path, archive: Path, code: str, sha_override: str | None = None):
        digest = hashlib.sha256(archive.read_bytes()).hexdigest().upper()
        with (folder / "download_manifest.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=["KommunKod", "Status", "ActualBytes", "SHA256"],
                delimiter=";",
            )
            writer.writeheader()
            writer.writerow({
                "KommunKod": code,
                "Status": "downloaded",
                "ActualBytes": archive.stat().st_size,
                "SHA256": sha_override or digest,
            })
        return folder / "download_manifest.csv"

    def test_batch_verifies_manifest_and_summarizes_cross_layer_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            archive, _ = self._package(folder, "2580")
            manifest = self._manifest(folder, archive, "2580")

            report = audit_batch(manifest, folder, ["2580"])

            self.assertEqual(report["status"], "complete")
            self.assertEqual(report["package_count"], 1)
            self.assertEqual(report["total_features"], 3)
            self.assertEqual(report["register_references_unique_across_packages"], 1)
            self.assertEqual(report["base_component_keys_with_multiple_register_references"], 0)
            self.assertEqual(report["objectidentities_repeated_across_packages_same_layer"], 0)
            self.assertEqual(report["outrett_relation_totals"]["rows"], 0)

    def test_manifest_hash_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            archive, _ = self._package(folder, "2580")
            manifest = self._manifest(folder, archive, "2580", "0" * 64)

            with self.assertRaisesRegex(ValueError, "SHA-256"):
                audit_batch(manifest, folder, ["2580"])


if __name__ == "__main__":
    unittest.main()
