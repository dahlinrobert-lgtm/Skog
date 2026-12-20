"""Actual native candidate on artificial loopback only; no provider dispatch."""
from contextlib import ExitStack
import hashlib
import pathlib
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_ftps_native_candidate as native
import test_sentinel_reference_laser_ftps_loopback_rehearsal as loop
from test_sentinel_reference_laser_ftps_native_tls_rehearsal import PKI


class NativeCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="native-candidate-fixture-")
        cls.addClassCleanup(temp.cleanup)
        cls.pki = PKI(temp.name)

    def setUp(self):
        env = patch.dict("os.environ", {key: "" for key in
                         ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE")})
        env.start()
        self.addCleanup(env.stop)
        orig_connect = socket.socket.connect
        orig_bind = socket.socket.bind

        def connect(sock, address):
            if type(address) is not tuple or len(address) != 2 or address[0] != loop.HOST:
                raise AssertionError("non-loopback connect forbidden")
            return orig_connect(sock, address)

        def bind(sock, address):
            if address != (loop.HOST, 0):
                raise AssertionError("nonfixture bind forbidden")
            return orig_bind(sock, address)

        for target, replacement in (("socket.socket.connect", connect),
                                    ("socket.socket.bind", bind),
                                    ("socket.getaddrinfo", lambda *a, **k: self.fail("DNS forbidden"))):
            guard = patch(target, replacement)
            guard.start()
            self.addCleanup(guard.stop)

    def run_fixture(self, scenario="complete", version=ssl.TLSVersion.TLSv1_2,
                    trust=True, bad_binding=False):
        result = None
        worker = server = session = raw = data = None
        deadline = time.monotonic() + loop.BUDGET
        with ExitStack() as stack:
            listener = loop.listener(stack, deadline)
            port = listener.getsockname()[1]
            server = loop.FixtureServer(self.pki, version, scenario, listener, deadline)
            worker = threading.Thread(target=server.serve, daemon=True)
            worker.start()
            try:
                raw = loop.connect(stack, port, port, deadline)
                session = native.NativeFixtureSession(raw, port, self.pki.client(trust),
                                                      loop.remaining(deadline))
                advertised = session.prepare()
                if advertised != server.port or bad_binding:
                    # Never connect to a mismatched fixture port.
                    data = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
                    session.complete(data, server.port if not bad_binding else port)
                else:
                    data = loop.connect(stack, advertised, server.port, deadline)
                    result = session.complete(data, server.port)
            except native.Stop:
                pass
            finally:
                if session is not None:
                    session.close()
                if raw is not None:
                    self.assertEqual(raw.fileno(), -1)
                if data is not None:
                    self.assertEqual(data.fileno(), -1)
                worker.join(max(0, deadline - time.monotonic()) + 0.5)
                self.assertFalse(worker.is_alive())
        return result, server, session

    def complete_version(self, version):
        result, server, session = self.run_fixture(version=version)
        self.assertIsNotNone(result)
        self.assertTrue(server.complete)
        self.assertTrue(server.resumed)
        self.assertEqual(server.commands, list(range(9)))
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["synthetic_command_attempts"], 9)
        self.assertTrue(result["synthetic_client_handles_closed"])
        self.assertTrue(result["synthetic_data_session_reused"])
        self.assertEqual(result["synthetic_census"]["declared_file_bytes"], 42)
        self.assertEqual(result["synthetic_census"]["entries"], 2)
        self.assertEqual(result["synthetic_listing_sha256"], hashlib.sha256(loop.PAYLOAD).hexdigest())
        self.assertEqual(result["actual_provider_requests"], 0)
        for key in ("actual_credentials_accessed", "listing_authorized", "download_authorized"):
            self.assertIs(result[key], False)
        with self.assertRaises(native.Stop):
            session.prepare()

    def blocked(self, scenario, sent, **kwargs):
        result, server, session = self.run_fixture(scenario, **kwargs)
        self.assertIsNone(result)
        self.assertEqual(server.commands, list(range(sent)))
        self.assertTrue(session._closed)
        return server

    def test_tls12(self): self.complete_version(ssl.TLSVersion.TLSv1_2)
    def test_tls13(self): self.complete_version(ssl.TLSVersion.TLSv1_3)
    def test_bad_greeting(self): self.blocked("greeting_failed", 0)
    def test_stalled_greeting(self): self.blocked("stalled_greeting", 0)
    def test_bad_auth(self): self.blocked("auth_failed", 3)
    def test_untrusted_certificate(self): self.blocked("complete", 1, trust=False)
    def test_epsv_invalid(self): self.blocked("epsv_invalid", 7)
    def test_epsv_mismatch(self):
        self.assertFalse(self.blocked("epsv_wrong_port", 7).data_accepted)
    def test_independent_port_binding(self):
        self.assertFalse(self.blocked("complete", 7, bad_binding=True).data_accepted)
    def test_mlsd_rejected(self): self.blocked("mlsd_failed", 8)
    def test_no_session_reuse(self): self.blocked("no_reuse", 8)
    def test_no_session_reuse_tls13(self):
        self.blocked("no_reuse", 8, version=ssl.TLSVersion.TLSv1_3)
    def test_ragged_data(self): self.blocked("ragged_data", 8)
    def test_transfer_failed(self): self.blocked("transfer_failed", 8)
    def test_quit_failed(self): self.blocked("quit_failed", 9)
    def test_ragged_control(self): self.blocked("ragged_control", 9)
    def test_invalid_listing(self): self.blocked("bad_listing", 9)
    def test_oversized_listing(self): self.blocked("oversized_data", 8)

    def test_context_policy(self):
        for mutate in (
            lambda ctx: setattr(ctx, "check_hostname", False),
            lambda ctx: setattr(ctx, "hostname_checks_common_name", True),
            lambda ctx: setattr(ctx, "minimum_version", ssl.TLSVersion.TLSv1_3),
        ):
            ctx = self.pki.client()
            mutate(ctx)
            with self.assertRaises(native.Stop):
                native._context_policy(ctx)
        ctx = self.pki.client()
        with patch.dict("os.environ", {"SSLKEYLOGFILE": "fixture"}):
            with self.assertRaises(native.Stop):
                native._context_policy(ctx)

    def test_closed_on_preflight_failure(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
            with self.assertRaises(native.Stop):
                native.NativeFixtureSession(raw, 23456, self.pki.client())
            self.assertEqual(raw.fileno(), -1)

    def test_invalid_timeouts_close_socket(self):
        for value in (True, 0, 11, float("nan"), float("inf")):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as raw:
                with self.assertRaises(native.Stop):
                    native.NativeFixtureSession(raw, 23456, self.pki.client(), value)
                self.assertEqual(raw.fileno(), -1)

    def test_wrong_control_port_closes_socket(self):
        deadline = time.monotonic() + 2
        with ExitStack() as stack:
            listener = loop.listener(stack, deadline)
            port = listener.getsockname()[1]
            raw = loop.connect(stack, port, port, deadline)
            loop.accept(stack, listener, deadline)
            with self.assertRaises(native.Stop):
                native.NativeFixtureSession(raw, 1024 if port != 1024 else 1025, self.pki.client())
            self.assertEqual(raw.fileno(), -1)

    def test_out_of_order_latches_closed(self):
        deadline = time.monotonic() + 2
        with ExitStack() as stack:
            listener = loop.listener(stack, deadline)
            port = listener.getsockname()[1]
            raw = loop.connect(stack, port, port, deadline)
            other = loop.accept(stack, listener, deadline)
            session = native.NativeFixtureSession(raw, port, self.pki.client())
            with self.assertRaises(native.Stop):
                session.complete(other, port)
            self.assertEqual(raw.fileno(), -1)
            self.assertNotEqual(other.fileno(), -1)  # invalid phase: caller owns input
            with self.assertRaises(native.Stop):
                session.prepare()

    def test_cli_inert(self):
        for args in ([], ["--activate"]):
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(pathlib.Path(native.__file__)), *args],
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout.strip(), b'{"status":"blocked","reason":"native_fixture_only","network_requests":0}')
            self.assertFalse(result.stderr)
