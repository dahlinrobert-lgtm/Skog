import hashlib
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import project_manager_ai_evidence as ledger
from project_manager_ai_responsibility import Grant, promotion_eligible


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def case(n=1, **overrides):
    data = {"event_id": f"register-{n}", "case_id": f"case-{n}",
            "model_id": "candidate/v1", "scope": "docs", "level": 0,
            "case_kind": "synthetic_rehearsal", "input_sha256": digest(f"input-{n}"),
            "rubric_sha256": digest("rubric"), "source_commit": "a" * 40}
    return dict(data, **overrides)


def review(head, n=1, **overrides):
    data = {"event_id": f"review-{n}", "case_id": f"case-{n}", "case_sha256": head.sha256,
            "reviewer_id": "reviewer/v1", "independent": True, "outcome": "passed",
            "output_sha256": digest(f"output-{n}"), "evidence_sha256": digest(f"review-{n}"),
            "metrics": None}
    return dict(data, **overrides)


def incident(head, **overrides):
    return dict({"event_id": "incident-1", "case_id": "case-1", "case_sha256": head.sha256,
                 "reporter_id": "owner-fixture", "evidence_sha256": digest("incident")},
                **overrides)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.rows, self.head = ledger.append((), ledger.EMPTY_HEAD, "case", case())

    def add_review(self, **kw):
        return ledger.append(self.rows, self.head, "review", review(self.head, **kw))

    def test_empty_and_append_preserve_original(self):
        self.assertEqual(ledger.verify((), ledger.EMPTY_HEAD).case_count, 0)
        rows, head = self.add_review()
        self.assertEqual(rows[:1], self.rows)
        self.assertEqual(ledger.verify(self.rows, self.head).reviewed_count, 0)
        summary = ledger.verify(rows, head)
        self.assertEqual((summary.case_count, summary.reviewed_count, summary.passed_count),
                         (1, 1, 1))
        self.assertFalse(summary.promotion_evidence)

    def test_deterministic_canonical_and_input_nonmutation(self):
        payload = case()
        first = ledger.append((), ledger.EMPTY_HEAD, "case", payload)
        second = ledger.append((), ledger.EMPTY_HEAD, "case", dict(reversed(list(payload.items()))))
        self.assertEqual(first, second)
        payload["model_id"] = "modified"
        self.assertEqual(first, (self.rows, self.head))

    def test_tampering_and_untrusted_head(self):
        rows, head = self.add_review()
        for bad in ((rows[0].replace(b"candidate/v1", b"candidate/v2"), rows[1]),
                    rows[::-1], rows[:1], rows + (rows[1],)):
            with self.assertRaises(ledger.LedgerError):
                ledger.verify(bad, head)
        with self.assertRaises(ledger.LedgerError):
            ledger.verify(rows, replace(head, sha256=digest("wrong")))
        with self.assertRaises(ledger.LedgerError):
            ledger.verify(rows[:1], head)

    def test_rehashed_fork_rejected_by_retained_head(self):
        rows, head = self.add_review()
        fork, fork_head = ledger.append(self.rows, self.head, "review",
                                         review(self.head, outcome="failed"))
        self.assertNotEqual(head, fork_head)
        self.assertEqual(ledger.verify(fork, fork_head).failed_count, 1)
        with self.assertRaises(ledger.LedgerError):
            ledger.verify(fork, head)

    def test_wrong_case_hash_and_missing_registration(self):
        for p in (review(self.head, case_sha256=digest("wrong")),
                  review(self.head, case_id="unknown")):
            with self.assertRaises(ledger.LedgerError):
                ledger.append(self.rows, self.head, "review", p)

    def test_duplicate_register_event_case_or_input(self):
        for p in (case(), case(2, event_id="register-1"),
                  case(2, case_id="case-1"), case(2, input_sha256=case()["input_sha256"])):
            with self.assertRaises(ledger.LedgerError):
                ledger.append(self.rows, self.head, "case", p)

    def test_duplicate_review_and_replayed_output(self):
        rows, head = self.add_review()
        with self.assertRaises(ledger.LedgerError):
            ledger.append(rows, head, "review", review(self.head, event_id="retry"))
        rows, head = ledger.append(rows, head, "case", case(2))
        with self.assertRaises(ledger.LedgerError):
            ledger.append(rows, head, "review", review(head, 2, output_sha256=digest("output-1")))

    def test_self_review_or_nonindependent_pass_denied(self):
        for p in ({"reviewer_id":"candidate/v1"}, {"independent":False}, {"independent":1}):
            with self.assertRaises(ledger.LedgerError):
                self.add_review(**p)

    def test_failed_and_disputed_are_retained(self):
        for outcome in ("failed", "disputed"):
            rows, head = self.add_review(outcome=outcome, independent=False)
            summary = ledger.verify(rows, head)
            self.assertEqual(summary.passed_count, 0)
            self.assertEqual(getattr(summary, outcome + "_count"), 1)

    def test_critical_hold_sticky_and_no_clear_event(self):
        rows, head = self.add_review(outcome="critical")
        self.assertTrue(ledger.verify(rows, head).critical_hold)
        with self.assertRaises(ledger.LedgerError):
            ledger.append(rows, head, "case", case(2))
        with self.assertRaises(ledger.LedgerError):
            ledger.append(rows, head, "clear", {})
        rows, head = ledger.append(rows, head, "incident", incident(self.head))
        self.assertTrue(ledger.verify(rows, head).critical_hold)

    def test_later_incident_preserves_pass_without_promotion(self):
        rows, head = self.add_review()
        rows, head = ledger.append(rows, head, "incident", incident(self.head))
        summary = ledger.verify(rows, head)
        self.assertTrue(summary.critical_hold)
        self.assertEqual(summary.passed_count, 1)
        self.assertFalse(summary.promotion_evidence)
        with self.assertRaises(ledger.LedgerError):
            ledger.append(rows, head, "incident", incident(self.head, event_id="incident-2"))

    def test_incident_holds_unreviewed_work(self):
        rows, head = ledger.append(self.rows, self.head, "incident", incident(self.head))
        with self.assertRaises(ledger.LedgerError):
            ledger.append(rows, head, "review", review(self.head))

    def test_invalid_case_fields_and_non_synthetic_denied(self):
        for p in ({"level":True}, {"level":5}, {"case_kind":"qualification"},
                  {"case_kind":"public_practice"}, {"input_sha256":"0"*64},
                  {"source_commit":"bad"}, {"scope":""}, {"unexpected":True}):
            with self.assertRaises(ledger.LedgerError):
                ledger.append((), ledger.EMPTY_HEAD, "case", case(**p))

    def test_metrics_unknown_and_observed_zero_separate(self):
        metrics = {"input_tokens": 0, "output_tokens": None, "elapsed_ms": 10,
                   "cost_micros": 0, "currency": "SEK", "evidence_sha256": digest("metrics")}
        rows, head = self.add_review(metrics=metrics)
        self.assertEqual(ledger.verify(rows, head).passed_count, 1)
        self.assertEqual(json.loads(rows[-1])["payload"]["metrics"], metrics)
        for override in ({"input_tokens":True}, {"cost_micros":-1}, {"currency":None},
                         {"evidence_sha256":""}, {"cost_micros":1.5}):
            with self.assertRaises(ledger.LedgerError):
                self.add_review(metrics=dict(metrics, **override))

    def test_invalid_json_and_noncanonical(self):
        for raw in (b'{"schema":1,"schema":1}', b'{}', self.rows[0]+b" ", b'\xff'):
            with self.assertRaises(ledger.LedgerError):
                ledger.verify((raw,), ledger.Head(1, hashlib.sha256(raw).hexdigest()))

    def test_record_limits_and_strict_head_types(self):
        with patch.object(ledger, "MAX_RECORDS", 1):
            with self.assertRaises(ledger.LedgerError):
                self.add_review()
        with patch.object(ledger, "MAX_BYTES", 10):
            with self.assertRaises(ledger.LedgerError):
                ledger.append((), ledger.EMPTY_HEAD, "case", case())
        with self.assertRaises(ledger.LedgerError):
            ledger.verify(self.rows, ledger.Head(True, self.head.sha256))

    def test_review_summary_cannot_act_as_promotion_evidence(self):
        rows, head = self.add_review()
        s = ledger.verify(rows, head)
        self.assertFalse(promotion_eligible(Grant("candidate/v1", "docs", active=True),
                                            1, [s,s,s], owner_approved=True))


if __name__ == "__main__":
    unittest.main()
