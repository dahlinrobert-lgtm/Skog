import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

FILE = Path(__file__).with_name("pm035-status-preview-bundle.py")
SPEC = importlib.util.spec_from_file_location("pm035_status_preview_bundle", FILE)
B = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(B)
ROOT = Path(__file__).resolve().parents[3]


class BundleTests(unittest.TestCase):
    def checkout(self, temp):
        root = Path(temp)
        for name in B.members(ROOT):
            if name in (B.INFO, B.README):
                continue
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, p)
        return root

    def test_exact_members_and_bytes(self):
        blob = B.build(ROOT)
        report = B.verify(ROOT, blob)
        self.assertEqual((report["assets"], report["members"]), (18, 21))
        self.assertEqual(report["release"], "HOLD")
        self.assertFalse(report["publicationAuthorized"])
        with zipfile.ZipFile(io.BytesIO(blob)) as arc:
            self.assertEqual(arc.namelist(), sorted(B.members(ROOT)))
            for path, data in B.members(ROOT).items():
                self.assertEqual(arc.read(path), data)
            info = json.loads(arc.read(B.INFO))
            self.assertEqual(info["actualBrowserRuns"], 0)
            self.assertEqual(info["assetBytes"], 96950)
            self.assertFalse(info["visualAcceptance"])
            self.assertFalse(info["collectorParityVerified"])
            self.assertFalse(info["qualificationRebound"])
            self.assertEqual(info["schema"], "pm035-status-preview-bundle-v3")
            self.assertTrue(info["entry"].endswith("pm035-status-entry.html"))
            self.assertTrue(info["app"].endswith("pm035-status-app-candidate.html"))
            self.assertTrue(info["web"].endswith("pm035-status-portal-web.html"))

    def test_reproducibility_and_no_unlisted_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            root = self.checkout(t)
            (root / "private-original.jpg").write_bytes(b"NOT_INCLUDED")
            self.assertEqual(B.build(root), B.build(ROOT))
            self.assertNotIn(b"NOT_INCLUDED", B.build(root))

    def test_every_asset_mutation(self):
        with tempfile.TemporaryDirectory() as t:
            root = self.checkout(t)
            for name in B.members(ROOT):
                if name in (B.INFO, B.README, B.MANIFEST_PATH):
                    continue
                p = root / name
                raw = p.read_bytes()
                p.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                with self.assertRaises(B.BundleError):
                    B.build(root)
                p.write_bytes(raw)

    def test_manifest_drift(self):
        with tempfile.TemporaryDirectory() as t:
            root = self.checkout(t)
            p = root / B.MANIFEST_PATH
            p.write_bytes(p.read_bytes() + b" ")
            with self.assertRaises(B.BundleError):
                B.build(root)

    def test_prior_manifest_and_cross_revision_asset_fail(self):
        with tempfile.TemporaryDirectory() as t:
            root = self.checkout(t)
            p = root / B.MANIFEST_PATH
            p.write_bytes((ROOT / "skogskoll/tests/fixtures/pm035-entry-requalification-assets.json").read_bytes())
            with self.assertRaises(B.BundleError):
                B.build(root)
        with tempfile.TemporaryDirectory() as t:
            root = self.checkout(t)
            p = root / B.WEB
            p.write_bytes((ROOT / "skogskoll/tests/browser/customer-journey/pm035-status-web-candidate.html").read_bytes())
            with self.assertRaises(B.BundleError):
                B.build(root)

    def test_missing_and_linked_asset(self):
        with tempfile.TemporaryDirectory() as t:
            root = self.checkout(t)
            p = root / B.ENTRY
            p.unlink()
            with self.assertRaises(OSError):
                B.build(root)
            try:
                p.symlink_to(ROOT / B.ENTRY)
            except (OSError, NotImplementedError):
                self.skipTest("symlink unavailable")
            with self.assertRaises(B.BundleError):
                B.build(root)

    def test_altered_archive_and_bounds(self):
        data = B.build(ROOT)
        for bad in (data[:-1], data + b"x", b"X" + data[1:], b"x" * (B.MAX_ARCHIVE + 1)):
            with self.assertRaises(B.BundleError):
                B.verify(ROOT, bad)

    def test_cli_writes_new_verified_archive_only(self):
        with tempfile.TemporaryDirectory() as t:
            dst = Path(t) / "preview.zip"
            args = [sys.executable, str(FILE), "--root", str(ROOT), "--output", str(dst)]
            r = subprocess.run(args, capture_output=True, check=True)
            self.assertEqual(json.loads(r.stdout)["sha256"], B.sha(dst.read_bytes()))
            original = dst.read_bytes()
            r = subprocess.run(args, capture_output=True)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(dst.read_bytes(), original)
            r = subprocess.run([sys.executable, str(FILE), "--serve"], capture_output=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(sorted(p.name for p in Path(t).iterdir()), ["preview.zip"])


if __name__ == "__main__":
    unittest.main()
