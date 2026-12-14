import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from scripts.private_property_reusable_snapshot_probe import ReusableSnapshot
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_sqlite_selective_probe import create_projection
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import query


class ReusableTests(unittest.TestCase):
    def setUp(self):
        f = VersionedIndexTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.publish()
        self.store = f.store
        self.path = create_projection(self.store)
        self.pin = freeze(self.store)
        self.reader = ReusableSnapshot(self.store, self.pin)
        self.addCleanup(self.reader.close)

    def test_reuse_and_parity(self):
        for q in (query(), query(tract="ABSENT"), query(code="9999")):
            expected = search(self.store, q, pin=self.pin, authorized=True)
            self.assertEqual(self.reader.search(q, authorized=True), expected)
        with patch("scripts.private_property_reusable_snapshot_probe.shutil.copyfileobj",
                   side_effect=AssertionError("unexpected recopy")):
            self.assertEqual(self.reader.search(query(), authorized=True)["status"], "ambiguous")

    def test_denial_before_io(self):
        with patch("scripts.private_property_reusable_snapshot_probe.digest",
                   side_effect=AssertionError("unexpected read")):
            for auth in (False, None, 1, "true"):
                self.assertEqual(self.reader.search(query(), authorized=auth)["status"], "blocked")

    def test_pointer_change_permanently_invalidates(self):
        self.assertNotEqual(self.reader.search(query(), authorized=True)["status"], "blocked")
        p = self.store.root / "active.json"
        raw = p.read_bytes()
        p.write_bytes(raw + b" ")
        self.assertEqual(self.reader.search(query(), authorized=True)["status"], "blocked")
        p.write_bytes(raw)
        self.assertEqual(self.reader.search(query(), authorized=True)["status"], "blocked")

    def test_copy_failure(self):
        with patch("scripts.private_property_reusable_snapshot_probe.shutil.copyfileobj",
                   side_effect=OSError("interrupted")):
            self.assertEqual(self.reader.search(query(), authorized=True)["status"], "blocked")
        self.assertIsNone(self.reader._custody)
        self.assertEqual(self.reader.search(query(), authorized=True)["status"], "blocked")

    def test_snapshot_tamper(self):
        from pathlib import Path
        self.assertNotEqual(self.reader.search(query(), authorized=True)["status"], "blocked")
        p = Path(self.reader._custody.name) / "verified.sqlite3"
        p.write_bytes(p.read_bytes() + b" ")
        self.assertEqual(self.reader.search(query(), authorized=True)["status"], "blocked")
        self.assertIsNone(self.reader._custody)

    def test_source_tamper(self):
        self.assertNotEqual(self.reader.search(query(), authorized=True)["status"], "blocked")
        self.path.write_bytes(self.path.read_bytes() + b" ")
        self.assertEqual(self.reader.search(query(), authorized=True)["status"], "blocked")

    def test_concurrent_callers_serialized(self):
        expected = search(self.store, query(), pin=self.pin, authorized=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.reader.search(query(), authorized=True), range(8)))
        self.assertEqual(results, [expected] * 8)

    def test_close_blocks(self):
        self.reader.close()
        self.assertEqual(self.reader.search(query(), authorized=True)["status"], "blocked")
