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
