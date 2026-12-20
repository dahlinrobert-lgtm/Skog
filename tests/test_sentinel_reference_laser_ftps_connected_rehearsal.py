import hashlib
import unittest
from unittest.mock import patch
from scripts import sentinel_reference_laser_ftps_connected_rehearsal as r

PAYLOAD = b"type=file;size=42; tile.tif\r\ntype=dir; folder\r\n"
REPLIES = [b"331 fixture\r\n", b"230 fixture\r\n", b"200 ok\r\n",
           b"200 ok\r\n", b"200 ok\r\n", b"229 (|||2021|)\r\n",
           b"150 start\r\n", b"226 complete\r\n", b"221 bye\r\n"]

class Tests(unittest.TestCase):
    def setUp(self):
        self.raw = r.FixtureStream([b"220 ready\r\n", b"234 TLS\r\n"])
        self.control = r.FixtureStream(REPLIES)
        self.data = r.FixtureStream([], ("192.0.2.1", 2021))
        self.protected = r.FixtureStream([PAYLOAD, b""], self.data.peer)
        self.raw.secured = self.control
        self.data.secured = self.protected
        self.now = 0
        self.scope = dict(r.discovery.SCOPE)
        self.native = patch("scripts.sentinel_reference_laser_ftps_tls_peer._context",
                            side_effect=AssertionError("native TLS forbidden"))
        self.guard = self.native.start()
        self.addCleanup(self.native.stop)

    def run_case(self):
        result = r.rehearse_connected(self.scope, self.raw, self.data, lambda: self.now)
        self.guard.assert_not_called()
        return result

    def blocked(self, attempts, reason=None):
        result = self.run_case()
        self.assertIsNone(result["synthetic_census"])
        self.assertIsNone(result["synthetic_listing_sha256"])
        self.assertEqual(result["synthetic_command_attempts"], attempts)
        self.assertFalse(result["actual_command_execution_authorized"])
        self.assertFalse(result["live_execution_authorized"])
        if reason:
            self.assertEqual(result["reason"], reason)
        return result

    def test_complete(self):
        result = self.run_case()
        self.assertEqual(result["reason"], "synthetic_connected_rehearsal_complete")
        self.assertEqual(result["synthetic_listing_sha256"], hashlib.sha256(PAYLOAD).hexdigest())
        self.assertIsNotNone(result["synthetic_census"])
        self.assertEqual(result["synthetic_command_attempts"], 9)
        self.assertEqual(self.raw.sent, [b"AUTH TLS\r\n"])
        self.assertEqual(self.control.sent, [c for c, _ in r.COMMANDS[1:]])
        self.assertEqual([x.closed for x in (self.raw,self.control,self.data,self.protected)], [1]*4)
        self.assertEqual(result["network_requests"], 0)

    def test_125(self):
        self.control.chunks[6] = b"125 start\r\n"
        self.assertIsNotNone(self.run_case()["synthetic_census"])

    def test_scope(self):
        self.scope["listing_limit"] = 2
        self.blocked(0, "synthetic_scope_mismatch")
        self.assertEqual(self.raw.closed, 0)
        self.assertEqual(self.data.closed, 0)

    def test_nonfixture(self):
        self.data = object()
        self.blocked(0, "synthetic_stream_required")
        self.assertEqual(self.raw.closed, 0)

    def test_alias(self):
        self.data = self.raw
        self.blocked(0)
        self.assertEqual(self.raw.closed, 1)

    def test_greeting(self):
        self.raw.chunks[0] = b"421 no\r\n"
        self.blocked(0)
        self.assertEqual(self.data.closed, 1)

    def test_auth_tls(self):
        self.raw.chunks[1] = b"500 no\r\n"
        self.blocked(1)
        self.assertEqual(self.control.sent, [])

    def test_tls_cert(self):
        self.control.cert = {}
        self.blocked(1, "synthetic_control_tls_failed")
        self.assertEqual(self.control.sent, [])

    def test_user(self):
        self.control.chunks[0] = b"230 unexpected\r\n"
        self.blocked(2)

    def test_pass(self):
        self.control.chunks[1] = b"530 denied\r\n"
        self.blocked(3)

    def test_pbsz(self):
        self.control.chunks[2] = b"500 no\r\n"
        self.blocked(4)

    def test_prot(self):
        self.control.chunks[3] = b"500 no\r\n"
        self.blocked(5)

    def test_type(self):
        self.control.chunks[4] = b"500 no\r\n"
        self.blocked(6)

    def test_epsv(self):
        self.control.chunks[5] = b"227 no\r\n"
        self.blocked(7)

    def test_mlsd(self):
        self.control.chunks[6] = b"550 no\r\n"
        self.blocked(8)
        self.assertEqual(self.data.closed, 1)

    def test_wrong_data_peer(self):
        self.data.peer = ("192.0.2.2", 2021)
        self.blocked(7, "synthetic_data_peer_failed")
        self.assertNotIn(b"MLSD\r\n", self.control.sent)

    def test_wrong_data_port(self):
        self.data.peer = ("192.0.2.1", 2022)
        self.blocked(7, "synthetic_data_peer_failed")

    def test_data_tls_cert(self):
        self.protected.cert = {}
        self.blocked(8, "synthetic_data_failed")

    def test_data_truncated(self):
        self.protected.chunks = [PAYLOAD]
        self.blocked(8, "synthetic_data_failed")

    def test_missing_226(self):
        self.control.chunks[7] = b"426 failed\r\n"
        self.blocked(8, "synthetic_transfer_incomplete")
        self.assertNotIn(b"QUIT\r\n", self.control.sent)

    def test_missing_221(self):
        self.control.chunks[8] = b"500 no\r\n"
        self.blocked(9)

    def test_cleanup_failure(self):
        with patch.object(self.control, "close", side_effect=OSError("private")):
            self.blocked(9, "synthetic_cleanup_failed")
        self.assertEqual(self.raw.closed, 1)

    def test_data_cleanup_failure(self):
        with patch.object(self.protected, "close", side_effect=OSError("private")):
            self.blocked(8, "synthetic_data_failed")
        self.assertEqual(self.raw.closed, 1)

    def test_bad_wire(self):
        self.protected.chunks = [b"type=file;size=2; ../bad\r\n", b""]
        self.blocked(9, "synthetic_projection_failed")

    def test_write_exception_no_retry(self):
        with patch.object(self.control, "sendall", side_effect=OSError("private")) as send:
            result = self.blocked(2, "synthetic_command_send_failed")
            send.assert_called_once()
            self.assertNotIn("private", str(result))

    def test_non_none_write(self):
        with patch.object(self.raw, "sendall", return_value=2) as send:
            self.blocked(1, "synthetic_command_send_failed")
            send.assert_called_once()

    def test_deadline_after_send(self):
        def slow(value):
            self.now = 11
        with patch.object(self.raw, "sendall", side_effect=slow) as send:
            self.blocked(1)
            send.assert_called_once()

    def test_deadline_after_cleanup(self):
        def slow():
            self.now = 11
        with patch.object(self.raw, "close", side_effect=slow):
            self.blocked(9, "synthetic_terminal_deadline")

    def test_unexpected_combined_reply(self):
        self.control.chunks[0] = b"331 fixture\r\n230 fixture\r\n"
        self.blocked(2)

    def test_no_native_context(self):
        self.raw.secured = object()
        self.blocked(0, "synthetic_connected_init")
        self.guard.assert_not_called()

    def test_wrapped_alias(self):
        self.data.secured = self.control
        self.blocked(0, "synthetic_connected_init")
        self.assertEqual(self.data.closed, 1)
        self.assertEqual(self.raw.closed, 1)

    def test_data_peer_changes_during_wrap(self):
        self.protected.peer = ("192.0.2.2", 2021)
        self.blocked(8, "synthetic_data_failed")
