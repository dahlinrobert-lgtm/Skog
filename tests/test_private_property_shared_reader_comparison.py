"""Classification and accounting tests for finite synthetic diagnostics."""
import unittest
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_reader_comparison import classify, summarize, LOOKUPS, p95


class SharedComparisonTests(unittest.TestCase):
    def test_denial_is_not_success_or_parity_failure(self):
        expected = {"status": "candidate", "candidates": []}
        self.assertEqual(classify(expected, expected), "matched")
        self.assertEqual(classify(blocked(), expected), "denied")
        with self.assertRaisesRegex(AssertionError, "parity mismatch"):
            classify({"status": "candidate", "candidates": [1]}, expected)
        with self.assertRaisesRegex(AssertionError, "invalid reference"):
            classify(blocked(), blocked())

    def test_accounting_preserves_denial_and_unattempted_work(self):
        result = summarize("shared", 2, 1, [
            dict(reader=0, matched=LOOKUPS, denied=0, unattempted=0,
                 durations=[10]*LOOKUPS, elapsed_ms=80),
            dict(reader=1, matched=1, denied=1, unattempted=LOOKUPS-2,
                 durations=[20], elapsed_ms=100)])
        self.assertEqual(result["scheduled"], 2*LOOKUPS)
        self.assertEqual(result["matched"], LOOKUPS+1)
        self.assertEqual(result["denied"], 1)
        self.assertEqual(result["unattempted"], LOOKUPS-2)
        self.assertEqual(result["matched_per_second"], LOOKUPS+1)
        self.assertEqual(result["verdict"], "incomplete_denial")
        self.assertEqual(result["p95_matched_ms"], 20)

    def test_incomplete_or_duplicate_records_fail(self):
        row = dict(reader=0, matched=1, denied=0, unattempted=LOOKUPS-1,
                   durations=[10], elapsed_ms=10)
        with self.assertRaisesRegex(AssertionError, "reader accounting"):
            summarize("serialized", 1, 1, [row])
        with self.assertRaisesRegex(AssertionError, "reader coverage"):
            summarize("serialized", 2, 1, [row, row])
        self.assertIsNone(p95([]))


if __name__ == "__main__":
    unittest.main()
