"""Offline regression of the separate manual history workflow; never dispatch."""
import os
from pathlib import Path
import re
import subprocess
import textwrap
import unittest

from scripts import samrad_history_audit_cli as cli

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/samrad-history-identity-audit.yml"


class HistoryWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")
        self.pin = re.search(r"ref: '([0-9a-f]{40})'", self.text).group(1)
        self.guard = textwrap.dedent(self.text.split("      - name: Validate owner approval before any checkout\n", 1)[1]
                     .split("        run: |\n", 1)[1].split("\n  audit:", 1)[0])
        self.env = {"REQUEST_REF": "refs/heads/main", "EVENT_NAME": "workflow_dispatch",
                    "REQUEST_REPO": cli.REPOSITORY, "WORKFLOW_REF": cli.WORKFLOW_REF,
                    "WORKFLOW_SHA": "b"*40, "APPROVED_WORKFLOW": "b"*40,
                    "ACTOR": cli.OWNER, "TRIGGERING_ACTOR": cli.OWNER,
                    "RUN_ATTEMPT": "1", "CONFIRM": "true", "APPROVED_EXECUTION": self.pin,
                    "APPROVED_PINS": cli.PINS_SHA256, "APPROVED_COHORT": cli.COHORT_SHA256,
                    "APPROVED_BUNDLE": cli.BUNDLE_PIN_SHA256}

    def check_guard(self, env):
        return subprocess.run(["bash", "-c", self.guard], env={"PATH": os.environ["PATH"], **env},
                              capture_output=True, text=True, timeout=5)

    def test_exact_owner_gate_and_each_wrong_or_missing_field(self):
        result = self.check_guard(self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        for key in self.env:
            for value in (None, "invalid"):
                env = dict(self.env)
                if value is None:
                    env.pop(key)
                else:
                    env[key] = value
                with self.subTest(key=key, value=value):
                    result = self.check_guard(env)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn("PASS:", result.stdout)

    def test_no_pr_schedule_or_push_live_trigger(self):
        trigger = self.text.split("on:\n", 1)[1].split("\npermissions:", 1)[0]
        self.assertEqual(re.findall(r"^  ([a-z_]+):", trigger, re.M), ["workflow_dispatch"])
        self.assertIn("default: false", trigger)
        self.assertIn("permissions: {}", self.text)
        self.assertIn("needs: gate", self.text)
        self.assertIn("contents: read", self.text)
        self.assertNotIn("contents: write", self.text)

    def test_checkout_pin_independent_gate_and_order(self):
        audit = self.text.split("\n  audit:\n", 1)[1]
        self.assertIn("inputs.approval_execution_sha == '" + self.pin + "'", audit)
        self.assertIn('test "$(git rev-parse HEAD)" = "' + self.pin + '"', audit)
        self.assertIn("EXPECTED_EXECUTION_SHA: '" + self.pin + "'", audit)
        self.assertIn("inputs.approval_workflow_sha == github.workflow_sha", audit)
        for digest in (cli.PINS_SHA256, cli.COHORT_SHA256, cli.BUNDLE_PIN_SHA256):
            self.assertIn(digest, audit)
        self.assertIn("timeout-minutes: 10", audit)
        self.assertIn("persist-credentials: false", audit)
        self.assertNotIn("            data\n", audit)
        self.assertLess(audit.index("Verify all three metadata"), audit.index("GITHUB_TOKEN:"))
        self.assertEqual(audit.count("python -B -m scripts.samrad_history_audit_cli"), 1)
