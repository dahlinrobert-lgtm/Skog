"""Public code bundle fixture only; no acquisition or report access."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SCRIPT = SCRIPTS / "inventory-owner-reviewed-bundle-candidate.ps1"


def manifest():
    text = SCRIPT.read_text(encoding="utf-8")
    return json.loads(text.split("$json=@'\n", 1)[1].split("\n'@", 1)[0])


def exact_bytes(name):
    if os.name == "nt":
        return subprocess.check_output(["git", "show", "HEAD:scripts/" + name], cwd=SCRIPTS.parent)
    return (SCRIPTS / name).read_bytes()


class BundleFixture(unittest.TestCase):
    def test_exact_eight_public_code_pins(self):
        rows = manifest()
        self.assertEqual(len(rows), 8)
        self.assertEqual(len({r["name"] for r in rows}), 8)
        for row in rows:
            self.assertRegex(row["name"], r"^[a-z0-9_-]+\.(?:ps1|py|cs)$")
            raw = exact_bytes(row["name"])
            self.assertEqual(len(raw), row["bytes"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
        self.assertLess(sum(r["bytes"] for r in rows), 65536)

    def test_revision_and_fixed_origin(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertRegex(source, r"revision='[0-9a-f]{40}'")
        self.assertIn("https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/", source)
        for guard in ("AllowAutoRedirect=$false", "UseCookies=$false", "UseProxy=$false",
                      "UseDefaultCredentials=$false", "CreateNew", "ApprovedPublicCodeAcquisition"):
            self.assertIn(guard, source)

    @unittest.skipUnless(os.name == "nt", "Windows PowerShell owned fixture only")
    def test_offline_powershell_bundle_and_preflight(self):
        import ctypes
        buf = ctypes.create_unicode_buffer(32768)
        n = ctypes.windll.kernel32.GetTempPathW(len(buf), buf)
        self.assertTrue(0 < n < len(buf))
        root = Path(buf.value).resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix="owner-bundle-fixture-", dir=root) as temp:
            bundle = Path(temp).resolve(strict=True)
            for row in manifest():
                (bundle / row["name"]).write_bytes(exact_bytes(row["name"]))
            (bundle / "python.exe").write_bytes(b"synthetic-python-not-executable")
            (bundle / "powershell.exe").write_bytes(b"synthetic-powershell-not-executable")
            script = r"""
param([string]$Module,[string]$Directory)
$ErrorActionPreference='Stop'
. $Module
$files=@{}
$m=Get-InventoryOwnerBundleManifestCandidate
foreach ($r in $m.files) { $files[$r.name]=[IO.File]::ReadAllBytes((Join-Path $Directory $r.name)) }
if (-not (Test-InventoryOwnerBundleBytesCandidate $files)) { throw 'fixture_pin_rejected' }
$first=$m.files[0].name
$old=$files[$first]
$files[$first]=[byte[]]@(1,2,3)
if (Test-InventoryOwnerBundleBytesCandidate $files) { throw 'fixture_bad_pin_accepted' }
$files[$first]=$old
$files['extra']=[byte[]]@(1)
if (Test-InventoryOwnerBundleBytesCandidate $files) { throw 'fixture_extra_accepted' }
$files.Remove('extra')
$hold=New-InventoryOwnerReviewedBundleCandidate
if ($hold.decision -cne 'HOLD' -or $hold.requests -ne 0 -or $hold.written_code_files -ne 0) { throw 'fixture_unapproved_acquisition' }
$hold=Invoke-InventoryOwnerBundlePreflightCandidate
if ($hold.decision -cne 'HOLD' -or $hold.verified_code_files -ne 0) { throw 'fixture_unapproved_preflight' }
$r=Invoke-InventoryOwnerBundlePreflightCandidate -ApprovedCodeOnly -BundleDirectory $Directory -PythonExe (Join-Path $Directory 'python.exe') -PowerShellExe (Join-Path $Directory 'powershell.exe')
if ($r.decision -cne 'candidate' -or $r.verified_code_files -ne 8 -or $r.report_reads -ne 0 -or $r.launches -ne 0 -or $r.pilot_authorized -or $r.python_sha256 -cnotmatch '^[a-f0-9]{64}$') { throw 'fixture_preflight_rejected' }
[IO.File]::WriteAllBytes((Join-Path $Directory $first),[byte[]]@(1))
$r=Invoke-InventoryOwnerBundlePreflightCandidate -ApprovedCodeOnly -BundleDirectory $Directory -PythonExe (Join-Path $Directory 'python.exe') -PowerShellExe (Join-Path $Directory 'powershell.exe')
if ($r.decision -cne 'HOLD' -or $r.verified_code_files -ne 0 -or $null -ne $r.python_sha256) { throw 'fixture_mutation_accepted' }
"""
            fixture = bundle / "fixture.ps1"
            fixture.write_text(script, encoding="utf-8")
            shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            path = str(bundle)
            path = path[0].upper() + path[1:]
            proc = subprocess.run([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive", "-File",
                                   str(fixture), str(SCRIPT), path], capture_output=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", errors="replace")[-2000:])


if __name__ == "__main__":
    unittest.main()
