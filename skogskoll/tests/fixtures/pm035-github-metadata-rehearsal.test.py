"""Offline checks of the exact inert candidate, including decoded pinned tests."""
import base64
import hashlib
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "pm035-github-metadata-rehearsal.py"
SPEC = importlib.util.spec_from_file_location("draft", FILE)
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)
DRAFT = (ROOT / R.DRAFT_NAME).read_bytes()
TEXT = DRAFT.decode()
SCRIPT = "\n".join(line[10:] for line in TEXT.split("        run: |\n", 1)[1].splitlines()) + "\n"


def decoded():
    rows = re.findall(r'/usr/bin/base64 --decode >"\$stage/([^"]+)" <<\'SEALED_SOURCE\'\n([A-Za-z0-9+/=\n]+)\nSEALED_SOURCE\n', SCRIPT)
    return {name: base64.b64decode(raw.replace("\n", ""), validate=True) for name, raw in rows}


class DraftTests(unittest.TestCase):
    def test_exact_generator_and_membership(self):
        self.assertEqual(DRAFT, R.render(ROOT))
        self.assertEqual(list(decoded()), list(R.NAMES))
        for name, raw in decoded().items():
            self.assertEqual(raw, (ROOT / name).read_bytes())
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), R.NAMES[name])

    def test_review_fixture_inert_even_if_misplaced(self):
        self.assertNotIn(".github/workflows", str(ROOT))
        self.assertIn("if: ${{ false && github.event_name == 'workflow_dispatch'", TEXT)
        self.assertIn("github.run_attempt == 1", TEXT)
        self.assertIn("github.ref == 'refs/heads/main'", TEXT)
        self.assertIn("github.repository == 'dahlinrobert-lgtm/Skog'", TEXT)
        self.assertIn("default: DO-NOT-RUN", TEXT)
        self.assertIn("permissions: {}", TEXT)
        self.assertIn("timeout-minutes: 5", TEXT)
        self.assertNotRegex(TEXT, r"(?m)^\s+uses:")
        self.assertEqual(TEXT.count("        run: |"), 1)

    def test_no_live_transport_or_provider_command(self):
        commands = [s for s in SCRIPT.splitlines() if s and not s.startswith("#")]
        for token in ("--reviewed-scope", "--private-output", "curl ", "wget ", "pip install", "npm install", "docker pull", "playwright install", "upload-artifact"):
            self.assertFalse(any(token in s for s in commands), token)
        self.assertIn("/usr/bin/env -i", SCRIPT)
        self.assertIn("/usr/bin/timeout --signal=KILL 30s", SCRIPT)
        self.assertIn('"provider_phase_present":false', SCRIPT)
        self.assertIn('"browser_authorized":false', SCRIPT)
        self.assertIn('"decision":"HOLD"', SCRIPT)

    def test_shell_syntax(self):
        bash = shutil.which("bash")
        if bash is None:
            self.skipTest("bash unavailable")
        result = subprocess.run([bash, "-n"], input=SCRIPT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_source_mutation_rejected_for_all_four(self):
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t)
            for name, raw in decoded().items():
                (folder / name).write_bytes(raw)
            for name, raw in decoded().items():
                (folder / name).write_bytes(raw + b"x")
                with self.assertRaises(ValueError):
                    R.render(folder)
                (folder / name).write_bytes(raw)
            self.assertEqual(R.render(folder), DRAFT)

    def test_exact_decoded_synthetic_tests(self):
        # Executes ONLY the already reviewed fake-HTTP/inert-process tests.
        with tempfile.TemporaryDirectory() as t:
            folder = Path(t)
            for name, data in decoded().items():
                (folder / name).write_bytes(data)
            for name, count in (("pm035-playwright-metadata-preflight.test.py", 15),
                                ("pm035-playwright-metadata-transport.test.py", 19)):
                r = subprocess.run([sys.executable, "-I", "-S", "-B", str(folder / name)],
                                   capture_output=True, text=True, timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertRegex(r.stderr, rf"Ran {count} tests? in ")
                self.assertIn("OK", r.stderr)

    def test_cli_check_only(self):
        self.assertEqual(subprocess.run([sys.executable, str(FILE), "--check"], capture_output=True).returncode, 0)
        for arg in ("--run", "--dispatch", "--activate"):
            self.assertEqual(subprocess.run([sys.executable, str(FILE), arg], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
