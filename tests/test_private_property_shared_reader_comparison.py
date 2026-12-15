"""Classification and accounting tests for finite synthetic diagnostics."""
import unittest
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_reader_comparison import classify, summarize, LOOKUPS, p95, trial_plan, extended_plan, EXTENDED_LOOKUPS


class SharedComparisonTests(unittest.TestCase):
    def test_extended_plan_is_shared_only_and_bounded(self):
        plan = extended_plan(200000)
        self.assertEqual(len(plan), 8)
        self.assertEqual(set(plan), {(rep, count, "shared") for rep in (1, 2)
                                    for count in (1, 2, 4, 8)})
        self.assertEqual(sum(count*EXTENDED_LOOKUPS for _, count, _ in plan), 960)
        self.assertEqual(len(extended_plan(200)), 4)
        self.assertEqual(sum(count*EXTENDED_LOOKUPS for _, count, _ in extended_plan(200)), 480)
        with self.assertRaises(ValueError):
            extended_plan(20000)

    def test_extended_progress_and_denied_work_accounting(self):
        record = dict(reader=0, matched=16, denied=1, unattempted=15,
                      durations=[10]*16, elapsed_ms=180, completion_ms_every_8=[80, 160])
        report = summarize("shared", 1, 0.18, [record], EXTENDED_LOOKUPS)
        self.assertEqual(report["scheduled"], 32)
        self.assertEqual(report["matched"], 16)
        self.assertEqual(report["denied"], 1)
        self.assertEqual(report["unattempted"], 15)
        self.assertEqual(report["verdict"], "incomplete_denial")
        self.assertEqual(report["per_reader"][0]["completion_ms_every_8"], [80, 160])
        for invalid in ([80], [160, 80], [80, 181]):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(AssertionError, "reader progress accounting"):
                summarize("shared", 1, 0.18,
                          [dict(record, completion_ms_every_8=invalid)], EXTENDED_LOOKUPS)

    def test_200k_plan_matches_verified_20k_design(self):
        plan = trial_plan(200000)
        self.assertEqual(plan, trial_plan(20000))
        self.assertEqual(len(plan), 16)
        self.assertEqual(len(set(plan)), 16)
        self.assertEqual(sum(count*LOOKUPS for _, count, _ in plan), 480)
        self.assertEqual(set(plan), {(rep, count, mode) for rep in (1, 2)
                                    for count in (1, 2, 4, 8)
                                    for mode in ("serialized", "shared")})
        first = [count for rep, count, _ in plan[::2] if rep == 1]
        second = [count for rep, count, _ in plan[::2] if rep == 2]
        self.assertEqual(first, second[::-1])
        for count in (1, 2, 4, 8):
            modes1 = [mode for rep, n, mode in plan if rep == 1 and n == count]
            modes2 = [mode for rep, n, mode in plan if rep == 2 and n == count]
            self.assertEqual(modes1, modes2[::-1])
        self.assertEqual(len(trial_plan(200)), 8)

    def test_unsupported_size_rejected(self):
        for size in (0, 100000, 200001, "200000", 200000.0):
            with self.subTest(size=size), self.assertRaises(ValueError):
                trial_plan(size)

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
