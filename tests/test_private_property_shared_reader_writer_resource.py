"""Finite ordinary writer diagnostic and private-copy resource census."""
import contextlib
import io
import json
import platform
import unittest

from scripts.private_property_shared_reader_writer_resource import (
    PHASES, plan, run, validate_custody,
)


class SharedWriterResourceTests(unittest.TestCase):
    def test_fixed_plan(self):
        tiny, large = plan(200), plan(200000)
        self.assertEqual(len(tiny), 4)
        self.assertEqual(large[:4], tiny)
        self.assertEqual([n for _, n in large[4:]],
                         [n for _, n in reversed(tiny)])
        self.assertEqual(sum(n*8 for _, n in large), 240)
        for rows in (0, True, 200.0, 20000, 200001):
            with self.assertRaises(ValueError):
                plan(rows)

    def test_census_checks(self):
        def samples(counts):
            return [dict(phase=p, custody=dict(files=n, logical_bytes=n*100))
                    for p, n in zip(PHASES, counts)]
        for remaining in (0, 2, 4):
            validate_custody(samples((0, 0, 4, remaining, 0, 0, 1, 0)), 4, 100)
        for counts in ((0, 0, 3, 0, 0, 0, 1, 0),
                       (0, 0, 4, 5, 0, 0, 1, 0),
                       (0, 0, 4, 0, 1, 0, 1, 0),
                       (0, 0, 4, 0, 0, 1, 1, 0),
                       (0, 0, 4, 0, 0, 0, 2, 0),
                       (0, 0, 4, 0, 0, 0, 1, 1)):
            with self.assertRaises(AssertionError):
                validate_custody(samples(counts), 4, 100)
        valid = samples((0, 0, 4, 0, 0, 0, 1, 0))
        with self.assertRaises(AssertionError):
            validate_custody(valid[:-1], 4, 100)
        valid[2]["custody"]["logical_bytes"] += 1
        with self.assertRaises(AssertionError):
            validate_custody(valid, 4, 100)

    @unittest.skipUnless(platform.system() == "Linux", "Linux resource checkpoints")
    def test_generated_200_row_matrix(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            summary = run(200)
        for key, value in dict(trials=4, scheduled=120, completed_rotations=4,
                               pre_wave_matched=60, post_commit_old_denied=15,
                               next_generation_matched=16, cleanup_verified=True).items():
            self.assertEqual(summary[key], value)
        self.assertEqual(sum(summary[k] for k in ("matched", "denied", "unattempted")), 120)
        lines = out.getvalue().splitlines()
        builds = [json.loads(l.split(" ", 1)[1]) for l in lines
                  if l.startswith("SHARED_WRITER_RESOURCE_BUILD ")]
        self.assertEqual(len(builds), 1)
        self.assertEqual([r["phase"] for r in builds[0]["checkpoints"]],
                         ["build_start", "build_ready", "build_cleanup"])
        reports = [json.loads(l.split(" ", 1)[1]) for l in lines
                   if l.startswith("SHARED_WRITER_RESOURCE ")]
        self.assertEqual([(r["repeat"], r["readers"]) for r in reports], plan(200))
        for report in reports:
            phases = report["checkpoints"]
            validate_custody(phases, report["readers"], summary["projection_bytes"])
            self.assertTrue(report["workspace_cleaned"])
            self.assertTrue(report["rotation_completed"])
            self.assertFalse(phases[0]["ledger"]["present"])
            self.assertTrue(phases[-1]["ledger"]["present"])
            for p in phases:
                self.assertGreater(p["current_rss_bytes"], 0)
                self.assertGreater(p["cumulative_hwm_bytes"], 0)
                self.assertGreaterEqual(p["cumulative_user_cpu_ms"], 0)


if __name__ == "__main__":
    unittest.main()
