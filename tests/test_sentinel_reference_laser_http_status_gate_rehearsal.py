import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from scripts import sentinel_reference_laser_http_status_gate_rehearsal as m
from scripts import sentinel_reference_laser_https_transport as transport
from scripts import sentinel_reference_laser_http_status_contract as status

NOW = dt.datetime(2026, 12, 19, 12, 0, tzinfo=dt.timezone.utc)
SELF = m._digest(Path(m.__file__).read_bytes())


def fixture(**changes):
    record = {"intent": m.INTENT, "synthetic_confirmation": True,
              "live_execution_authorized": False, "scope": m.SCOPE,
              "gate_sha256": SELF, "dependency_sha256": m.PINS,
              "issued_utc": "2026-12-19T12:00:00Z", "expires_utc": "2026-12-19T12:30:00Z"}
    record.update(changes)
    return json.dumps(record).encode()


def direct(worker, index, seconds):
    return worker(index, time.monotonic() + 5)


class GateTests(unittest.TestCase):
    def assert_safe(self, result):
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["network_requests"], 0)
        self.assertNotIn("PRIVATE_FIXTURE", json.dumps(result))
        for flag in m.FLAGS:
            self.assertIs(result[flag], False)

    def invoke(self, custody, raw=None, digest=None, numeric=403, supervisor=direct, now=NOW):
        raw = fixture() if raw is None else raw
        result = m._run(raw, m._digest(raw) if digest is None else digest,
                        now, custody, numeric, supervisor)
        self.assert_safe(result)
        return result

    def test_exact_pins_and_gate(self):
        directory = Path(m.__file__).absolute().parent
        self.assertEqual(m._verify_code(directory, Path(m.__file__).name), SELF)
        with tempfile.TemporaryDirectory() as d:
            custody = Path(d).absolute()
            result = self.invoke(custody)
            self.assertEqual(result["diagnostic"]["http_status"], 403)
            self.assertTrue(result["synthetic_marker_consumed"])
            self.assertEqual(result["request_attempts_upper_bound"], 1)
            self.assertEqual((custody / m.MARKER).read_bytes(), (m._digest(fixture()) + "\n").encode())

    def test_distinct_approval_rejects_old_and_scope_changes(self):
        for changes in ({"intent": "laser-two-root-metadata-20261219-v1"},
                        {"synthetic_confirmation": 1}, {"live_execution_authorized": True},
                        {"scope": {**m.SCOPE, "index": False}},
                        {"scope": {**m.SCOPE, "max_attempts": 2}},
                        {"scope": {**m.SCOPE, "url": "PRIVATE_FIXTURE"}},
                        {"gate_sha256": "a" * 64}, {"dependency_sha256": {}},
                        {"extra": "PRIVATE_FIXTURE"}):
            with tempfile.TemporaryDirectory() as d:
                custody = Path(d).absolute()
                result = self.invoke(custody, fixture(**changes))
                self.assertEqual(result["reason"], "approval_record")
                self.assertEqual(result["synthetic_workers_started"], 0)
                self.assertFalse((custody / m.MARKER).exists())

    def test_digest_duplicate_and_size(self):
        with tempfile.TemporaryDirectory() as d:
            custody = Path(d).absolute()
            for raw, digest in ((fixture(), "b" * 64),
                                (b"x" * (m.MAX_RECORD + 1), None),
                                (fixture()[:-1] + b',"intent":"duplicate"}', None)):
                result = self.invoke(custody, raw, digest)
                self.assertIn(result["reason"], ("approval_digest", "approval_record"))
                self.assertFalse((custody / m.MARKER).exists())

    def test_approval_expiry(self):
        for changes in ({"expires_utc": "2026-12-19T12:00:00Z"},
                        {"issued_utc": "2026-12-19T12:01:00Z"},
                        {"expires_utc": "2026-12-19T12:30:01Z"},
                        {"expires_utc": "2026-12-19T12:30:00+00:00"}):
            with tempfile.TemporaryDirectory() as d:
                result = self.invoke(Path(d).absolute(), fixture(**changes))
                self.assertIn(result["reason"], ("approval_expiry", "approval_record"))
                self.assertEqual(result["synthetic_workers_started"], 0)

    def test_replay_marker_prevents_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            custody = Path(d).absolute()
            self.invoke(custody)
            marker = (custody / m.MARKER).read_bytes()
            result = self.invoke(custody, supervisor=lambda *args: self.fail("replay dispatched"))
            self.assertEqual(result["reason"], "approval_already_consumed")
            self.assertEqual(result["synthetic_workers_started"], 0)
            self.assertEqual((custody / m.MARKER).read_bytes(), marker)

    def test_concurrent_create_only(self):
        with tempfile.TemporaryDirectory() as d:
            custody = Path(d).absolute()
            def compete(_):
                try:
                    m._consume(custody, "a" * 64)
                    return "won"
                except m.Stop as exc:
                    return exc.args[0]
            with ThreadPoolExecutor(max_workers=4) as executor:
                results = list(executor.map(compete, range(4)))
            self.assertEqual(results.count("won"), 1)
            self.assertEqual(results.count("approval_already_consumed"), 3)

    def test_marker_failure_consumes_before_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            custody = Path(d).absolute()
            with patch.object(m.os, "fsync", side_effect=OSError("PRIVATE_FIXTURE")):
                result = self.invoke(custody, supervisor=lambda *args: self.fail("dispatched"))
            self.assertEqual(result["reason"], "marker_write_failed")
            self.assertTrue(result["synthetic_marker_consumed"])
            self.assertTrue((custody / m.MARKER).exists())

    def test_dependency_mutation(self):
        source = Path(m.__file__).absolute().parent
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d).absolute()
            for name in (*m.PINS, Path(m.__file__).name):
                (directory / name).write_bytes((source / name).read_bytes())
            self.assertEqual(m._verify_code(directory, Path(m.__file__).name), SELF)
            name = next(iter(m.PINS))
            (directory / name).write_bytes(b"tamper")
            with self.assertRaisesRegex(m.Stop, "^code_digest$"):
                m._verify_code(directory, Path(m.__file__).name)

    def test_bound_receipt_mutations(self):
        for changes in ({"index": False}, {"nonce": "replay"}, {"approval_digest": "a" * 64},
                        {"contract": "other"}, {"extra": "PRIVATE_FIXTURE"}):
            with tempfile.TemporaryDirectory() as d:
                def bad(worker, index, seconds):
                    return {**direct(worker, index, seconds), **changes}
                result = self.invoke(Path(d).absolute(), supervisor=bad)
                self.assertEqual(result["reason"], "untrusted_receipt")
                self.assertIsNone(result["diagnostic"])
                self.assertTrue(result["synthetic_marker_consumed"])
        for changes in ({"diagnostic": status.classify_status(0, 404)},
                        {"request_attempts_upper_bound": True}, {"live_execution_authorized": True}):
            with tempfile.TemporaryDirectory() as d:
                def bad(worker, index, seconds):
                    envelope = direct(worker, index, seconds)
                    envelope["receipt"].update(changes)
                    return envelope
                result = self.invoke(Path(d).absolute(), supervisor=bad)
                self.assertEqual(result["reason"], "untrusted_receipt")

    def test_cross_invocation_receipt_replay(self):
        old = []
        def capture(worker, index, seconds):
            old.append(direct(worker, index, seconds))
            return old[0]
        with tempfile.TemporaryDirectory() as d:
            self.invoke(Path(d).absolute(), supervisor=capture)
        with tempfile.TemporaryDirectory() as d:
            result = self.invoke(Path(d).absolute(), supervisor=lambda *args: old[0])
            self.assertEqual(result["reason"], "untrusted_receipt")
            self.assertIsNone(result["diagnostic"])

    def test_cleanup_or_timeout_never_retries(self):
        for supervisor, reason in ((lambda *args: transport._result("blocked", "deadline"), "deadline"),
                                   (lambda *args: (_ for _ in ()).throw(RuntimeError("PRIVATE_FIXTURE")),
                                    "worker_cleanup_unverified")):
            with tempfile.TemporaryDirectory() as d:
                custody = Path(d).absolute()
                result = self.invoke(custody, supervisor=supervisor)
                self.assertEqual(result["reason"], reason)
                self.assertEqual(result["synthetic_workers_started"], 1)
                self.assertTrue(result["synthetic_marker_consumed"])
                self.assertIsNone(result["diagnostic"])
                self.assertTrue((custody / m.MARKER).exists())

    def test_spawned_fake_and_200_stays_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            result = self.invoke(Path(d).absolute(), numeric=200, supervisor=transport._supervise)
            self.assertEqual(result["reason"], "http_200_unvalidated")
            self.assertEqual(result["diagnostic"]["http_status"], 200)
            self.assertFalse(result["root_schema_observed"])

    def test_cli_always_inert(self):
        for args in ([], ["--confirm-owner-one-shot-root-metadata-only", "PRIVATE_FIXTURE"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", m.__file__, *args],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 2)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["reason"], "activation_not_implemented")
            self.assertEqual(payload["synthetic_workers_started"], 0)
            self.assert_safe(payload)


if __name__ == "__main__":
    unittest.main()
