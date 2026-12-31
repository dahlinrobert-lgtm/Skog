"""Generated end-to-end admission, HOLD, CAS and recovery regression."""
from contextlib import closing
import tempfile
import unittest
from unittest.mock import patch

from scripts import sgu_mineral_rights_synthetic_pipeline as p

s, c, d = p.s, p.c, p.d


class TestSyntheticPipeline(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix=s.PREFIX)
        self.addCleanup(self.folder.cleanup)
        self.mode = "checkpoint7"
        self.path = s.create(self.folder.name, self.mode)
        self.prefix = ()
        self.head = s.GENESIS
        self.attempts = c.generated(20, 25, 40)

    def inputs(self, obs, response=None, receipt=None):
        day = c._decode(obs)["day"]
        response = p.fixture_response(obs) if response is None else response
        receipt = d._raw(p.transfer.rehearse_transfer(response)) if receipt is None else receipt
        approval = p.fixture_approval(self.mode, self.prefix, self.head, day, obs, response, receipt)
        return (self.path, self.mode, self.prefix, self.head, day, obs, response, receipt,
                approval, c.sha(approval))

    def advance(self, obs):
        args = self.inputs(obs)
        result = p.advance(*args)
        self.assertTrue(p.verify_handoff(*args, result["head"], result["handoff"],
                                        c.sha(result["handoff"]), result["manifest"]))
        self.prefix += (c.sha(obs),)
        self.head = result["head"]
        return c._decode(result["handoff"])

    def unchanged(self):
        self.assertEqual(s.audit(self.path, self.mode, self.prefix, self.head)["revision"], len(self.prefix))

    def test_matched_complete_daily_chain(self):
        for i, obs in enumerate(self.attempts):
            receipt = self.advance(obs)
            self.assertEqual(receipt["revision"], i+1)
            self.assertEqual(receipt["customer_events"], [])
            self.assertFalse(receipt["production_authorized"])
            self.assertFalse(receipt["publication_authorized"])
            self.assertTrue(receipt["full_audit_verified"])
            self.assertTrue(receipt["tail_verified"])
            if i == 0:
                self.assertEqual(receipt["disposition"], "BASELINE")
                self.assertIsNone(receipt["change_counts"])
            if i == 6:
                self.assertEqual(receipt["disposition"], "REPLAY")
            if i == 16:
                self.assertEqual(receipt["disposition"], "HOLD")
                self.assertEqual(receipt["accepted_index"], 15)
            if i == 17:
                self.assertEqual(receipt["change_counts"]["absent"], 1)
        self.assertEqual(s.audit(self.path, self.mode, self.prefix, self.head)["restored"], self.attempts)

    def test_incomplete_before_baseline_and_recovery(self):
        bad = c._decode(self.attempts[0])
        bad["complete"] = False
        held = self.advance(d._raw(bad))
        self.assertEqual(held["disposition"], "HOLD")
        self.assertIsNone(held["accepted_sha256"])
        self.assertFalse(held["tail_verified"])
        self.assertIsNone(held["tail_manifest_sha256"])
        baseline = self.advance(self.attempts[1])
        self.assertEqual(baseline["disposition"], "BASELINE")
        self.assertIsNone(baseline["change_counts"])

    def test_incomplete_transfer_never_appends(self):
        obs = self.attempts[0]
        partial = p.fixture_response(obs)[:-1]
        args = self.inputs(obs, response=partial)
        with self.assertRaisesRegex(ValueError, "transfer receipt"):
            p.advance(*args)
        self.unchanged()

    def test_false_pass_receipt_never_appends(self):
        obs = self.attempts[0]
        receipt = c._decode(d._raw(p.transfer.rehearse_transfer(p.fixture_response(obs))))
        receipt["verified_bytes"] += 1
        with self.assertRaisesRegex(ValueError, "transfer receipt"):
            p.advance(*self.inputs(obs, receipt=d._raw(receipt)))
        self.unchanged()

    def test_valid_other_package_never_appends(self):
        with self.assertRaisesRegex(ValueError, "package observation binding"):
            p.advance(*self.inputs(self.attempts[0], response=p.fixture_response(self.attempts[1])))
        self.unchanged()

    def test_day_scope_and_approval_pin(self):
        args = list(self.inputs(self.attempts[0]))
        args[4] = "2026-01-31"
        with self.assertRaisesRegex(ValueError, "identity"):
            p.advance(*args)
        args = list(self.inputs(self.attempts[0]))
        args[-1] = "0"*64
        with self.assertRaisesRegex(ValueError, "approval pin"):
            p.advance(*args)
        bad = c._decode(self.attempts[0])
        bad["scope"] = "other"
        with self.assertRaisesRegex(ValueError, "identity"):
            self.inputs(d._raw(bad))
        self.unchanged()

    def test_stale_approval_different_future_attempt(self):
        stale = self.inputs(self.attempts[1])
        self.advance(self.attempts[0])
        with self.assertRaises(ValueError):
            p.advance(*stale)
        self.unchanged()
        now = list(self.inputs(self.attempts[1]))
        now[-2:] = stale[-2:]
        with self.assertRaisesRegex(ValueError, "approval binding"):
            p.advance(*now)
        self.unchanged()

    def test_exact_transaction_retry_same_handoff(self):
        args = self.inputs(self.attempts[0])
        first = p.advance(*args)
        second = p.advance(*args)
        self.assertEqual(second["transaction"], "COMMIT_REPLAY")
        self.assertEqual(first["handoff"], second["handoff"])
        self.assertEqual(first["manifest"], second["manifest"])

    def test_postcommit_failure_exact_retry(self):
        args = self.inputs(self.attempts[0])
        with patch.object(p.t, "prepare_manifest", side_effect=ValueError("injected postcommit")):
            with self.assertRaisesRegex(ValueError, "injected postcommit"):
                p.advance(*args)
        result = p.advance(*args)
        self.assertEqual(result["transaction"], "COMMIT_REPLAY")
        self.assertTrue(p.verify_handoff(*args, result["head"], result["handoff"],
                                        c.sha(result["handoff"]), result["manifest"]))

    def test_handoff_tamper_and_prefix_corruption(self):
        self.advance(self.attempts[0])
        args = self.inputs(self.attempts[1])
        r = p.advance(*args)
        forged = c._decode(r["handoff"])
        forged["publication_authorized"] = True
        forged = d._raw(forged)
        for handoff, pin, manifest in ((forged, c.sha(r["handoff"]), r["manifest"]),
                                       (forged, c.sha(forged), r["manifest"]),
                                       (r["handoff"], c.sha(r["handoff"]), b"bad")):
            with self.assertRaises(ValueError):
                p.verify_handoff(*args, r["head"], handoff, pin, manifest)
        with closing(s._connect(self.path)) as db:
            db.execute("UPDATE attempts SET frame=? WHERE seq=0", (b"bad",))
        with self.assertRaises(ValueError):
            p.verify_handoff(*args, r["head"], r["handoff"], c.sha(r["handoff"]), r["manifest"])

    def test_same_day_conflict_preserves_accepted(self):
        base = self.advance(self.attempts[0])
        changed = c._decode(self.attempts[0])
        changed["source_sha256"] = "1"*64
        held = self.advance(d._raw(changed))
        self.assertEqual(held["disposition"], "HOLD")
        self.assertEqual(held["reason"], "same_day_conflict")
        self.assertEqual(held["accepted_sha256"], base["accepted_sha256"])
        self.assertIsNone(held["change_counts"])

    def test_checkpoint30_fixture(self):
        self.folder2 = tempfile.TemporaryDirectory(prefix=s.PREFIX)
        self.addCleanup(self.folder2.cleanup)
        self.mode = "checkpoint30"
        self.path = s.create(self.folder2.name, self.mode)
        self.advance(self.attempts[0])
        r = self.advance(self.attempts[1])
        self.assertTrue(r["tail_verified"])


if __name__ == "__main__":
    unittest.main()
