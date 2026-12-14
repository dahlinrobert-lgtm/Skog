import unittest
from unittest.mock import patch
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_sqlite_selective_probe import create_projection, KEYS
from scripts.private_property_perf_probe import invoke
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import query

class StreamingTests(unittest.TestCase):
    def setUp(self):
        f = VersionedIndexTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        f.publish()
        self.store = f.store
        self.path = create_projection(self.store)
        self.pin = freeze(self.store)

    def test_parity_without_current(self):
        for q in (query(), query(tract="ABSENT"), query(code="9999")):
            expected = invoke(self.store,q)
            with patch.object(SyntheticIndexStore,"current",side_effect=AssertionError("full decode")):
                self.assertEqual(search(self.store,q,pin=self.pin,authorized=True),
                                 {k:expected[k] for k in KEYS})

    def test_denial_before_io(self):
        with patch("scripts.private_property_streaming_probe.digest",side_effect=AssertionError("read")):
            self.assertEqual(search(self.store,query(),pin=self.pin)["status"],"blocked")

    def test_each_mutable_file(self):
        for p in (self.path,self.path.parent/"catalog.json",self.path.parent/"manifest.json",self.store.root/"active.json"):
            raw = p.read_bytes()
            try:
                p.write_bytes(raw+b" ")
                self.assertEqual(search(self.store,query(),pin=self.pin,authorized=True)["status"],"blocked")
            finally:
                p.write_bytes(raw)

    def test_invalid_designation_before_io(self):
        for q in (None, {}, dict(query(), enhet=True), dict(query(), enhet=-1),
                  dict(query(), kommunkod="abcd"), dict(query(), extra=True)):
            with patch("scripts.private_property_streaming_probe.digest", side_effect=AssertionError("read")):
                self.assertEqual(search(self.store,q,pin=self.pin,authorized=True)["status"],"blocked")

    def test_non_boolean_authorization(self):
        for capability in (None, 1, "true", False):
            with patch("scripts.private_property_streaming_probe.digest", side_effect=AssertionError("read")):
                self.assertEqual(search(self.store,query(),pin=self.pin,authorized=capability)["status"],"blocked")

    def test_deleted_row_and_resealed_sidecar(self):
        import sqlite3, json
        from scripts.private_property_streaming_probe import digest
        with sqlite3.connect(self.path) as db:
            db.execute("DELETE FROM entries WHERE ordinal=0")
        seal = self.path.parent/"experimental-selective.seal.json"
        value = json.loads(seal.read_bytes())
        value["sqlite_sha256"] = digest(self.path)
        seal.write_text(json.dumps(value))
        self.assertEqual(search(self.store,query(),pin=self.pin,authorized=True)["status"],"blocked")
        with self.assertRaises(ValueError):
            freeze(self.store)

    def test_same_count_payload_tamper(self):
        import sqlite3
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE entries SET payload='{}' WHERE ordinal=0")
        self.assertEqual(search(self.store,query(),pin=self.pin,authorized=True)["status"],"blocked")
        with self.assertRaises(ValueError):
            freeze(self.store)

    def test_cross_municipality_expansion(self):
        result = search(self.store,query(),pin=self.pin,authorized=True)
        self.assertEqual(result["status"],"ambiguous")
        self.assertEqual(len(result["candidates"][0]["representations"]),2)

    def test_result_limit(self):
        with patch("scripts.private_property_offline_api.MAX_REPRESENTATIONS",1):
            self.assertEqual(search(self.store,query(),pin=self.pin,authorized=True)["status"],"blocked")

    def test_change_during_lookup(self):
        from scripts.private_property_sqlite_selective_probe import selective_lookup
        def changed(*args):
            result = selective_lookup(*args)
            p = self.path.parent/"catalog.json"
            p.write_bytes(p.read_bytes()+b" ")
            return result
        with patch("scripts.private_property_streaming_probe.selective_lookup",side_effect=changed):
            self.assertEqual(search(self.store,query(),pin=self.pin,authorized=True)["status"],"blocked")

    def test_copy_race_rejected(self):
        import shutil
        original = shutil.copyfileobj
        def altered(source, target, *args, **kwargs):
            original(source,target,*args,**kwargs)
            target.write(b"altered")
        with patch("scripts.private_property_streaming_probe.shutil.copyfileobj",side_effect=altered):
            self.assertEqual(search(self.store,query(),pin=self.pin,authorized=True)["status"],"blocked")

    def test_source_sidecar_not_used_by_snapshot(self):
        from pathlib import Path
        sidecar = Path(str(self.path)+"-wal")
        sidecar.write_bytes(b"synthetic invalid WAL")
        expected = invoke(self.store,query())
        self.assertEqual(search(self.store,query(),pin=self.pin,authorized=True),
                         {k:expected[k] for k in KEYS})
