"""Synthetic-only bounded normal writer resource checkpoints."""
import contextlib
import io
import json
import platform
import tempfile
import unittest
from pathlib import Path

from scripts.private_property_shared_reader_writer_resource import (
    PHASES, plan, run,
)
from scripts.private_property_shared_reader_resource import disk_tree


class SharedWriterResourceTests(unittest.TestCase):
    def test_strict_plan(self):
        tiny = plan(200)
        large = plan(200000)
        self.assertEqual(len(tiny), 4)
        self.assertEqual(len(large), 8)
        self.assertEqual(large[:4], tiny)
        self.assertEqual([n for _, n in large[4:]], [n for _, n in reversed(tiny)])
        self.assertEqual(sum(n * 8 for _, n in large), 240)
        for value in (0, True, 200.0, 20000, 200001, "200000"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                plan(value)

    @unittest.skipUnless(platform.system() == "Linux", "Linux resource checkpoints")
    def test_bounded_200_row_writer_lifecycle(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            summary = run(200)
        self.assertEqual(summary["trials"], 4)
        self.assertEqual(summary["completed_rotations"], 4)
        self.assertEqual(summary["pre_wave_matched"], 60)
        self.assertEqual(summary["scheduled"], 120)
        self.assertEqual(summary["scheduled"], sum(summary[k] for k in (
            "matched", "denied", "unattempted")))
        self.assertEqual(summary["post_commit_old_denied"], 15)
        self.assertEqual(summary["next_generation_matched"], 16)
        self.assertTrue(summary["cleanup_verified"])
        records = [json.loads(line.split(" ", 1)[1])
                   for line in out.getvalue().splitlines()
                   if line.startswith("SHARED_WRITER_RESOURCE ")]
        self.assertEqual(len(records), 4)
        for report in records:
            phases = report["checkpoints"]
            self.assertEqual(tuple(p["phase"] for p in phases), PHASES)
            self.assertTrue(report["workspace_cleaned"])
            self.assertTrue(report["rotation_completed"])
            self.assertEqual(phases[2]["custody"]["files"], report["readers"])
            self.assertEqual(phases[3]["custody"], phases[2]["custody"])
            self.assertEqual(phases[4]["custody"]["files"], report["readers"] + 2)
            self.assertEqual(phases[-1]["custody"]["files"], 0)
            self.assertTrue(phases[-1]["ledger"]["present"])
            self.assertFalse(phases[0]["ledger"]["present"])
            self.assertEqual(phases[2]["custody"]["logical_bytes"],
                             report["readers"] * summary["projection_bytes"])
            self.assertEqual(phases[4]["custody"]["logical_bytes"],
                             (report["readers"] + 2) * summary["projection_bytes"])
            self.assertEqual(phases[0]["source"], phases[-1]["source"])
            for p in phases:
                self.assertGreater(p["current_rss_bytes"], 0)
                self.assertGreater(p["cumulative_hwm_bytes"], 0)
                self.assertGreaterEqual(p["cumulative_user_cpu_ms"], 0)
        builds = [json.loads(line.split(" ", 1)[1])
                  for line in out.getvalue().splitlines()
                  if line.startswith("SHARED_WRITER_RESOURCE_BUILD ")]
        self.assertEqual(len(builds), 1)
        self.assertEqual([c["phase"] for c in builds[0]["checkpoints"]],
                         ["build_start", "build_ready", "build_cleanup"])


if __name__ == "__main__":
    unittest.main()
