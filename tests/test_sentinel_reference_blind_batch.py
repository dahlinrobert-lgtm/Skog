from dataclasses import replace
from datetime import timedelta
import hashlib
import json
import unittest

from scripts.sentinel_reference_blind_batch import (
    SyntheticBatchAssignment, SyntheticBatchSubmission, freeze_synthetic_review_batch,
    reconcile_synthetic_review_batch, verify_synthetic_batch_receipt,
)
from scripts.sentinel_reference_blind_review import (
    SyntheticReviewPacket, SyntheticReviewVote, build_synthetic_review_packet,
)
from scripts.sentinel_reference_selection_manifest import freeze_synthetic_selection
from test_sentinel_reference_selection_manifest import fixtures, quotas
from test_sentinel_reference_blind_review import GATES


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class BlindBatch(unittest.TestCase):
    def context(self, test=3):
        candidates = fixtures()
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
                    sha(("area-"+rid).encode()), sha(("before-"+rid).encode()),
                    sha(("after-"+rid).encode()), ref.before, ref.after, ref.window_start, ref.window_end)
            assignments.append(SyntheticBatchAssignment(rid, p, ("a", "b"), GATES))
        return {"selection": selection, "selection_sha256": sha(selection),
                "candidates": candidates, "quotas": q, "frame_version": "fixture-v1",
                "seed": 7, "assignments": tuple(assignments), "confirm_synthetic": True}

    def prepare(self, ctx):
        raw = freeze_synthetic_review_batch(**ctx)
        return ctx | {"plan": raw, "expected_plan_sha256": sha(raw)}

    def submit(self, assignment, state="unchanged_forest", stable=True):
        p = assignment.packet
        pin = sha(build_synthetic_review_packet(p, confirm_synthetic=True))
        a = SyntheticReviewVote("a", pin, "unchanged_forest", state, stable, True)
        return SyntheticBatchSubmission(p.packet_id, (a, replace(a, reviewer_id="b")))

    def reconcile(self, ctx, submissions=()):
        raw = reconcile_synthetic_review_batch(**ctx, submissions=submissions)
        obj = json.loads(raw)
        self.assertFalse(obj["real_reference_verified"])
        self.assertFalse(obj["model_evaluation_authorized"])
        self.assertFalse(obj["statistical_independence_verified"])
        self.assertEqual(sum(obj["status_counts"].values()), obj["selected_row_count"])
        return raw, obj

    def test_exact_mapping_and_opaque_packets(self):
        ctx = self.prepare(self.context())
        selection = json.loads(ctx["selection"])
        plan = json.loads(ctx["plan"])
        self.assertEqual([x["row_id"] for x in plan["rows"]], selection["selected_row_ids"])
        for x in plan["rows"]:
            for key in ("row_id", "split", "requested_class", "model_score"):
                self.assertNotIn(key, x["packet"])
        self.assertNotIn("excluded_row_ids", plan)

    def test_every_row_retained_when_all_missing(self):
        ctx = self.prepare(self.context())
        _, obj = self.reconcile(ctx)
        self.assertEqual(obj["selected_row_count"], len(ctx["assignments"]))
        self.assertEqual(obj["status_counts"]["pending_second_review"], len(ctx["assignments"]))
        self.assertTrue(obj["all_selected_rows_accounted"])
        self.assertFalse(obj["all_selected_rows_have_two_votes"])
        self.assertTrue(all(x["fixture_class"] == "indeterminate" for x in obj["rows"]))

    def test_unavailable_explicit_and_never_eligible(self):
        ctx = self.context()
        a, *rest = ctx["assignments"]
        unavailable = SyntheticBatchAssignment(a.row_id, None, unavailable_reason="rights_hold")
        ctx = self.prepare(ctx | {"assignments": (unavailable, *rest)})
        _, result = self.reconcile(ctx, tuple(self.submit(x) for x in rest))
        self.assertEqual(result["status_counts"]["unavailable"], 1)
        self.assertFalse(result["all_selected_rows_have_two_votes"])
        self.assertEqual(next(x for x in result["rows"] if x["row_id"] == a.row_id),
                         {"row_id": a.row_id, "status": "unavailable", "reason": "rights_hold",
                          "fixture_class": "indeterminate"})

    def test_one_vote_and_all_unavailable_are_not_complete(self):
        ctx = self.prepare(self.context())
        first = self.submit(ctx["assignments"][0])
        _, partial = self.reconcile(ctx, (replace(first, votes=first.votes[:1]),))
        self.assertEqual(partial["status_counts"]["pending_second_review"], len(ctx["assignments"]))
        self.assertFalse(partial["all_selected_rows_have_two_votes"])
        item = next(x for x in partial["rows"] if x.get("packet_id") == first.packet_id)
        self.assertEqual(item["review_receipt"]["received_reviewers"], ["a"])
        base = self.context()
        unavailable = tuple(SyntheticBatchAssignment(a.row_id, None, unavailable_reason="source_hold")
                            for a in base["assignments"])
        _, missing = self.reconcile(self.prepare(base | {"assignments": unavailable}))
        self.assertTrue(missing["all_selected_rows_accounted"])
        self.assertFalse(missing["all_selected_rows_have_two_votes"])
        self.assertEqual(missing["status_counts"]["unavailable"], len(unavailable))

    def test_complete_even_if_abstention_or_disagreement_not_accuracy(self):
        ctx = self.prepare(self.context())
        submissions = list(self.submit(x) for x in ctx["assignments"])
        a, b = submissions[0].votes
        submissions[0] = replace(submissions[0], votes=(a, replace(b, stability_over_window=False)))
        _, obj = self.reconcile(ctx, tuple(submissions))
        self.assertTrue(obj["all_selected_rows_have_two_votes"])
        self.assertEqual(obj["status_counts"]["disagreement"], 1)
        self.assertGreater(obj["status_counts"]["abstain"], 0)  # positive windows do not bracket stability
        self.assertEqual(obj["selected_row_count"], 6)
        self.assertNotIn("accuracy", obj)

    def test_no_candidate_label_used_and_no_reselection(self):
        ctx = self.prepare(self.context())
        pos = next(a for a in ctx["assignments"] if a.row_id == "pos")
        negative = self.submit(pos)
        positive = self.submit(pos, "harvest", False)
        _, one = self.reconcile(ctx, (negative,))
        _, two = self.reconcile(ctx, (positive,))
        self.assertEqual([x["row_id"] for x in one["rows"]], [x["row_id"] for x in two["rows"]])
        self.assertEqual(next(x for x in one["rows"] if x["row_id"] == "pos")["fixture_class"], "indeterminate")
        self.assertEqual(next(x for x in two["rows"] if x["row_id"] == "pos")["fixture_class"], "positive_harvest")

    def test_missing_duplicate_excluded_mapping_rejected(self):
        ctx = self.context(test=2)
        a, b, *rest = ctx["assignments"]
        excluded = json.loads(ctx["selection"])["excluded_row_ids"][0]
        for assignments in (ctx["assignments"][:-1], (a, a, *rest),
                            (replace(a, row_id=excluded), b, *rest)):
            with self.assertRaises(ValueError):
                self.prepare(ctx | {"assignments": assignments})

    def test_invalid_unavailable_and_duplicate_packet(self):
        ctx = self.context()
        a, b, *rest = ctx["assignments"]
        for bad in (replace(a, unavailable_reason="rights_hold"),
                    SyntheticBatchAssignment(a.row_id, None, unavailable_reason="invented"),
                    SyntheticBatchAssignment(a.row_id, None, ("a", "b"), GATES, "rights_hold")):
            with self.assertRaises(ValueError):
                self.prepare(ctx | {"assignments": (bad, b, *rest)})
        with self.assertRaises(ValueError):
            self.prepare(ctx | {"assignments": (a, replace(b, packet=replace(
                b.packet, packet_id=a.packet.packet_id)), *rest)})

    def test_source_time_mismatch(self):
        ctx = self.context()
        a, *rest = ctx["assignments"]
        for changed in (replace(a.packet, source="independent_field"),
                        replace(a.packet, before=a.packet.before + timedelta(days=1)),
                        replace(a.packet, window_end=a.packet.window_end + timedelta(days=1))):
            with self.assertRaises(ValueError):
                self.prepare(ctx | {"assignments": (replace(a, packet=changed), *rest)})

    def test_mutated_plan_and_repin_rejected(self):
        ctx = self.prepare(self.context())
        changed = ctx["plan"].replace(b'"mapped"', b'"fake"')
        for change in ({"plan": changed}, {"plan": changed, "expected_plan_sha256": sha(changed)},
                       {"expected_plan_sha256": "0"*64}):
            with self.assertRaises(ValueError):
                self.reconcile(ctx | change)

    def test_same_dates_cross_row_swap_after_pin_rejected(self):
        ctx = self.prepare(self.context())
        a = next(x for x in ctx["assignments"] if x.row_id == "pos")
        b = next(x for x in ctx["assignments"] if x.row_id == "duplicate")
        swapped = tuple(replace(x, packet=b.packet) if x == a else replace(x, packet=a.packet)
                        if x == b else x for x in ctx["assignments"])
        with self.assertRaises(ValueError):
            self.reconcile(ctx | {"assignments": swapped})

    def test_changed_roster_or_gates_after_pin_rejected(self):
        ctx = self.prepare(self.context())
        a, *rest = ctx["assignments"]
        for altered in (replace(a, reviewers=("a", "c")),
                        replace(a, gates=replace(GATES, rights_verified=False))):
            with self.assertRaises(ValueError):
                self.reconcile(ctx | {"assignments": (altered, *rest)})

    def test_cross_packet_duplicate_unknown_empty_submission(self):
        ctx = self.prepare(self.context())
        a, b = (self.submit(x) for x in ctx["assignments"][:2])
        for bad in ((a, a), (replace(a, packet_id=b.packet_id),),
                    (replace(a, packet_id="0"*64),), (replace(a, votes=()),)):
            with self.assertRaises(ValueError):
                self.reconcile(ctx, bad)

    def test_order_invariant_and_receipt_rebuild(self):
        ctx = self.prepare(self.context())
        submissions = tuple(self.submit(a) for a in ctx["assignments"])
        raw, _ = self.reconcile(ctx, submissions)
        changed = ctx | {"assignments": tuple(reversed(ctx["assignments"]))}
        self.assertEqual(raw, self.reconcile(changed, tuple(reversed(submissions)))[0])
        self.assertTrue(verify_synthetic_batch_receipt(
            raw, expected_receipt_sha256=sha(raw), submissions=submissions, **ctx)["exact_rebuild_verified"])
        edited = raw.replace(b'"all_selected_rows_accounted":true', b'"all_selected_rows_accounted":false')
        for pin in (sha(raw), sha(edited)):
            with self.assertRaises(ValueError):
                verify_synthetic_batch_receipt(edited, expected_receipt_sha256=pin,
                                               submissions=submissions, **ctx)
        with self.assertRaises(ValueError):
            verify_synthetic_batch_receipt(raw, expected_receipt_sha256=sha(raw),
                                           submissions=submissions[:-1], **ctx)

    def test_selection_rebuild_pin_and_explicit_confirmation(self):
        ctx = self.context()
        for change in ({"selection_sha256": "0"*64}, {"seed": 8},
                       {"confirm_synthetic": 1}, {"assignments": list(ctx["assignments"])}):
            with self.assertRaises(ValueError):
                self.prepare(ctx | change)


if __name__ == "__main__":
    unittest.main()
