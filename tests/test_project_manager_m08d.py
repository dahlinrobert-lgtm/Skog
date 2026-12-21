"""Owner-approved synthetic M08D candidate and independent reviewer checks.

This is not a production module, ingestion adapter or authorization mechanism.
The exact submitted prototype is pinned before importing its offline tests.
"""
import hashlib
import itertools
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import runpy
import unittest

FIXTURE = Path(__file__).parent / "fixtures" / "project_manager_m08d_prototype.py"
PIN = "40980c543d721cde2ecb10edee85ba438626502a2d9df1f75c0846019bbf9556"
if hashlib.sha256(FIXTURE.read_bytes()).hexdigest() != PIN:
    raise RuntimeError("M08D submitted fixture differs from reviewed bytes")
candidate = runpy.run_path(str(FIXTURE))
CandidateTests = candidate["ProposalEngineTests"]
E, e, base, S = (candidate[k] for k in ("ProposalEngine", "event", "BASE", "SyntheticEvent"))


class IndependentReviewerTests(unittest.TestCase):
    def test_distinct_failure_signals(self):
        x = E()
        x.handle(e(1, "scheduled_workflow_failed", failure_fingerprint="a"))
        x.handle(e(2, "scheduled_workflow_failed", failure_fingerprint="b"))
        self.assertEqual(len(x.tasks), 2)

    def test_future_success_before_older_failure(self):
        x = E()
        x.handle(e(2, "scheduled_workflow_succeeded", 1))
        r = x.handle(e(1, "scheduled_workflow_failed", 0))
        self.assertTrue(r["task"]["technical_recovery"])
        self.assertFalse(r["task"]["verified_resolution"])

    def test_merge_before_older_conflict(self):
        x = E()
        x.handle(e(2, "pull_request_merged", 1, entity_id="42", head_sha="bbbbbbb"))
        r = x.handle(e(1, "pull_request_conflict", 0, entity_id="42", head_sha="aaaaaaa"))
        self.assertEqual(r["task"]["status"], "mergad_avvaktar_verifiering")

    def test_failure_success_failure_all_orderings(self):
        events = [e(1, "scheduled_workflow_failed", 0), e(2, "scheduled_workflow_succeeded", 1), e(3, "scheduled_workflow_failed", 2)]
        for seq in itertools.permutations(events):
            x = E()
            for ent in seq:
                x.handle(ent)
            t = next(iter(x.tasks.values()))
            self.assertFalse(t.technical_recovery)
            self.assertEqual(t.priority, "P0")
            self.assertFalse(t.verified_resolution)

    def test_all_orderings_final_success(self):
        events = [e(1, "scheduled_workflow_failed", 0), e(2, "scheduled_workflow_failed", 1), e(3, "scheduled_workflow_succeeded", 2)]
        for seq in itertools.permutations(events):
            x = E()
            for ent in seq:
                x.handle(ent)
            t = next(iter(x.tasks.values()))
            self.assertTrue(t.technical_recovery)
            self.assertFalse(t.verified_resolution)

    def test_old_token_notice_keeps_new_expiry(self):
        x = E()
        x.handle(e(2, "token_expiring", 1, entity_id="alias", expires_at=base + timedelta(days=2)))
        r = x.handle(e(1, "token_expiring", 0, entity_id="alias", expires_at=base + timedelta(days=1)))
        self.assertEqual(r["task"]["expires_at"], (base + timedelta(days=2)).isoformat())
        self.assertFalse(r["task"]["continued_need_confirmed"])

    def test_event_id_mutation_no_task_mutation(self):
        x = E()
        ev = e(1, "scheduled_workflow_failed")
        x.handle(ev)
        before = [t.to_dict() for t in x.tasks.values()]
        with self.assertRaises(ValueError):
            x.handle(replace(ev, occurred_at=base + timedelta(hours=1)))
        self.assertEqual(before, [t.to_dict() for t in x.tasks.values()])

    def test_equal_pr_time_order_independent_head(self):
        a = e(1, "pull_request_conflict", 0, entity_id="42", head_sha="aaaaaaa")
        b = e(2, "pull_request_merged", 0, entity_id="42", head_sha="bbbbbbb")
        outcomes = []
        for seq in ((a, b), (b, a)):
            x = E()
            for v in seq:
                x.handle(v)
            outcomes.append(next(iter(x.tasks.values())).to_dict())
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertIsNone(outcomes[0]["head_sha"])
        self.assertTrue(outcomes[0]["head_sha_ambiguous"])

    def test_missing_field_rejected_consistently(self):
        with self.assertRaises(ValueError):
            S.from_untrusted_email({"message_id": "msg-1"})

    def test_identical_github_event_new_message_retains_provenance(self):
        x = E()
        a = e(1, "scheduled_workflow_failed")
        x.handle(a)
        r = x.handle(replace(a, message_id="new-msg"))
        self.assertEqual(r["task"]["occurrence_count"], 1)
        self.assertIn("new-msg", r["task"]["message_ids"])

    def test_equal_token_time_order_independence(self):
        a = e(1, "token_expiring", 0, entity_id="alias", expires_at=base + timedelta(days=1))
        b = e(2, "token_expiring", 0, entity_id="alias", expires_at=base + timedelta(days=2))
        outcomes = []
        for seq in ((a, b), (b, a)):
            x = E()
            for v in seq:
                x.handle(v)
            outcomes.append(next(iter(x.tasks.values())).to_dict())
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertIsNone(outcomes[0]["expires_at"])
        self.assertTrue(outcomes[0]["expires_at_ambiguous"])
        self.assertFalse(outcomes[0]["continued_need_confirmed"])

    def test_pending_duplicate_provenance_replayed(self):
        x = E()
        a = e(2, "scheduled_workflow_succeeded", 1)
        x.handle(a)
        x.handle(replace(a, message_id="dup-success"))
        r = x.handle(e(1, "scheduled_workflow_failed", 0))
        self.assertEqual(r["task"]["occurrence_count"], 2)
        self.assertEqual(set(r["task"]["message_ids"]), {"msg-1", "msg-2", "dup-success"})
        self.assertTrue(r["task"]["technical_recovery"])
        self.assertFalse(x._pending)

    def test_full_state_scheduled_all_orders(self):
        events = [e(1, "scheduled_workflow_failed", 0), e(2, "scheduled_workflow_failed", 1), e(3, "scheduled_workflow_succeeded", 2)]
        results = []
        for seq in itertools.permutations(events):
            x = E()
            for v in seq:
                x.handle(v)
            results.append(next(iter(x.tasks.values())).to_dict())
        self.assertTrue(all(v == results[0] for v in results))

    def test_full_state_pr_all_orders(self):
        events = [e(1, "pull_request_conflict", 0, entity_id="42", head_sha="aaaaaaa"), e(2, "pull_request_conflict", 1, entity_id="42", head_sha="bbbbbbb"), e(3, "pull_request_merged", 2, entity_id="42", head_sha="ccccccc")]
        results = []
        for seq in itertools.permutations(events):
            x = E()
            for v in seq:
                x.handle(v)
            results.append(next(iter(x.tasks.values())).to_dict())
        self.assertTrue(all(v == results[0] for v in results))

    def test_untrusted_mixed_key_types_rejected_consistently(self):
        v = e(1, "scheduled_workflow_failed")._payload(True)
        v.update({"unknown": "x", 1: "x"})
        with self.assertRaises(ValueError):
            S.from_untrusted_email(v)

    def test_duplicate_after_release_stays_idempotent(self):
        x = E()
        a = e(2, "scheduled_workflow_succeeded", 1)
        x.handle(a)
        x.handle(e(1, "scheduled_workflow_failed", 0))
        v = x.handle(replace(a, message_id="another-success"))
        self.assertEqual(v["action"], "duplicate")
        self.assertEqual(v["task"]["occurrence_count"], 2)
        self.assertIn("another-success", v["task"]["message_ids"])


if __name__ == "__main__":
    unittest.main()
