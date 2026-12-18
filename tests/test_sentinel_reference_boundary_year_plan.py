from datetime import date, datetime
import unittest

from scripts.sentinel_reference_boundary_year_plan import plan_synthetic_boundary_years

YEARS = tuple(range(2021, 2027))


def plan(anchor, years=YEARS, municipality="2580"):
    return plan_synthetic_boundary_years(municipality, anchor, years,
                                         confirm_synthetic=True)


class BoundaryYearPlanTests(unittest.TestCase):
    def test_earliest_anchor_requires_2021(self):
        r = plan(date(2022, 1, 1))
        self.assertEqual(r["full_window_review_years"], [2021, 2022])
        self.assertEqual(r["anchor_year"], 2022)
        self.assertEqual(r["window"]["start"], "2021-11-02")

    def test_latest_mature_anchor_requires_2026(self):
        r = plan(date(2025, 12, 22), municipality="2582")
        self.assertEqual(r["full_window_review_years"], [2025, 2026])
        self.assertEqual(r["window"]["end"], "2026-12-17")

    def test_crosses_three_calendar_years(self):
        r = plan(date(2023, 1, 15))
        self.assertEqual(r["full_window_review_years"], [2022, 2023, 2024])

    def test_missing_year_not_replaced(self):
        r = plan(date(2023, 1, 15), (2022, 2024))
        self.assertEqual(r["listed_metadata_only_years"], [2022, 2024])
        self.assertEqual(r["missing_metadata_years"], [2023])
        self.assertFalse(r["anchor_year_listed"])

    def test_complete_metadata_is_not_acceptance(self):
        r = plan(date(2024, 7, 1))
        self.assertEqual(r["missing_metadata_years"], [])
        for key in ("reference_time_policy_approved", "annual_validity_verified",
                    "historical_fitness_verified", "cross_provider_equivalence_verified",
                    "geometry_verified", "actual_selection_verified",
                    "actual_reference_verified", "model_evaluation_authorized"):
            self.assertIs(r[key], False)

    def test_incomplete_window_blocks(self):
        with self.assertRaisesRegex(ValueError, "not mature"):
            plan(date(2025, 12, 23))

    def test_bad_anchor_or_municipality_blocks(self):
        for anchor in (date(2021, 12, 31), date(2026, 1, 1), datetime(2023, 1, 1)):
            with self.subTest(anchor=anchor), self.assertRaises(ValueError):
                plan(anchor)
        with self.assertRaises(ValueError):
            plan(date(2023, 1, 1), municipality="2581")

    def test_invalid_year_inventory_blocks(self):
        for years in ((2023, 2023), (2020,), (2027,), ("2023",), (True,), [2023]):
            with self.subTest(years=years), self.assertRaises(ValueError):
                plan(date(2023, 1, 1), years)

    def test_requires_confirmation(self):
        with self.assertRaises(ValueError):
            plan_synthetic_boundary_years("2580", date(2023, 1, 1), YEARS)


if __name__ == "__main__":
    unittest.main()
