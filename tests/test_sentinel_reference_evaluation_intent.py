from dataclasses import replace
import json
import unittest

from scripts.sentinel_reference_evaluation_intent import (
    SyntheticEvaluationIntent, freeze_synthetic_evaluation_intent,
    verify_synthetic_evaluation_intent,
)
from scripts.sentinel_reference_post_review import audit_synthetic_post_review
from scripts.sentinel_reference_blind_batch import SyntheticBatchAssignment
from test_sentinel_reference_post_review import (
    base_candidates, context, prepare, submission, change_assignment, sha,
)

INTENT = SyntheticEvaluationIntent("intent-a", "run-a", "a"*64, "b"*64)


def reviewed(ctx, submissions=None):
    prepared = prepare(ctx, submissions)
    report = audit_synthetic_post_review(**prepared)
    return prepared | {"report": report, "expected_report_sha256": sha(report), "intent": INTENT}


class EvaluationIntent(unittest.TestCase):
    def freeze(self, ctx):
        raw = freeze_synthetic_evaluation_intent(**ctx)
        obj = json.loads(raw)
        for flag in ("actual_model_bytes_verified", "actual_protocol_bytes_verified", "trusted_time_verified",
                     "durable_custody_verified", "one_use_consumption_verified", "statistical_independence_verified",
                     "real_reference_verified", "model_evaluation_authorized"):
            self.assertIs(obj[flag], False)
        self.assertTrue(obj["private_reference_artifact"])
        return raw, obj

    def test_exact_whole_groups_and_fixed_binary_scope(self):
        ctx = reviewed(context())
        _, obj = self.freeze(ctx)
        self.assertEqual(obj["binary_test_candidate_group_count"], 2)
        self.assertEqual(obj["binary_test_group_ids"], ["duplicate", "neg"])
        self.assertEqual(obj["other_change_test_group_ids"], ["other"])
        self.assertEqual(len(obj["reviewed_groups"]), 5)
        self.assertEqual(sum(len(g["row_ids"]) for g in obj["reviewed_groups"]), 6)
        g = next(g for g in obj["reviewed_groups"] if g["group_id"] == "duplicate")
        self.assertEqual(g["row_ids"], ["duplicate", "pos"])
        self.assertEqual(g["reviewed_fixture_class"], "positive_harvest")

    def test_exact_upstream_model_and_protocol_pins(self):
        ctx = reviewed(context())
        _, obj = self.freeze(ctx)
        for key, expected in (("post_review_report_sha256", ctx["expected_report_sha256"]),
                             ("selection_sha256", ctx["selection_sha256"]),
                             ("plan_sha256", ctx["expected_plan_sha256"]),
                             ("batch_receipt_sha256", ctx["expected_receipt_sha256"]),
                             ("model_sha256", INTENT.model_sha256), ("protocol_sha256", INTENT.protocol_sha256)):
            self.assertEqual(obj[key], expected)
        self.assertNotIn("predictions", obj)
        self.assertNotIn("accuracy", obj)

    def test_pending_or_unavailable_cannot_form_intent(self):
        ctx = context()
        pending = tuple(submission(a) for a in ctx["assignments"] if a.row_id != "duplicate")
        unavailable = SyntheticBatchAssignment("duplicate", None, unavailable_reason="rights_hold")
        for blocked in (reviewed(ctx, pending),
                        reviewed(ctx | {"assignments": tuple(unavailable if a.row_id == "duplicate" else a
                                                          for a in ctx["assignments"])})):
            with self.assertRaisesRegex(ValueError, "blocked post-review"):
                self.freeze(blocked)

    def test_mixed_or_disagreeing_group_cannot_form_intent(self):
        ctx = context()
        mixed = tuple(submission(a, "other_change" if a.row_id == "duplicate" else None)
                      for a in ctx["assignments"])
        votes = tuple(submission(a) for a in ctx["assignments"])
        first = votes[0]
        a, b = first.votes
        disagreement = (replace(first, votes=(a, replace(b, stability_over_window=False))),) + votes[1:]
        for v in (mixed, disagreement):
            with self.assertRaisesRegex(ValueError, "blocked post-review"):
                self.freeze(reviewed(ctx, v))

    def test_digest_conflict_and_missing_test_cannot_form_intent(self):
        ctx = context()
        a = next(a for a in ctx["assignments"] if a.row_id == "dev")
        b = next(a for a in ctx["assignments"] if a.row_id == "neg")
        conflict = change_assignment(ctx, "neg", packet=replace(b.packet, area_sha256=a.packet.area_sha256))
        for blocked in (reviewed(conflict), reviewed(context(test=0))):
            with self.assertRaisesRegex(ValueError, "blocked post-review"):
                self.freeze(blocked)

    def test_missing_binary_class_cannot_form_intent(self):
        ctx = context()
        votes = tuple(submission(a, "other_change" if a.row_id in ("pos", "duplicate") else None)
                      for a in ctx["assignments"])
        with self.assertRaisesRegex(ValueError, "blocked post-review"):
            self.freeze(reviewed(ctx, votes))

    def test_candidate_pre_review_labels_not_final_truth(self):
        altered = tuple(replace(c, row=replace(c.row, reference=replace(
                  c.row.reference, requested_class="indeterminate"))) if c.row.row_id in ("pos", "duplicate")
                  else c for c in base_candidates())
        ctx = reviewed(context(altered))
        self.assertIsNone(json.loads(ctx["selection"])["selected_audit"]["test_binary_candidate_group_count"])
        _, obj = self.freeze(ctx)
        self.assertEqual(obj["binary_test_candidate_group_count"], 2)

    def test_exact_rebuild_order_invariant(self):
        ctx = reviewed(context())
        raw, _ = self.freeze(ctx)
        reordered = ctx | {"candidates": tuple(reversed(ctx["candidates"])), "quotas": tuple(reversed(ctx["quotas"])),
                           "assignments": tuple(reversed(ctx["assignments"])), "submissions": tuple(reversed(ctx["submissions"]))}
        self.assertEqual(raw, self.freeze(reordered)[0])
        outcome = verify_synthetic_evaluation_intent(raw, expected_intent_sha256=sha(raw), **reordered)
        self.assertTrue(outcome["exact_rebuild_verified"])
        self.assertFalse(outcome["model_evaluation_authorized"])
        self.assertFalse(outcome["one_use_consumption_verified"])

    def test_intent_tampering_even_rehashed_fails_rebuild(self):
        ctx = reviewed(context())
        raw, _ = self.freeze(ctx)
        for key, value in (("binary_test_group_ids", ["neg"]), ("other_change_test_group_ids", []),
                           ("model_evaluation_authorized", True), ("scope_policy", "all-rows")):
            obj = json.loads(raw)
            obj[key] = value
            changed = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
            for pin in (sha(raw), sha(changed)):
                with self.assertRaises(ValueError):
                    verify_synthetic_evaluation_intent(changed, expected_intent_sha256=pin, **ctx)

    def test_changed_run_intent_model_and_protocol_rejected_against_pin(self):
        ctx = reviewed(context())
        raw, _ = self.freeze(ctx)
        for change in ({"intent_id": "intent-b"}, {"run_id": "run-b"},
                       {"model_sha256": "c"*64}, {"protocol_sha256": "d"*64}):
            updated = ctx | {"intent": replace(INTENT, **change)}
            self.assertNotEqual(raw, self.freeze(updated)[0])
            with self.assertRaises(ValueError):
                verify_synthetic_evaluation_intent(raw, expected_intent_sha256=sha(raw), **updated)

    def test_mutated_report_and_changed_voting_rejected(self):
        ctx = reviewed(context())
        changed = ctx["report"].replace(b'"test_binary_candidate_group_count":2', b'"test_binary_candidate_group_count":3')
        for change in ({"report": changed}, {"report": changed, "expected_report_sha256": sha(changed)},
                       {"expected_receipt_sha256": "0"*64}, {"submissions": ctx["submissions"][:-1]}):
            with self.assertRaises(ValueError):
                self.freeze(ctx | change)

    def test_new_consistent_review_snapshot_cannot_replace_locked_intent(self):
        ctx = context()
        initial = reviewed(ctx)
        raw, _ = self.freeze(initial)
        # Change a fixture reviewer roster on one packet and rebuild every
        # downstream artifact. Both snapshots are valid, but not identical.
        a = next(a for a in ctx["assignments"] if a.row_id == "dev")
        changed = change_assignment(ctx, "dev", reviewers=("x", "y"))
        votes = tuple(replace(s, votes=tuple(replace(v, reviewer_id=r) for v, r in zip(s.votes, ("x","y"))))
                      if s.packet_id == a.packet.packet_id else s
                      for s in (submission(x) for x in changed["assignments"]))
        new = reviewed(changed, votes)
        self.assertNotEqual(raw, self.freeze(new)[0])
        with self.assertRaises(ValueError):
            verify_synthetic_evaluation_intent(raw, expected_intent_sha256=sha(raw), **new)

    def test_validation_and_no_implicit_authorization(self):
        ctx = reviewed(context())
        for spec in (None, {}, replace(INTENT, intent_id="unsafe space"),
                     replace(INTENT, run_id=1), replace(INTENT, model_sha256="A"*64),
                     replace(INTENT, protocol_sha256="x")):
            with self.assertRaises(ValueError):
                self.freeze(ctx | {"intent": spec})
        for confirm in (False, None, 1):
            with self.assertRaises(ValueError):
                self.freeze(ctx | {"confirm_synthetic": confirm})


if __name__ == "__main__":
    unittest.main()
