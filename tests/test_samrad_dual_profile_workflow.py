"""Offline regression for the exact S3d.3b4 dispatch binding; never dispatch."""
import itertools
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/samrad-pinned-compatibility-audit.yml"
COMMIT = "23c03a5f073a1eb4b826f511a91428d1396eb384"
PINS = "921db82434d2426a08613f75b88d3685ef8ba16eb04423d9266af1ed288d7287"
COHORT = "c4a97301c31990f23601cc43b17848bc80fab48d1b995f19e1ebb6a0e9e76662"
OLD_COMMIT = "bd5bdf2e82446316c715ac1ef387c0ca47235482"
PINS_PATH = "docs/snapshot-rehearsals/samrad-s3d-pins-20261230.json"
COHORT_PATH = "docs/snapshot-rehearsals/samrad-s3d-profile-cohort-20261230.json"


def shell_step(workflow, name):
    section = workflow.split("      - name: " + name + "\n", 1)[1]
    code = section.split("        run: |\n", 1)[1].split("\n      - ", 1)[0]
    return textwrap.dedent(code)


class WorkflowBindingTests(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")
        self.guard = shell_step(self.text, "Validate manual approval before checkout")
        self.valid = {"REQUEST_REF": "refs/heads/main", "CONFIRM": "true",
                      "RUN_ATTEMPT": "1", "APPROVED_COMMIT": COMMIT,
                      "APPROVED_PINS": PINS, "APPROVED_COHORT": COHORT}

    def run_guard(self, values):
        return subprocess.run(["bash", "-c", self.guard], env={"PATH": os.environ["PATH"], **values},
                              text=True, capture_output=True, timeout=5)

    def test_exact_gate_all_64_boolean_combinations(self):
        for bits in itertools.product((False, True), repeat=6):
            with self.subTest(bits=bits):
                values = {key: value if bit else "invalid-sentinel"
                          for (key, value), bit in zip(self.valid.items(), bits, strict=True)}
                result = self.run_guard(values)
                self.assertEqual(result.returncode, 0 if all(bits) else 1)
                self.assertNotIn("invalid-sentinel", result.stdout + result.stderr)

    def test_stale_replay_and_near_match_denied(self):
        cases = [("APPROVED_COMMIT", OLD_COMMIT), ("APPROVED_COMMIT", COMMIT.upper()),
                 ("APPROVED_COMMIT", COMMIT + " "), ("APPROVED_PINS", PINS.upper()),
                 ("APPROVED_COHORT", COHORT.upper()), ("APPROVED_COHORT", " " + COHORT),
                 ("APPROVED_COHORT", ""), ("RUN_ATTEMPT", "2"), ("RUN_ATTEMPT", "01"),
                 ("REQUEST_REF", "refs/heads/other"), ("CONFIRM", "True"), ("CONFIRM", "false")]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                self.assertEqual(self.run_guard({**self.valid, key: value}).returncode, 1)
        for key in self.valid:
            with self.subTest(missing=key):
                self.assertNotEqual(self.run_guard({k: v for k, v in self.valid.items() if k != key}).returncode, 0)

    def test_audit_job_exact_independent_gate_and_no_automatic_trigger(self):
        trigger = self.text.split("on:\n", 1)[1].split("\npermissions:", 1)[0]
        self.assertEqual(re.findall(r"^  ([a-z_]+):", trigger, re.M),
                         ["pull_request", "workflow_dispatch"])
        audit = self.text.split("\n  audit:\n", 1)[1]
        conditions = ("github.event_name == 'workflow_dispatch'", "github.ref == 'refs/heads/main'",
                      "inputs.confirm_archive_audit == true", f"inputs.approval_commit_sha == '{COMMIT}'",
                      f"inputs.approval_pins_sha256 == '{PINS}'",
                      f"inputs.approval_cohort_sha256 == '{COHORT}'", "github.run_attempt == '1'")
        self.assertIn("    needs: tests\n    if: " + " && ".join(conditions) + "\n", audit)
        self.assertNotIn(OLD_COMMIT, self.text)
        self.assertNotIn("continue-on-error:", self.text)
        self.assertIn("permissions:\n  contents: read\njobs:", self.text)
        self.assertEqual(re.findall(r"timeout-minutes: (\d+)", self.text), ["5", "10"])
        self.assertEqual(self.text.count("persist-credentials: false"), 2)
        self.assertNotIn("            data\n", self.text)
        self.assertIn("default: false", trigger)
        self.assertIn("approval_cohort_sha256:", trigger)

    def test_both_checkouts_pinned_and_data_reader_last(self):
        self.assertEqual(self.text.count(COMMIT), 6)
        self.assertIn("ref: ${{ github.event_name == 'workflow_dispatch' && '" + COMMIT + "' || github.sha }}", self.text)
        self.assertIn("ref: '" + COMMIT + "'", self.text)
        self.assertEqual(self.text.count('test "$(git rev-parse HEAD)" = "' + COMMIT + '"'), 2)
        self.assertEqual(self.text.count("GITHUB_TOKEN:"), 1)
        self.assertLess(self.text.index("Verify both exact metadata files before archive reader"),
                        self.text.index("GITHUB_TOKEN:"))
        self.assertIn("python -B -m scripts.samrad_dual_profile_audit --pins " + PINS_PATH
                      + " --cohort " + COHORT_PATH + ' --confirm-pins-sha256 "$APPROVED_PINS_SHA256"'
                      + ' --confirm-cohort-sha256 "$APPROVED_COHORT_SHA256"', self.text)
        self.assertNotIn("run: python -B -m scripts.samrad_compatibility_audit --", self.text)
        self.assertIn("if: github.event_name == 'pull_request'\n        run: python -B -m unittest discover -s tests -p test_samrad_dual_profile_workflow.py -v", self.text)

    def test_real_metadata_digest_guard_without_data_reads(self):
        code = shell_step(self.text, "Verify both exact metadata files before archive reader")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in (PINS_PATH, COHORT_PATH):
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes((ROOT / path).read_bytes())
            def check():
                return subprocess.run(["bash", "-c", code], cwd=root, capture_output=True,
                                      text=True, timeout=5).returncode
            self.assertEqual(check(), 0)
            for path in (PINS_PATH, COHORT_PATH):
                dest = root / path
                raw = dest.read_bytes()
                dest.write_bytes(raw + b"\n")
                self.assertNotEqual(check(), 0)
                dest.unlink()
                self.assertNotEqual(check(), 0)
                dest.write_bytes(raw)


if __name__ == "__main__":
    unittest.main()
