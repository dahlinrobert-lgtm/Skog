from dataclasses import replace
from datetime import date
import unittest

from scripts.sentinel_reference_coastal_pilot_scope import SyntheticPilotSlot
from scripts.sentinel_reference_orthophoto_intervals import SyntheticCapture, SyntheticObservation
from scripts.sentinel_fusion_source_receipts_synthetic import (
    SyntheticTimePolicy, SyntheticOpticalEpoch, SyntheticSentinelPair,
    SyntheticLaserInput, SyntheticMosaicBenchmark, SyntheticSourceReceipt,
    SyntheticOrthoReferenceReceipt, synthetic_policy_digest, review_synthetic_source_receipts,
)


def day(s):
    return date.fromisoformat(s)


P = SyntheticPilotSlot("p1", "potential_positive", "2580", day("2024-06-01"),
                       "s1", "pg", True, True, True)
C = replace(P, slot_id="c1", dependency_group="cg", role="potential_control", matched_positive="p1")
SLOTS = (P, C)
POLICY = tuple(SyntheticTimePolicy(s.slot_id, day("2024-05-25"), day("2024-09-01"))
               for s in SLOTS)
DIGEST = synthetic_policy_digest(SLOTS, POLICY, confirm_synthetic=True)


def ortho(id_, d, slot=P, **changes):
    return replace(SyntheticObservation(slot.slot_id, day(d), day(d), day(d),
        (SyntheticCapture(id_, day(d), day(d)),), True, True, True), **changes)


def optical():
    return SyntheticSentinelPair(
        SyntheticOpticalEpoch("b", day("2024-05-01"), day("2024-05-01"), "full", True),
        SyntheticOpticalEpoch("a", day("2024-08-01"), day("2024-08-01"), "full", True))


def laser():
    return SyntheticLaserInput("scan", "delivery", day("2023-08-01"), day("2023-08-01"), "full", True)


def mosaic():
    return SyntheticMosaicBenchmark("mos", day("2025-01-01"), day("2025-01-01"), "full", True, True)


def receipt(source, payload, slot=P, **changes):
    return replace(SyntheticSourceReceipt(slot.slot_id, slot.dependency_group, DIGEST,
        slot.slot_id + "-" + source, source, "fixture_allowed", payload), **changes)


def ref(before, after, slot=P):
    return SyntheticOrthoReferenceReceipt(slot.slot_id, slot.dependency_group, DIGEST,
                                        slot.slot_id + "-reference", before, after)


class SourceReceiptTests(unittest.TestCase):
    def review(self, *rows, refs=(), policies=POLICY, confirm=True):
        return review_synthetic_source_receipts(SLOTS, policies, rows, refs, confirm_synthetic=confirm)

    def status(self, source, payload):
        return next(r for r in self.review(receipt(source, payload))["matrix"]["outcomes"]
                    if r["source"] == source and r["slot_id"] == P.slot_id)["status"]

    def test_all_four_and_role_distinction(self):
        rows = (receipt("sentinel2_l2a", optical()), receipt("ordinary_orthophoto", ortho("input","2024-05-01")),
                receipt("laser_tree_height", laser()), receipt("satmosaik", mosaic()))
        out = self.review(*rows)
        for counts in out["matrix"]["counts_by_source"].values():
            self.assertEqual(counts["qualified_metadata"], 1)
            self.assertEqual(counts["missing"], 1)
            self.assertEqual(sum(counts.values()), 10)
        self.assertEqual(out["source_roles"]["satmosaik"], "historical_benchmark_only")
        self.assertFalse(out["actual_input_cutoff_verified"])
        self.assertFalse(out["matrix"]["actual_rights_verified"])

    def test_sentinel_cutoff_and_before_limit(self):
        v = optical()
        self.assertEqual(self.status("sentinel2_l2a", replace(v, after=replace(v.after,
            first=day("2024-09-02"), last=day("2024-09-02")))), "unsupported")
        self.assertEqual(self.status("sentinel2_l2a", replace(v, before=replace(v.before,
            first=day("2024-05-25"), last=day("2024-05-25")))), "unsupported")

    def test_sentinel_coverage_and_date_uncertainty(self):
        v = optical()
        self.assertEqual(self.status("sentinel2_l2a", replace(v, after=replace(v.after,
            footprint="partial"))), "candidate_overlap")
        self.assertEqual(self.status("sentinel2_l2a", replace(v, after=replace(v.after,
            acquisition_days_confirmed=False))), "candidate_overlap")
        with self.assertRaisesRegex(ValueError, "shared_optical_acquisition"):
            self.status("sentinel2_l2a", replace(v, after=replace(v.after, acquisition_id="b")))

    def test_ortho_uses_contributor_dates_not_dominant(self):
        v = ortho("old", "2024-05-01", item_last_day=day("2024-06-01"),
                  contributors=(SyntheticCapture("old", day("2024-05-01"), day("2024-05-27")),))
        self.assertEqual(self.status("ordinary_orthophoto", v), "unsupported")
        self.assertEqual(self.status("ordinary_orthophoto", replace(v, full_same_area_coverage=False)), "unknown")

    def test_laser_date_association(self):
        self.assertEqual(self.status("laser_tree_height", replace(laser(),
            scan_date_association_confirmed=False)), "candidate_overlap")
        self.assertEqual(self.status("laser_tree_height", replace(laser(),
            first=day("2024-05-25"), last=day("2024-05-25"))), "unsupported")

    def test_mosaic_provenance_and_qa(self):
        self.assertEqual(self.status("satmosaik", replace(mosaic(),
            pixel_date_provenance_confirmed=False)), "candidate_overlap")
        self.assertEqual(self.status("satmosaik", replace(mosaic(),
            geographic_qa_confirmed=False)), "unknown")

    def test_reference_separate_from_input_cutoff(self):
        v = ref(ortho("refb","2024-05-01"), ortho("refa","2025-01-01"))
        out = self.review(receipt("ordinary_orthophoto", ortho("in","2024-05-01")), refs=(v,))
        self.assertEqual(out["reference_intervals"][0]["status"], "synthetic_reference_interval_feasible")
        self.assertFalse(out["actual_independence_verified"])
        self.assertEqual(out["reference_missing_slots"], 1)
        self.assertFalse(out["matrix"]["independent_reference_verified"])

    def test_reference_input_capture_reuse_even_unresolved(self):
        input_ = receipt("ordinary_orthophoto", ortho("same","2024-05-01",
                         complete_contributor_inventory=False))
        v = ref(ortho("same","2024-05-01"), ortho("refa","2025-01-01"))
        out = self.review(input_, refs=(v,))
        self.assertIn("input_reference_capture_reuse", out["reference_intervals"][0]["reason_codes"])

    def test_reference_control_requires_bracket(self):
        v = ref(ortho("b","2024-05-01", C), ortho("a","2025-01-01", C), C)
        result = self.review(refs=(v,))["reference_intervals"][0]
        self.assertIn("control_window_not_bracketed", result["reason_codes"])

    def test_wrong_payload_group_and_stale_policy(self):
        r = receipt("laser_tree_height", laser())
        for patch in ({"source":"satmosaik"}, {"dependency_group":"other"},
                      {"policy_digest":"0"*64}, {"slot_id":"p9"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.review(replace(r, **patch))

    def test_policy_gate_and_binding(self):
        r = receipt("laser_tree_height", laser())
        changed = tuple(replace(p, prediction_cutoff=day("2024-10-01")) for p in POLICY)
        with self.assertRaisesRegex(ValueError, "stale_policy"):
            self.review(r, policies=changed)
        with self.assertRaisesRegex(ValueError, "matched_policy_mismatch"):
            self.review(policies=(POLICY[0], changed[1]))
        with self.assertRaises(ValueError):
            self.review(confirm=False)

    def test_duplicates_and_reference_wrong_area(self):
        r = receipt("laser_tree_height", laser())
        with self.assertRaises(ValueError):
            self.review(r,r)
        v = ref(ortho("b","2024-05-01", C), ortho("a","2025-01-01", C))
        out = self.review(refs=(v,))
        self.assertIn("reference_area_mismatch", out["reference_intervals"][0]["reason_codes"])

    def test_order_invariant(self):
        r = receipt("laser_tree_height", laser())
        q = receipt("sentinel2_l2a", optical())
        self.assertEqual(self.review(r,q), self.review(q,r,policies=tuple(reversed(POLICY))))
