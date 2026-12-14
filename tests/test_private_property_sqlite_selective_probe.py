"""No-network synthetic security regression for a non-serving SQLite comparison."""
import hashlib
import json
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_inventory_envelope import canonical_json
from scripts.private_property_perf_probe import invoke
from scripts.private_property_sqlite_selective_probe import (
    checked_db, compare, create_projection, selective_lookup)
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import package, query, row
from tests.test_private_property_versioned_index import VersionedIndexTests


class SelectiveSQLiteTests(unittest.TestCase):
    def setUp(self):
        self.fixture = VersionedIndexTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.store = self.fixture.store

    def publish(self, packages=None):
        self.fixture.publish(packages=packages)
        return create_projection(self.store)

    def test_existing_cross_municipality_ambiguous_reference_parity(self):
        self.publish()
        compare(self.store, query())
        compare(self.store, query(tract="ABSENT"))
        compare(self.store, query(code="9999"))
        active, db = checked_db(self.store)
        try:
            actual = selective_lookup(db,active["catalog"],query())
            self.assertEqual(actual["status"],"ambiguous")
            self.assertEqual(len(actual["candidates"][0]["representations"]),2)
        finally:
            db.close()

    def test_unresolved_cross_municipality_nonmatch_parity(self):
        packages = {"2580":package([row(ref=None)]),
                    "2582":package([row(code="2582")],"2582")}
        self.publish(packages)
        compare(self.store,query())
        active, db = checked_db(self.store)
        try:
            self.assertEqual(selective_lookup(db,active["catalog"],query())["status"],
                             "missing_reference")
        finally:
            db.close()

    def test_only_unresolved_matching_returns_missing_reference(self):
        packages = {"2580":package([row(ref=None)]),
                    "2582":package([row(code="2582",unit=8)],"2582")}
        self.publish(packages)
        compare(self.store,query())
        active, db = checked_db(self.store)
        try:
            self.assertEqual(selective_lookup(db,active["catalog"],query())["status"],
                             "missing_reference")
        finally:
            db.close()

    def test_incomplete_release_blocks_before_projection(self):
        incomplete = dict(self.fixture.release, status="partial")
        with self.assertRaisesRegex(ValueError, "release incomplete"):
            self.fixture.publish(release=incomplete)

    def test_incomplete_package_blocks_before_projection(self):
        packages = {"2580":dict(package([row()]), status="partial"),
                    "2582":package([row(code="2582")],"2582")}
        with self.assertRaises(ValueError):
            self.fixture.publish(packages=packages)

    def test_unauthorized_denies_before_active_index_access(self):
        self.publish()
        with patch.object(SyntheticIndexStore,"search_current",
                          side_effect=AssertionError("index read on unauthorized request")):
            answer=invoke(self.store,query(),authorized=False)
        self.assertEqual(answer["status"],"blocked")
        self.assertEqual(answer["reason"],"offline_capability_required")

    def test_catalog_corruption_blocks_both_paths(self):
        self.publish()
        path=self.store.root/"versions"/"v1"/"catalog.json"
        original=Path.read_bytes
        with patch.object(Path,"read_bytes",
                          lambda p: b"{}" if p==path else original(p)):
            self.assertEqual(invoke(self.store,query())["status"],"blocked")
            with self.assertRaises(ValueError):
                checked_db(self.store)

    def test_manifest_corruption_blocks_projection(self):
        self.publish()
        path=self.store.root/"versions"/"v1"/"manifest.json"
        original=Path.read_bytes
        with patch.object(Path,"read_bytes",
                          lambda p: b"{}" if p==path else original(p)):
            with self.assertRaises(ValueError):
                checked_db(self.store)

    def test_sqlite_byte_tamper_blocks_projection(self):
        path=self.publish()
        with path.open("ab") as writer:
            writer.write(b"altered")
        with self.assertRaisesRegex(ValueError,"altered projection"):
            checked_db(self.store)

    def test_missing_projection_and_incomplete_rows_block(self):
        path=self.publish()
        path.unlink()
        with self.assertRaises(OSError):
            checked_db(self.store)

    def test_resealed_missing_row_still_fails_census(self):
        path=self.publish()
        with sqlite3.connect(path) as db:
            db.execute("DELETE FROM entries WHERE ordinal=0")
            db.commit()
        seal_path=path.with_name("experimental-selective.seal.json")
        seal=json.loads(seal_path.read_bytes())
        seal["sqlite_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
        seal_path.write_bytes(canonical_json(seal))
        with self.assertRaisesRegex(ValueError,"census mismatch"):
            checked_db(self.store)

    def test_reprojection_overwrite_rejected(self):
        self.publish()
        with self.assertRaisesRegex(ValueError,"create-only"):
            create_projection(self.store)


if __name__=="__main__":
    unittest.main()
