"""Fixed artificial explicit-FTPS loopback rehearsal, not a provider adapter.

Only ephemeral listeners on numeric 127.0.0.1; no DNS, caller-controlled
endpoint, provider, credentials, persistent data, or production activation.
"""
from contextlib import ExitStack
import socket
import ssl
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_ftps_control_reader as reader_lib
from scripts import sentinel_reference_laser_ftps_tls_peer as tls
from scripts import sentinel_reference_laser_ftps_connected_rehearsal as connected
from scripts import sentinel_reference_laser_ftps_mlsd_rehearsal as wire
from test_sentinel_reference_laser_ftps_native_tls_rehearsal import PKI, NAME

HOST = "127.0.0.1"
PAYLOAD = b"type=file;size=42; tile.tif\r\ntype=dir; folder\r\n"
BUDGET = 5
SCENARIOS = frozenset({"complete", "greeting_failed", "auth_failed", "epsv_invalid",
                       "epsv_wrong_port", "mlsd_failed", "no_reuse", "ragged_data",
                       "transfer_failed", "quit_failed", "ragged_control", "bad_listing",
                       "oversized_data", "stalled_greeting"})


def remaining(deadline):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("fixture deadline")
    return left


def listener(stack, deadline):
    sock = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
    sock.settimeout(remaining(deadline))
    sock.bind((HOST, 0))
    sock.listen(1)
    return sock


def connect(stack, port, expected, deadline):
    if type(port) is not int or port != expected or not 1024 <= port <= 65535:
        raise ValueError("fixture port rejected")
    sock = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
    sock.settimeout(remaining(deadline))
    sock.connect((HOST, port))
    if sock.getpeername() != (HOST, port):
        raise ValueError("fixture peer rejected")
    return sock


def accept(stack, sock, deadline):
    sock.settimeout(remaining(deadline))
    raw, peer = sock.accept()
    stack.enter_context(raw)
    if peer[0] != HOST:
        raise ValueError("fixture peer rejected")
    raw.settimeout(remaining(deadline))
    return raw


def send(sock, data, deadline):
    sock.settimeout(remaining(deadline))
    sock.sendall(data)
    remaining(deadline)


def read_command(sock, expected, deadline):
    raw = bytearray()
    for _ in range(64):
        sock.settimeout(remaining(deadline))
        chunk = sock.recv(1)
        if not chunk:
            raise ValueError("fixture command EOF")
        raw.extend(chunk)
        if raw.endswith(b"\r\n"):
            if bytes(raw) != expected:
                raise ValueError("fixture command mismatch")
            return
    raise ValueError("fixture command budget")


def protect(stack, ctx, raw, deadline, server=False, session=None):
    raw.settimeout(remaining(deadline))
    if server:
        sock = ctx.wrap_socket(raw, server_side=True, do_handshake_on_connect=False,
                               suppress_ragged_eofs=False)
    else:
        sock = ctx.wrap_socket(raw, server_hostname=NAME, session=session,
                               do_handshake_on_connect=False, suppress_ragged_eofs=False)
    stack.enter_context(sock)
    sock.settimeout(remaining(deadline))
    sock.do_handshake()
    remaining(deadline)
    if sock.version() not in ("TLSv1.2", "TLSv1.3") or sock.getpeername()[0] != HOST:
        raise ValueError("fixture TLS peer")
    if not server and not sock.getpeercert():
        raise ValueError("fixture TLS certificate")
    return sock


def finish(stack, sock, deadline):
    sock.settimeout(remaining(deadline))
    plain = sock.unwrap()
    stack.enter_context(plain)
    plain.close()
    remaining(deadline)


def abrupt(sock):
    # Close the underlying socket without TLS close_notify.
    socket.close(sock.detach())


class FixtureServer:
    def __init__(self, pki, version, scenario, control_listener, deadline):
        self.pki = pki
        self.version = version
        self.scenario = scenario
        self.listener = control_listener
        self.deadline = deadline
        self.port = None
        self.complete = False
        self.data_accepted = False
        self.resumed = False
        self.commands = []

    def step(self, sock, index, reply):
        command = connected.COMMANDS[index][0]
        read_command(sock, command, self.deadline)
        self.commands.append(index)
        send(sock, reply, self.deadline)

    def serve(self):
        try:
            with ExitStack() as stack:
                raw = accept(stack, self.listener, self.deadline)
                if self.scenario == "stalled_greeting":
                    # Wait for a byte the client must never send before 220.
                    raw.settimeout(remaining(self.deadline))
                    raw.recv(1)
                    return
                if self.scenario == "greeting_failed":
                    send(raw, b"421 fixture\r\n", self.deadline)
                    return
                send(raw, b"220 fixture\r\n", self.deadline)
                self.step(raw, 0, b"234 fixture\r\n")
                ctx = self.pki.server(version=self.version)
                control = protect(stack, ctx, raw, self.deadline, server=True)
                self.step(control, 1, b"331 fixture\r\n")
                self.step(control, 2, b"530 fixture\r\n" if self.scenario == "auth_failed" else b"230 fixture\r\n")
                if self.scenario == "auth_failed":
                    return
                for index in (3, 4, 5):
                    self.step(control, index, b"200 fixture\r\n")
                # Listener comes into existence only after EPSV is received.
                read_command(control, connected.COMMANDS[6][0], self.deadline)
                self.commands.append(6)
                data_listener = listener(stack, self.deadline)
                self.port = data_listener.getsockname()[1]
                advertised = self.port
                if self.scenario == "epsv_wrong_port":
                    advertised = 1024 if self.port != 1024 else 1025
                reply = (b"229 invalid\r\n" if self.scenario == "epsv_invalid"
                         else f"229 (|||{advertised}|)\r\n".encode("ascii"))
                send(control, reply, self.deadline)
                if self.scenario in ("epsv_invalid", "epsv_wrong_port"):
                    return
                data_raw = accept(stack, data_listener, self.deadline)
                self.data_accepted = True
                self.step(control, 7, b"550 fixture\r\n" if self.scenario == "mlsd_failed" else b"150 fixture\r\n")
                if self.scenario == "mlsd_failed":
                    return
                data_ctx = self.pki.server(version=self.version) if self.scenario == "no_reuse" else ctx
                data = protect(stack, data_ctx, data_raw, self.deadline, server=True)
                self.resumed = data.session_reused
                if self.scenario == "no_reuse":
                    return
                payload = (b"x" * (reader_lib.MAX_LISTING_BYTES + 1) if self.scenario == "oversized_data"
                           else b"invalid listing\r\n" if self.scenario == "bad_listing" else PAYLOAD)
                send(data, payload, self.deadline)
                if self.scenario == "ragged_data":
                    abrupt(data)
                    return
                finish(stack, data, self.deadline)
                send(control, b"426 fixture\r\n" if self.scenario == "transfer_failed" else b"226 fixture\r\n", self.deadline)
                if self.scenario == "transfer_failed":
                    return
                self.step(control, 8, b"500 fixture\r\n" if self.scenario == "quit_failed" else b"221 fixture\r\n")
                if self.scenario == "quit_failed":
                    return
                if self.scenario == "ragged_control":
                    abrupt(control)
                    return
                finish(stack, control, self.deadline)
            self.complete = True
        except Exception:
            # Result is never accepted after a peer exception.
            self.complete = False


def rehearsal(pki, version, scenario):
    """Fixed test-only socket orchestration, terminal projection after both closes."""
    if scenario not in SCENARIOS or version not in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
        raise ValueError("fixture scenario rejected")
    deadline = time.monotonic() + BUDGET
    reason, payload = "fixture_failed", None
    attempts = 0
    data_connected = resumed = False
    server = worker = None
    try:
        with ExitStack() as stack:
            control_listener = listener(stack, deadline)
            port = control_listener.getsockname()[1]
            server = FixtureServer(pki, version, scenario, control_listener, deadline)
            worker = threading.Thread(target=server.serve, daemon=True)
            worker.start()
            raw = connect(stack, port, port, deadline)
            reader = reader_lib.ControlReader(raw)
            reader._end = min(reader._end, deadline)
            if reader.receive() != (220, None):
                raise ValueError("fixture greeting")
            ctx = pki.client()
            control = raw
            for index, (command, codes) in enumerate(connected.COMMANDS):
                attempts += 1
                send(control, command, deadline)
                code, advertised = reader.receive()
                if code not in codes or ((index == 6) != (advertised is not None)):
                    raise ValueError("fixture reply")
                if index == 0:
                    control = protect(stack, ctx, raw, deadline)
                    reader._stream = control
                elif index == 6:
                    # Fixture port must be bound by the local server, not arbitrary.
                    data_raw = connect(stack, advertised, server.port, deadline)
                    data_connected = True
                    if tls._peer(data_raw)[0] != tls._peer(control)[0]:
                        raise ValueError("fixture data peer")
                elif index == 7:
                    data = protect(stack, ctx, data_raw, deadline, session=control.session)
                    resumed = data.session_reused
                    if not resumed:
                        raise ValueError("fixture session required")
                    payload = reader.receive_listing_bytes(data)
                    finish(stack, data, deadline)
                    if reader.receive() != (226, None):
                        raise ValueError("fixture transfer")
                elif index == 8:
                    finish(stack, control, deadline)
            reason = "fixture_complete"
    except Exception:
        reason = "fixture_failed"
    finally:
        if worker is not None:
            worker.join(max(0, deadline - time.monotonic()) + 0.5)
            if worker.is_alive():
                reason = "fixture_cleanup_unverified"
            elif not server.complete:
                reason = "fixture_failed"
        if time.monotonic() >= deadline:
            reason = "fixture_deadline"
    census = None
    if reason == "fixture_complete":
        try:
            census = wire._parse_wire(payload)
        except Exception:
            reason = "fixture_projection_failed"
    return {"reason": reason, "synthetic_census": census, "attempts": attempts,
            "data_connected": data_connected, "session_reused": resumed,
            "server_session_reused": server.resumed if server else False,
            "server_data_accepted": server.data_accepted if server else False,
            "server_commands": server.commands if server else [],
            "server_exited": worker is not None and not worker.is_alive(),
            "actual_provider_requests": 0, "live_execution_authorized": False}


class LoopbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="ftps-loopback-fixture-")
        cls.addClassCleanup(temp.cleanup)
        cls.pki = PKI(temp.name)

    def setUp(self):
        env = patch.dict("os.environ", {key: "" for key in ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE")})
        env.start()
        self.addCleanup(env.stop)
        # Exact loopback sockets only. Block name lookup and any nonliteral bind/connect.
        original_connect = socket.socket.connect
        original_bind = socket.socket.bind
        def checked_connect(sock, address):
            if type(address) is not tuple or len(address) != 2 or address[0] != HOST:
                raise AssertionError("non-loopback connect forbidden")
            return original_connect(sock, address)
        def checked_bind(sock, address):
            if address != (HOST, 0):
                raise AssertionError("non-ephemeral loopback bind forbidden")
            return original_bind(sock, address)
        for target, replacement in (("socket.socket.connect", checked_connect),
                                    ("socket.socket.bind", checked_bind),
                                    ("socket.getaddrinfo", lambda *a, **k: self.fail("DNS forbidden"))):
            guard = patch(target, replacement)
            guard.start()
            self.addCleanup(guard.stop)

    def run_fixture(self, scenario, version=ssl.TLSVersion.TLSv1_2):
        result = rehearsal(self.pki, version, scenario)
        self.assertTrue(result["server_exited"], result)
        self.assertEqual(result["actual_provider_requests"], 0)
        self.assertFalse(result["live_execution_authorized"])
        return result

    def complete(self, version):
        result = self.run_fixture("complete", version)
        self.assertEqual(result["reason"], "fixture_complete", result)
        self.assertEqual(result["synthetic_census"]["declared_file_bytes"], 42)
        self.assertEqual(result["synthetic_census"]["entries"], 2)
        self.assertEqual(result["attempts"], 9)
        self.assertEqual(result["server_commands"], list(range(9)))
        self.assertTrue(result["session_reused"])
        self.assertTrue(result["server_session_reused"])
        self.assertTrue(result["server_data_accepted"])

    def blocked(self, scenario, attempts):
        result = self.run_fixture(scenario)
        self.assertNotEqual(result["reason"], "fixture_complete", result)
        self.assertIsNone(result["synthetic_census"])
        self.assertEqual(result["attempts"], attempts, result)
        return result

    def test_tls12(self): self.complete(ssl.TLSVersion.TLSv1_2)
    def test_tls13(self): self.complete(ssl.TLSVersion.TLSv1_3)
    def test_greeting(self): self.blocked("greeting_failed", 0)
    def test_auth(self): self.blocked("auth_failed", 3)
    def test_invalid_epsv(self):
        self.assertFalse(self.blocked("epsv_invalid", 7)["data_connected"])
    def test_wrong_port(self):
        self.assertFalse(self.blocked("epsv_wrong_port", 7)["data_connected"])
    def test_mlsd_rejected(self): self.blocked("mlsd_failed", 8)
    def test_no_session_reuse(self):
        self.assertFalse(self.blocked("no_reuse", 8)["session_reused"])
    def test_ragged_data(self): self.blocked("ragged_data", 8)
    def test_transfer_failed(self): self.blocked("transfer_failed", 8)
    def test_quit_failed(self): self.blocked("quit_failed", 9)
    def test_ragged_control(self): self.blocked("ragged_control", 9)
    def test_bad_listing(self): self.blocked("bad_listing", 9)
    def test_oversized_data(self): self.blocked("oversized_data", 8)
    def test_stalled_greeting(self):
        self.assertEqual(self.blocked("stalled_greeting", 0)["reason"], "fixture_deadline")
    def test_port_guard(self):
        with ExitStack() as stack:
            with self.assertRaises(ValueError):
                connect(stack, 2345, 3456, time.monotonic()+1)
