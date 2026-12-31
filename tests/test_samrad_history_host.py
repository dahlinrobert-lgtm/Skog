"""Synthetic tests for the pinned builder seam and actual subprocess limits."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts.samrad_history_host import (load_identity_helpers, ROOT, apply_host_limits,
                                         ADDRESS_BYTES, CPU_SECONDS, WALL_SECONDS)
from test_samrad_history_parity import builder_identity_fixture


class HostContractTests(unittest.TestCase):
    def test_exact_pinned_helpers_match_builder_fixture(self):
        actual = load_identity_helpers(ROOT / "scripts/build_harvest_event_bundle.py")
        expected = builder_identity_fixture()
        for value in (None, 0, False, " å ", " SAKNAS ", {}, {"z": [1, "å"], "a": True}):
            for name in actual:
                self.assertEqual(actual[name](value), expected[name](value))

    def test_changed_builder_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "builder.py"
            raw = (ROOT / "scripts/build_harvest_event_bundle.py").read_bytes()
            path.write_bytes(raw + b"\nraise RuntimeError('sentinel')\n")
            with self.assertRaises(ValueError):
                load_identity_helpers(path)
            path.write_bytes(b"x" * (64 * 1024 + 1))
            with self.assertRaises(ValueError):
                load_identity_helpers(path)

    def test_reject_unsupported_host_before_setting_limits(self):
        with patch("scripts.samrad_history_host.platform.system", return_value="Other"), \
             patch("scripts.samrad_history_host.resource.setrlimit") as limits:
            with self.assertRaises(ValueError):
                apply_host_limits()
            limits.assert_not_called()

    def test_real_subprocess_limits(self):
        code = ("import json, resource, signal; "
                "from scripts.samrad_history_host import apply_host_limits; apply_host_limits(); "
                "print(json.dumps([resource.getrlimit(resource.RLIMIT_AS), "
                "resource.getrlimit(resource.RLIMIT_CPU), resource.getrlimit(resource.RLIMIT_CORE), "
                "signal.getitimer(signal.ITIMER_REAL)[0]]))")
        run = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT,
                             capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        address, cpu, core, remaining = json.loads(run.stdout)
        self.assertEqual(address, [ADDRESS_BYTES, ADDRESS_BYTES])
        self.assertEqual(cpu, [CPU_SECONDS, CPU_SECONDS])
        self.assertEqual(core, [0, 0])
        self.assertGreater(remaining, WALL_SECONDS - 5)
        self.assertLessEqual(remaining, WALL_SECONDS)

    def test_host_rehearsal_cli_has_no_data_authority(self):
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_TOKEN"}
        run = subprocess.run([sys.executable, "-B", "-m", "scripts.samrad_history_host"],
                             cwd=ROOT, env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "PASS_HOST_CONTRACT_ONLY")
        self.assertFalse(report["data_read_authorized"])
        self.assertFalse(report["publication_authorized"])

    def test_synthetic_audit_under_real_limits_and_pinned_helpers(self):
        code = ("import sys, json; sys.path.insert(0, 'tests'); "
                "from scripts.samrad_history_host import apply_host_limits, load_identity_helpers, ROOT; "
                "from test_samrad_history_audit import HistoryAuditTests; "
                "apply_host_limits(); case=HistoryAuditTests(); args=case.make(); "
                "case.helpers=load_identity_helpers(ROOT / 'scripts/build_harvest_event_bundle.py'); "
                "report=case.audit(*args); print(json.dumps(report))")
        run = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT,
                             capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(report["status"], "PASS_IDENTITY_SUPPORT_ONLY")
        self.assertEqual(report["attempted_reads"], 5)
        self.assertFalse(report["publication_authorized"])

    def test_tighter_inherited_limit_denied(self):
        code = ("import resource; from scripts.samrad_history_host import apply_host_limits; "
                "resource.setrlimit(resource.RLIMIT_CPU, (10, 10)); apply_host_limits()")
        run = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT,
                             capture_output=True, text=True, timeout=15)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("history host HOLD", run.stderr)


if __name__ == "__main__":
    unittest.main()
