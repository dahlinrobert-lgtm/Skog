"""Existing SQLite fixtures composed for synthetic copy and restart checks."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import os
import tempfile
import threading
import unittest
from unittest.mock import patch

import enrollment_custody_rehearsal as custody
from enrollment_witness_rehearsal import NAMESPACE, Scope, attempt, reconcile


class WitnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.w, self.l = root / "w.sqlite", root / "l.sqlite"
        for path in (self.w, self.l):
            self.assertEqual(custody.initialize(path).state, "unused")
        self.scope = Scope(NAMESPACE, self.w, self.l)

    def kwargs(self, **kw):
        return dict(dict(namespace=NAMESPACE, witness_path=self.w,
                         ledger_path=self.l), **kw)

    def run_attempt(self, scope=None, packet=None, **kw):
        args = self.kwargs(**kw)
        args.setdefault("now", 1050)
        return attempt(self.scope if scope is None else scope,
                       dict(custody.FIXTURE) if packet is None else packet, **args)

    def check(self, obs, reason):
        self.assertEqual(obs.reason, reason)
        self.assertEqual(obs.disposition, "HOLD")
        for field in ("enrollment_allowed", "token_request_allowed", "api_allowed",
                      "spend_allowed", "independent_authority_verified"):
            self.assertIs(getattr(obs, field), False)

    def test_roundtrip(self):
        self.check(self.run_attempt(), "synthetic_two_commits_observed")
        self.check(reconcile(self.scope, **self.kwargs()), "both_spent_outcome_unknown")
        self.check(self.run_attempt(), "both_spent_outcome_unknown")

    def test_wrong_namespace(self):
        self.check(self.run_attempt(namespace="alternate"), "scope_unknown")

    def test_wrong_store(self):
        other = self.l.with_name("copy.sqlite")
        other.write_bytes(self.l.read_bytes())
        self.check(self.run_attempt(ledger_path=other), "scope_unknown")

    def test_alias_store(self):
        other = self.l.with_name("hardlink.sqlite")
        os.link(self.w, other)
        self.check(self.run_attempt(replace(self.scope, ledger_path=other),
                                    ledger_path=other), "scope_unknown")

    def test_symlink(self):
        other = self.l.with_name("link.sqlite")
        other.symlink_to(self.l)
        self.check(self.run_attempt(replace(self.scope, ledger_path=other),
                                    ledger_path=other), "scope_unknown")

    def test_expired_and_stop(self):
        self.check(self.run_attempt(now=1080), "fixture_rejected")
        self.check(self.run_attempt(stop=True), "stop")
        self.check(reconcile(self.scope, **self.kwargs()), "both_unused_fixture_only")

    def test_missing_store(self):
        self.l.unlink()
        self.check(self.run_attempt(), "scope_unknown")
        self.assertFalse(self.l.exists())

    def test_retained_witness_blocks_ledger_restore(self):
        old = self.l.read_bytes()
        self.check(self.run_attempt(), "synthetic_two_commits_observed")
        self.l.write_bytes(old)
        self.check(self.run_attempt(), "reserved_unresolved_no_retry")

    def test_restored_witness_with_spent_ledger(self):
        old = self.w.read_bytes()
        self.check(self.run_attempt(), "synthetic_two_commits_observed")
        self.w.write_bytes(old)
        self.check(self.run_attempt(), "divergent_or_unavailable")

    def test_interruption_after_witness(self):
        real = custody.consume
        def fail_ledger(path, packet, **kw):
            if path == self.l:
                return custody.Receipt("custody_unknown", "unknown")
            return real(path, packet, **kw)
        with patch.object(custody, "consume", side_effect=fail_ledger):
            self.check(self.run_attempt(), "reserved_unresolved_no_retry")
        self.check(reconcile(self.scope, **self.kwargs()), "reserved_unresolved_no_retry")
        self.check(self.run_attempt(), "reserved_unresolved_no_retry")

    def test_ambiguous_witness_commit(self):
        real = custody.consume
        def ambiguous(path, packet, **kw):
            result = real(path, packet, **kw)
            self.assertTrue(result.synthetic_commit_observed)
            return custody.Receipt("custody_unknown", "unknown")
        with patch.object(custody, "consume", side_effect=ambiguous) as call:
            self.check(self.run_attempt(), "witness_not_confirmed")
            self.assertEqual(call.call_count, 1)
        self.check(self.run_attempt(), "reserved_unresolved_no_retry")

    def test_concurrent_eight(self):
        barrier = threading.Barrier(8)
        def worker(_):
            barrier.wait(timeout=5)
            return self.run_attempt()
        with ThreadPoolExecutor(max_workers=8) as pool:
            observations = list(pool.map(worker, range(8)))
        self.assertEqual(sum(r.reason == "synthetic_two_commits_observed"
                             for r in observations), 1)
        for o in observations:
            self.assertEqual(o.disposition, "HOLD")
            self.assertFalse(o.api_allowed)

    def test_both_rolled_back_exposes_gap(self):
        old_w, old_l = self.w.read_bytes(), self.l.read_bytes()
        self.check(self.run_attempt(), "synthetic_two_commits_observed")
        self.w.write_bytes(old_w)
        self.l.write_bytes(old_l)
        # A whole-domain rollback cannot be detected by these local files.
        self.check(self.run_attempt(), "synthetic_two_commits_observed")


if __name__ == "__main__":
    unittest.main()
