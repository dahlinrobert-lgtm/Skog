"""Regression cases for benchmark classification; no runtime safety downgrade."""
import unittest
from scripts.private_property_managed_steady_load import classify_lookup
from scripts.private_property_reusable_snapshot_probe import blocked


class ManagedSteadyClassificationTests(unittest.TestCase):
    def setUp(self):
        self.expected = {"status": "candidate", "candidates": [{"reference": "SYNTHETIC"}],
                         "unresolved_matching_features": [], "ambiguous_reasons": []}

    def test_exact_parity_is_success(self):
        self.assertEqual(classify_lookup(dict(self.expected), self.expected), "success")

    def test_fail_closed_is_reported_as_denied_not_a_success(self):
        self.assertEqual(classify_lookup(blocked(), self.expected), "denied")

    def test_changed_result_with_same_status_remains_a_hard_failure(self):
        changed = dict(self.expected, candidates=[])
        with self.assertRaisesRegex(AssertionError, "lookup parity mismatch"):
            classify_lookup(changed, self.expected)

    def test_other_status_remains_a_hard_failure(self):
        with self.assertRaisesRegex(AssertionError, "lookup parity mismatch"):
            classify_lookup({"status": "ambiguous"}, self.expected)


if __name__ == "__main__":
    unittest.main()
