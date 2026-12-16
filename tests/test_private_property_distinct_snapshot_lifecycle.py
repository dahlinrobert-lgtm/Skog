"""Two distinct synthetic releases: no conflation of retention and authorization."""
import contextlib
import io
import json
import platform
import unittest

from scripts.private_property_distinct_snapshot_lifecycle import (
    PHASES, assert_different, new_packages, plan, run,
)


class DistinctSnapshotLifecycleTests(unittest.TestCase):
    def test_sizes_and_reader_candidate(self):
        self.assertEqual(plan(200), 4)
        self.assertEqual(plan(200000), 4)
        for size in (0, True, 200.0, 20000, 200001, -1):
            with self.assertRaises(ValueError):
                plan(size)

    def test_new_source_is_complete_and_independent(self):
        packages = new_packages(200)
        self.assertEqual(set(packages), {"2580", "2582"})
        self.assertEqual(sum(len(p["rows"]) for p in packages.values()), 200)
        self.assertEqual({p["archive_sha256"] for p in packages.values()},
                         {"c"*64, "d"*64})
        for code, pkg in packages.items():
            self.assertEqual(pkg["status"], "complete")
            self.assertEqual(len(pkg["rows"]), 100)
            self.assertTrue(all(r["source"]["archive_sha256"] == pkg["archive_sha256"]
                                and r["attributes"]["trakt"] == "NEXT"
                                for r in pkg["rows"]))

    def test_distinct_generation_gate_rejects_reused_bytes(self):
        old = ("a", "b", "c", "d", "v1")
        new = ("e", "f", "g", "h", "v2")
        hit = {"status": "candidate", "candidates": [1]}
        changed = {"status": "candidate", "candidates": [2]}
        assert_different(old, new, hit, changed)
        for invalid, result in ((old, changed),
                                (("e", "f", "g", "d", "v2"), changed),
                                (new, hit)):
            with self.assertRaises(AssertionError):
                assert_different(old, invalid, hit, result)

    @unittest.skipUnless(platform.system() == "Linux", "Linux resource checkpoints")
    def test_200_row_complete_lifecycle(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            summary = run(200)
        self.assertEqual(summary["rows"], 200)
        self.assertEqual(summary["readers"], 4)
        for key in ("distinct", "incomplete_rejected", "atomic_activation",
                    "old_original_retained", "custody_cleaned", "workspace_cleaned"):
            self.assertIs(summary[key], True)
        reports = [json.loads(line.split(" ", 1)[1])
                   for line in output.getvalue().splitlines()
                   if line.startswith("DISTINCT_SNAPSHOT ")]
        self.assertEqual(len(reports), 1)
        report = reports[0]
        self.assertNotEqual(report["old_projection_sha256"],
                            report["new_projection_sha256"])
        self.assertEqual(report["post_switch_old_denials"], 4)
        self.assertEqual(report["new_reference_matches"], 1)
        points = report["observations"]
        self.assertEqual(tuple(p["phase"] for p in points), PHASES)
        self.assertEqual([p["custody"]["files"] for p in points],
                         [4, 4, 4, 4, 0, 0, 1, 0, 0])
        self.assertEqual(points[1]["new_version"]["files"], 0)
        self.assertGreater(points[2]["new_version"]["logical_bytes"], 0)
        self.assertGreater(points[3]["old_version"]["logical_bytes"], 0)
        self.assertGreater(points[3]["new_version"]["logical_bytes"], 0)
        self.assertTrue(all(p["current_rss_bytes"] > 0
                            and p["cumulative_hwm_bytes"] > 0
                            and p["free_filesystem_bytes"] > 0
                            for p in points))


if __name__ == "__main__":
    unittest.main()
