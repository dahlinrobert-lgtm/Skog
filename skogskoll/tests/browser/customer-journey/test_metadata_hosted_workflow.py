"""Offline-only checks for the manually staged no-provider workflow."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

import metadata_runner_preflight as preflight

HERE = Path(__file__).resolve().parent
WORKFLOW = HERE.parents[3] / ".github/workflows/v1-metadata-runner-no-provider.yml"
HEADER, SHELL = WORKFLOW.read_text(encoding="utf-8").split("        run: |\n", 1)
SHELL = textwrap.dedent(SHELL)
SOURCE = SHELL.split("<<'SEALED_PREFLIGHT'\n", 1)[1].split("\nSEALED_PREFLIGHT\n", 1)[0] + "\n"
VALIDATOR = SHELL.split("<<'VALIDATE_REPORT'\n", 1)[1].split("\nVALIDATE_REPORT\n", 1)[0]
EXPECTED_HEADER = """name: V1 metadata runner no-provider observation
on:
  workflow_dispatch:
    inputs:
      confirmation:
        description: One owner-approved no-provider observation only
        required: true
        type: choice
        options:
          - DO-NOT-RUN
          - RUN-NO-PROVIDER-ONCE
        default: DO-NOT-RUN
permissions: {}
concurrency:
  group: v1-metadata-no-provider-observation
  cancel-in-progress: false
jobs:
  observation:
    if: github.event_name == 'workflow_dispatch' && github.repository == 'dahlinrobert-lgtm/Skog' && github.ref == 'refs/heads/main' && github.run_attempt == 1 && inputs.confirmation == 'RUN-NO-PROVIDER-ONCE'
    runs-on: ubuntu-24.04
    timeout-minutes: 3
    steps:
      - name: Observe fixed local indicators only
        shell: bash
"""


class HostedWorkflowTests(unittest.TestCase):
    def test_exact_manual_only_gate(self):
        self.assertEqual(HEADER, EXPECTED_HEADER)
        self.assertNotIn("${{", SHELL)
        self.assertEqual(SHELL.count("<<'SEALED_PREFLIGHT'"), 1)
        self.assertEqual(SHELL.count("<<'VALIDATE_REPORT'"), 1)

    def test_exact_source_and_pin(self):
        data = SOURCE.encode("utf-8")
        self.assertEqual(data, (HERE / "metadata_runner_preflight.py").read_bytes())
        self.assertEqual(len(data), 7834)
        sha = hashlib.sha256(data).hexdigest()
        self.assertEqual(sha, "5db70be49a6baf70531b1dd3621a29d7045be40348cee6659118bcacc530b90d")
        self.assertIn(sha, SHELL)
        self.assertIn("sha256sum --check --status", SHELL)
        self.assertLess(SHELL.index("sha256sum --check --status"), SHELL.index("/usr/bin/timeout"))

    def test_bash_syntax_and_bounds(self):
        result = subprocess.run(["bash", "-n"], input=SHELL, text=True,
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(SHELL.count("env -i LANG=C LC_ALL=C /usr/bin/python3.12 -I -S -B"), 2)
        self.assertIn("timeout --signal=KILL 20s", SHELL)
        self.assertIn("timeout --signal=KILL 10s", SHELL)
        self.assertIn("head -c 4097", SHELL)
        self.assertIn(' -le 4096', SHELL)
        self.assertIn("trap cleanup EXIT", SHELL)

    def validate(self, raw):
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "report.json"
            candidate.write_bytes(raw)
            return subprocess.run([sys.executable, "-I", "-S", "-B", "-c",
                                   VALIDATOR, str(candidate)], env={"LANG":"C", "LC_ALL":"C"},
                                  capture_output=True, timeout=5)

    def test_actual_local_report_accepted_as_hold(self):
        report = preflight.preflight()
        result = self.validate(json.dumps(report).encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), report)
        self.assertLessEqual(len(result.stdout), 4096)
        self.assertEqual(report["status"], "hold")

    def test_reject_mutated_and_extra_fields(self):
        report = preflight.preflight()
        report.update(observation_status="complete", reason="candidate_indicators_not_met",
                      candidate_indicators_match=False, ipv4_nonloopback_routes=1,
                      ipv6_nonloopback_routes=1)
        for key in ("ubuntu_release_match", "architecture_match", "python_major_minor_match",
                    "isolated_flags_match", "nonroot", "no_new_privs", "seccomp_filter",
                    "effective_capabilities_zero", "forbidden_env_names_absent"):
            report[key] = False
        self.assertEqual(self.validate(json.dumps(report).encode()).returncode, 0)
        for changes in ({"status":"pass"}, {"execution_authorized":True},
                        {"ipv4_nonloopback_routes":True}, {"reason":"arbitrary"},
                        {"unexpected":"raw address"}, {"candidate_indicators_match":True},
                        {"observation_status":"complete", "nonroot":None}):
            with self.subTest(changes=changes):
                result = self.validate(json.dumps(report | changes).encode())
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")

    def test_reject_malformed_duplicate_and_oversize(self):
        good = json.dumps(preflight.preflight()).encode()
        for raw in (b"{}", b"not-json", good[:-1]+b',"status":"hold"}',
                    good+b' '*4096, b"\xff"):
            with self.subTest(size=len(raw)):
                result = self.validate(raw)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
