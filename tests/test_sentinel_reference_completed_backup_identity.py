import contextlib
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_completed_backup_identity as check


class CompletedBackupIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name).resolve() / check.TARGET
        self.payload = b"synthetic bytes, not a zip"
        self.path.write_bytes(self.payload)
        for name, value in (("EXPECTED_BYTES", len(self.payload)),
                            ("EXPECTED_SHA256", hashlib.sha256(self.payload).hexdigest())):
            patcher = patch.object(check, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def verify(self, path=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return check.verify(path or self.path, confirmed=True)

    def test_confirmation_before_path_access(self):
        with patch.object(check.custody, "_path_info", side_effect=AssertionError):
            with self.assertRaisesRegex(check.custody.Error, "confirmation_required"):
                check.verify(self.path)

    def test_exact_bytes_only_no_source_claim(self):
        report = self.verify()
        self.assertEqual(report["status"], "completed_backup_byte_identity_complete")
        self.assertTrue(report["two_local_hash_reads_equal"])
        for flag in ("actual_reference_verified", "actual_selection_verified",
                     "zip_parsed", "gpkg_contents_verified", "municipality_scope_verified",
                     "supplier_checksum_verified", "model_evaluation_authorized"):
            self.assertIs(report[flag], False)
        self.assertEqual(report["network_requests"], 0)
        self.assertNotIn(str(self.path), str(report))
        self.assertEqual(self.payload, self.path.read_bytes())

    def test_planned_archive_rejected_before_path_access(self):
        with patch.object(check.custody, "_path_info", side_effect=AssertionError):
            with self.assertRaisesRegex(check.custody.Error, "local_path_denied"):
                self.verify(self.path.with_name("sksAvverkAnm_gpkg.zip"))

    def test_relative_path_rejected(self):
        with self.assertRaisesRegex(check.custody.Error, "local_path_denied"):
            self.verify(Path(check.TARGET))

    def test_size_mismatch(self):
        self.path.write_bytes(b"x")
        with self.assertRaisesRegex(check.custody.Error, "local_size_mismatch"):
            self.verify()

    def test_hash_mismatch(self):
        self.path.write_bytes(b"x" * len(self.payload))
        with self.assertRaisesRegex(check.custody.Error, "local_digest_mismatch"):
            self.verify()

    def test_second_hash_mismatch(self):
        with patch.object(check.custody, "_digest", side_effect=[check.EXPECTED_SHA256, "0"*64]):
            with self.assertRaisesRegex(check.custody.Error, "local_digest_mismatch"):
                self.verify()

    def test_identity_change(self):
        with patch.object(check.custody, "_check_stable",
                          side_effect=[None, check.custody.Error("local_source_changed")]):
            with self.assertRaisesRegex(check.custody.Error, "local_source_changed"):
                self.verify()


if __name__ == "__main__":
    unittest.main()
