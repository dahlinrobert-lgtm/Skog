"""Offline gate routing regression: never use serial to hide parallel failure."""
import itertools
from pathlib import Path
import subprocess
import sys
import unittest

from scripts import ci_snapshot_candidate_mode as candidate


class CandidateModeTests(unittest.TestCase):
    def test_only_two_exclusive_success_routes(self):
        statuses = ("success", "failure", "cancelled", "skipped", "", "unexpected")
        for mode, serial, workers in itertools.product(
                ("parallel", "serial", "", "unexpected"), statuses, statuses):
            with self.subTest(mode=mode, serial=serial, workers=workers):
                good = ((mode, serial, workers) in
                        (("parallel", "skipped", "success"),
                         ("serial", "success", "skipped")))
                if good:
                    candidate.verify_mode(mode, serial, workers)
                else:
                    with self.assertRaises(ValueError):
                        candidate.verify_mode(mode, serial, workers)

    def test_cli_selected_route_status_exit(self):
        script = Path(candidate.__file__).resolve()
        for mode, serial, workers, good in (
                ("parallel", "skipped", "success", True),
                ("serial", "success", "skipped", True),
                ("parallel", "success", "failure", False),
                ("parallel", "success", "success", False),
                ("serial", "success", "cancelled", False)):
            with self.subTest(mode=mode, serial=serial, workers=workers):
                proc = subprocess.run(
                    [sys.executable, "-I", str(script), "--mode", mode,
                     "--serial-result", serial, "--workers-result", workers],
                    capture_output=True, timeout=30)
                self.assertEqual(proc.returncode == 0, good)


if __name__ == "__main__":
    unittest.main()
