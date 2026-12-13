import hashlib
import json
import unittest
from scripts.harvest_derived_test_envelope import build_envelope, replay_matches

class EnvelopeTests(unittest.TestCase):
    def fixture(self):
        raw = json.dumps({"cutting_notifications":{"features":[{"id":"a"},{"id":"b"}]}}).encode()
        return dict(source_bytes=raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
                    snapshot_id="20261202T180727Z", source_ids=["a","b"],
                    projected_ids=["a"], quarantined=[("b","invalid_source")])

    def test_order_independent_replay(self):
        args = self.fixture()
        first = build_envelope(**args)
        args["source_ids"].reverse()
        self.assertTrue(replay_matches(first, build_envelope(**args)))
        self.assertFalse(first["serving_approved"])

    def test_hash_and_identity_binding(self):
        for changes in ({"expected_sha256":"0"*64},
                        {"source_ids":["a","c"],"quarantined":[("c","invalid_source")]},
                        {"snapshot_id":"bad"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                build_envelope(**(self.fixture() | changes))

    def test_changed_disposition_rejected(self):
        args = self.fixture()
        first = build_envelope(**args)
        args["quarantined"] = [("b","projected_invalid_topology")]
        with self.assertRaises(ValueError):
            replay_matches(first, build_envelope(**args))
