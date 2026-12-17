"""Synthetic-only tests of a local read-only mark candidate inventory."""
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts import topografi50_local_mark_inventory as local
from scripts import topografi50_national_mark_acquisition as mark
from scripts import topografi50_geotorget_metadata_probe as probe


def archive(name="synthetic.gpkg"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(name, b"synthetic-not-a-database")
    return buffer.getvalue()


class LocalInventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).absolute()
        self.path = self.root / mark.TARGET
        self.body = archive()
        self.path.write_bytes(self.body)
        size = patch.object(mark, "EXPECTED_BYTES", len(self.body))
        size.start()
        self.addCleanup(size.stop)
        self.output = io.StringIO()

    def run_inventory(self, path=None, confirmed=True):
        with redirect_stdout(self.output), \
                patch.object(probe, "_get_json") as metadata, \
                patch.object(mark, "_stream_asset") as asset, \
                patch.object(zipfile.ZipFile, "open") as member_open, \
                patch.object(zipfile.ZipFile, "extractall") as extract:
            try:
                return local.inventory(self.path if path is None else path, confirmed=confirmed)
            finally:
                for denied in (metadata, asset, member_open, extract):
                    denied.assert_not_called()

    def test_exact_hash_central_only_and_original_preserved(self):
        before = self.path.stat()
        result = self.run_inventory()
        self.assertEqual(result["status"], "local_mark_candidate_inventory_complete")
        self.assertEqual(result["archive_bytes"], len(self.body))
        self.assertEqual(result["sha256"], hashlib.sha256(self.body).hexdigest())
        self.assertEqual(result["gpkg_filename_candidates"], 1)
        self.assertEqual(result["network_requests"], 0)
        self.assertTrue(result["observed_file_identity_stable"])
        self.assertTrue(result["two_local_hash_reads_equal"])
        self.assertTrue(result["original_file_preserved"])
        for flag in ("supplier_delivery_identity_verified", "supplier_checksum_verified",
                     "accepted_reference", "extracted", "zip_crc_verified",
                     "geopackage_contents_verified", "county_pilot_verified",
                     "adversarial_immutability_verified"):
            self.assertIs(result[flag], False)
        self.assertEqual(self.path.read_bytes(), self.body)
        self.assertEqual(self.path.stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(list(self.root.iterdir()), [self.path])
        message = json.dumps(result) + self.output.getvalue()
        self.assertNotIn(str(self.root), message)
        self.assertNotIn("synthetic.gpkg", message)

    def test_confirmation_name_absolute_and_exact_size_before_open(self):
        with patch("builtins.open") as op:
            for path, confirmed, reason in (
                    (self.path, False, "confirmation_required"),
                    (self.path, 1, "confirmation_required"),
                    (Path(mark.TARGET), True, "local_path_denied"),
                    (self.root / "different.zip", True, "local_path_denied"),
                    (self.root / ".." / mark.TARGET, True, "local_path_denied")):
                with self.assertRaisesRegex(local.Error, "^" + reason + "$"):
                    self.run_inventory(path, confirmed)
            with patch.object(mark, "EXPECTED_BYTES", len(self.body) + 1):
                with self.assertRaisesRegex(local.Error, "^local_size_mismatch$"):
                    self.run_inventory()
            op.assert_not_called()

    def test_hardlink_denied_and_original_untouched(self):
        alias = self.root / "alias.zip"
        try:
            os.link(self.path, alias)
        except OSError as exc:
            self.skipTest("filesystem does not support hardlinks")
        with self.assertRaisesRegex(local.Error, "^local_file_type_or_identity_denied$"):
            self.run_inventory()
        self.assertEqual(self.path.read_bytes(), self.body)

    def test_symlink_or_parent_link_denied(self):
        sub = self.root / "real"
        sub.mkdir()
        target = sub / mark.TARGET
        target.write_bytes(self.body)
        alias = self.root / "alias"
        try:
            alias.symlink_to(sub, target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaisesRegex(local.Error, "^local_reparse_or_link_denied$"):
            self.run_inventory(alias / mark.TARGET)
        self.path.unlink()
        self.path.symlink_to(target)
        with self.assertRaisesRegex(local.Error, "^local_reparse_or_link_denied$"):
            self.run_inventory()

    def test_digest_mismatch_denied(self):
        with patch.object(local, "_digest", side_effect=["a"*64, "b"*64]):
            with self.assertRaisesRegex(local.Error, "^local_digest_mismatch$"):
                self.run_inventory()
        self.assertEqual(self.path.read_bytes(), self.body)

    def test_source_change_after_hash_denied(self):
        real_digest = local._digest
        def changed(file, length):
            digest = real_digest(file, length)
            # Change an observed property, without modifying original payload.
            stat = self.path.stat()
            os.utime(self.path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 2_000_000_000))
            return digest
        with patch.object(local, "_digest", side_effect=changed):
            with self.assertRaisesRegex(local.Error, "^local_source_changed$"):
                self.run_inventory()
        self.assertEqual(self.path.read_bytes(), self.body)

    def test_traversal_and_no_candidate_fail_closed(self):
        for name, reason in (("../mark.gpkg", "zip_member_name_denied"),
                             ("synthetic.txt", "zip_no_geopackage_candidate")):
            body = archive(name)
            self.path.write_bytes(body)
            with patch.object(mark, "EXPECTED_BYTES", len(body)):
                with self.assertRaisesRegex(local.Error, "^" + reason + "$"):
                    self.run_inventory()
            self.assertEqual(self.path.read_bytes(), body)

    def test_bounded_central_reader_rejects_large_reads_and_seek(self):
        with open(self.path, "rb") as file:
            reader = mark._CentralReader(file, len(self.body))
            with self.assertRaisesRegex(local.Error, "^zip_read_budget_exceeded$"):
                reader.read(mark.MAX_CENTRAL_BYTES + 1)
            with self.assertRaisesRegex(local.Error, "^zip_seek_denied$"):
                reader.seek(len(self.body) + 1)
            with self.assertRaises(OSError):
                reader.seek(-1)

    def test_cli_sanitizes_unexpected_os_error_and_exact_confirmation(self):
        with patch.object(local.sys, "argv", ["script", "--confirm-local-mark-inventory", str(self.path)]), \
                patch.object(local, "inventory", side_effect=OSError("private path")), \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(local.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["reason"], "local_read_or_inventory_failed")
        self.assertNotIn("private path", output.getvalue())
        with patch.object(local.sys, "argv", ["script", str(self.path)]), \
                patch.object(local, "inventory") as action, redirect_stdout(io.StringIO()):
            self.assertEqual(local.main(), 2)
            action.assert_not_called()


if __name__ == "__main__":
    unittest.main()
