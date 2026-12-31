import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sgu_mineral_rights_synthetic_writer as writer


def valid_receipt():
    return json.dumps(dict.fromkeys(writer.CHECKS, True)).encode()


class WriterTests(unittest.TestCase):
    def assert_hold(self, result, reason):
        self.assertEqual(result["result"], "HOLD")
        self.assertEqual(result["reason"], reason)
        self.assertEqual(result["checks"], {})
        self.assertEqual(result["attempted"], 0)
        self.assertTrue(all(result[k] is False for k in (
            "download_authorized", "private_custody_verified", "aggregate_disk_verified",
            "rss_verified", "baseline_authorized", "source_activation", "publication_authorized")))

    def test_receipt_strict(self):
        raw = valid_receipt()
        self.assertEqual(writer._decode(raw), dict.fromkeys(writer.CHECKS, True))
        for label, bad in (("empty", b"{}"), ("null", b"null"), ("nonascii", b"\xff"),
                           ("number", raw.replace(b"true", b"1")),
                           ("false", raw.replace(b"true", b"false")),
                           ("duplicate", raw[:-1]+b',"limits_inherited":true}'),
                           ("unknown", raw[:-1]+b',"extra":true}')):
            with self.subTest(case=label), self.assertRaisesRegex(writer.host._Hold, "writer_receipt"):
                writer._decode(bad)

    def test_unsupported_host(self):
        with patch.object(writer.host, "PRLIMIT", "/no-prlimit-writer"):
            self.assert_hold(writer.rehearse_writer(), "unsupported_host")

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_no_file_or_extra_file(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for label in ("empty", "extra"):
                if label == "extra":
                    (root/"unexpected").write_bytes(b"x")
                with self.subTest(case=label), self.assertRaisesRegex(writer.host._Hold, "unexpected_temp_entries"):
                    writer._parent_readback(root, time.monotonic()+3)

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_parent_rejects_bad_metadata_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / writer.transfer.NAME
            path.write_bytes(b"x")
            path.chmod(0o600)
            with self.assertRaisesRegex(writer.host._Hold, "writer_file_metadata"):
                writer._parent_readback(root, time.monotonic()+3)
            with path.open("wb") as stream:
                stream.truncate(writer.FILE_BYTES)
            with self.assertRaisesRegex(writer.host._Hold, "parent_readback_hash"):
                writer._parent_readback(root, time.monotonic()+3)

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_parent_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            path = Path(other)/"fixture"
            path.write_bytes(b"x")
            (Path(d)/writer.transfer.NAME).symlink_to(path)
            with self.assertRaisesRegex(writer.host._Hold, "writer_file_metadata"):
                writer._parent_readback(Path(d), time.monotonic()+3)
            self.assertEqual(path.read_bytes(), b"x")

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_forged_receipt_without_file_is_hold(self):
        with patch.object(writer, "_argv", return_value=[sys.executable]), \
             patch.object(writer.host, "_bounded_child", return_value=valid_receipt()):
            self.assert_hold(writer.rehearse_writer(), "unexpected_temp_entries")

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_failed_or_timeout_child_is_hold(self):
        for reason in ("worker_nonzero", "worker_timeout", "worker_output_bound"):
            with self.subTest(reason=reason), patch.object(writer, "_argv", return_value=[sys.executable]), \
                 patch.object(writer.host, "_bounded_child", side_effect=writer.host._Hold(reason)):
                self.assert_hold(writer.rehearse_writer(), reason)

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_actual_limited_writer_and_parent_readback(self):
        if not os.path.isfile(writer.host.PRLIMIT):
            self.skipTest("prlimit unavailable")
        result = writer.rehearse_writer()
        self.assertEqual(result, writer._receipt("PASS", "synthetic_writer_limits_only",
                        dict.fromkeys(writer.PARENT_CHECKS, True)))

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_actual_wrong_file_limit_rejects_before_write(self):
        if not os.path.isfile(writer.host.PRLIMIT):
            self.skipTest("prlimit unavailable")
        argv = writer._argv()
        argv[2] = "--fsize=0:0"
        with tempfile.TemporaryDirectory(prefix=writer.PREFIX) as d:
            result = subprocess.run(argv, cwd=d, env={"TMPDIR": d}, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(os.listdir(d), [])

    @unittest.skipUnless(sys.platform == "linux", "Linux writer")
    def test_actual_wrong_root_rejects_before_write(self):
        if not os.path.isfile(writer.host.PRLIMIT):
            self.skipTest("prlimit unavailable")
        with tempfile.TemporaryDirectory() as d:
            result = subprocess.run(writer._argv(), cwd=d, env={"TMPDIR": d}, capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(os.listdir(d), [])


if __name__ == "__main__":
    unittest.main()
