"""Existing GIS storage CI: observe installed distribution identities in child."""
import json
import os
import subprocess
import sys
import unittest
from scripts.samrad_history_host import ROOT
from scripts.samrad_combined_runtime import PACKAGES
from scripts.samrad_combined_audit_cli import RUNTIME_FILE, runtime_matches


class CombinedRuntimeGISTests(unittest.TestCase):
    def test_installed_runtime_observation_is_not_execution_approval(self):
        child = subprocess.run([sys.executable, "-B", "-m", "scripts.samrad_combined_runtime"],
                               cwd=ROOT, env={**os.environ,"PROJ_NETWORK":"OFF"},
                               capture_output=True,text=True,timeout=90)
        report = json.loads(child.stdout)
        self.assertEqual(child.returncode,0,report)
        self.assertEqual(report["status"],"PASS_RUNTIME_OBSERVATION_ONLY",report)
        self.assertEqual(set(report["packages"]),set(PACKAGES))
        self.assertFalse(report["runtime_identity_qualified"])
        self.assertFalse(report["data_read_authorized"])
        print("SAMRAD_RUNTIME_RECORD_OBSERVATION",json.dumps(report,sort_keys=True))
        pin = (ROOT / "docs/snapshot-rehearsals" / RUNTIME_FILE).read_bytes()
        self.assertTrue(runtime_matches(pin, report), "observed installed runtime pin mismatch")


if __name__ == "__main__":
    unittest.main()
