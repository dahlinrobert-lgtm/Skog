"""Offline-only checks: the sole activated job is an exact, sealed census.
Never launches the wrapper, reads a live host or dispatches Actions.
"""
import base64
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "skogskoll/tests/fixtures/pm035-github-host-census.py"
WORKFLOW = ROOT / ".github/workflows/pm035-v3-host-census.yml"
SOURCE_SHA = "d7d5392cfa891a5134d063a220f0b43a09436e9bca3b7cdf6e8baf31d071127d"
SCOPE = "PM035-HOST-CENSUS-ONLY-V3"
CONFIRM = "RUN-HOST-CENSUS-ONCE"
CONDITIONS = {
    "github.event_name": "workflow_dispatch",
    "github.repository": "dahlinrobert-lgtm/Skog",
    "github.ref": "refs/heads/main",
    "github.actor": "dahlinrobert-lgtm",
    "github.triggering_actor": "dahlinrobert-lgtm",
    "github.run_number": "1",
    "github.run_attempt": "1",
    "inputs.confirmation": CONFIRM,
}
EXPR = " && ".join(f"{key} == '{value}'" for key, value in CONDITIONS.items())
EXPR += " && github.sha == inputs.reviewed_main && github.workflow_sha == inputs.reviewed_main"
HEADER = """# Owner-approved HOST CENSUS ONLY. No runtime, browser, provider or installation.
# A wrong first dispatch consumes the opportunity; no retries/resets/rename.
name: PM035 V3 host census (one-shot)
"on":
  workflow_dispatch:
    inputs:
      confirmation:
        description: Explicit host census only; no browser, provider or installation
        type: choice
        required: true
        options:
          - DO-NOT-RUN
          - RUN-HOST-CENSUS-ONCE
        default: DO-NOT-RUN
      reviewed_main:
        description: Exact current main commit SHA after independent preflight
        type: string
        required: true
        default: ''
permissions: {}
concurrency:
  group: pm035-v3-host-census-one-shot
  cancel-in-progress: false
jobs:
  host-census:
    # Validate public repository, standard runner and zero prior runs before dispatch.
    if: ${{ """ + EXPR + """ }}
    runs-on: ubuntu-24.04
    timeout-minutes: 3
    steps:
      - name: Sealed sanitized census only
        shell: bash
        env:
          PM035_REVIEWED_MAIN: ${{ inputs.reviewed_main }}
          PM035_CONFIRMATION: ${{ inputs.confirmation }}
        run: |
"""
SCRIPT_HEAD = """set -euo pipefail
umask 077
# No diagnostic paths or raw stderr in public logs. Absent receipt means HOLD.
exec 2>/dev/null
[[ "${PM035_CONFIRMATION:-}" == RUN-HOST-CENSUS-ONCE ]]
[[ "${PM035_REVIEWED_MAIN:-}" =~ ^[a-f0-9]{40}$ ]]
[[ "${GITHUB_SHA:-}" == "$PM035_REVIEWED_MAIN" ]]
[[ "${GITHUB_WORKFLOW_SHA:-}" == "$PM035_REVIEWED_MAIN" ]]
test -x /usr/bin/python3.12
stage="$(/usr/bin/mktemp -d "${RUNNER_TEMP:?}/pm035-host.XXXXXXXX")"
trap '/usr/bin/rm -rf -- "$stage"' EXIT
cd -- "$stage"
/usr/bin/base64 --decode > census.py <<'SEALED_CENSUS'
"""
SCRIPT_TAIL = """SEALED_CENSUS
printf '%s  census.py\\n' '""" + SOURCE_SHA + """' | /usr/bin/sha256sum --check --status
/usr/bin/python3.12 -I -S -B census.py --reviewed-main "$PM035_REVIEWED_MAIN" --reviewed-scope PM035-HOST-CENSUS-ONLY-V3
"""


def expected_workflow(source):
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("reviewed census source drift")
    encoded = "\n".join(textwrap.wrap(base64.b64encode(source).decode("ascii"), 76)) + "\n"
    body = SCRIPT_HEAD + encoded + SCRIPT_TAIL
    return (HEADER + textwrap.indent(body, " " * 10)).encode("ascii")


ACTIVE_WORKFLOW_SHA = "d2a16a33f4e0c13d96cf9b24ff17c4495bf21c2645b6df74268fd97256cde1f3"


def expected_retired_workflow(source):
    active = expected_workflow(source)
    if hashlib.sha256(active).hexdigest() != ACTIVE_WORKFLOW_SHA:
        raise ValueError("reviewed active workflow drift")
    seam = b"    if: ${{ github.event_name"
    if active.count(seam) != 1:
        raise ValueError("activation seam drift")
    return active.replace(seam, b"    if: ${{ false && github.event_name", 1)


def eligible(values):
    """Literal conjunction model only; actual GitHub evaluation not exercised."""
    if not all(values.get(key) == value for key, value in CONDITIONS.items()):
        return False
    sha = values.get("inputs.reviewed_main")
    return (isinstance(sha, str) and re.fullmatch(r"[a-f0-9]{40}", sha) is not None
            and values.get("github.sha") == sha and values.get("github.workflow_sha") == sha)


class HostActivationTests(unittest.TestCase):
    def setUp(self):
        self.source = SOURCE.read_bytes()
        self.workflow = WORKFLOW.read_bytes()

    def test_exact_reviewed_projection(self):
        self.assertEqual(self.workflow, expected_retired_workflow(self.source))

    def test_retirement_only_disables_the_exact_historical_guard(self):
        active = expected_workflow(self.source)
        marker = b"    if: ${{ false && github.event_name"
        self.assertEqual(self.workflow.count(marker), 1)
        self.assertEqual(self.workflow.replace(marker, b"    if: ${{ github.event_name", 1), active)
        self.assertNotEqual(self.workflow, active)
        self.assertEqual(self.workflow.split(b"        run: |\n", 1)[1],
                         active.split(b"        run: |\n", 1)[1])

    def test_seal_rejects_source_drift(self):
        with self.assertRaises(ValueError):
            expected_workflow(self.source + b"\n")

    def test_sealed_bytes_exact(self):
        body = self.workflow.decode().split("        run: |\n", 1)[1]
        script = textwrap.dedent(body)
        encoded = script.split("<<'SEALED_CENSUS'\n", 1)[1].split("\nSEALED_CENSUS\n", 1)[0]
        self.assertEqual(base64.b64decode(encoded.replace("\n", ""), validate=True), self.source)
        self.assertIn(SOURCE_SHA, script)
        self.assertIn("sha256sum --check --status", script)
        self.assertLess(script.index("sha256sum --check --status"), script.index("python3.12 -I -S -B"))

    def test_first_owner_dispatch_only(self):
        sha = "a" * 40
        values = {**CONDITIONS, "inputs.reviewed_main": sha, "github.sha": sha, "github.workflow_sha": sha}
        self.assertTrue(eligible(values))
        for key in values:
            with self.subTest(key=key):
                self.assertFalse(eligible({**values, key: "unexpected"}))
                self.assertFalse(eligible({k: v for k, v in values.items() if k != key}))
        for key, val in (("github.run_number", "2"), ("github.run_attempt", "2"),
                         ("inputs.confirmation", "DO-NOT-RUN"), ("github.ref", "refs/heads/test")):
            self.assertFalse(eligible({**values, key: val}))
        for v in ("", "A"*40, "a"*39, "a"*41):
            self.assertFalse(eligible({**values, "inputs.reviewed_main": v, "github.sha": v, "github.workflow_sha": v}))

    def test_manual_standard_runner_and_no_permissions(self):
        text = self.workflow.decode()
        self.assertIn('default: DO-NOT-RUN', text)
        self.assertIn("permissions: {}", text)
        self.assertIn("runs-on: ubuntu-24.04", text)
        self.assertIn("timeout-minutes: 3", text)
        self.assertEqual(text.count("      - name:"), 1)
        self.assertNotRegex(text, r"(?m)^\s+(uses|schedule|push|pull_request|workflow_call|services|container|secrets):")
        self.assertNotIn("secrets.", text)

    def test_mutated_workflow_not_exact_projection(self):
        for old, new in ((b"timeout-minutes: 3", b"timeout-minutes: 4"),
                         (b"permissions: {}", b"permissions: write-all"),
                         (b"ubuntu-24.04", b"self-hosted"),
                         (b"DO-NOT-RUN", b"RUN-HOST-CENSUS-ONCE"),
                         (b"--check --status", b"--version"),
                         (b"github.run_attempt == '1'", b"github.run_attempt == '2'")):
            self.assertIn(old, self.workflow)
            self.assertNotEqual(self.workflow.replace(old, new, 1), expected_retired_workflow(self.source))

    def test_shell_syntax_only(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash unavailable")
        body = textwrap.dedent(self.workflow.decode().split("        run: |\n", 1)[1])
        result = subprocess.run([bash, "-n"], input=body, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
