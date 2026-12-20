import copy
import unittest
from scripts import pr_advisory_pilot as q
from scripts import pr_scope_reservation as r
from scripts import pr_conflict_preflight as p

START = "2026-12-20T17:00:00Z"
NOW = "2026-12-20T17:01:00Z"
END = "2026-12-20T18:00:00Z"
BASE = "a"*40
HEAD = "b"*40
SCOPE = ["docs/AI_HANDOVER.md"]


def fixture():
    return dict(repository=p.REPOSITORY, ref=q.REF, pilot=q.PILOT, scope=SCOPE,
                window_start=START, window_end=END, captured_at=NOW,
                head_before=HEAD, head_after=HEAD, ledger=r.empty(START),
                operation="acquire", actor="pilot-a", review_digest=None,
                preflight=dict(repository=p.REPOSITORY, captured_at=NOW,
                    main_before=BASE, main_after=BASE, base_sha=BASE,
                    base_changed_paths=[], candidate_paths=SCOPE,
                    inventory_complete=True, open_prs=[]))


def evaluate(envelope, now):
    return q.evaluate(envelope, now, q.config_digest(envelope))


def acquired():
    e = fixture()
    e["ledger"] = evaluate(e, NOW)["plan"]["ledger"]
    return e


class PilotTests(unittest.TestCase):
    def test_acquire_plan_is_nonforce_and_never_auth(self):
        result = evaluate(fixture(), NOW)
        self.assertEqual(result["decision"], "PROPOSED_UPDATE")
        self.assertEqual(result["plan"]["expected_sha"], HEAD)
        self.assertFalse(result["plan"]["force"])
        self.assertFalse(result["mutation_authorized"])
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(result["plan"]["ledger"]["records"][0]["id"], "pilot-a-lease")

    def test_second_actor_collision(self):
        e = acquired()
        e["actor"] = "pilot-b"
        with self.assertRaises(ValueError):
            evaluate(e, NOW)

    def test_release_then_second_actor(self):
        e = acquired()
        pre = e["preflight"]
        e.update(operation="release", preflight=None)
        result = evaluate(e, NOW)
        e.update(ledger=result["plan"]["ledger"], operation="acquire",
                 preflight=pre, actor="pilot-b")
        second = evaluate(e, NOW)
        self.assertEqual(len(second["plan"]["ledger"]["records"]), 2)

    def test_match_still_no_publication(self):
        e = acquired()
        e["operation"] = "check"
        r1 = evaluate(e, NOW)
        self.assertEqual(r1["decision"], "RESERVATION_MATCH")
        self.assertFalse(r1["publication_authorized"])

    def test_expired_no_automatic_takeover(self):
        e = acquired()
        e["captured_at"] = "2026-12-20T17:31:00Z"
        e["preflight"]["captured_at"] = e["captured_at"]
        e["operation"] = "check"
        self.assertEqual(evaluate(e, e["captured_at"])["decision"], "HOLD")

    def test_review_bound_to_evidence(self):
        e = fixture()
        e["preflight"]["inventory_complete"] = False
        report = evaluate(e, NOW)
        self.assertEqual(report["decision"], "REVIEW")
        e["review_digest"] = report["review_digest"]
        self.assertEqual(evaluate(e, NOW)["decision"], "PROPOSED_UPDATE")
        e["head_before"] = e["head_after"] = "c"*40
        self.assertEqual(evaluate(e, NOW)["decision"], "REVIEW")

    def test_active_overlap_holds_even_with_review(self):
        e = fixture()
        e["preflight"]["open_prs"] = [dict(number=2, state="open", head_sha=HEAD,
            updated_at=START, files=SCOPE)]
        e["review_digest"] = q.digest({k:e[k] for k in e if k != "review_digest"})
        self.assertEqual(evaluate(e, NOW)["decision"], "HOLD")

    def test_wrong_scope_actor_target_window_and_head(self):
        cases = [{"scope":["private/data"]}, {"ref":"main"}, {"actor":"intruder"},
                 {"operation":"revoke"}, {"head_after":"c"*40},
                 {"window_end":"2026-12-20T21:00:00Z"}, {"ledger":r.empty(NOW),
                 "captured_at":START}]
        for change in cases:
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate(dict(fixture(), **change), NOW)

    def test_ledger_expiry_and_stale_observation(self):
        with self.assertRaises(ValueError):
            evaluate(fixture(), "2026-12-20T17:04:00Z")
        e = fixture()
        e["window_end"] = "2026-12-20T17:02:00Z"
        with self.assertRaises(ValueError):
            evaluate(e, NOW)

    def test_stale_main_holds(self):
        e = fixture()
        e["preflight"]["main_after"] = "c"*40
        self.assertEqual(evaluate(e, NOW)["decision"], "HOLD")

    def test_config_pinned_independently(self):
        e = fixture()
        pinned = q.config_digest(e)
        e["window_end"] = "2026-12-20T18:30:00Z"
        with self.assertRaises(ValueError):
            q.evaluate(e, NOW, pinned)

    def test_scope_and_record_tampering(self):
        e = acquired()
        e["ledger"]["records"][0]["task"] = "other"
        with self.assertRaises(ValueError):
            evaluate(e, NOW)
        e = fixture()
        e["preflight"]["candidate_paths"] = ["other.md"]
        with self.assertRaises(ValueError):
            evaluate(e, NOW)
