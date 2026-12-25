"""Offline-only checks of the activation diff. Never dispatches a workflow."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "skogskoll/tests/fixtures/pm035-github-metadata-rehearsal.yml"
WORKFLOW = ROOT / ".github/workflows/pm035-metadata-offline-rehearsal.yml"
SOURCE_SHA = "e36dbe3f04eff7ecf3c27ae4ca105f7e52e1f3ac7d89bf1df532da64ef425bfd"
OLD_HEADER = (
    "# INERT REVIEW FIXTURE. Not in .github/workflows. Do not copy/activate without\n"
    "# separate owner approval, review of runner/cost/custody and fresh source pins.\n"
    "# This job rehearses ONLY the existing fake-HTTP tests. Provider phase is absent.\n"
    "name: PM035 metadata transport offline rehearsal (candidate)"
)
NEW_HEADER = (
    "# OWNER-APPROVED ONE-SHOT OFFLINE REHEARSAL ONLY; no provider phase.\n"
    "# Only this new workflow's first run and its first attempt may execute.\n"
    "# Incorrect first dispatch consumes the opportunity; never retry or reset.\n"
    "name: PM035 metadata transport offline rehearsal (one-shot)"
)
OLD_GUARD = (
    "    # Intentionally disabled even if misplaced under .github/workflows.\n"
    "    # Enabling is a separate reviewed change, not part of this fixture.\n"
    "    if: ${{ false && github.event_name == 'workflow_dispatch' && "
    "github.repository == 'dahlinrobert-lgtm/Skog' && github.ref == 'refs/heads/main' && "
    "github.run_attempt == 1 && inputs.confirmation == 'RUN-OFFLINE-REHEARSAL-ONCE' }}"
)
CONDITIONS = {
    "github.event_name": "workflow_dispatch",
    "github.repository": "dahlinrobert-lgtm/Skog",
    "github.ref": "refs/heads/main",
    "github.actor": "dahlinrobert-lgtm",
    "github.triggering_actor": "dahlinrobert-lgtm",
    "github.run_number": "1",
    "github.run_attempt": "1",
    "inputs.confirmation": "RUN-OFFLINE-REHEARSAL-ONCE",
}
EXPR = " && ".join(f"{key} == '{value}'" for key, value in CONDITIONS.items())
NEW_GUARD = (
    "    # Owner must check visibility, standard runner and no prior run.\n"
    "    # Run 1 / attempt 1 only: no automatic retry or second manual dispatch.\n"
    "    if: ${{ " + EXPR + " }}"
)


def expected(fixture):
    if hashlib.sha256(fixture).hexdigest() != SOURCE_SHA:
        raise ValueError("fixture pin drift")
    source = fixture.decode()
    if source.count(OLD_HEADER) != 1 or source.count(OLD_GUARD) != 1:
        raise ValueError("activation seam drift")
    return source.replace(OLD_HEADER, NEW_HEADER).replace(OLD_GUARD, NEW_GUARD).encode()


ACTIVE_SHA = "f07eb5028f75dcf5a3d1a077b9796487a1864e978cb0d7d180ddd3c9464c15bb"
RETIRED_GUARD = NEW_GUARD.replace("if: ${{ ", "if: ${{ false && ", 1)


def retired(active):
    """Retirement is a single exact guard change; historical workflow stays reconstructible."""
    if hashlib.sha256(active).hexdigest() != ACTIVE_SHA:
        raise ValueError("active workflow pin drift")
    source = active.decode()
    if source.count(NEW_GUARD) != 1:
        raise ValueError("retirement seam drift")
    return source.replace(NEW_GUARD, RETIRED_GUARD).encode()


def eligible(values):
    """Models only the literal equality conjunction; not a GitHub integration test."""
    return all(values.get(key) == value for key, value in CONDITIONS.items())


class ActivationTests(unittest.TestCase):
    def test_exact_projection(self):
        active = expected(FIXTURE.read_bytes())
        self.assertEqual(hashlib.sha256(active).hexdigest(), ACTIVE_SHA)
        self.assertEqual(WORKFLOW.read_bytes(), retired(active))

    def test_retirement_rejects_modified_active(self):
        active = expected(FIXTURE.read_bytes())
        with self.assertRaises(ValueError):
            retired(active + b"x")

    def test_retirement_only_changes_guard(self):
        active = expected(FIXTURE.read_bytes())
        actual = WORKFLOW.read_bytes()
        self.assertEqual(actual, retired(active))
        self.assertNotEqual(actual, active)
        self.assertEqual(actual.replace(RETIRED_GUARD.encode(), NEW_GUARD.encode()), active)
        self.assertEqual(actual.count(RETIRED_GUARD.encode()), 1)
        self.assertNotIn(NEW_GUARD.encode(), actual)
        self.assertIn(b"if: ${{ false && ", actual)

    def test_reject_modified_fixture(self):
        with self.assertRaises(ValueError):
            expected(FIXTURE.read_bytes() + b"x")

    def test_run_step_unchanged(self):
        sep = b"        run: |\n"
        self.assertEqual(FIXTURE.read_bytes().split(sep, 1)[1],
                         WORKFLOW.read_bytes().split(sep, 1)[1])

    def test_first_owner_dispatch_only(self):
        self.assertTrue(eligible(CONDITIONS))
        for key in CONDITIONS:
            self.assertFalse(eligible({**CONDITIONS, key: "unexpected"}), key)
            self.assertFalse(eligible({k: v for k, v in CONDITIONS.items() if k != key}), key)
        self.assertFalse(eligible({**CONDITIONS, "github.run_number": "2"}))
        self.assertFalse(eligible({**CONDITIONS, "github.run_attempt": "2"}))
        self.assertFalse(eligible({**CONDITIONS, "inputs.confirmation": "DO-NOT-RUN"}))

    def test_manual_standard_runner_and_no_permissions(self):
        text = WORKFLOW.read_text()
        trigger = text.split('"on":\n',1)[1].split("permissions:",1)[0]
        self.assertIn("  workflow_dispatch:",trigger)
        self.assertNotIn("  push:", trigger)
        self.assertNotIn("  pull_request:", trigger)
        self.assertNotIn("  schedule:", trigger)
        self.assertIn("default: DO-NOT-RUN", text)
        self.assertIn("permissions: {}",text)
        self.assertIn("    runs-on: ubuntu-24.04",text)
        self.assertIn("    timeout-minutes: 5",text)
        self.assertNotRegex(text, r"(?m)^\s+uses:")
        self.assertIn("    if: ${{ false && " + EXPR + " }}", text)

    def test_shell_syntax(self):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash unavailable")
        body = WORKFLOW.read_text().split("        run: |\n",1)[1]
        script = "\n".join(line[10:] for line in body.splitlines()) + "\n"
        result = subprocess.run([bash,"-n"],input=script,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
