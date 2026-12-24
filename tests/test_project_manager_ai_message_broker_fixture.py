"""Finite local broker exercise. All identity, clock and grants are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_message_broker_fixture import (
    ActorContext, BrokerFixture, Grant, Head, MAX_TTL, OWNER, OwnerConsent, Revocation,
    SOURCE, VIEW_SHA, grant_sha256,
)
from project_manager_ai_message_text_view import DISPLAY_ID, MESSAGE_ID, WORK_ID, Review

FIXTURES = Path(__file__).resolve().parents[1] / "docs/ai-reviews/fixtures"
G1 = Grant("mock-grant-main", "mock-actor-main", "main_ai", SOURCE, VIEW_SHA,
           100, 100 + MAX_TTL, ("read", "receipt"))
G2 = replace(G1, grant_id="mock-grant-reserve", actor_id="mock-actor-reserve", slot="reserve_ai")
A1 = ActorContext(G1.grant_id, G1.actor_id, G1.slot)
A2 = ActorContext(G2.grant_id, G2.actor_id, G2.slot)
R1 = Revocation(OWNER, grant_sha256(G1))


def consent(g):
    return OwnerConsent(OWNER, grant_sha256(g), True)


def receipt(**changes):
    obj = dict(status="UTKAST", work_id=WORK_ID, message_id=MESSAGE_ID,
               display_id=DISPLAY_ID, challenge="A1E2E7946975",
               reception_mode="text_only_or_summary")
    obj.update(changes)
    return json.dumps(obj).encode()


class BrokerFixtureTests(unittest.TestCase):
    def setUp(self):
        self.raw = (FIXTURES / "mock-shared-read-001.json").read_bytes()
        self.view = (FIXTURES / "mock-shared-view-001.txt").read_text(encoding="utf-8")
        self.broker = self.create()
        self.genesis = self.broker.snapshot()

    def create(self, grants=(G1, G2), consents=None, raw=None, view=None):
        return BrokerFixture(self.raw if raw is None else raw,
                             self.view if view is None else view, grants,
                             tuple(consent(g) for g in grants) if consents is None else consents)

    def assert_inert(self, result):
        self.assertEqual(result.status, "HOLD")
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(result, flag), False)

    def post(self, *, actor=A1, now=101, key="mock-request-1", raw=None, expected=None):
        r = self.broker.submit(self.broker.snapshot().head if expected is None else expected,
                               actor, now, key, receipt() if raw is None else raw)
        self.assert_inert(r)
        self.assertIsNone(r.content)
        return r

    def test_exact_source_and_view_pinned(self):
        for raw, view in ((self.raw[:-1], self.view), (self.raw, self.view[:-1]),
                          (self.raw, "summary")):
            with self.assertRaises(ValueError):
                self.create(raw=raw, view=view)

    def test_exact_consent_and_no_unapproved_or_duplicate_grants(self):
        c1, c2 = consent(G1), consent(G2)
        for consents in ((), (c2, c1), (replace(c1, approved=False), c2),
                         (replace(c1, owner_id="mock-other"), c2)):
            with self.assertRaises(ValueError):
                self.create(consents=consents)
        for second in (G1, replace(G2, actor_id=G1.actor_id), replace(G2, slot=G1.slot)):
            with self.assertRaises(ValueError):
                self.create(grants=(G1, second))

    def test_grant_scope_and_lifetime(self):
        for g in (replace(G1, expires_at=401), replace(G1, expires_at=100),
                  replace(G1, operations=("write",)), replace(G1, view_sha256="0"*64),
                  replace(G1, source=replace(SOURCE, revision="a"*40)),
                  replace(G1, issued_at=True), replace(G1, actor_id=OWNER)):
            with self.assertRaises(ValueError):
                grant_sha256(g)

    def test_read_only_no_mutation_repeated_two_slots(self):
        for actor in (A1, A1, A2):
            r = self.broker.read(self.genesis.head, actor, 101)
            self.assert_inert(r)
            self.assertEqual(r.reason, "synthetic_read_only")
            self.assertEqual(r.content, self.view)
            self.assertEqual(self.broker.snapshot(), self.genesis)

    def test_injected_actor_scope_is_separate_from_body(self):
        for actor in (None, replace(A1, slot=G2.slot),
                      replace(A1, actor_id=G2.actor_id), replace(A1, grant_id=G2.grant_id)):
            r = self.broker.read(self.genesis.head, actor, 101)
            self.assert_inert(r)
            self.assertIsNone(r.content)
            self.assertNotEqual(self.post(actor=actor).reason, "synthetic_receipt_observed")
        self.assertEqual(self.broker.snapshot(), self.genesis)

    def test_read_only_scope_rejects_receipt(self):
        self.broker = self.create(grants=(replace(G1, operations=("read",)),))
        s = self.broker.snapshot()
        self.assertEqual(self.broker.read(s.head, A1, 101).content, self.view)
        self.assertEqual(self.post().reason, "operation_denied")
        self.assertEqual(self.broker.snapshot(), s)

    def test_expires_at_exclusive_and_unknown_clock(self):
        self.assertEqual(self.broker.read(self.genesis.head, A1, 399).content, self.view)
        for now in (400, 401, 99, None, True, 101.0):
            r = self.broker.read(self.genesis.head, A1, now)
            self.assert_inert(r)
            self.assertIsNone(r.content)
            self.assertNotEqual(self.post(now=now).reason, "synthetic_receipt_observed")
        self.assertEqual(self.broker.snapshot(), self.genesis)

    def test_first_receipt_append_only_and_two_slots(self):
        a = self.post()
        self.assertEqual(a.observation, "TEXT_MATCH_ONLY")
        first = self.broker.snapshot()
        self.assertEqual(first.head.count, 1)
        self.assertEqual(first.events[0].evidence_sha256, hashlib.sha256(receipt()).hexdigest())
        self.assertEqual(self.post(actor=A2, now=102).observation, "TEXT_MATCH_ONLY")
        both = self.broker.snapshot()
        self.assertEqual(both.head.count, 2)
        self.assertEqual(both.events[:1], first.events)

    def test_exact_replay_conflict_and_no_replacement(self):
        self.post()
        first = self.broker.snapshot()
        self.assertEqual(self.post(now=102).reason, "exact_replay")
        for key, raw in (("mock-new-request", receipt()), ("mock-request-1", receipt(challenge="wrong"))):
            self.assertEqual(self.post(now=103, key=key, raw=raw).reason, "terminal_receipt_conflict")
        self.assertEqual(self.broker.snapshot(), first)

    def test_unknown_and_malformed_receipt_terminal_not_promoted(self):
        for raw, category in ((receipt(challenge="unknown"), "UNKNOWN"),
                              (b"{}", "REJECT"), (receipt(sha256=SOURCE.sha256), "REJECT")):
            self.broker = self.create()
            r = self.post(raw=raw)
            self.assertEqual(r.observation, category)
            first = self.broker.snapshot()
            self.assertEqual(self.post(key="mock-second").reason, "terminal_receipt_conflict")
            self.assertEqual(self.broker.snapshot(), first)

    def test_invalid_budget_key_and_receipt_type_no_write(self):
        for key, raw in (("arbitrary", receipt()), ("mock-valid", b""), ("mock-valid", b"x"*2049),
                         ("mock-valid", receipt().decode())):
            self.assertEqual(self.post(key=key, raw=raw).reason, "receipt_scope_or_size")
        self.assertEqual(self.broker.snapshot(), self.genesis)

    def test_review_unexpected_no_write(self):
        with patch("project_manager_ai_message_broker_fixture.review",
                   return_value=Review("unexpected")):
            self.assertEqual(self.post().reason, "review_unexpected")
        self.assertEqual(self.broker.snapshot(), self.genesis)

    def test_stale_head_and_noncanonical_count_denied(self):
        self.post()
        s = self.broker.snapshot()
        for h in (self.genesis.head, Head(True, s.head.sha256),
                  Head(1, "0"*64)):
            self.assertEqual(self.post(expected=h, actor=A2).reason, "stale_head")
            self.assertIsNone(self.broker.read(h, A2, 101).content)
        self.assertEqual(self.broker.snapshot(), s)

    def test_clock_rollback_after_write(self):
        self.post(now=150)
        s = self.broker.snapshot()
        self.assertEqual(self.post(now=149, actor=A2).reason, "clock_unknown_or_rollback")
        self.assertIsNone(self.broker.read(s.head, A2, 149).content)
        self.assertEqual(self.broker.snapshot(), s)

    def test_revocation_preserves_receipt_and_blocks_new_reads_replay(self):
        self.post()
        s = self.broker.snapshot()
        r = self.broker.revoke(s.head, R1, 102)
        self.assert_inert(r)
        self.assertEqual(r.reason, "synthetic_revoked")
        after = self.broker.snapshot()
        self.assertEqual(after.events[:1], s.events)
        self.assertEqual(after.head.count, 2)
        self.assertIsNone(self.broker.read(after.head, A1, 103).content)
        self.assertEqual(self.post(now=103).reason, "revoked")
        self.assertEqual(self.broker.revoke(after.head, R1, 103).reason, "already_revoked")
        self.assertEqual(self.broker.snapshot(), after)
        self.assertEqual(self.broker.read(after.head, A2, 103).content, self.view)

    def test_revocation_needs_separate_owner_and_pin(self):
        for r in (None, ActorContext(G1.grant_id, OWNER, G1.slot),
                  replace(R1, owner_id="mock-other"), replace(R1, grant_sha256="0"*64)):
            x = self.broker.revoke(self.genesis.head, r, 101)
            self.assert_inert(x)
            self.assertNotEqual(x.reason, "synthetic_revoked")
        self.assertEqual(self.broker.snapshot(), self.genesis)

    def test_revocation_before_receipt_and_after_expiry(self):
        for now in (101, 401):
            self.broker = self.create()
            s = self.broker.snapshot()
            self.assertEqual(self.broker.revoke(s.head, R1, now).reason, "synthetic_revoked")
            self.assertEqual(self.post(now=now).reason, "revoked")
            self.assertEqual(len(self.broker.snapshot().events), 1)

    def test_concurrent_compare_and_swap_one_winner(self):
        def run(actor):
            return self.broker.submit(self.genesis.head, actor, 101, "mock-race", receipt())
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(run, (A1, A2)))
        self.assertEqual(sorted(r.reason for r in outcomes),
                         ["stale_head", "synthetic_receipt_observed"])
        self.assertEqual(self.broker.snapshot().head.count, 1)
        for r in outcomes:
            self.assert_inert(r)

    def test_new_instance_is_not_durable_custody(self):
        self.post()
        other = self.create()
        self.assertEqual(other.snapshot(), self.genesis)
        self.assertNotEqual(other.snapshot(), self.broker.snapshot())


if __name__ == "__main__":
    unittest.main()
