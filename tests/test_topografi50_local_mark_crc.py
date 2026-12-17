"""Synthetic only; no real source bytes or credentials."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts import topografi50_local_mark_crc as crc


class LocalCRC(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name).resolve() / "mark_ln25.zip"
        self.payload = b"synthetic member only" * 100

    def write(self, name="mark.gpkg", *, extra=False, compression=zipfile.ZIP_DEFLATED):
        with zipfile.ZipFile(self.path, "w", compression=compression) as z:
            z.writestr(name, self.payload)
            if extra:
                z.writestr("extra.txt", b"no")

    def pins(self, **overrides):
        data = self.path.read_bytes()
        values = dict(EXPECTED_BYTES=len(data), EXPECTED_SHA256=hashlib.sha256(data).hexdigest(),
                      EXPECTED_EXPANDED=len(self.payload))
        values.update(overrides)
        return patch.multiple(crc, **values)

    def test_exact_pins_and_crc_success(self):
        self.write()
        before = self.path.read_bytes()
        with self.pins():
            out = crc.review(self.path, confirmed=True)
        self.assertTrue(out["zip_crc_verified"])
        self.assertEqual(out["member_bytes_read"], len(self.payload))
        self.assertTrue(out["two_local_hash_reads_equal"])
        self.assertEqual(out["network_requests"], 0)
        self.assertFalse(out["geopackage_contents_verified"])
        self.assertFalse(out["accepted_reference"])
        self.assertFalse(out["county_scope_verified"])
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_confirmation(self):
        with self.assertRaisesRegex(crc.Error, "confirmation_required"):
            crc.review(self.path)

    def test_wrong_size(self):
        self.write()
        with self.pins(EXPECTED_BYTES=1), self.assertRaisesRegex(crc.Error, "local_size_mismatch"):
            crc.review(self.path, confirmed=True)

    def test_wrong_hash(self):
        self.write()
        with self.pins(EXPECTED_SHA256="0"*64), self.assertRaisesRegex(crc.Error, "candidate_hash_mismatch"):
            crc.review(self.path, confirmed=True)

    def test_wrong_expansion(self):
        self.write()
        with self.pins(EXPECTED_EXPANDED=len(self.payload)+1), self.assertRaisesRegex(crc.Error, "candidate_central_inventory_mismatch"):
            crc.review(self.path, confirmed=True)

    def test_extra_member(self):
        self.write(extra=True)
        with self.pins(), self.assertRaisesRegex(crc.Error, "candidate_central_inventory_mismatch"):
            crc.review(self.path, confirmed=True)

    def test_corrupted_payload_even_with_matching_archive_hash(self):
        self.write(compression=zipfile.ZIP_STORED)
        data = bytearray(self.path.read_bytes())
        pos = data.index(self.payload)
        data[pos] ^= 1
        self.path.write_bytes(data)
        with self.pins(), self.assertRaises(zipfile.BadZipFile):
            crc.review(self.path, confirmed=True)

    def test_second_hash_changes(self):
        self.write()
        expected = hashlib.sha256(self.path.read_bytes()).hexdigest()
        with self.pins(), patch.object(crc.local, "_digest", side_effect=[expected, "0"*64]):
            with self.assertRaisesRegex(crc.Error, "candidate_hash_mismatch"):
                crc.review(self.path, confirmed=True)

    def test_wrong_name(self):
        with self.assertRaisesRegex(crc.Error, "local_path_denied"):
            crc.review(self.path.with_name("mark_sverige.zip"), confirmed=True)


if __name__ == "__main__":
    unittest.main()
