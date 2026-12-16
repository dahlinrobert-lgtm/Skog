"""Fixed plan, disk census and isolated generated resource regression."""
import contextlib
import io
import json
import platform
import tempfile
import unittest
from pathlib import Path

from scripts.private_property_shared_reader_resource import PHASES, disk_tree, file_usage, plan, run


class SharedResourceTests(unittest.TestCase):
    def test_fixed_plan(self):
        tiny, large = plan(200), plan(200000)
        self.assertEqual(len(tiny), 4)
        self.assertEqual(large[:4], tiny)
        self.assertEqual([n for _, n in large[4:]], [n for _, n in reversed(tiny)])
        self.assertEqual(sum(n*8 for _, n in large), 240)
        for rows in (0, True, 200.0, 20000, 200001):
            with self.assertRaises(ValueError):
                plan(rows)

    def test_disk_logical_accounting(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            (path/"sub").mkdir()
            (path/"one").write_bytes(b"abc")
            (path/"sub"/"two").write_bytes(b"12345")
            report = disk_tree(path)
            self.assertEqual(report["files"], 2)
            self.assertEqual(report["logical_bytes"], 8)
            self.assertEqual(disk_tree(path/"missing")["logical_bytes"], 0)
            self.assertEqual(file_usage(path/"one")["logical_bytes"], 3)
            self.assertFalse(file_usage(path/"absent")["present"])

    @unittest.skipUnless(platform.system() == "Linux", "Linux resource checkpoints")
    def test_generated_200_row_matrix(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            summary = run(200)
        self.assertEqual(summary["trials"], 4)
        self.assertEqual(summary["scheduled"], 120)
        self.assertEqual(summary["matched"], 120)
        self.assertEqual(summary["denied"], 0)
        self.assertEqual(summary["unattempted"], 0)
        self.assertTrue(summary["cleanup_verified"])
        build = [json.loads(l.split(" ", 1)[1]) for l in out.getvalue().splitlines()
                 if l.startswith("SHARED_RESOURCE_BUILD ")]
        self.assertEqual(len(build), 1)
        self.assertEqual([r["phase"] for r in build[0]["checkpoints"]],
                         ["build_start", "build_ready", "build_cleanup"])
        reports = [json.loads(l.split(" ", 1)[1]) for l in out.getvalue().splitlines()
                   if l.startswith("SHARED_RESOURCE ")]
        self.assertEqual(len(reports), 4)
        for report in reports:
            phases = report["checkpoints"]
            self.assertEqual(tuple(r["phase"] for r in phases), PHASES)
            self.assertTrue(report["workspace_cleaned"])
            self.assertEqual(phases[2]["custody"]["files"], report["readers"])
            self.assertEqual(phases[2]["custody"]["logical_bytes"],
                             report["readers"]*summary["projection_bytes"])
            self.assertEqual(phases[-1]["custody"]["files"], 0)
            self.assertTrue(phases[1]["ledger"]["present"])
            self.assertFalse(phases[0]["ledger"]["present"])
            for phase in phases:
                self.assertGreater(phase["current_rss_bytes"], 0)
                self.assertGreater(phase["cumulative_hwm_bytes"], 0)
                self.assertGreaterEqual(phase["cumulative_user_cpu_ms"], 0)


if __name__ == "__main__":
    unittest.main()
