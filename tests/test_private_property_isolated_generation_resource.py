"""Regression gates for two distinct synthetic generations in separate processes."""
import contextlib
import io
import json
import platform
import unittest

from scripts.private_property_isolated_generation_resource import PHASES, run
from scripts.private_property_distinct_snapshot_lifecycle import plan
from scripts.private_property_synchronized_resource_sampler import MAX_TREE_RESTARTS


class IsolatedGenerationResourceTests(unittest.TestCase):
    def test_explicit_sizes_only(self):
        self.assertEqual(plan(200), 4)
        self.assertEqual(plan(200000), 4)
        for size in (0, 100, True, 200.0, 20000, 200001):
            with self.assertRaises(ValueError):
                plan(size)

    @unittest.skipUnless(platform.system() == "Linux", "Linux-only process resource measurements")
    def test_200_separate_processes_with_signed_custody(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            summary = run(200)
        self.assertEqual(summary["rows"], 200)
        self.assertTrue(summary["distinct"])
        self.assertTrue(summary["builder_isolated"])
        self.assertTrue(summary["workspace_cleaned"])
        self.assertEqual(summary["old_denials"], 4)
        reports = [json.loads(line.split(" ", 1)[1])
                   for line in out.getvalue().splitlines()
                   if line.startswith("ISOLATED_GENERATION ")]
        self.assertEqual(len(reports), 1)
        report = reports[0]
        self.assertTrue(report["distinct_process_measurements"])
        self.assertGreaterEqual(report["synchronized"]["sample_count"], 2)
        self.assertGreaterEqual(report["synchronized"]["whole_tree_restarts"], 0)
        self.assertLessEqual(report["synchronized"]["whole_tree_restarts"],
                             MAX_TREE_RESTARTS * report["synchronized"]["sample_count"])
        self.assertGreater(report["synchronized"]["max_observed_combined_rss_bytes"], 0)
        self.assertGreater(report["synchronized"]["max_observed_allocated_file_bytes"], 0)
        self.assertEqual(report["synchronized"]["verdict"], "bounded_sampled_lower_bound_only")
        builder = report["builder"]["observations"]
        serving = report["serving"]["observations"]
        self.assertNotEqual(builder[0]["process_pid"], serving[0]["process_pid"])
        self.assertEqual(tuple(p["phase"] for p in serving), PHASES)
        self.assertEqual([p["custody"]["files"] for p in serving],
                         [4,4,4,0,0,1,0,0])
        self.assertEqual(report["serving"]["new_reference_matches"], 1)
        self.assertTrue(report["serving"]["old_original_retained"])
        self.assertGreater(serving[1]["new_version"]["logical_bytes"], 0)
        self.assertGreater(serving[1]["old_version"]["logical_bytes"], 0)
        for observation in builder + serving:
            self.assertGreater(observation["current_rss_bytes"], 0)
            self.assertGreater(observation["cumulative_hwm_bytes"], 0)
            self.assertGreater(observation["free_filesystem_bytes"], 0)


if __name__ == "__main__":
    unittest.main()

