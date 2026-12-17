from dataclasses import replace
import hashlib
import json
import unittest

from scripts.sentinel_reference_post_review import (
    audit_synthetic_post_review, verify_synthetic_post_review,
)
from scripts.sentinel_reference_blind_batch import (
    SyntheticBatchAssignment, SyntheticBatchSubmission, freeze_synthetic_review_batch,
    reconcile_synthetic_review_batch,
)
from scripts.sentinel_reference_blind_review import SyntheticReviewPacket, SyntheticReviewVote, build_synthetic_review_packet
from scripts.sentinel_reference_selection_manifest import freeze_synthetic_selection
from test_sentinel_reference_selection_manifest import candidate, quotas
from test_sentinel_reference_blind_review import GATES


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def base_candidates():
    return (candidate("dev", "development"), candidate("cal", "calibration"),
            candidate("pos", cls="positive_harvest"), candidate("duplicate", cls="positive_harvest", unit_id="unit-pos"),
            candidate("neg"), candidate("other", cls="other_change"))


def context(candidates=None, test=3):
    candidates = base_candidates() if candidates is None else candidates
    q = quotas(test)
    selection = freeze_synthetic_selection(candidates, q, frame_version="fixture-v1",
                                           seed=7, confirm_synthetic=True)
    selected = set(json.loads(selection)["selected_row_ids"])
    assignments = []
    for c in candidates:
        rid, ref = c.row.row_id, c.row.reference
        if rid not in selected:
            continue
        p = SyntheticReviewPacket(sha(("packet-"+rid).encode()), ref.source,
            sha(("area-"+rid).encode()), sha(("before-"+rid).encode()), sha(("after-"+rid).encode()),
            ref.before, ref.after, ref.window_start, ref.window_end)
        assignments.append(SyntheticBatchAssignment(rid, p, ("a", "b"), GATES))
    return {"selection": selection, "selection_sha256": sha(selection),
            "candidates": candidates, "quotas": q, "frame_version": "fixture-v1",
            "seed": 7, "assignments": tuple(assignments), "confirm_synthetic": True}


def submission(a, state=None):
    if state is None:
        state = "harvest" if a.row_id in ("pos", "duplicate") else (
            "other_change" if a.row_id == "other" else "unchanged_forest")
    p = a.packet
    pin = sha(build_synthetic_review_packet(p, confirm_synthetic=True))
    vote = SyntheticReviewVote("a", pin, "unchanged_forest", state, state == "unchanged_forest", True)
    return SyntheticBatchSubmission(p.packet_id, (vote, replace(vote, reviewer_id="b")))


def prepare(ctx, submissions=None):
    plan = freeze_synthetic_review_batch(**ctx)
    if submissions is None:
        submissions = tuple(submission(a) for a in ctx["assignments"] if a.packet is not None)
    prepared = ctx | {"plan": plan, "expected_plan_sha256": sha(plan), "submissions": submissions}
    receipt = reconcile_synthetic_review_batch(**prepared)
    return prepared | {"receipt": receipt, "expected_receipt_sha256": sha(receipt)}


def change_assignment(ctx, rid, **changes):
    return ctx | {"assignments": tuple(replace(a, **changes) if a.row_id == rid else a for a in ctx["assignments"])}


class PostReview(unittest.TestCase):
    def audit(self, ctx):
        raw = audit_synthetic_post_review(**ctx)
        obj = json.loads(raw)
        for flag in ("statistical_independence_verified", "actual_geometry_verified",
                     "actual_evidence_verified", "real_reference_verified", "model_evaluation_authorized"):
            self.assertIs(obj[flag], False)
        self.assertEqual(sum(p["rows"] for p in obj["partitions"].values()), obj["selected_row_count"])
        self.assertEqual(sum(p["groups"] for p in obj["partitions"].values()), obj["selected_group_count"])
        self.assertEqual(sum(len(g["members"]) for g in obj["groups"]), obj["selected_row_count"])
        return raw, obj

    def group(self, obj, rid):
        return next(g for g in obj["groups"] if any(m["row_id"] == rid for m in g["members"]))

    def test_homogeneous_group_once_other_change_separate(self):
        _, obj = self.audit(prepare(context()))
        self.assertEqual(obj["selected_row_count"], 6)
        self.assertEqual(obj["selected_group_count"], 5)
        self.assertEqual(obj["test_binary_candidate_group_count"], 2)
        self.assertEqual(obj["blockers"], [])
        self.assertEqual(self.group(obj, "pos")["group_class"], "positive_harvest")
        self.assertEqual(len(self.group(obj, "pos")["members"]), 2)
        self.assertEqual(obj["partitions"]["test"]["candidate_group_classes"]["other_change"], 1)

    def test_unavailable_or_missing_member_blocks_whole_group(self):
        ctx = context()
        pending = tuple(submission(a) for a in ctx["assignments"] if a.row_id != "duplicate")
        _, obj = self.audit(prepare(ctx, pending))
        self.assertEqual(self.group(obj, "pos")["group_class"], "indeterminate")
        self.assertIn("unresolved_member", self.group(obj, "pos")["blockers"])
        self.assertIn("unresolved_selected_group", obj["blockers"])
        self.assertIsNone(obj["test_binary_candidate_group_count"])
        a = SyntheticBatchAssignment("duplicate", None, unavailable_reason="rights_hold")
        ctx = ctx | {"assignments": tuple(a if x.row_id == "duplicate" else x for x in ctx["assignments"])}
        _, obj = self.audit(prepare(ctx))
        self.assertEqual(self.group(obj, "pos")["row_status_counts"]["unavailable"], 1)
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_one_vote_disagreement_and_two_vote_abstention(self):
        ctx = context()
        original = tuple(submission(a) for a in ctx["assignments"])
        a = next(s for s in original if s.packet_id == sha(b"packet-duplicate"))
        first, second = a.votes
        for votes, status in (
            ((first,), "pending_second_review"),
            ((first, replace(second, after_state="other_change")), "disagreement"),
            (tuple(replace(v, temporal_adequacy=False) for v in a.votes), "abstain"),
        ):
            with self.subTest(status=status):
                voteset = tuple(replace(s, votes=votes) if s == a else s for s in original)
                _, obj = self.audit(prepare(ctx, voteset))
                self.assertEqual(self.group(obj, "pos")["row_status_counts"][status], 1)
                self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_mixed_eligible_group_not_split(self):
        ctx = context()
        votes = tuple(submission(a, "other_change" if a.row_id == "duplicate" else None)
                      for a in ctx["assignments"])
        _, obj = self.audit(prepare(ctx, votes))
        mixed = self.group(obj, "pos")
        self.assertEqual(mixed["eligible_member_classes"], ["other_change", "positive_harvest"])
        self.assertEqual(mixed["group_class"], "indeterminate")
        self.assertIn("mixed_selected_group", obj["blockers"])
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_unresolved_development_also_suppresses_denominator(self):
        ctx = context()
        _, obj = self.audit(prepare(ctx, tuple(submission(a) for a in ctx["assignments"] if a.row_id != "dev")))
        self.assertEqual(obj["partitions"]["test"]["candidate_group_classes"]["positive_harvest"], 1)
        self.assertEqual(obj["partitions"]["test"]["candidate_group_classes"]["negative_stable"], 1)
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_same_group_shared_hash_allowed(self):
        ctx = context()
        a = next(a for a in ctx["assignments"] if a.row_id == "pos")
        b = next(a for a in ctx["assignments"] if a.row_id == "duplicate")
        ctx = change_assignment(ctx, "duplicate", packet=replace(b.packet, area_sha256=a.packet.area_sha256,
                            before_evidence_sha256=a.packet.before_evidence_sha256))
        _, obj = self.audit(prepare(ctx))
        self.assertEqual(obj["packet_dependency_conflicts"], [])
        self.assertEqual(obj["test_binary_candidate_group_count"], 2)

    def test_shared_area_same_split_blocks_no_regroup(self):
        ctx = context()
        a = next(a for a in ctx["assignments"] if a.row_id == "pos")
        b = next(a for a in ctx["assignments"] if a.row_id == "neg")
        ctx = change_assignment(ctx, "neg", packet=replace(b.packet, area_sha256=a.packet.area_sha256))
        _, obj = self.audit(prepare(ctx))
        self.assertEqual(obj["selected_group_count"], 5)
        self.assertEqual(obj["packet_dependency_conflicts"][0]["kind"], "area")
        self.assertFalse(obj["packet_dependency_conflicts"][0]["cross_split"])
        self.assertEqual(self.group(obj, "pos")["group_class"], "indeterminate")
        self.assertEqual(self.group(obj, "neg")["group_class"], "indeterminate")
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_shared_evidence_across_roles_and_splits_even_pending(self):
        ctx = context()
        a = next(a for a in ctx["assignments"] if a.row_id == "dev")
        b = next(a for a in ctx["assignments"] if a.row_id == "neg")
        ctx = change_assignment(ctx, "neg", packet=replace(b.packet, after_evidence_sha256=a.packet.before_evidence_sha256))
        _, obj = self.audit(prepare(ctx, tuple(submission(a) for a in ctx["assignments"] if a.row_id != "dev")))
        self.assertIn("packet_digest_crosses_splits", obj["blockers"])
        self.assertTrue(obj["packet_dependency_conflicts"][0]["cross_split"])
        self.assertEqual(obj["packet_dependency_conflicts"][0]["kind"], "evidence")
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_transitive_digest_conflicts_and_no_merging(self):
        ctx = context()
        by_id = {a.row_id: a for a in ctx["assignments"]}
        ctx = change_assignment(ctx, "neg", packet=replace(by_id["neg"].packet,
                    area_sha256=by_id["dev"].packet.area_sha256,
                    after_evidence_sha256=by_id["pos"].packet.before_evidence_sha256))
        _, obj = self.audit(prepare(ctx))
        self.assertEqual(len(obj["packet_dependency_conflicts"]), 2)
        for rid in ("dev", "neg", "pos"):
            self.assertIn("packet_digest_crosses_frozen_groups", self.group(obj, rid)["blockers"])
        self.assertEqual(obj["selected_group_count"], 5)
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_all_unavailable_and_namespace_separation(self):
        ctx = context()
        a = next(a for a in ctx["assignments"] if a.row_id == "dev")
        b = next(a for a in ctx["assignments"] if a.row_id == "neg")
        separate = change_assignment(ctx, "neg", packet=replace(b.packet, area_sha256=a.packet.before_evidence_sha256))
        _, obj = self.audit(prepare(separate))
        self.assertFalse(obj["packet_dependency_conflicts"])
        unavailable = tuple(SyntheticBatchAssignment(a.row_id, None, unavailable_reason="source_hold")
                            for a in ctx["assignments"])
        _, obj = self.audit(prepare(ctx | {"assignments": unavailable}))
        self.assertEqual(obj["selected_row_count"], len(unavailable))
        self.assertTrue(all(g["group_class"] == "indeterminate" for g in obj["groups"]))
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_missing_binary_class_and_missing_test_group(self):
        ctx = context()
        votes = tuple(submission(a, "other_change" if a.row_id in ("pos", "duplicate") else None)
                      for a in ctx["assignments"])
        _, obj = self.audit(prepare(ctx, votes))
        self.assertIn("missing_positive_or_negative_test_group", obj["blockers"])
        self.assertIsNone(obj["test_binary_candidate_group_count"])
        _, obj = self.audit(prepare(context(test=0)))
        self.assertIn("missing_development_or_test", obj["blockers"])
        self.assertIsNone(obj["test_binary_candidate_group_count"])

    def test_excluded_rows_not_promoted_and_frozen_input_labels_not_truth(self):
        rows = base_candidates()
        # The frozen candidate data says indeterminate for pos/duplicate,
        # but their dates support later positive blind-review votes.
        altered = tuple(replace(c, row=replace(c.row, reference=replace(
                  c.row.reference, requested_class="indeterminate"))) if c.row.row_id in ("pos", "duplicate")
                  else c for c in rows)
        ctx = context(altered)
        self.assertIsNone(json.loads(ctx["selection"])["selected_audit"]["test_binary_candidate_group_count"])
        _, obj = self.audit(prepare(ctx))
        self.assertEqual(obj["test_binary_candidate_group_count"], 2)
        ctx = context(test=2)
        _, obj = self.audit(prepare(ctx))
        excluded = set(json.loads(ctx["selection"])["excluded_row_ids"])
        result_ids = {m["row_id"] for g in obj["groups"] for m in g["members"]}
        self.assertFalse(excluded & result_ids)
        self.assertEqual(len(excluded), obj["excluded_frame_row_count"])

    def test_recomputed_receipt_tampering_and_changed_expected_inputs(self):
        ctx = prepare(context())
        changed = ctx["receipt"].replace(b'"all_selected_rows_accounted":true',
                                         b'"all_selected_rows_accounted":false')
        for change in ({"receipt": changed}, {"receipt": changed, "expected_receipt_sha256": sha(changed)},
                       {"submissions": ctx["submissions"][:-1]}, {"expected_plan_sha256": "0"*64},
                       {"confirm_synthetic": 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.audit(ctx | change)

    def test_deterministic_report_and_external_pin_rebuild(self):
        ctx = prepare(context())
        raw, _ = self.audit(ctx)
        reordered = ctx | {"candidates": tuple(reversed(ctx["candidates"])), "quotas": tuple(reversed(ctx["quotas"])),
                           "assignments": tuple(reversed(ctx["assignments"])), "submissions": tuple(reversed(ctx["submissions"]))}
        self.assertEqual(raw, self.audit(reordered)[0])
        self.assertTrue(verify_synthetic_post_review(raw, expected_report_sha256=sha(raw), **ctx)["exact_rebuild_verified"])
        changed = raw.replace(b'"test_binary_candidate_group_count":2', b'"test_binary_candidate_group_count":999')
        for pin in (sha(raw), sha(changed)):
            with self.assertRaises(ValueError):
                verify_synthetic_post_review(changed, expected_report_sha256=pin, **ctx)


if __name__ == "__main__":
    unittest.main()
