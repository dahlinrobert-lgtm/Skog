from dataclasses import replace
from datetime import date, datetime
import unittest

from scripts.sentinel_reference_coastal_pilot_scope import (
    SyntheticPilotSlot, review_synthetic_pilot_scope,
)


def positive(i=1):
    return SyntheticPilotSlot("p"+str(i), "potential_positive", "2580",
                              date(2024, 6, 1), "forest-size-a", "pg"+str(i),
                              True, True, True)


def control(i=1):
    return replace(positive(i), slot_id="c"+str(i), role="potential_control",
                   dependency_group="cg"+str(i), matched_positive="p"+str(i))


def review(*slots):
    return review_synthetic_pilot_scope(slots, confirm_synthetic=True)


class CoastalPilotScopeTests(unittest.TestCase):
    def test_matched_pair_uses_existing_window_and_no_promotion(self):
        result = review(positive(), control())
        self.assertEqual(result["windows"]["p1"], result["windows"]["c1"])
        self.assertEqual(result["windows"]["p1"]["start"], "2024-04-02")
        self.assertEqual(result["windows"]["p1"]["end"], "2025-05-27")
        self.assertEqual(result["unfilled_slots"], {"potential_positive": 4, "potential_control": 4})
        for key in ("actual_geography_verified", "actual_selection_verified",
                    "real_reference_verified", "model_evaluation_authorized"):
            self.assertIs(result[key], False)
        self.assertEqual(result["source_requests"], 0)

    def test_limits_and_unfilled_slots_without_substitution(self):
        self.assertEqual(review(positive())["unfilled_slots"]["potential_control"], 5)
        rows = [positive(i) for i in range(1, 6)] + [control(i) for i in range(1, 6)]
        self.assertEqual(review(*rows)["selected_counts"], {"potential_positive": 5, "potential_control": 5})
        with self.assertRaises(ValueError):
            review(*(positive(i) for i in range(1, 7)))

    def test_municipal_and_mask_boundaries(self):
        self.assertTrue(review(replace(positive(), municipality="2582"))["scope_fixture_accepted"])
        for patch in ({"municipality": "2581"}, {"contained_in_municipality": False},
                      {"contained_in_reviewed_study_mask": False}, {"forest_frame_confirmed": False},
                      {"contained_in_reviewed_study_mask": 1}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                review(replace(positive(), **patch))

    def test_anchor_period_and_maturity(self):
        self.assertTrue(review(replace(positive(), anchor=date(2022,1,1)))["scope_fixture_accepted"])
        self.assertTrue(review(replace(positive(), anchor=date(2025,12,22)))["scope_fixture_accepted"])
        for anchor in (date(2021,12,31), date(2026,1,1), date(2025,12,23),
                       datetime(2024,6,1)):
            with self.subTest(anchor=anchor), self.assertRaises(ValueError):
                review(replace(positive(), anchor=anchor))

    def test_control_requires_matching_positive_stratum_and_anchor(self):
        for changed in ({"matched_positive": "p99"}, {"municipality":"2582"},
                        {"stratum":"other"}, {"anchor":date(2024,6,2)}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                review(positive(), replace(control(), **changed))
        with self.assertRaises(ValueError):
            review(control())
        with self.assertRaises(ValueError):
            review(positive(), control(), replace(control(), slot_id="c2", dependency_group="cg2"))

    def test_no_duplicates_or_shared_groups_and_explicit_fixture_gate(self):
        for slots in ((positive(), positive()), (positive(), replace(control(), dependency_group="pg1"))):
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                review(*slots)
        with self.assertRaises(ValueError):
            review_synthetic_pilot_scope((positive(),), confirm_synthetic=False)
        with self.assertRaises(TypeError):
            replace(positive(), model_score=0.9)
