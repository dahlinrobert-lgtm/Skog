"""Fresh generation and terminal-only public release regressions (offline)."""
import copy
import unittest
from scripts import pr_advisory_pilot as q
from scripts import pr_advisory_release_review as gate
from scripts import pr_scope_reservation as r
from test_pr_advisory_pilot import fixture, evaluate
from test_pr_advisory_release_review import packet, eval_


def v2():
    e = fixture()
    for key in ("window_start", "window_end", "captured_at"):
        e[key] = e[key].replace("2026-12-20", "2026-12-23")
    e["preflight"]["captured_at"] = e["captured_at"]
    e["ledger"] = r.empty(e["window_start"])
    e.update(ref=q.NEXT_REF, pilot=q.NEXT_PILOT)
    return e


def v2_packet():
    x = packet()
    e = v2()
    e["ledger"] = evaluate(e, e["captured_at"])["plan"]["ledger"]
    for field in ("binding", "observation"):
        for key, value in x[field].items():
            if isinstance(value, str) and value.startswith("2026-12-20"):
                x[field][key] = value.replace("2026-12-20", "2026-12-23")
    x["binding"]["pilot"] = q.NEXT_PILOT
    e.update(operation="release", preflight=None, captured_at=x["observation"]["captured_at"])
    x["pilot"] = e
    return x


class GenerationTests(unittest.TestCase):
    def test_next_acquire_exact_target(self):
        e = v2()
        result = evaluate(e, e["captured_at"])
        self.assertEqual(result["plan"]["ref"], q.NEXT_REF)
        self.assertEqual(result["plan"]["ledger"]["records"][0]["task"], q.NEXT_PILOT)
        self.assertIs(result["mutation_authorized"], False)

    def test_mixed_target_rejected(self):
        for change in (dict(ref=q.REF), dict(pilot=q.PILOT), dict(ref="main")):
            e = dict(v2(), **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate(e, e["captured_at"])

    def test_legacy_reactivation_rejected(self):
        e = dict(v2(), ref=q.REF, pilot=q.PILOT)
        with self.assertRaises(ValueError):
            evaluate(e, e["captured_at"])

    def test_future_generation_cannot_replay_legacy_window(self):
        e = dict(fixture(), ref=q.NEXT_REF, pilot=q.NEXT_PILOT)
        with self.assertRaises(ValueError):
            evaluate(e, e["captured_at"])

    def test_old_ledger_cannot_cross_generation(self):
        e = v2()
        e["ledger"] = evaluate(e, e["captured_at"])["plan"]["ledger"]
        e["ledger"]["records"][0]["task"] = q.PILOT
        e["operation"] = "check"
        with self.assertRaises(ValueError):
            evaluate(e, e["captured_at"])

    def test_v2_direct_release_rejected(self):
        x = v2_packet()
        e = x["pilot"]
        with self.assertRaises(ValueError):
            evaluate(e, e["captured_at"])

    def test_terminal_review_only_plan(self):
        x = v2_packet()
        now = x["pilot"]["captured_at"]
        result = eval_(x, now=now)
        self.assertEqual(result["decision"], "REVIEW")
        result = eval_(x, result["review_digest"], now=now)
        self.assertEqual(result["decision"], "PROPOSED_UPDATE")
        self.assertEqual(result["plan"]["ref"], q.NEXT_REF)
        self.assertIs(result["mutation_authorized"], False)
        self.assertIs(result["plan"]["force"], False)

    def test_v2_open_pr_holds(self):
        x = v2_packet()
        x["observation"].update(state="open", merged=False, merged_at=None,
                                closed_at=None, merge_commit_sha=None)
        result = eval_(x, q.digest(x), now=x["pilot"]["captured_at"])
        self.assertEqual(result["decision"], "HOLD")
        self.assertIsNone(result["plan"])

    def test_cross_generation_receipt_rejected(self):
        x = v2_packet()
        x["binding"]["pilot"] = q.PILOT
        with self.assertRaises(ValueError):
            eval_(x, now=x["pilot"]["captured_at"])
