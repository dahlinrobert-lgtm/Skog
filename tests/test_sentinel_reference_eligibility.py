from dataclasses import replace
from datetime import date, datetime
import unittest

from scripts.sentinel_reference_eligibility import SyntheticReference, review_synthetic


def fixture(**changes):
    base = SyntheticReference(
        source="independent_aerial", requested_class="negative_stable",
        before=date(2020, 5, 1), after=date(2020, 9, 1),
        window_start=date(2020, 6, 1), window_end=date(2020, 8, 1),
        before_state="unchanged_forest", after_state="unchanged_forest",
        independent_verified=True, product_provenance_verified=True,
        rights_verified=True, actual_acquisition_dates_verified=True,
        same_area_coverage_verified=True, temporal_adequacy_reviewed=True,
        blinded_selection=True, blinded_review=True, reviewer_agreement=True,
        stability_over_window_verified=True,
    )
    return replace(base, **changes)


class ReferenceEligibilityTest(unittest.TestCase):
    def review(self, reference):
        result = review_synthetic(reference, confirm_synthetic=True)
        self.assertIs(result["synthetic_only"], True)
        self.assertIs(result["real_reference_verified"], False)
        self.assertIs(result["model_evaluation_authorized"], False)
        return result

    def blocked(self, reference, reason):
        result = self.review(reference)
        self.assertFalse(result["fixture_eligible"])
        self.assertEqual(result["fixture_class"], "indeterminate")
        self.assertIn(reason, result["reason_codes"])

    def test_stable_requires_independent_positive_evidence(self):
        self.assertEqual(self.review(fixture())["fixture_class"], "negative_stable")

    def test_excluded_sources_even_with_all_assertions_true(self):
        for source in ("sentinel", "completed_harvest", "notification", "absence_only", "modelled", "unknown"):
            with self.subTest(source=source):
                self.blocked(fixture(source=source), "not_direct_independent_source")

    def test_each_gate_is_required_for_negative(self):
        for field in ("independent_verified", "product_provenance_verified", "rights_verified",
                      "actual_acquisition_dates_verified", "same_area_coverage_verified",
                      "temporal_adequacy_reviewed", "blinded_selection", "blinded_review",
                      "reviewer_agreement", "stability_over_window_verified"):
            with self.subTest(field=field):
                self.assertFalse(self.review(fixture(**{field: False}))["fixture_eligible"])

    def test_uncertain_or_changed_negative_observations(self):
        for state in ("harvest", "other_change", "uncertain"):
            with self.subTest(state=state):
                self.blocked(fixture(after_state=state), "stable_forest_not_observed_twice")
                self.blocked(fixture(before_state=state), "stable_forest_not_observed_twice")

    def test_negative_requires_both_window_edges(self):
        self.blocked(fixture(before=date(2020, 6, 2)), "negative_window_not_bracketed")
        self.blocked(fixture(after=date(2020, 7, 31)), "negative_window_not_bracketed")
        self.assertTrue(self.review(fixture(before=date(2020, 6, 1), after=date(2020, 8, 1)))["fixture_eligible"])

    def change(self, cls="positive_harvest", state="harvest", **changes):
        return fixture(**({"requested_class": cls, "after_state": state,
                          "before": date(2020, 6, 2), "after": date(2020, 7, 31),
                          "stability_over_window_verified": False} | changes))

    def test_positive_and_other_change_are_separate(self):
        self.assertEqual(self.review(self.change())["fixture_class"], "positive_harvest")
        self.assertEqual(self.review(self.change("other_change", "other_change",
                         source="independent_field"))["fixture_class"], "other_change")
        self.blocked(self.change("positive_harvest", "other_change"), "change_not_observed")
        self.blocked(self.change("other_change", "harvest"), "change_not_observed")

    def test_event_interval_only_partly_in_window(self):
        self.blocked(self.change(before=date(2020, 5, 31)), "event_interval_not_contained")
        self.blocked(self.change(after=date(2020, 8, 2)), "event_interval_not_contained")

    def test_indeterminate_cannot_be_promoted(self):
        self.blocked(fixture(requested_class="indeterminate"), "indeterminate_requested")

    def test_malformed_input_fails_closed(self):
        for change in ({"source": "invented"}, {"requested_class": None},
                       {"before_state": []}, {"before": "2020-05-01"},
                       {"before": datetime(2020, 5, 1)}, {"after": date(2020, 5, 1)},
                       {"window_end": date(2020, 6, 1)}, {"rights_verified": 1},
                       {"reviewer_agreement": "true"}, {"blinded_review": None}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.review(fixture(**change))

    def test_explicit_synthetic_confirmation_and_type(self):
        for confirm in (False, 1, None):
            with self.subTest(confirm=confirm), self.assertRaises(ValueError):
                review_synthetic(fixture(), confirm_synthetic=confirm)
        with self.assertRaises(ValueError):
            review_synthetic({}, confirm_synthetic=True)


if __name__ == "__main__":
    unittest.main()
