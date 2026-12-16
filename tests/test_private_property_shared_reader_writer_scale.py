"""Fixed-size, accounting and generated workload regression coverage."""
import contextlib
import io
import unittest

from scripts.private_property_shared_reader_writer_scale import plan, run, summarize


class SharedWriterScaleTests(unittest.TestCase):
    def test_fixed_plan(self):
        tiny = plan(200)
        larger = plan(20000)
        self.assertEqual(len(tiny), 4)
        self.assertEqual(larger[:4], tiny)
        self.assertEqual([count for _, count in larger[4:]],
                         [count for _, count in reversed(tiny)])
        self.assertEqual(sum(count*8 for _, count in larger), 240)
        self.assertEqual(plan(200000), larger)
        self.assertEqual(sum(count*4 for _, count in plan(200000)), 120)
        self.assertEqual(sum(count*8 for _, count in plan(200000)), 240)
        for size in (True, 0, 200.0, 200000.0, 20001, 200001, 1000000):
            with self.assertRaises(ValueError):
                plan(size)

    def test_accounting_rejects_missing_or_inconsistent_results(self):
        record = dict(reader=0, pre_wave_matched=4, matched=2, denied=1, unattempted=5,
                      call_windows_overlap_writer=2, started_after_observed_return=1)
        self.assertEqual(summarize(1, [record])["scheduled"], 8)
        with self.assertRaises(AssertionError):
            summarize(2, [record])
        for changes in (dict(unattempted=4), dict(denied=0, matched=3),
                        dict(call_windows_overlap_writer=4),
                        dict(started_after_observed_return=2)):
            with self.assertRaises(AssertionError):
                summarize(1, [dict(record, **changes)])

    def test_generated_200_row_matrix(self):
        with contextlib.redirect_stdout(io.StringIO()):
            summary = run(200)
        self.assertEqual(summary["trials"], 4)
        self.assertEqual(summary["completed_rotations"], 4)
        self.assertEqual(summary["pre_wave_matched"], 60)
        self.assertEqual(summary["post_commit_old_denied"], 15)
        self.assertEqual(summary["next_generation_matched"], 16)
        self.assertEqual(summary["scheduled"], 120)
        self.assertEqual(sum(summary[k] for k in ("matched", "denied", "unattempted")), 120)


if __name__ == "__main__":
    unittest.main()
