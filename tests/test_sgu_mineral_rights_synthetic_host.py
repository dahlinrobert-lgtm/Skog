"""Fixed synthetic child process and negative supervisor rehearsals."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import sgu_mineral_rights_synthetic_host as host


class HostContract(unittest.TestCase):
    def assert_hold(self, receipt, reason):
        self.assertEqual(receipt["result"], "HOLD")
        self.assertEqual(receipt["reason"], reason)
        self.assertEqual(receipt["checks"], {})
        self.assertTrue(all(receipt[k] is False for k in (
            "download_authorized", "source_activation", "private_custody_verified",
            "baseline_authorized", "publication_authorized")))

    def test_strict_receipt(self):
        raw = json.dumps(dict.fromkeys(host.CHECKS, True)).encode()
        self.assertEqual(host._decode(raw), dict.fromkeys(host.CHECKS, True))
        for bad in (b"{}", b"null", b"[]", b"raw diagnostics",
                    raw[:-1] + b',"unexpected":true}',
                    raw[:-1] + b',"limits_inherited":true}',
                    raw.replace(b"true", b"1"), raw.replace(b"true", b"false")):
            with self.subTest(bad=bad), self.assertRaisesRegex(host._Hold, "worker_receipt"):
                host._decode(bad)

    def test_unsupported_host(self):
        with patch.object(host, "PRLIMIT", "/no-such-prlimit-mrr"):
            self.assert_hold(host.rehearse_host(), "unsupported_host")

    def test_missing_receipt_fails_closed(self):
        with patch.object(host, "_argv", return_value=[sys.executable]), \
                patch.object(host, "_bounded_child", return_value=b""):
            self.assert_hold(host.rehearse_host(), "worker_receipt")

    def test_temp_unexpected_file_fails_closed(self):
        def fake_child(_argv, workdir):
            with open(os.path.join(workdir, "unexpected"), "wb") as stream:
                stream.write(b"synthetic")
            return json.dumps(dict.fromkeys(host.CHECKS, True)).encode()
        with patch.object(host, "_argv", return_value=[sys.executable]), \
                patch.object(host, "_bounded_child", side_effect=fake_child):
            self.assert_hold(host.rehearse_host(), "unexpected_temp_entries")


@unittest.skipUnless(sys.platform == "linux", "Linux process supervisor only")
class ChildProcess(unittest.TestCase):
    def run_child(self, code, timeout=5):
        with tempfile.TemporaryDirectory() as workdir:
            return host._bounded_child(
                [sys.executable, "-I", "-B", "-c", code], workdir, timeout)

    def test_wall_timeout(self):
        with self.assertRaisesRegex(host._Hold, "worker_timeout"):
            self.run_child("import time; time.sleep(10)", timeout=0.15)

    def test_wait_after_stdout_closed(self):
        with self.assertRaisesRegex(host._Hold, "worker_timeout"):
            self.run_child("import os,time; os.close(1); time.sleep(10)", timeout=0.15)

    def test_output_bound(self):
        with self.assertRaisesRegex(host._Hold, "worker_output_bound"):
            self.run_child("import os; os.write(1,b'x'*8192)")

    def test_nonzero_and_stderr_discarded(self):
        with self.assertRaisesRegex(host._Hold, "worker_nonzero"):
            self.run_child("import sys; print('private-like synthetic', file=sys.stderr); sys.exit(7)")
        self.assertEqual(self.run_child("import sys; print('ignored',file=sys.stderr); print('ok')"),
                         b"ok\n")

    def test_environment_scrubbed(self):
        with patch.dict(os.environ, {"MRR_SYNTHETIC_SECRET_MARKER": "not-a-real-secret"}):
            self.assertEqual(self.run_child(
                "import os; print('MRR_SYNTHETIC_SECRET_MARKER' in os.environ)"), b"False\n")

    @unittest.skipUnless(os.path.isfile(host.PRLIMIT), "prlimit unavailable")
    def test_actual_limited_fixture(self):
        outcome = host.rehearse_host()
        self.assertEqual(outcome, host._receipt(
            "PASS", "synthetic_process_limits_only", dict.fromkeys(host.CHECKS, True)))

    @unittest.skipUnless(os.path.isfile(host.PRLIMIT), "prlimit unavailable")
    def test_direct_unqualified_worker_rejected(self):
        cmd = [sys.executable, "-I", "-B", str(host.SCRIPT), "--worker"]
        with tempfile.TemporaryDirectory() as workdir:
            # Explicitly wrong, but bounded, limits; not dependent on the test host's ambient caps.
            r = subprocess.run([host.PRLIMIT, "--as=134217728:134217728", "--", *cmd],
                               cwd=workdir, capture_output=True, timeout=5)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, b"")
            self.assertEqual(os.listdir(workdir), [])


if __name__ == "__main__":
    unittest.main()
