"""Characterize the offline model's trust boundary; not an authentication test."""
import unittest
from scripts import pr_scope_reservation as r
from scripts import pr_conflict_preflight as p

START = "2026-12-20T17:00:00Z"
LATER = "2026-12-20T17:05:00Z"
EXPIRED = "2026-12-20T17:30:00Z"
BASE = "a" * 40
SCOPE = ["docs/AI_HANDOVER.md"]


def reservation():
    return r.transition(r.empty(START), dict(op="acquire", id="lease-a",
        actor="chat-a", task="synthetic", base_sha=BASE, paths=SCOPE), START, 0)


class TrustBoundaryTests(unittest.TestCase):
    def test_self_asserted_actor_not_authenticated(self):
        ledger = reservation()
        # Two callers can supply the exact same strings; identical input is
        # deliberately indistinguishable. A match never authorizes publication.
        first = r.check(ledger, LATER, "lease-a", "chat-a", BASE, SCOPE)
        second = r.check(ledger, LATER, "lease-a", "chat-a", BASE, SCOPE)
        self.assertEqual(first, second)
        self.assertEqual(first["decision"], "RESERVATION_MATCH")
        self.assertIs(first["publication_authorized"], False)

    def test_copied_actor_can_request_release_in_model(self):
        ledger = reservation()
        released = r.transition(ledger, dict(op="release", id="lease-a",
                                actor="chat-a"), LATER, 1)
        self.assertEqual(released["records"][0]["status"], "released")
        self.assertEqual(ledger["records"][0]["status"], "held")

    def test_owner_review_boolean_not_authenticated(self):
        ledger = reservation()
        request = dict(op="revoke", id="lease-a", actor="synthetic-reviewer")
        with self.assertRaises(ValueError):
            r.transition(ledger, request, LATER, 1)
        # Explicit test flag: this is not evidence that the actual owner approved.
        result = r.transition(ledger, request, LATER, 1, owner_review=True)
        self.assertEqual(result["records"][0]["status"], "revoked")

    def test_caller_supplied_time_cannot_prove_freshness(self):
        ledger = reservation()
        expired = r.check(ledger, EXPIRED, "lease-a", "chat-a", BASE, SCOPE)
        replay = r.check(ledger, LATER, "lease-a", "chat-a", BASE, SCOPE)
        self.assertEqual(expired["decision"], "HOLD")
        self.assertEqual(replay["decision"], "RESERVATION_MATCH")
        self.assertIs(replay["publication_authorized"], False)

    def test_match_does_not_override_active_pr_overlap(self):
        ledger = reservation()
        match = r.check(ledger, LATER, "lease-a", "chat-a", BASE, SCOPE)
        report = p.evaluate(dict(repository=p.REPOSITORY, captured_at=LATER,
            main_before=BASE, main_after=BASE, base_sha=BASE,
            base_changed_paths=[], candidate_paths=SCOPE, inventory_complete=True,
            open_prs=[dict(number=1, state="open", head_sha="b"*40,
                           updated_at=START, files=SCOPE)]), p.timestamp(LATER))
        self.assertEqual(match["decision"], "RESERVATION_MATCH")
        self.assertEqual(report["decision"], "HOLD")
        self.assertIs(report["publication_authorized"], False)

    def test_match_does_not_override_changed_main(self):
        ledger = reservation()
        match = r.check(ledger, LATER, "lease-a", "chat-a", BASE, SCOPE)
        report = p.evaluate(dict(repository=p.REPOSITORY, captured_at=LATER,
            main_before="b"*40, main_after="b"*40, base_sha=BASE,
            base_changed_paths=["unrelated.md"], candidate_paths=SCOPE,
            inventory_complete=True, open_prs=[]), p.timestamp(LATER))
        self.assertEqual(match["decision"], "RESERVATION_MATCH")
        self.assertIn("candidate_base_not_current", report["holds"])
        self.assertIs(report["publication_authorized"], False)
