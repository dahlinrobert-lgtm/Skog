from dataclasses import replace
from datetime import date, datetime
import hashlib
import json
import unittest

from scripts.sentinel_reference_blind_review import (
    SyntheticReviewPacket, SyntheticReviewVote, SyntheticCustodianGates,
    build_synthetic_review_packet, reconcile_synthetic_reviews,
)


def packet(**changes):
    return replace(SyntheticReviewPacket(
        "1"*64, "independent_aerial", "2"*64, "3"*64, "4"*64,
        date(2020, 5, 1), date(2020, 9, 1), date(2020, 6, 1), date(2020, 8, 1),
    ), **changes)


GATES = SyntheticCustodianGates(True, True, True, True, True, True, True)


class BlindReviewTest(unittest.TestCase):
    def context(self, p=None, **changes):
        p = p or packet()
        raw = build_synthetic_review_packet(p, confirm_synthetic=True)
        pin = hashlib.sha256(raw).hexdigest()
        a = SyntheticReviewVote("reviewer-a", pin, "unchanged_forest", "unchanged_forest", True, True)
        b = replace(a, reviewer_id="reviewer-b")
        return {"packet": p, "packet_bytes": raw, "expected_packet_sha256": pin,
                "expected_reviewers": ("reviewer-a", "reviewer-b"), "votes": (a, b),
                "gates": GATES, "confirm_synthetic": True} | changes

    def review(self, ctx):
        result = reconcile_synthetic_reviews(**ctx)
        for key in ("actual_evidence_verified", "actual_reviewer_identity_verified",
                    "actual_blinding_verified", "real_reference_verified", "model_evaluation_authorized"):
            self.assertIs(result[key], False)
        return result

    def test_packet_projection_and_exact_schema(self):
        raw = self.context()["packet_bytes"]
        self.assertEqual(set(json.loads(raw)), {"schema", "synthetic_only", "packet_id",
            "source", "area_sha256", "before_evidence_sha256", "after_evidence_sha256",
            "before", "after", "window_start", "window_end"})
        for forbidden in (b"expected_class", b"score", b"split", b"row_id", b"reviewer"):
            self.assertNotIn(forbidden, raw)

    def test_two_agree_stable(self):
        result = self.review(self.context())
        self.assertEqual(result["status"], "eligible_fixture")
        self.assertEqual(result["eligibility"]["fixture_class"], "negative_stable")

    def test_positive_and_other_change_derived_not_supplied(self):
        for state, label in (("harvest", "positive_harvest"), ("other_change", "other_change")):
            ctx = self.context(packet(before=date(2020, 6, 2), after=date(2020, 7, 30)))
            ctx["votes"] = tuple(replace(v, after_state=state, stability_over_window=False)
                                 for v in ctx["votes"])
            with self.subTest(state=state):
                self.assertEqual(self.review(ctx)["eligibility"]["fixture_class"], label)

    def test_incomplete_votes_no_promotion(self):
        ctx = self.context()
        for votes in ((), ctx["votes"][:1]):
            r = self.review(ctx | {"votes": votes})
            self.assertEqual(r["status"], "pending_second_review")
            self.assertFalse(r["eligibility"]["fixture_eligible"])

    def test_disagreement_not_adjudicated(self):
        ctx = self.context()
        for changes in ({"after_state": "harvest", "stability_over_window": False},
                        {"stability_over_window": False}, {"temporal_adequacy": False}):
            a, b = ctx["votes"]
            r = self.review(ctx | {"votes": (a, replace(b, **changes))})
            self.assertEqual(r["status"], "disagreement")
            self.assertEqual(r["eligibility"]["fixture_class"], "indeterminate")

    def test_agreed_uncertain_and_missing_stability_abstain(self):
        ctx = self.context()
        for changes in ({"before_state": "uncertain", "stability_over_window": False},
                        {"stability_over_window": False}, {"temporal_adequacy": False}):
            r = self.review(ctx | {"votes": tuple(replace(v, **changes) for v in ctx["votes"])})
            self.assertEqual(r["status"], "abstain")

    def test_existing_date_and_source_gates_preserved(self):
        for p in (packet(before=date(2020, 6, 2)), packet(source="sentinel"),
                  packet(source="completed_harvest"), packet(source="absence_only")):
            self.assertFalse(self.review(self.context(p))["eligibility"]["fixture_eligible"])
        ctx = self.context(packet())
        ctx["votes"] = tuple(replace(v, after_state="harvest", stability_over_window=False)
                             for v in ctx["votes"])
        self.assertFalse(self.review(ctx)["eligibility"]["fixture_eligible"])

    def test_all_custodian_gates_required(self):
        for key in GATES.__dataclass_fields__:
            self.assertFalse(self.review(self.context(gates=replace(GATES, **{key: False})))
                             ["eligibility"]["fixture_eligible"])

    def test_duplicate_unassigned_and_cross_packet_votes_rejected(self):
        ctx = self.context()
        a, b = ctx["votes"]
        for votes in ((a, a), (a, replace(b, reviewer_id="other")),
                      (a, replace(b, packet_sha256="a"*64)), (a, b, b)):
            with self.subTest(votes=votes), self.assertRaises(ValueError):
                self.review(ctx | {"votes": votes})
        with self.assertRaises(ValueError):
            self.review(ctx | {"expected_reviewers": ("reviewer-a", "reviewer-a")})

    def test_packet_mutation_and_pin_substitution(self):
        ctx = self.context()
        raw = ctx["packet_bytes"]
        changed = raw.replace(b"2020-05-01", b"2020-05-02")
        for patch in ({"packet_bytes": changed}, {"packet_bytes": changed,
                       "expected_packet_sha256": hashlib.sha256(changed).hexdigest()},
                      {"packet": packet(before=date(2020, 5, 2))},
                      {"packet_bytes": raw+b" "}, {"expected_packet_sha256": "0"*64}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.review(ctx | patch)

    def test_receipt_deterministic_and_binds_votes_and_gates(self):
        ctx = self.context()
        initial = self.review(ctx)
        reversed_result = self.review(ctx | {"votes": tuple(reversed(ctx["votes"])),
                                               "expected_reviewers": tuple(reversed(ctx["expected_reviewers"]))})
        self.assertEqual(initial, reversed_result)
        self.assertNotEqual(initial["receipt_sha256"], self.review(ctx | {
            "gates": replace(GATES, rights_verified=False)})["receipt_sha256"])
        self.assertNotEqual(initial["receipt_sha256"], self.review(ctx | {
            "votes": ctx["votes"][:1]})["receipt_sha256"])
        body = {k: v for k, v in initial.items() if k != "receipt_sha256"}
        raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                         allow_nan=False).encode("ascii")
        self.assertEqual(hashlib.sha256(raw).hexdigest(), initial["receipt_sha256"])

    def test_malformed_and_contradictory_votes(self):
        ctx = self.context()
        a, b = ctx["votes"]
        for patch in ({"after_state": "harvest"}, {"before_state": []},
                      {"stability_over_window": 1}, {"temporal_adequacy": "yes"}):
            with self.assertRaises(ValueError):
                self.review(ctx | {"votes": (a, replace(b, **patch))})
        with self.assertRaises(ValueError):
            self.review(ctx | {"gates": replace(GATES, rights_verified=1)})

    def test_packet_validation_and_confirmation(self):
        for patch in ({"before": datetime(2020, 5, 1)}, {"after": date(2020, 4, 1)},
                      {"source": "invented"}, {"after_evidence_sha256": "3"*64},
                      {"packet_id": "expected-positive"}, {"area_sha256": None}):
            with self.assertRaises(ValueError):
                build_synthetic_review_packet(packet(**patch), confirm_synthetic=True)
        for confirm in (False, None, 1):
            with self.assertRaises(ValueError):
                self.review(self.context(confirm_synthetic=confirm))
        with self.assertRaises(ValueError):
            build_synthetic_review_packet({}, confirm_synthetic=True)


if __name__ == "__main__":
    unittest.main()
