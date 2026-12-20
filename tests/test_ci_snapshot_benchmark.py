"""Offline regression for experimental module partition and parity."""
import copy
import io
import unittest
from collections import Counter

from scripts import ci_snapshot_benchmark as benchmark


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.modules = {f"test_m{i}": [f"test_m{i}.C.test_a"] for i in range(5)}
        self.weights = dict(zip(self.modules, (5, 4, 3, 2, 1)))
        self.events = [["start", ids[0], ""] for ids in self.modules.values()]
        self.events += [["success", ids[0], ""] for ids in self.modules.values()]
        self.baseline = {
            "count": 1, "index": 0, "inventory": self.modules,
            "module_seconds": self.weights, "successful": True,
            "revision": "fixture", "environment": {"python": "fixture"},
            "selected": [v[0] for v in self.modules.values()],
            "events": self.events, "tests_run": 5,
            "runner_seconds": 10, "elapsed_seconds": 11,
        }
        self.reports = []
        for count in (2, 4):
            for i, group in enumerate(benchmark.partition(self.modules, self.weights, count)):
                ids = [self.modules[m][0] for m in group]
                self.reports.append({
                    **self.baseline, "count": count, "index": i,
                    "selected": ids, "events": [e for e in self.events if e[1] in ids],
                    "tests_run": len(ids), "runner_seconds": 3, "elapsed_seconds": 4,
                })

    def test_partition_is_deterministic_exact_and_nonempty(self):
        for count in (1, 2, 4):
            groups = benchmark.partition(self.modules, self.weights, count)
            self.assertTrue(all(groups))
            self.assertEqual(Counter(m for g in groups for m in g),
                             Counter(self.modules.keys()))
            self.assertEqual(groups, benchmark.partition(
                dict(reversed(list(self.modules.items()))), self.weights, count))

    def test_partition_rejects_profile_mismatch(self):
        with self.assertRaises(ValueError):
            benchmark.partition(self.modules, {}, 2)

    def test_compare_success(self):
        report = benchmark.compare(self.baseline, self.reports)
        self.assertTrue(report["outcomes_equal"])
        self.assertEqual(report["tests_run"], 5)

    def test_missing_duplicate_or_extra_shards_block(self):
        for reports in (self.reports[:-1], self.reports + self.reports[:1],
                        self.reports[:-1] + self.reports[:1]):
            with self.subTest(count=len(reports)), self.assertRaises(ValueError):
                benchmark.compare(self.baseline, reports)

    def test_changed_provenance_failure_assignment_or_outcome_blocks(self):
        for field, value in (("revision", "other"), ("environment", {}),
                             ("successful", False), ("inventory", {}),
                             ("selected", []), ("tests_run", 0), ("events", [])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                reports = copy.deepcopy(self.reports)
                reports[0][field] = value
                benchmark.compare(self.baseline, reports)

    def test_same_count_different_outcome_blocks(self):
        reports = copy.deepcopy(self.reports)
        reports[0]["events"][-1][0] = "skip"
        with self.assertRaises(ValueError):
            benchmark.compare(self.baseline, reports)

    def test_duplicate_identity_rejected(self):
        test = BenchmarkTests("test_compare_success")
        with self.assertRaises(ValueError):
            benchmark.inventory(unittest.TestSuite([test, test]))

    def test_custom_suite_rejected(self):
        class Custom(unittest.TestSuite):
            pass
        with self.assertRaises(ValueError):
            benchmark.inventory(Custom())

    def test_fixture_skip_and_subtest_recorded_and_suite_shape_preserved(self):
        class Normal(unittest.TestCase):
            def test_sub(self):
                with self.subTest(n=7):
                    self.assertTrue(True)

        @unittest.skip("fixture skip")
        class Skipped(unittest.TestCase):
            def test_skip(self):
                pass

        class FixtureSkipped(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise unittest.SkipTest("class fixture")
            def test_never_started(self):
                pass

        suite = unittest.TestSuite([unittest.TestSuite([Normal("test_sub")]),
                                    Skipped("test_skip"),
                                    FixtureSkipped("test_never_started")])
        modules = benchmark.inventory(suite)
        selected = benchmark.select(suite, set(modules))
        self.assertEqual(benchmark.inventory(selected), modules)
        result = unittest.TextTestRunner(
            stream=io.StringIO(), resultclass=benchmark.RecordingResult).run(selected)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(result.testsRun, 2)
        kinds = Counter(e[0] for e in result.events)
        self.assertEqual(kinds["start"], 2)
        self.assertEqual(kinds["skip"], 2)
        self.assertEqual(kinds["subtest_pass"], 1)
        self.assertTrue(next(e[1] for e in result.events if e[0] == "subtest_pass").startswith(
            "subtest-sha256:"))


if __name__ == "__main__":
    unittest.main()
