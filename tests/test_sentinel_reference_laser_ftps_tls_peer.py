import os
import ssl
import unittest
from unittest.mock import patch
from scripts import sentinel_reference_laser_ftps_tls_peer as tls

class Stream:
    def __init__(self, chunks=(), peer=("192.0.2.1", 21)):
        self.chunks = list(chunks)
        self.peer = peer
        self.closed = 0
        self.timeout = None
        self.tls_version = "TLSv1.3"
        self.cert = {"subjectAltName": (("DNS", tls.HOST),)}
        self.fail = False

    def getpeername(self):
        return self.peer

    def settimeout(self, value):
        self.timeout = value

    def recv(self, cap):
        return self.chunks.pop(0)

    def do_handshake(self):
        if self.fail:
            raise ssl.SSLError("private detail")

    def getpeercert(self):
        return self.cert

    def version(self):
        return self.tls_version

    def close(self):
        self.closed += 1

class Context:
    verify_mode = ssl.CERT_REQUIRED
    check_hostname = True
    hostname_checks_common_name = False
    keylog_filename = None

    def __init__(self, secured):
        self.secured = secured
        self.calls = []
        self.loaded = []

    def load_default_certs(self, purpose):
        self.loaded.append(purpose)

    def wrap_socket(self, raw, **kwargs):
        self.calls.append((raw, kwargs))
        return self.secured

class Tests(unittest.TestCase):
    def setUp(self):
        self.raw = Stream([b"234 OK\r\n"])
        self.control = Stream([b"229 Entering (|||2021|)\r\n", b"150 OK\r\n", b"226 OK\r\n"])
        self.data = Stream(peer=("192.0.2.1", 2021))
        self.protected = Stream([b"data", b""], self.data.peer)
        self.ctx1 = Context(self.control)
        self.ctx2 = Context(self.protected)
        self.env = patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.factory = patch.object(tls.ssl, "SSLContext", side_effect=[self.ctx1, self.ctx2])
        self.mock = self.factory.start()
        self.addCleanup(self.factory.stop)
        self.boundary = tls.TLSBoundary(self.raw, lambda: 0)
        self.addCleanup(self.boundary.close)

    def upgrade(self):
        self.assertEqual(self.boundary.receive_control(), (234, None))
        self.boundary.upgrade_control()

    def prepare(self):
        self.upgrade()
        self.assertEqual(self.boundary.receive_control(), (229, 2021))
        self.assertEqual(self.boundary.receive_control(), (150, None))

    def reject(self, action):
        with self.assertRaises(tls.Stop):
            action()
        self.assertEqual(self.raw.closed, 1)
        with self.assertRaises(tls.Stop):
            self.boundary.receive_control()

    def test_success(self):
        self.prepare()
        self.assertEqual(self.boundary.receive_listing(self.data), b"data")
        self.assertEqual(self.boundary.receive_control(), (226, None))
        self.assertEqual(self.data.closed, 1)
        self.assertEqual(self.protected.closed, 1)
        self.boundary.close()
        self.assertEqual(self.control.closed, 1)
        self.assertEqual(self.raw.closed, 1)

    def test_context_policy(self):
        self.prepare()
        self.boundary.receive_listing(self.data)
        for ctx in (self.ctx1, self.ctx2):
            self.assertEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_2)
            self.assertEqual(ctx.maximum_version, ssl.TLSVersion.TLSv1_3)
            self.assertFalse(ctx.hostname_checks_common_name)
            self.assertEqual(ctx.loaded, [ssl.Purpose.SERVER_AUTH])
            self.assertEqual(ctx.calls[0][1], dict(server_hostname=tls.HOST,
                do_handshake_on_connect=False, suppress_ragged_eofs=False))
        self.assertEqual(self.mock.call_count, 2)

    def test_no_234(self):
        self.reject(self.boundary.upgrade_control)
        self.mock.assert_not_called()

    def test_repeat_upgrade(self):
        self.upgrade()
        self.reject(self.boundary.upgrade_control)
        self.assertEqual(self.mock.call_count, 1)

    def test_no_cert(self):
        self.control.cert = {}
        self.boundary.receive_control()
        self.reject(self.boundary.upgrade_control)
        self.assertEqual(self.control.closed, 1)

    def test_old_tls(self):
        self.control.tls_version = "TLSv1.1"
        self.boundary.receive_control()
        self.reject(self.boundary.upgrade_control)

    def test_control_different_peer(self):
        self.control.peer = ("192.0.2.2", 21)
        self.boundary.receive_control()
        self.reject(self.boundary.upgrade_control)

    def test_handshake_failure(self):
        self.control.fail = True
        self.boundary.receive_control()
        with self.assertRaisesRegex(tls.Stop, "^tls_handshake_failed$"):
            self.boundary.upgrade_control()
        self.assertEqual(self.control.closed, 1)
        self.assertEqual(self.raw.closed, 1)

    def test_data_wrong_ip(self):
        self.prepare()
        self.data.peer = ("192.0.2.2", 2021)
        self.reject(lambda: self.boundary.receive_listing(self.data))
        self.assertEqual(self.data.closed, 1)
        self.assertEqual(self.mock.call_count, 1)

    def test_data_wrong_port(self):
        self.prepare()
        self.data.peer = ("192.0.2.1", 2022)
        self.reject(lambda: self.boundary.receive_listing(self.data))

    def test_data_changed_after_wrap(self):
        self.prepare()
        self.protected.peer = ("192.0.2.1", 2022)
        self.reject(lambda: self.boundary.receive_listing(self.data))
        self.assertEqual(self.protected.closed, 1)

    def test_data_without_150(self):
        self.upgrade()
        self.boundary.receive_control()
        self.reject(lambda: self.boundary.receive_listing(self.data))

    def test_repeat_listing(self):
        self.prepare()
        self.boundary.receive_listing(self.data)
        new = Stream(peer=self.data.peer)
        self.reject(lambda: self.boundary.receive_listing(new))
        self.assertEqual(new.closed, 1)
        self.assertEqual(self.mock.call_count, 2)

    def test_plain_epsv(self):
        self.raw.chunks = [b"229 (|||2021|)\r\n"]
        self.reject(self.boundary.receive_control)

    def test_repeated_epsv(self):
        self.upgrade()
        self.boundary.receive_control()
        self.control.chunks = [b"229 (|||2021|)\r\n"]
        self.reject(self.boundary.receive_control)

    def test_env_override(self):
        self.boundary.receive_control()
        os.environ["SSLKEYLOGFILE"] = "unused"
        self.reject(self.boundary.upgrade_control)
        self.mock.assert_not_called()

    def test_context_hostname_off(self):
        self.ctx1.check_hostname = False
        self.boundary.receive_control()
        self.reject(self.boundary.upgrade_control)

    def test_context_cert_off(self):
        self.ctx1.verify_mode = ssl.CERT_NONE
        self.boundary.receive_control()
        self.reject(self.boundary.upgrade_control)

    def test_ragged_eof(self):
        self.prepare()
        def bad(cap):
            raise ssl.SSLEOFError("private detail")
        self.protected.recv = bad
        self.reject(lambda: self.boundary.receive_listing(self.data))
        self.assertEqual(self.protected.closed, 1)

    def test_deadline(self):
        self.boundary.receive_control()
        self.boundary._reader._clock = lambda: 11
        self.reject(self.boundary.upgrade_control)
        self.mock.assert_not_called()

    def test_close_failure(self):
        self.prepare()
        def bad():
            raise OSError("private detail")
        self.protected.close = bad
        self.reject(lambda: self.boundary.receive_listing(self.data))
        self.assertEqual(self.control.closed, 1)

    def test_bad_initial_peer(self):
        raw = Stream(peer=("example.com", 21))
        with self.assertRaises(tls.Stop):
            tls.TLSBoundary(raw)
        self.assertEqual(raw.closed, 1)

    def test_ipv6_scope_rejected(self):
        raw = Stream(peer=("fe80::1", 21, 0, 3))
        with self.assertRaises(tls.Stop):
            tls.TLSBoundary(raw)
        self.assertEqual(raw.closed, 1)

    def test_close_idempotent(self):
        self.boundary.close()
        self.boundary.close()
        self.assertEqual(self.raw.closed, 1)
