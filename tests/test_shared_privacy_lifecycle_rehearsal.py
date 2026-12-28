"""Pure invented lifecycle metadata and existing synthetic continuity integration."""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import unittest

from scripts import shared_field_privacy_rehearsal as p01
from scripts import shared_privacy_lifecycle_rehearsal as m
from scripts import lansstyrelsen_production_field_register as p1b
from scripts import nature_snapshot_continuity_rehearsal as continuity

ROOT = Path(__file__).resolve().parents[1]
P0 = ROOT / "docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_V1.json"


def digest(label):
    return hashlib.sha256(("invented-lifecycle:" + label).encode()).hexdigest()


def target(source=p01.PROFILES[0], view="diary_state", field="status",
           cls="scoped_context", alias="synthetic-item-a"):
    return m.Target(p01.UseKey(source, p01.FIXTURE_VERSION, view, field,
                               p01.CLASSES[cls][0], "persist", p01.FIXTURE_SURFACE), alias)


def lanes(revision):
    return tuple((lane, digest(f"{revision}:{lane}")) for lane in m.LANES)


def state(t=None):
    return m.Fence(t or target(), 1, "active", lanes(1), digest("decision-1"), 1, 30, 25, False)


def action(s, kind="correct", tick=10):
    return m.Action(s.target, s.generation, s.generation + 1, s.decision_receipt,
                    digest(f"decision-{s.generation+1}"), kind, tick, tick + 10,
                    lanes(s.generation + 1) if kind == "correct" else ())


def copy(s, lane):
    return m.Copy(s.target, s.generation, lane, dict(s.lane_digests).get(lane, digest("absent")))


class PrivacyLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = P0.read_bytes()
        cls.inherited = p1b.REGISTER.read_bytes()

    def hold(self, result):
        self.assertEqual(result.gate.decision, "HOLD")
        self.assertTrue(all(v is False for k, v in vars(result.gate).items()
                            if k.endswith("_allowed") or k == "authority_verified"))
        return result

    def change(self, s, a, candidate=None, actual=None, as_of=10):
        return self.hold(m.propose(self.policy, self.inherited, s, s if actual is None else actual,
                                   a, a if candidate is None else candidate, as_of))

    def checked(self, s, c, as_of=10, actual=None):
        return self.hold(m.check_copy(self.policy, self.inherited, s,
                                      s if actual is None else actual, c, as_of))

    def reject(self, result, reason):
        self.assertEqual((result.gate.classification, result.gate.reason), ("unverified", reason))
        self.assertIsNone(result.state)
        self.assertFalse(result.fixture_copy_consistent)

    def test_current_copy_all_positive_fixture_lanes(self):
        s = state()
        for lane in m.LANES:
            with self.subTest(lane=lane):
                self.assertTrue(self.checked(s, copy(s, lane)).fixture_copy_consistent)

    def test_raw_log_and_unknown_never_admitted(self):
        s = state()
        for lane in (*m.DENIED_LANES, "other"):
            self.reject(self.checked(s, copy(s, lane)), "lane_not_admitted")

    def test_correction_increments_and_preserves_deadlines(self):
        s = state()
        r = self.change(s, action(s))
        self.assertEqual(r.gate.classification, "synthetic_fence_proposed")
        self.assertEqual((r.state.generation, r.state.status), (2, "active"))
        self.assertEqual((r.state.retention_until_tick, r.state.review_until_tick), (30, 25))
        self.assertEqual(s.lane_digests, lanes(1))
        for lane in m.LANES:
            self.reject(self.checked(r.state, copy(s, lane)), "copy_generation")
            self.assertTrue(self.checked(r.state, copy(r.state, lane)).fixture_copy_consistent)

    def test_old_digest_relabelled_new_generation_rejected(self):
        s = state()
        n = self.change(s, action(s)).state
        for lane in m.LANES:
            self.reject(self.checked(n, replace(copy(s, lane), generation=2)), "copy_digest")

    def test_erase_blocks_all_lanes_including_restore(self):
        s = state()
        n = self.change(s, action(s, "erase")).state
        self.assertEqual((n.status, n.lane_digests), ("erased", ()))
        for lane in m.LANES:
            self.reject(self.checked(n, copy(s, lane)), "fence_suppressed")
            self.reject(self.checked(n, replace(copy(s, lane), generation=2)), "fence_suppressed")
        self.reject(self.change(n, action(n, tick=11), as_of=11), "erasure_terminal")

    def test_restriction_not_restored_by_correction(self):
        s = state()
        n = self.change(s, action(s, "restrict")).state
        self.assertEqual(n.status, "restricted")
        self.reject(self.checked(n, copy(s, "backup")), "fence_suppressed")
        self.reject(self.change(n, action(n, tick=11), as_of=11), "correction_not_current")
        self.assertEqual(self.change(n, action(n, "erase", 11), as_of=11).state.status, "erased")

    def test_preservation_conflict_does_not_cancel_suppression(self):
        s = replace(state(), preservation_required=True)
        self.reject(self.change(s, action(s, "erase")), "preservation_conflict")
        n = self.change(s, action(s, "restrict")).state
        self.assertTrue(n.preservation_required)
        self.assertEqual(n.status, "restricted")

    def test_retention_deadline_not_automatic_erase(self):
        s = state()
        self.reject(self.checked(s, copy(s, "cache"), as_of=30), "retention_or_review_expired")
        self.reject(self.change(s, action(s, "retention_expiry", 29), as_of=30), "expiry_not_due")
        n = self.change(s, action(s, "retention_expiry", 30), as_of=30).state
        self.assertEqual(n.status, "restricted")
        self.assertEqual(n.retention_until_tick, 30)
        self.assertEqual(s.status, "active")

    def test_review_expiry_even_before_retention(self):
        s = state()
        self.reject(self.checked(s, copy(s, "backup"), as_of=25), "retention_or_review_expired")
        self.reject(self.change(s, action(s, tick=25), as_of=25), "correction_not_current")

    def test_action_stale_or_future(self):
        s = state()
        self.reject(self.change(s, action(s, tick=11)), "action_time")
        self.reject(self.change(s, replace(action(s), valid_until_tick=10)), "action_time")
        self.reject(self.change(s, action(s, tick=1)), "action_time")

    def test_generation_skip_boolean_and_replay(self):
        s = state()
        a = action(s)
        self.reject(self.change(s, replace(a, next_generation=3)), "action_generation")
        self.reject(self.change(s, replace(a, prior_generation=True)), "action_generation")
        n = self.change(s, a).state
        self.reject(self.change(n, a, as_of=11), "action_generation")

    def test_missing_or_reused_decision_receipt(self):
        s = state()
        a = action(s)
        self.reject(self.change(s, replace(a, decision_receipt=s.decision_receipt)), "action_receipt")
        self.reject(self.change(s, replace(a, decision_receipt="x")), "action_receipt")
        self.reject(self.change(s, replace(a, prior_receipt=digest("wrong"))), "action_generation")

    def test_expected_action_is_independent(self):
        s = state()
        a = action(s)
        candidate = replace(a, decision_receipt=digest("other"))
        self.reject(self.change(s, a, candidate), "current_action_mismatch")

    def test_old_head_vs_independent_current_denied(self):
        s = state()
        n = self.change(s, action(s)).state
        self.reject(self.checked(n, copy(s, "backup"), actual=s), "current_fence_mismatch")
        self.reject(self.change(n, action(n, tick=11), actual=s, as_of=11),
                    "current_fence_mismatch")

    def test_scope_and_unaffected_other_source(self):
        s = state()
        other = state(target(p01.PROFILES[1], p01.FIXTURE_GROUP_VIEW,
                             p01.GROUPS[0][2][0]))
        self.reject(self.change(s, action(other)), "action_scope")
        self.reject(self.checked(s, copy(other, "backup")), "copy_scope")
        self.change(s, action(s, "erase"))
        self.assertTrue(self.checked(other, copy(other, "backup")).fixture_copy_consistent)

    def test_alias_and_field_scope(self):
        s = state()
        for t in (target(alias="synthetic-item-b"),
                  target(field="source_date")):
            self.reject(self.checked(s, copy(state(t), "cache")), "copy_scope")

    def test_production_and_wrong_product_rejected(self):
        s = state()
        t = replace(s.target, use=replace(s.target.use, product_version="production"))
        self.reject(self.checked(state(t), copy(state(t), "cache")), "fixture_context_only")
        t = replace(s.target, use=replace(s.target.use, source_id="lantmateriet.fastighetsindelning_direkt"))
        self.reject(self.checked(state(t), copy(state(t), "cache")), "unknown_field")
        t = replace(s.target, use=replace(s.target.use, purpose_id="other-purpose"))
        self.reject(self.checked(state(t), copy(state(t), "cache")), "purpose_mismatch")

    def test_copy_digests_not_interchangeable(self):
        s = state()
        c = replace(copy(s, "cache"), digest=dict(s.lane_digests)["index"])
        self.reject(self.checked(s, c), "copy_digest")
        self.reject(self.checked(s, replace(copy(s, "cache"), generation=True)), "copy_generation")
        self.reject(self.checked(s, replace(copy(s, "cache"), generation=2)), "copy_generation")

    def test_lane_completeness_and_replacement_freshness(self):
        s = state()
        a = action(s)
        self.reject(self.change(s, replace(a, replacement_digests=lanes(1))), "replacement_not_fresh")
        self.reject(self.change(s, replace(a, replacement_digests=lanes(2)[:-1])), "lane_coverage")
        self.reject(self.change(s, replace(a, replacement_digests=lanes(2)[::-1])), "lane_digest")
        self.reject(self.change(s, replace(action(s, "erase"), replacement_digests=lanes(2))),
                    "unexpected_replacement")

    def test_malformed_fence_and_suppressed_digests(self):
        s = state()
        self.reject(self.checked(replace(s, status="erased"), copy(s, "cache")), "suppressed_has_projection")
        self.reject(self.checked(replace(s, preservation_required=1), copy(s, "cache")), "fence_fields")
        self.reject(self.checked(s, copy(s, "cache"), as_of=True), "current_time")

    def test_policy_pin_and_authority_injection(self):
        s = state()
        self.reject(self.hold(m.check_copy(self.policy + b" ", self.inherited, s, s,
                                           copy(s, "cache"), 10)), "policy_pin")
        self.reject(self.change(s, action(s), {"authorized": True}), "action_shape")

    def test_source_absence_and_baseline_never_privacy_decision(self):
        s = state()
        for code in m.OBSERVATIONS:
            r = self.hold(m.observe(self.policy, self.inherited, s, s, code, 10))
            self.assertEqual(r.gate.classification, "synthetic_source_observation_no_fence_change")
            self.assertIs(r.state, s)
        self.reject(self.hold(m.observe(self.policy, self.inherited, s, s, "erase", 10)),
                    "unknown_observation_code")

    def test_real_synthetic_continuity_incomplete_and_baseline(self):
        s = state()
        ledger = continuity.new_ledger("synthetic-diary-search")
        for i, complete, records in ((1, True, [{"id":"synthetic-x", "value":"synthetic-y"}]),
                                      (2, False, []), (3, True, [])):
            stamp = f"2000-01-0{i}T00:00:00Z"
            run = f"synthetic-run-{i}"
            raw = json.dumps(dict(schema=1, source=ledger.source, run_id=run,
                                  observed_at=stamp, complete=complete,
                                  expected_count=len(records), records=records)).encode()
            intent = continuity.Intent(ledger.source, run, stamp, hashlib.sha256(raw).hexdigest(),
                                       ledger.revision)
            d = continuity.propose(ledger, intent, raw)
            ledger = d.ledger
            self.assertEqual(d.new_transitions, ())
            self.assertEqual(ledger.state, (("synthetic-x", "synthetic-y"),))
            r = self.hold(m.observe(self.policy, self.inherited, s, s, d.code, 10))
            self.assertIs(r.state, s)

    def test_consecutive_corrections_never_accept_old_backup(self):
        one = state()
        two = self.change(one, action(one)).state
        three = self.change(two, action(two, tick=11), as_of=11).state
        self.assertEqual(three.generation, 3)
        for previous in (one, two):
            self.reject(self.checked(three, copy(previous, "backup"), as_of=11), "copy_generation")
        self.assertTrue(self.checked(three, copy(three, "backup"), as_of=11).fixture_copy_consistent)

    def test_complete_source_removal_is_not_privacy_erasure(self):
        s = state()
        ledger = continuity.new_ledger("synthetic-project-layer")
        for i, ids in ((1, ("synthetic-a", "synthetic-b")), (2, ("synthetic-b",))):
            stamp = f"2000-01-0{i}T00:00:00Z"
            run = f"synthetic-run-{i}"
            raw = json.dumps(dict(schema=1, source=ledger.source, run_id=run,
                                  observed_at=stamp, complete=True, expected_count=len(ids),
                                  records=[{"id": k, "value": "synthetic-value"} for k in ids])).encode()
            intent = continuity.Intent(ledger.source, run, stamp, hashlib.sha256(raw).hexdigest(),
                                       ledger.revision)
            d = continuity.propose(ledger, intent, raw)
            ledger = d.ledger
            if i == 2:
                self.assertEqual(d.new_transitions[0].kind, "removed_from_source")
            r = self.hold(m.observe(self.policy, self.inherited, s, s, d.code, 10))
            self.assertIs(r.state, s)

    def test_observation_cannot_resurrect_erased_candidate(self):
        s = state()
        n = self.change(s, action(s, "erase")).state
        r = self.hold(m.observe(self.policy, self.inherited, n, n, "OBSERVED", 11))
        self.assertIs(r.state, n)
        self.reject(self.checked(n, copy(s, "backup"), as_of=11), "fence_suppressed")


if __name__ == "__main__":
    unittest.main()
