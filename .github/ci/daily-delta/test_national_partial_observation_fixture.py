"""Run explicitly with unittest; no provider connection, no production data."""
import copy
import unittest
from unittest.mock import patch

from national_partial_observation_fixture import rehearse, SCOPE


class PartialObservationFixtureTests(unittest.TestCase):
    def setUp(self):
        self.args = dict(
            scope=SCOPE, observed_at="2026-01-03T12:00:00Z",
            initial_ids=["FX0001", "FX0002", "FX0003"],
            observed_ids=["FX0001", "FX0003"], integrity_verified=True,
            final_status="observed", final_ids=["FX0001", "FX0002", "FX0003"],
            baseline={"scope": SCOPE, "observed_at": "2026-01-01T12:00:00Z",
                      "ids": ["FX0001", "FX0002"]},
        )

    def run_case(self, **updates):
        args = {**self.args, **updates}
        before = copy.deepcopy(args)
        with patch("socket.socket", side_effect=AssertionError("network denied")), \
             patch("socket.getaddrinfo", side_effect=AssertionError("DNS denied")), \
             patch("socket.create_connection", side_effect=AssertionError("network denied")):
            result = rehearse(**args)
        self.assertEqual(args, before)
        for key in ("baseline_replaced", "whole_day_verified", "absence_is_removal",
                    "customer_publication_allowed", "alerts_allowed", "production_authority"):
            self.assertIs(result[key], False)
        self.assertEqual(result["actual_source_requests"], 0)
        return result

    def test_partial_keeps_positive_separate_from_last_complete(self):
        result = self.run_case()
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["positive_fixture_ids"], ["FX0001", "FX0003"])
        self.assertEqual(result["last_complete_baseline"], self.args["baseline"])
        self.assertEqual(result["diagnostic"]["missing_still_listed_count"], 1)

    def test_disappearance_is_diagnostic_not_removal(self):
        result = self.run_case(final_ids=["FX0001", "FX0003"])
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["diagnostic"]["missing_no_longer_listed_count"], 1)
        self.assertFalse(result["diagnostic"]["inventory_stable"])

    def test_equal_cardinality_inventory_exchange(self):
        result = self.run_case(final_ids=["FX0001", "FX0003", "FX0004"])
        self.assertEqual(result["diagnostic"]["newly_listed_count"], 1)
        self.assertEqual(result["diagnostic"]["no_longer_listed_count"], 1)
        self.assertEqual(result["diagnostic"]["missing_no_longer_listed_count"], 1)
        self.assertEqual(result["status"], "partial")

    def test_missing_final_observation_is_unknown(self):
        for final_status in ("not_run", "failed"):
            with self.subTest(final_status=final_status):
                result = self.run_case(final_status=final_status, final_ids=None)
                self.assertEqual(result["status"], "partial")
                self.assertIsNone(result["diagnostic"]["missing_still_listed_count"])
                self.assertIsNone(result["diagnostic"]["inventory_stable"])

    def test_all_initial_ids_but_unverified_final_inventory(self):
        result = self.run_case(observed_ids=self.args["initial_ids"],
                               final_status="failed", final_ids=None)
        self.assertEqual(result["status"], "inventory_unverified")
        self.assertEqual(result["diagnostic"]["unresolved_count"], 0)

    def test_all_initial_ids_but_final_inventory_changed(self):
        result = self.run_case(observed_ids=self.args["initial_ids"],
                               final_ids=["FX0001", "FX0003", "FX0004"])
        self.assertEqual(result["status"], "inventory_changed")
        self.assertFalse(result["diagnostic"]["inventory_stable"])

    def test_complete_candidate_is_still_inert(self):
        result = self.run_case(observed_ids=self.args["initial_ids"])
        self.assertEqual(result["status"], "complete_candidate")
        self.assertTrue(result["diagnostic"]["inventory_stable"])

    def test_no_positive_observation_is_unavailable_not_empty_forest(self):
        result = self.run_case(observed_ids=[])
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["positive_fixture_ids"], [])
        self.assertEqual(result["last_complete_baseline"], self.args["baseline"])

    def test_partial_first_observation_never_creates_baseline(self):
        result = self.run_case(baseline=None)
        self.assertIsNone(result["last_complete_baseline"])
        self.assertFalse(result["baseline_replaced"])

    def test_sporadic_observation_preserves_original_baseline_date(self):
        result = self.run_case(observed_at="2026-02-01T12:00:00Z")
        self.assertEqual(result["observed_at"], "2026-02-01T12:00:00Z")
        self.assertEqual(result["last_complete_baseline"]["observed_at"], "2026-01-01T12:00:00Z")

    def test_positive_no_longer_in_final_inventory_not_current_claim(self):
        result = self.run_case(final_ids=["FX0001", "FX0002"])
        self.assertIn("FX0003", result["positive_fixture_ids"])
        self.assertFalse(result["diagnostic"]["inventory_stable"])

    def test_permutation_independent(self):
        self.assertEqual(self.run_case(),
                         self.run_case(initial_ids=list(reversed(self.args["initial_ids"])),
                                       observed_ids=list(reversed(self.args["observed_ids"])),
                                       final_ids=list(reversed(self.args["final_ids"]))))

    def test_refuse_duplicates_and_outside_inventory(self):
        for updates in ({"initial_ids": ["FX0001", "FX0001"]},
                        {"observed_ids": ["FX0001", "FX0001"]},
                        {"final_ids": ["FX0001", "FX0001"]},
                        {"observed_ids": ["FX0010"]}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                self.run_case(**updates)

    def test_refuse_invalid_final_status_combinations(self):
        for updates in ({"final_status": "failed"}, {"final_status": "not_run"},
                        {"final_ids": None}, {"final_ids": []},
                        {"final_status": "guessed"}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                self.run_case(**updates)

    def test_refuse_unverified_or_nonfixture_input(self):
        for updates in ({"integrity_verified": False}, {"integrity_verified": 1},
                        {"scope": "real"}, {"initial_ids": ["123"]},
                        {"initial_ids": []}, {"initial_ids": tuple(self.args["initial_ids"])},
                        {"initial_ids": ["FX%04d" % i for i in range(1001)]},
                        {"observed_at": "2026-02-30T12:00:00Z"}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                self.run_case(**updates)

    def test_refuse_wrong_baseline_scope_time_or_shape(self):
        for baseline in ({**self.args["baseline"], "scope": "other"},
                         {**self.args["baseline"], "observed_at": self.args["observed_at"]},
                         {**self.args["baseline"], "extra": True},
                         {**self.args["baseline"], "ids": ["FX0001", "FX0001"]}):
            with self.subTest(baseline=baseline), self.assertRaises(ValueError):
                self.run_case(baseline=baseline)


if __name__ == "__main__":
    unittest.main()
