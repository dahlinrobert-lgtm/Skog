"""Only synthetic local input and source pins; no production report."""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from inventory_owner_pinned_worker_candidate import SOURCE_PINS, ALIASES, prepare_fixture_input, fixture_command
from inventory_owner_watchdog_candidate import supervise_fixture

NOW = "2026-12-21T08:00:00Z"


def source_bytes():
    # Windows checkout may translate LF; obtain exact tracked blobs for the
    # CI test only. No network or code acquisition in the candidate itself.
    if os.name == "nt":
        return {name: subprocess.check_output(["git", "show", "HEAD:scripts/" + name],
                                              cwd=SCRIPTS.parent) for name in SOURCE_PINS}
    return {name: (SCRIPTS / name).read_bytes() for name in SOURCE_PINS}


def request(path=r"C:\private-fixture\report.json"):
    return {"schema": "owner-fixture-1", "report_path": path,
            "bindings": [{"dataset_alias": alias, "root_id": "a"*64 if i < 2 else "b"*64,
                          "relative_path": "private-fixture\\candidate-" + str(i) + ".zip"}
                         for i, alias in enumerate(ALIASES)]}


def wire(job):
    return json.dumps(job, ensure_ascii=True).encode("ascii")


class PinnedWorker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = source_bytes()

    def test_exact_pins_and_frame(self):
        for name, blob in self.sources.items():
            self.assertEqual(hashlib.sha256(blob).hexdigest(), SOURCE_PINS[name])
        frame = prepare_fixture_input(self.sources, wire(request()), NOW)
        value = json.loads(frame)
        self.assertEqual(value["job"], request())
        for name, blob in self.sources.items():
            self.assertEqual(base64.b64decode(value["sources"][name]), blob)

    def test_changed_missing_extra_and_crlf(self):
        for name in SOURCE_PINS:
            for replacement in (self.sources[name]+b" ", self.sources[name].replace(b"\n", b"\r\n")):
                sources = dict(self.sources)
                sources[name] = replacement
                self.assertIsNone(prepare_fixture_input(sources, wire(request()), NOW))
        missing = dict(self.sources)
        missing.pop(next(iter(missing)))
        self.assertIsNone(prepare_fixture_input(missing, wire(request()), NOW))
        self.assertIsNone(prepare_fixture_input(dict(self.sources, extra=b"x"), wire(request()), NOW))

    def test_duplicate_case_collision_and_extra_field(self):
        raw = wire(request())
        for prefix in (b'{"schema":"owner-fixture-1",', b'{"Schema":"owner-fixture-1",', b'{"secret":"x",'):
            self.assertIsNone(prepare_fixture_input(self.sources, prefix+raw[1:], NOW))

    def test_path_denials(self):
        for path in (r"\\server\share\r.json", r"C:\a\..\r.json", r"C:\a\r.json:stream",
                     r"C:\a\CON.json", r"C:\a\r.zip", r"C:r.json", r"C:\a.\r.json"):
            self.assertIsNone(prepare_fixture_input(self.sources, wire(request(path)), NOW))

    def test_binding_denials(self):
        for value in (r"..\secret.zip", r"C:\secret.zip", r"\\remote\x", ""):
            job = request()
            job["bindings"][0]["relative_path"] = value
            self.assertIsNone(prepare_fixture_input(self.sources, wire(job), NOW))
        job = request()
        job["bindings"][1]["relative_path"] = job["bindings"][0]["relative_path"].upper()
        self.assertIsNone(prepare_fixture_input(self.sources, wire(job), NOW))
        job = request()
        job["bindings"][1]["dataset_alias"] = ALIASES[0]
        self.assertIsNone(prepare_fixture_input(self.sources, wire(job), NOW))

    def test_input_bound_encoding_and_clock(self):
        for raw in (b"", b"\xff", b" "*16385):
            self.assertIsNone(prepare_fixture_input(self.sources, raw, NOW))
        self.assertIsNone(prepare_fixture_input(self.sources, wire(request()), "2026-02-31T08:00:00Z"))

    def test_no_private_argv(self):
        cmd = fixture_command(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
        self.assertIsNotNone(cmd)
        script = base64.b64decode(cmd[-1]).decode("utf-16-le")
        self.assertNotIn("private-fixture", script)
        self.assertIn("OpenStandardInput", script)
        self.assertIsNone(fixture_command("powershell.exe"))

    def test_supervisor_input_bound(self):
        cmd = [sys.executable, "-I", "-c", "raise SystemExit(0)"]
        for invalid in (b"", b"x"*131073, "private"):
            result = supervise_fixture(cmd, NOW, fixture_input=invalid)
            self.assertEqual(result["reason"], "invalid_fixture_scope")
            self.assertIsNone(result["receipt"])

    def test_supervisor_input_roundtrip_and_timeout(self):
        # Synthetic child verifies exact input without echoing any of it.
        sample = b"abc" * 30000
        digest = hashlib.sha256(sample).hexdigest()
        payload = {"schema_version":"status-candidate-1","report_state":"metadata_ready",
                   "reason":"fresh_complete_declared_scope","observed_at_utc":"2026-12-21T07:00:00Z",
                   "max_age_hours":36,"physical_residency_verified":False,"file_read_authorized":False,
                   "datasets":[dict(dataset_alias=a,candidate_count=None,scope_covered=False,status="unknown",
                                    reason="scope_not_covered",physical_residency_verified=False,file_read_authorized=False)
                               for a in ALIASES]}
        raw = json.dumps(payload).encode()
        receipt = dict(decision="candidate", byte_count=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                       base64=base64.b64encode(raw).decode())
        code = ("import sys,hashlib; assert hashlib.sha256(sys.stdin.buffer.read()).hexdigest()==" + repr(digest)
                + "; print(" + repr(json.dumps(receipt)) + ")")
        self.assertEqual(supervise_fixture([sys.executable,"-I","-c",code],NOW,5,fixture_input=sample)["receipt"], receipt)
        result = supervise_fixture([sys.executable,"-I","-c","import time; time.sleep(20)"], NOW, 1.2, fixture_input=sample)
        self.assertEqual(result["decision"], "HOLD")
        self.assertIsNone(result["receipt"])

    def test_sanitized_stage_codes(self):
        cmd = [sys.executable, '-I', '-c', 'raise SystemExit(44)']
        self.assertEqual(supervise_fixture(cmd, NOW)['reason'], 'child_failed')
        result = supervise_fixture(cmd, NOW, fixture_diagnostics=True)
        self.assertEqual(result['reason'], 'worker_pin_rejected')
        self.assertIsNone(result['receipt'])
        self.assertEqual(supervise_fixture([sys.executable, '-I', '-c', 'raise SystemExit(89)'], NOW, fixture_diagnostics=True)['reason'], 'child_failed')

    @unittest.skipUnless(os.name == "nt", "Windows native fixture only")
    def test_native_pinned_worker(self):
        shell = str(Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe")
        # Use the same Windows temp-root API as the already passing .NET fixture.
        # Resolve only the owned synthetic fixture directory, never owner paths.
        import ctypes
        buffer = ctypes.create_unicode_buffer(32768)
        n = ctypes.windll.kernel32.GetTempPathW(len(buffer), buffer)
        self.assertTrue(0 < n < len(buffer), 'fixture_temp_root_unavailable')
        temp_root = Path(buffer.value).resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix="inventory-pin-fixture-", dir=temp_root) as directory:
            p = Path(directory).resolve(strict=True) / "report.json"
            path = str(p)
            path = path[0].upper() + path[1:]
            job = request(path)
            report = {"schema_version":"2.1","scan_mode":"read-only","generated_at_utc":"2026-12-21T07:00:00.1234567Z",
                      "inventory_status":"complete","discovery_complete":True,"hash_enabled":False,"error_count":0,
                      "root_count":1,"file_count":1,
                      "roots":[{"root_id":"a"*64,"status":"complete","error_count":0,"file_count":1}],
                      "files":[{"root_id":"a"*64,"relative_path":job["bindings"][0]["relative_path"],"size_bytes":10}]}
            p.write_bytes(b"\xef\xbb\xbf"+wire(report))
            exact_path = str(p.resolve(strict=True))
            job['report_path'] = exact_path[0].upper() + exact_path[1:]
            frame = prepare_fixture_input(self.sources, wire(job), NOW)
            self.assertIsNotNone(frame)
            cmd = fixture_command(shell)
            self.assertIsNotNone(cmd)
            result = supervise_fixture(cmd, NOW, fixture_input=frame, fixture_diagnostics=True)
            self.assertEqual(result["decision"], "candidate", result["reason"])
            decoded = json.loads(base64.b64decode(result["receipt"]["base64"]))
            self.assertEqual([d["candidate_count"] for d in decoded["datasets"]], [1,0,None])
            # Rewrite only the owned synthetic fixture with an ambiguous
            # otherwise-valid report. Strict report guard must suppress receipt.
            ambiguous = b'{"SCHEMA_VERSION":"2.1",' + wire(report)[1:]
            p.write_bytes(ambiguous)
            denied = supervise_fixture(cmd, NOW, fixture_input=frame, fixture_diagnostics=True)
            self.assertEqual(denied["decision"], "HOLD")
            self.assertEqual(denied["reason"], "worker_projection_rejected")
            self.assertIsNone(denied["receipt"])
            # Tamper the framed pinned source; parent deliberately bypassed only
            # in this fixture to prove worker-side pin rejection before read.
            tampered = json.loads(frame)
            name = next(iter(SOURCE_PINS))
            tampered["sources"][name] = base64.b64encode(b"tampered").decode()
            result = supervise_fixture(cmd, NOW, fixture_input=wire(tampered), fixture_diagnostics=True)
            self.assertEqual(result["decision"], "HOLD")
            self.assertEqual(result["reason"], "worker_pin_rejected")
            self.assertIsNone(result["receipt"])


if __name__ == "__main__":
    unittest.main()
