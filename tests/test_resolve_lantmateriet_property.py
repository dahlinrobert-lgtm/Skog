"""Synthetic tests for the manifest-verified read-only property resolver."""
import csv, hashlib, sqlite3, tempfile, unittest, zipfile
from pathlib import Path
from scripts.resolve_lantmateriet_property import (
    InvalidSelectionError, PackageIntegrityError, PackageUnavailableError,
    resolve_connection, resolve_batch, LAYERS,
)

COLUMNS = """fid INTEGER PRIMARY KEY, objektidentitet TEXT, registerenhetsreferens TEXT,
objekttyp TEXT, etikett TEXT, kommunkod TEXT, kommunnamn TEXT, trakt TEXT,
block TEXT, enhet INTEGER, omradesnummer INTEGER, samjelittera TEXT"""
KEY = {"kommunkod": "2580", "trakt": "TEST", "block": "1", "enhet": 7}


def make_connection():
    db = sqlite3.connect(":memory:")
    for layer in LAYERS:
        db.execute(f'CREATE TABLE "{layer}" ({COLUMNS})')
    return db


def add(db, layer, fid, identity, reference, object_type, label,
        municipality="2580", tract="TEST", block="1", unit=7):
    db.execute(f'INSERT INTO "{layer}" VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
        (fid, identity, reference, object_type, label, municipality, "LULEÅ", tract, block, unit, 1, None))


def make_archive(folder: Path, code: str):
    gpkg = folder / f"fastighetsindelning_kn{code}.gpkg"
    db = sqlite3.connect(gpkg)
    for layer in LAYERS:
        db.execute(f'CREATE TABLE "{layer}" ({COLUMNS})')
    for row in [(LAYERS[0], 1, "area-1", "ref-1", "fastighetsområde", "1:7"),
                (LAYERS[1], 2, "point-1", "ref-1", "fastighetsområde", "(1:7)"),
                (LAYERS[2], 3, "line-1", "ref-1", "fastighetsområde", "1:7>1")]:
        add(db, *row)
    db.commit()
    db.close()
    archive = gpkg.with_suffix(".zip")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
        zipped.write(gpkg, gpkg.name)
    return archive


def write_manifest(folder: Path, archives):
    path = folder / "download_manifest.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["KommunKod", "Status", "ActualBytes", "SHA256"], delimiter=";")
        writer.writeheader()
        for code, archive in archives.items():
            writer.writerow({"KommunKod": code, "Status": "downloaded", "ActualBytes": archive.stat().st_size,
                "SHA256": hashlib.sha256(archive.read_bytes()).hexdigest().upper()})
    return path


class ResolverTests(unittest.TestCase):
    def test_one_reference_returns_all_representations_and_provenance(self):
        db = make_connection()
        add(db, LAYERS[0], 1, "area-1", "ref-1", "fastighetsområde", "1:7")
        add(db, LAYERS[1], 2, "point-1", "ref-1", "fastighetsområde", "(1:7)")
        add(db, LAYERS[2], 3, "line-1", "ref-1", "fastighetsområde", "1:7>1")
        result = resolve_connection(db, KEY, "2580", "A" * 64)
        self.assertEqual(result["status"], "resolved")
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(result["candidates"][0]["representation_count"], 3)
        self.assertEqual({x["source"]["layer"] for x in result["candidates"][0]["representations"]}, set(LAYERS))
        self.assertTrue(all(x["source"]["archive_sha256"] == "A" * 64 for x in result["candidates"][0]["representations"]))
        self.assertFalse(result["features_merged_or_deduplicated"])
        db.close()

    def test_multiple_references_require_explicit_selection(self):
        db = make_connection()
        add(db, LAYERS[0], 1, "a", "ref-a", "fastighetsområde", "1:7")
        add(db, LAYERS[1], 2, "b", "ref-b", "fastighetsområde", "1:7")
        result = resolve_connection(db, KEY, "2580", "A" * 64)
        self.assertEqual(result["status"], "ambiguous")
        self.assertEqual(result["candidate_count"], 2)
        selected = resolve_connection(db, KEY, "2580", "A" * 64, selected_reference="ref-a")
        self.assertEqual(selected["status"], "selected")
        self.assertEqual(selected["selected_reference"], "ref-a")
        self.assertEqual(selected["candidate_count"], 2)
        with self.assertRaisesRegex(InvalidSelectionError, "not among"):
            resolve_connection(db, KEY, "2580", "A" * 64, selected_reference="missing")
        db.close()

    def test_reference_with_multiple_component_signatures_remains_ambiguous(self):
        db = make_connection()
        add(db, LAYERS[0], 1, "a", "ref-a", "fastighetsområde", "1:7")
        add(db, LAYERS[0], 2, "b", "ref-a", "fastighetsområde", "1:8", unit=8)
        result = resolve_connection(db, KEY, "2580", "A" * 64)
        self.assertEqual(result["status"], "ambiguous")
        self.assertIn("reference_has_multiple_component_signatures", result["ambiguous_reasons"])
        db.close()

    def test_missing_reference_is_not_guessed(self):
        db = make_connection()
        add(db, LAYERS[0], 1, "outrett-1", None, "outrett fastighetsområde", None)
        result = resolve_connection(db, KEY, "2580", "A" * 64)
        self.assertEqual(result["status"], "missing_reference")
        self.assertEqual(result["candidate_count"], 0)
        self.assertEqual(len(result["unresolved_matching_features"]), 1)
        db.close()

    def test_not_found_and_exact_typed_fields(self):
        db = make_connection()
        add(db, LAYERS[0], 1, "a", "ref-a", "fastighetsområde", "1:7", tract="test")
        self.assertEqual(resolve_connection(db, KEY, "2580", "A" * 64)["status"], "not_found")
        with self.assertRaisesRegex(ValueError, "enhet must be an integer"):
            resolve_connection(db, {**KEY, "enhet": "7"}, "2580", "A" * 64)
        db.close()

    def test_batch_verifies_all_archives_and_expands_shared_reference(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            archives = {"2580": make_archive(folder, "2580"), "2582": make_archive(folder, "2582")}
            result = resolve_batch(write_manifest(folder, archives), folder, ["2580", "2582"], KEY)
            self.assertEqual(result["status"], "resolved")
            self.assertEqual(result["package_count"], 2)
            self.assertEqual(result["candidate_count"], 1)
            self.assertEqual(result["candidates"][0]["representation_count"], 6)
            self.assertEqual({x["source"]["package_municipality_code"] for x in result["candidates"][0]["representations"]}, {"2580", "2582"})

    def test_batch_classifies_archive_size_mismatch_as_package_integrity_error(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            archive = make_archive(folder, "2580")
            manifest = write_manifest(folder, {"2580": archive})
            rows = manifest.read_text(encoding="utf-8-sig").replace(
                str(archive.stat().st_size), str(archive.stat().st_size + 1)
            )
            manifest.write_text(rows, encoding="utf-8-sig")
            with self.assertRaisesRegex(PackageIntegrityError, "archive size differs"):
                resolve_batch(manifest, folder, ["2580"], KEY)

    def test_batch_fails_closed_when_requested_package_is_absent_from_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            archive = make_archive(folder, "2580")
            with self.assertRaisesRegex(PackageUnavailableError, "2582: no row in download manifest"):
                resolve_batch(write_manifest(folder, {"2580": archive}), folder, ["2580", "2582"], KEY)


if __name__ == "__main__":
    unittest.main()
