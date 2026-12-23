"""Offline unit tests. No actual photo used, no network."""
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "pm035-photo-original-preflight.py"
spec = spec_from_file_location("photo_preflight", SCRIPT)
mod = module_from_spec(spec)
spec.loader.exec_module(mod)


class PhotoGateTests(unittest.TestCase):
    def test_exact_catalog(self):
        raw = (HERE / "pm035-photo-candidates.json").read_bytes()
        self.assertEqual(mod.catalog_check(raw)["id"], mod.CANDIDATE)

    def test_catalog_mutations(self):
        raw = (HERE / "pm035-photo-candidates.json").read_bytes()
        for bad in [raw + b" ", raw[:-1], raw.replace(b'"publicationAllowed": false', b'"publicationAllowed": true')]:
            with self.subTest(bad_size=len(bad)), self.assertRaises(ValueError):
                mod.catalog_check(bad)

    def test_synthetic_byte_pin(self):
        raw = b"synthetic"
        pin = hashlib.sha1(raw).hexdigest()
        self.assertEqual(mod.pinned_bytes(raw, len(raw), pin), hashlib.sha256(raw).hexdigest())
        for bad in [raw + b"x", raw[:-1], b"X" + raw[1:]]:
            with self.subTest(data=bad), self.assertRaises(ValueError):
                mod.pinned_bytes(bad, len(raw), pin)
        with self.assertRaises(ValueError):
            mod.pinned_bytes(raw, mod.MAX_BYTES + 1, pin)

    def test_synthetic_jpeg(self):
        out = io.BytesIO()
        with Image.new("RGB", (32, 24), "green") as im:
            im.save(out, format="JPEG")
        raw = out.getvalue()
        self.assertEqual(mod.check_jpeg(raw, (32, 24))["format"], "JPEG")
        with self.assertRaises(ValueError):
            mod.check_jpeg(raw, (24, 32))
        with self.assertRaises(ValueError):
            mod.check_jpeg(raw, (mod.MAX_PIXELS, 2))

    def test_wrong_format(self):
        out = io.BytesIO()
        with Image.new("RGB", (32, 24), "green") as im:
            im.save(out, format="PNG")
        with self.assertRaises(ValueError):
            mod.check_jpeg(out.getvalue(), (32, 24))

    def test_missing_truncated_symlink_and_nonregular(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            image = folder / mod.EXPECTED_NAME
            with self.assertRaises(OSError):
                mod.read_original(folder)
            image.write_bytes(b"fake")
            with self.assertRaises(ValueError):
                mod.read_original(folder)
            image.unlink()
            image.symlink_to(folder / "missing")
            with self.assertRaises(OSError):
                mod.read_original(folder)
            image.unlink()
            image.mkdir()
            with self.assertRaises(ValueError):
                mod.read_original(folder)

    def test_exact_size_wrong_bytes(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            image = folder / mod.EXPECTED_NAME
            with image.open("wb") as stream:
                stream.truncate(mod.EXPECTED_SIZE)
            raw = mod.read_original(folder)
            self.assertEqual(len(raw), mod.EXPECTED_SIZE)
            with self.assertRaises(ValueError):
                mod.pinned_bytes(raw, mod.EXPECTED_SIZE, mod.EXPECTED_SHA1)

    def test_plan_and_absence_hold(self):
        import json
        plan = subprocess.run([sys.executable, str(SCRIPT), "--plan"], capture_output=True, check=True, text=True)
        report = json.loads(plan.stdout)
        self.assertEqual(report["status"], "HOLD")
        self.assertFalse(report["original_bytes_verified"])
        self.assertFalse(report["publication_allowed"])
        with tempfile.TemporaryDirectory() as name:
            failed = subprocess.run([sys.executable, str(SCRIPT), "--check-dir", name], capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertFalse(json.loads(failed.stdout)["original_bytes_verified"])
            self.assertNotIn(name, failed.stdout)


if __name__ == "__main__":
    unittest.main()
