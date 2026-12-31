"""Synthetic-only orchestration tests; no real blob reader or dispatch."""
import gzip
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from scripts.samrad_archive_receipt import canonical, sha
from scripts.samrad_compatibility_audit import git_blob_id
from scripts.samrad_history_audit import (aggregate_history_support, validate_bundle_pin,
                                          BUNDLE_PATH, BUNDLE_PIN_SHA256, MAX_BYTES)
from scripts.samrad_dual_profile_audit import PINS_SHA256, COHORT_SHA256
import test_samrad_compatibility_audit as fixtures
from test_samrad_history_parity import builder_identity_fixture


class HistoryAuditTests(unittest.TestCase):
    def make(self, **kw):
        pins, cohort, reader = fixtures.DualProfileTests().make(**kw)
        payload = json.loads(gzip.decompress(reader(pins["archives"][0])))
        reader.reset_mock()
        builder = builder_identity_fixture()
        self.helpers = {k: builder[k] for k in ("canonical_hash", "usable_case_number")}
        # Create a retained graph from the actual legacy positive witness.
        from scripts.samrad_history_parity import project_positive_witnesses, SOURCE
        try:
            p = project_positive_witnesses([payload], **self.helpers)
            data = {"observations": [{"source_id": SOURCE, "observation_id": oid,
                    "source_record_id": record, "content_hash": "sha256:" + digest}
                    for oid, record, digest in sorted(p.versions)],
                    "events": [{"event_id": e, "event_type": "forest_consultation"}
                               for e in sorted(p.events)],
                    "evidence": [{"event_id": e, "observation_id": o} for e, o in sorted(p.links)]}
        except ValueError:
            data = {"observations": [], "events": [], "evidence": []}
        return pins, cohort, reader, data

    def audit(self, pins, cohort, reader, data, *, alter_pin=None, wrong_digest=False,
              wrong_bundle=False, error=False):
        p, c, body = canonical(pins), canonical(cohort), canonical(data)
        entry = {"path": BUNDLE_PATH, "blob": git_blob_id(body), "bytes": len(body)}
        pin = {"schema_version": 1, "repository": pins["repository"], "reviewed_commit": "a"*40,
               "pins_sha256": sha(p), "cohort_sha256": sha(c), "bundle": entry}
        if alter_pin:
            alter_pin(pin)
        b = canonical(pin)
        def read(e):
            if e["path"] == BUNDLE_PATH:
                if error:
                    raise RuntimeError("private-sentinel")
                return b"bad" if wrong_bundle else body
            return reader(e)
        self.read = Mock(side_effect=read)
        self.factory = Mock(return_value=self.read)
        return aggregate_history_support(p, c, b, approved_pins_sha256=sha(p),
            approved_cohort_sha256=sha(c), approved_bundle_sha256="0"*64 if wrong_digest else sha(b),
            reader_factory=self.factory, **self.helpers)

    def test_exact_single_pass_legacy_support_separate(self):
        args = self.make()
        result = self.audit(*args)
        self.assertEqual(result["status"], "PASS_IDENTITY_SUPPORT_ONLY", result)
        self.assertEqual(result["profile"]["strict"]["status"], "HOLD")
        self.assertEqual(result["attempted_reads"], 5)
        self.assertEqual([x.args[0]["path"] for x in self.read.call_args_list],
                         [e["path"] for e in args[0]["archives"] + args[0]["legacy"]] + [BUNDLE_PATH])
        self.assertTrue(result["bundle_verified"])
        self.assertGreater(result["identity"]["counts"]["versions"]["retained_legacy_only_supported"], 0)
        self.assertFalse(result["publication_authorized"])
        self.assertNotIn("samrad-case:", json.dumps(result))

    def test_wrong_digest_or_pin_zero_reader(self):
        for alter in (lambda p: p.update(cohort_sha256="0"*64),
                      lambda p: p["bundle"].update(bytes=True),
                      lambda p: p["bundle"].update(path="other"),
                      lambda p: p["bundle"].update(bytes=661669),
                      lambda p: p["bundle"].update(blob=self.args[0]["archives"][0]["blob"])):
            self.args = self.make()
            self.assertEqual(self.audit(*self.args, alter_pin=alter)["status"], "HOLD")
            self.factory.assert_not_called()
        self.assertEqual(self.audit(*self.make(), wrong_digest=True)["status"], "HOLD")
        self.factory.assert_not_called()

    def test_profile_failure_prevents_bundle(self):
        result = self.audit(*self.make(native_route=True))
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(self.read.call_count, 1)
        self.assertFalse(result["bundle_verified"])

    def test_pair_failure_prevents_bundle(self):
        result = self.audit(*self.make(bad_latest=True))
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(self.read.call_count, 4)

    def test_bundle_failure_never_retries(self):
        for kw in ({"wrong_bundle": True}, {"error": True}):
            result = self.audit(*self.make(), **kw)
            self.assertEqual(result["status"], "HOLD")
            self.assertFalse(result["bundle_verified"])
            self.assertEqual(self.read.call_count, 5)
            self.assertNotIn("private-sentinel", json.dumps(result))

    def test_malformed_bundle_graph_holds(self):
        args = self.make()
        args[3]["evidence"].clear()
        result = self.audit(*args)
        self.assertEqual(result["status"], "HOLD")
        self.assertTrue(result["bundle_verified"])
        self.assertEqual(self.read.call_count, 5)

    def test_projection_limit_prevents_bundle(self):
        args = self.make()
        with patch("scripts.samrad_history_parity.MAX_IDENTITIES", 0):
            result = self.audit(*args)
        self.assertEqual(result["status"], "HOLD")
        self.assertEqual(self.read.call_count, 1)

    def test_aggregate_byte_limit_before_reader(self):
        with patch("scripts.samrad_history_audit.MAX_BYTES", 1):
            result = self.audit(*self.make())
        self.assertEqual(result["status"], "HOLD")
        self.factory.assert_not_called()

    def test_real_metadata_only_pin(self):
        root = Path(__file__).resolve().parents[1] / "docs/snapshot-rehearsals"
        entry = validate_bundle_pin((root / "samrad-s3d-history-bundle-20261231.json").read_bytes(),
            approved_bundle_sha256=BUNDLE_PIN_SHA256, pins_sha256=PINS_SHA256, cohort_sha256=COHORT_SHA256)
        self.assertEqual(entry["bytes"], 661668)
        self.assertEqual(MAX_BYTES, 21911908)


if __name__ == "__main__":
    unittest.main()
