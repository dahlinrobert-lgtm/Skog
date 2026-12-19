"""Synthetic-only composition of existing QA and Azure adapters.

No account, credentials, SDK client construction or real-data input. A complete
manifest is constructed only inside this test harness for the exact fake client.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import sqlite3
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.validate_lantmateriet_fastighetsindelning_gpkg import (
    DEFAULT_SCHEMA, validate_archive,
)
from scripts.lantmateriet_municipal_qa_candidate import municipal_qa_candidate

CODE = "9768"
POINTER = f"municipalities/{CODE}/active.json"


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _wkb(typ, *parts):
    return struct.pack("<BI", 1, typ) + b"".join(parts)


def _coords(points):
    return struct.pack("<I", len(points)) + b"".join(struct.pack("<dd", *p) for p in points)


def _fixture(root, offset=0, invalid_polygon=False):
    """Minimal schema-conformant SQLite/GPKG test archive with actual WKB."""
    gpkg = root / "synthetic.gpkg"
    square = [(offset, 0), (offset+2, 0), (offset+2, 2), (offset, 2), (offset, 0)]
    bowtie = [(offset, 0), (offset+2, 2), (offset, 2), (offset+2, 0), (offset, 0)]
    polygon = _wkb(3, struct.pack("<I", 1), _coords(square))
    blobs = {
        "POINT": _wkb(1, struct.pack("<dd", offset, 0)),
        "LINESTRING": _wkb(2, _coords(square[:2])),
        "POLYGON": _wkb(3, struct.pack("<I", 1), _coords(bowtie)) if invalid_polygon else polygon,
        "MULTIPOLYGON": _wkb(6, struct.pack("<I", 1), polygon),
    }
    schema = json.loads(DEFAULT_SCHEMA.read_text())["expected_layers"]
    conn = sqlite3.connect(gpkg)
    try:
        conn.executescript("""
            CREATE TABLE gpkg_contents (table_name TEXT PRIMARY KEY, data_type TEXT, srs_id INTEGER);
            CREATE TABLE gpkg_geometry_columns (table_name TEXT PRIMARY KEY, column_name TEXT,
                geometry_type_name TEXT, srs_id INTEGER, z TINYINT, m TINYINT);
        """)
        for name, layer in schema.items():
            columns = ", ".join(f'"{column}" {kind}' + (" PRIMARY KEY" if column == "fid" else "")
                                for column, kind in layer["columns"])
            conn.execute(f'CREATE TABLE "{name}" ({columns})')
            conn.execute("INSERT INTO gpkg_contents VALUES (?, ?, ?)",
                         (name, layer["data_type"], layer["srs_id"]))
            geom_type = layer["geometry_type"]
            if geom_type:
                conn.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geom', ?, 3006, 0, 0)",
                             (name, geom_type))
                blob = b"GP\x00\x01" + struct.pack("<i", 3006) + blobs[geom_type]
                kind = "outrett fastighetsområde" if name == "registerenhetsomradesyta" else "synthetic"
                conn.execute(f'INSERT INTO "{name}" (fid, geom, objektidentitet, objekttyp) VALUES (1, ?, ?, ?)',
                             (blob, f"fixture-{name}", kind))
        conn.execute("""INSERT INTO outrettomradesinformation
            (fid, omradesreferens, lanskod, kommunkod, trakt, lopnummer, typ, registerenhetsomradesytaid)
            VALUES (1, 'fixture-registerenhetsomradesyta', '99', ?, 'TEST', 1, 'synthetic', 1)""", (CODE,))
        conn.commit()
    finally:
        conn.close()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zipped:
        zipped.write(gpkg, "synthetic.gpkg")
    return buffer.getvalue()


class StructuralFixtureTests(unittest.TestCase):
    def test_schema_fixture_all_layers_are_nonempty(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "fixture.zip"
            path.write_bytes(_fixture(root))
            result = validate_archive(path)
            self.assertEqual(result["status"], "complete")
            self.assertEqual(result["layer_count"], 7)
            self.assertEqual(result["total_layer_rows"], 7)
            self.assertEqual(result["outrett_relation"]["linked_info_count"], 1)


class QaPublicationChainTests(unittest.TestCase):
    def setUp(self):
        from tests.test_lantmateriet_azure_municipal_pointer import Blob, Container
        from scripts.audit_lantmateriet_fastighetsindelning_geometry import audit_archive
        from scripts.lantmateriet_azure_blob_import import publish_delivery
        from scripts.lantmateriet_azure_municipal_pointer import publish_active_municipal_version

        # Extend the existing CAS fake with stream reads and targeted readback failure.
        class Stream(io.BytesIO):
            def readall(self):
                return self.read()

        class SharedBlob(Blob):
            def download_blob(self):
                value = self.container.store[self.name]["data"]
                if self.name == self.container.corrupt_read:
                    value += b"corrupt"
                return Stream(value)

        class SharedContainer(Container):
            corrupt_read = None

            def get_blob_client(self, name):
                return SharedBlob(self, name)

        self.fake = SharedContainer()
        self.audit = audit_archive
        self.publish_delivery = publish_delivery
        self.activate = publish_active_municipal_version
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def prepare(self, delivery, offset=0, invalid=False):
        root = self.root / delivery
        root.mkdir()
        original = _fixture(root, offset, invalid)
        candidate = municipal_qa_candidate(municipality_code=CODE, delivery_id=delivery,
            archive_bytes=original, expected_sha256=_sha(original), expected_bytes=len(original),
            auditor=self.audit)
        self.assertFalse(candidate["azure_write_authorized"])
        self.assertFalse(candidate["delivery_manifest_candidate"]["complete"])
        self.assertEqual(candidate["qa"]["total_layer_rows"], 7)
        stage = root / "delivery"
        (stage / "packages").mkdir(parents=True)
        (stage / f"packages/{CODE}.zip").write_bytes(original)
        # Provenance binds exact candidate bytes and QA aggregates in the test manifest.
        manifest = copy.deepcopy(candidate["delivery_manifest_candidate"])
        manifest.update(status="complete", complete=True, synthetic_fixture_only=True,
                        qa_candidate_sha256=_sha(_json(candidate)), qa_candidate=candidate)
        raw = _json(manifest)
        (stage / "manifest.json").write_bytes(raw)
        return stage, raw, original

    def publish(self, delivery, stage, raw):
        result = self.publish_delivery(self.fake, delivery_dir=stage, delivery_id=delivery)
        self.assertEqual(result["manifest_sha256"], _sha(raw))
        self.assertEqual(self.fake.store[f"deliveries/{delivery}/manifest.json"]["data"], raw)
        return result

    def switch(self, delivery, raw):
        # This check is test-only, on the in-memory fake. It does NOT prove atomic
        # remote pinning across a real storage read and CAS in the existing adapter.
        self.assertEqual(self.fake.store[f"deliveries/{delivery}/manifest.json"]["data"], raw)
        result = self.activate(self.fake, municipality_code=CODE, delivery_id=delivery)
        self.assertEqual(result["delivery_manifest_sha256"], _sha(raw))
        return result

    def baseline(self):
        stage, raw, original = self.prepare("fixture-v1")
        self.publish("fixture-v1", stage, raw)
        self.switch("fixture-v1", raw)
        return copy.deepcopy(self.fake.store)

    def test_distinct_generation_switch_and_retained_original(self):
        before = self.baseline()
        stage, raw, original = self.prepare("fixture-v2", offset=10)
        old_package = f"deliveries/fixture-v1/packages/{CODE}.zip"
        self.assertNotEqual(before[old_package]["data"], original)
        result = self.publish("fixture-v2", stage, raw)
        self.assertEqual(result["newly_uploaded_packages"], 1)
        self.assertEqual(self.fake.store[POINTER], before[POINTER])
        pointer = self.switch("fixture-v2", raw)
        self.assertEqual(pointer["package_sha256"], _sha(original))
        self.assertEqual(json.loads(self.fake.store[POINTER]["data"]), pointer)
        for key in before.keys() - {POINTER}:
            self.assertEqual(self.fake.store[key], before[key])
        self.assertEqual(self.publish("fixture-v2", stage, raw)["newly_uploaded_packages"], 0)

    def test_real_geometry_failure_preserves_baseline(self):
        before = self.baseline()
        with self.assertRaisesRegex(ValueError, "geometry failure"):
            self.prepare("fixture-invalid", invalid=True)
        self.assertEqual(self.fake.store, before)

    def test_changed_local_package_never_uploaded(self):
        before = self.baseline()
        stage, raw, _ = self.prepare("fixture-v2", offset=10)
        (stage / f"packages/{CODE}.zip").write_bytes(b"changed")
        with self.assertRaisesRegex(RuntimeError, "integrity mismatch"):
            self.publish("fixture-v2", stage, raw)
        self.assertEqual(self.fake.store, before)

    def test_readback_failure_keeps_old_pointer_and_no_new_manifest(self):
        before = self.baseline()
        stage, raw, _ = self.prepare("fixture-v2", offset=10)
        self.fake.corrupt_read = f"deliveries/fixture-v2/packages/{CODE}.zip"
        with self.assertRaisesRegex(RuntimeError, "content differs"):
            self.publish("fixture-v2", stage, raw)
        self.assertEqual(self.fake.store[POINTER], before[POINTER])
        self.assertNotIn("deliveries/fixture-v2/manifest.json", self.fake.store)
        for key in before:
            self.assertEqual(self.fake.store[key], before[key])

    def test_pointer_rechecks_package_and_refuses_corrupted_data(self):
        before = self.baseline()
        stage, raw, _ = self.prepare("fixture-v2", offset=10)
        self.publish("fixture-v2", stage, raw)
        self.fake.corrupt_read = f"deliveries/fixture-v2/packages/{CODE}.zip"
        with self.assertRaisesRegex(RuntimeError, "checksum"):
            self.switch("fixture-v2", raw)
        self.assertEqual(self.fake.store[POINTER], before[POINTER])

    def test_cas_conflict_keeps_previous_pointer(self):
        before = self.baseline()
        stage, raw, _ = self.prepare("fixture-v2", offset=10)
        self.publish("fixture-v2", stage, raw)
        self.fake.fail_next_conditional = True
        with self.assertRaisesRegex(RuntimeError, "concurrently"):
            self.switch("fixture-v2", raw)
        self.assertEqual(self.fake.store[POINTER], before[POINTER])

    def test_competing_verified_generation_is_not_overwritten(self):
        before = self.baseline()
        stage, raw, _ = self.prepare("fixture-v2", offset=10)
        self.publish("fixture-v2", stage, raw)
        winner_stage, winner_raw, _ = self.prepare("fixture-v3", offset=20)
        self.publish("fixture-v3", winner_stage, winner_raw)
        self.switch("fixture-v3", winner_raw)
        winner = copy.deepcopy(self.fake.store[POINTER])
        # Rehearse interleaving: the competing write lands at the stale CAS.
        self.fake.store[POINTER] = copy.deepcopy(before[POINTER])
        self.fake.race_next_conditional = winner
        with self.assertRaisesRegex(RuntimeError, "concurrently"):
            self.switch("fixture-v2", raw)
        self.assertEqual(self.fake.store[POINTER], winner)
        self.assertEqual(json.loads(winner["data"])["delivery_id"], "fixture-v3")

    def test_manifest_readback_failure_has_no_pointer_switch(self):
        before = self.baseline()
        stage, raw, _ = self.prepare("fixture-v2", offset=10)
        self.fake.corrupt_read = "deliveries/fixture-v2/manifest.json"
        with self.assertRaisesRegex(RuntimeError, "content differs"):
            self.publish("fixture-v2", stage, raw)
        self.assertEqual(self.fake.store[POINTER], before[POINTER])
        # The create-only manifest may exist, but is not accepted as verified.
        self.assertIn("deliveries/fixture-v2/manifest.json", self.fake.store)

    def test_incomplete_candidate_manifest_cannot_upload(self):
        stage, raw, _ = self.prepare("fixture-v1")
        manifest = json.loads(raw)["qa_candidate"]["delivery_manifest_candidate"]
        (stage / "manifest.json").write_bytes(_json(manifest))
        with self.assertRaisesRegex(RuntimeError, "not explicitly complete"):
            self.publish_delivery(self.fake, delivery_dir=stage, delivery_id="fixture-v1")
        self.assertEqual(self.fake.store, {})
