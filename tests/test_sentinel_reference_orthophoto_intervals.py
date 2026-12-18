import unittest
from dataclasses import replace
from datetime import date, datetime
from scripts.sentinel_reference_orthophoto_intervals import (
    SyntheticCapture, SyntheticObservation, review_synthetic_intervals,
)


def d(s):
    return date.fromisoformat(s)


def capture(name, first, last=None):
    return SyntheticCapture(name, d(first), d(last or first))


def obs(name, first, last=None, **changes):
    value = SyntheticObservation("same-area", d(first), d(first), d(last or first),
                                 (capture(name, first, last),), True, True, True)
    return replace(value, **changes)


class OrthophotoIntervalTests(unittest.TestCase):
    def review(self, before=None, after=None, role="potential_positive", anchor="2024-06-01", **kwargs):
        return review_synthetic_intervals(d(anchor), role,
            before or obs("before", "2024-05-01"), after or obs("after", "2024-08-01"),
            confirm_synthetic=kwargs.get("confirm_synthetic", True))

    def test_positive_range_not_reference(self):
        result = self.review()
        self.assertEqual(result["status"], "synthetic_interval_feasible")
        self.assertEqual(result["before_aoi_days"], ["2024-05-01"] * 2)
        for key in ("actual_aoi_coverage_verified", "actual_acquisition_dates_verified",
                    "actual_selection_verified", "real_reference_verified", "stability_verified",
                    "model_evaluation_authorized", "assets_requested", "customer_publication"):
            self.assertIs(result[key], False)
        self.assertEqual(result["source_requests"], 0)

    def test_contributing_range_not_dominant_day(self):
        before = obs("unused", "2024-04-01", "2024-05-01", dominant_day=d("2024-05-01"),
                     contributors=(capture("b1", "2024-04-01"), capture("b2", "2024-05-01")))
        result = self.review(before=before)
        self.assertIn("positive_interval_outside_window", result["reason_codes"])
        self.assertEqual(result["before_aoi_days"], ["2024-04-01", "2024-05-01"])

    def test_all_gates_and_nonempty_contributors(self):
        for key in ("complete_contributor_inventory", "full_same_area_coverage", "acquisition_days_verified"):
            with self.subTest(key=key):
                result = self.review(before=obs("b", "2024-05-01", **{key: False}))
                self.assertIn("incomplete_aoi_acquisition_evidence", result["reason_codes"])
        result = self.review(before=obs("b", "2024-05-01", contributors=()))
        self.assertIsNone(result["before_aoi_days"])
        self.assertEqual(result["status"], "synthetic_interval_unresolved")

    def test_control_brackets_window_at_boundaries(self):
        result = self.review(obs("b", "2024-04-01", "2024-04-02"),
                             obs("a", "2025-05-27", "2025-05-28"), role="potential_control")
        self.assertEqual(result["status"], "synthetic_interval_feasible")
        self.assertIs(result["stability_verified"], False)

    def test_control_latest_before_or_earliest_after_misses_boundary(self):
        for b, a in ((obs("b", "2024-04-01", "2024-04-03"), obs("a", "2025-05-28")),
                     (obs("b", "2024-04-01"), obs("a", "2025-05-26", "2025-05-29"))):
            self.assertIn("control_window_not_bracketed", self.review(b, a, role="potential_control")["reason_codes"])

    def test_touch_overlap_and_reverse(self):
        for day in ("2024-05-01", "2024-04-30", "2024-05-02"):
            b = obs("b", "2024-05-01", "2024-05-02")
            self.assertIn("observation_intervals_overlap_or_touch", self.review(b, obs("a", day))["reason_codes"])

    def test_mismatched_area_and_shared_capture(self):
        result = self.review(obs("same", "2024-05-01"), obs("same", "2024-08-01", area_token="other"))
        self.assertEqual(result["reason_codes"], ["area_mismatch", "shared_capture"])

    def test_duplicate_and_outside_item(self):
        c = capture("b", "2024-05-01")
        for items in ((c, c), (capture("b", "2024-04-30"),), (capture("b", "2024-05-02", "2024-05-01"),)):
            with self.assertRaises(ValueError):
                self.review(before=obs("b", "2024-05-01", contributors=items))

    def test_invalid_item_days(self):
        for changes in ({"dominant_day": d("2024-04-30")}, {"item_last_day": d("2026-12-18")},
                        {"dominant_day": datetime(2024, 5, 1)}, {"item_last_day": d("2024-04-30")}):
            with self.assertRaises(ValueError):
                self.review(before=obs("b", "2024-05-01", **changes))

    def test_strict_scope_and_confirmation(self):
        for kwargs in ({"confirm_synthetic": False}, {"role": "negative_stable"},
                       {"anchor": "2025-12-23"}, {"anchor": "2021-12-31"}):
            with self.assertRaises(ValueError):
                self.review(**kwargs)

    def test_strict_gates_and_budget(self):
        for changes in ({"full_same_area_coverage": 1}, {"contributors": (capture("b", "2024-05-01"),) * 65}):
            with self.assertRaises(ValueError):
                self.review(before=obs("b", "2024-05-01", **changes))

    def test_item_range_can_exceed_aoi_range_only_with_complete_evidence(self):
        b = obs("b", "2024-03-01", "2024-06-01", contributors=(capture("b", "2024-05-01"),))
        self.assertEqual(self.review(b)["status"], "synthetic_interval_feasible")
        self.assertEqual(self.review(replace(b, full_same_area_coverage=False))["status"], "synthetic_interval_unresolved")
