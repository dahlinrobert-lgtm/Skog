"""Inert native connected-stream candidate; only artificial local FTPS.

No socket creation/connect/DNS, provider endpoint, real credential input,
system trust loading, owner approval or activation. A separate fixture owns
listener creation and the hard supervisor deadline.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"native_fixture_only","network_requests":0}')
    raise SystemExit(2)

import hashlib
import math
import os
import socket
import ssl
import time

from . import sentinel_reference_laser_ftps_connected_rehearsal as connected
from . import sentinel_reference_laser_ftps_control_reader as reader_lib
from . import sentinel_reference_laser_ftps_mlsd_rehearsal as wire
from . import sentinel_reference_laser_ftps_tls_peer as tls

FIXTURE_IP = "127.0.0.1"
FIXTURE_NAME = "ftps-fixture.invalid"
MAX_SECONDS = 10
Stop = reader_lib.Stop


def _port(value):
    return type(value) is int and 1024 <= value <= 65535


def _raw_peer(stream, port):
    if (type(stream) is not socket.socket or not _port(port)
            or stream.family != socket.AF_INET or stream.type != socket.SOCK_STREAM
            or stream.getpeername() != (FIXTURE_IP, port)):
        raise Stop("native_fixture_peer")


def _context_policy(ctx):
    if (type(ctx) is not ssl.SSLContext or ctx.protocol != ssl.PROTOCOL_TLS_CLIENT
            or any(os.environ.get(k) for k in ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE"))):
        raise Stop("native_fixture_context")
    tls._validate_context(ctx)


class NativeFixtureSession:
    """One exact loopback control and data stream, with fixture-only credentials.

    On valid stage entry, custody of an exact raw socket transfers even on
    rejection. Invalid stage/type never transfers custody; caller must close it.
    No successful aggregate until clean TLS shutdown, terminal FTP replies,
    bounded parser checks and descriptor closure. Caller must independently
    verify fixture listener/worker cleanup; no hard process deadline here.
    """
    def __init__(self, control, expected_control_port, context, timeout_seconds=MAX_SECONDS):
        self._handles = []
        self._closed = False
        self._phase = "init"
        self._attempts = 0
        self._resumed = False
        self._ctx = context
        self._control_port = expected_control_port
        self._data_port = None
        self._reader = None
        if type(control) is not socket.socket:
            raise Stop("native_fixture_socket_required")
        self._adopt(control)
        try:
            if (type(timeout_seconds) not in (int, float)
                    or not math.isfinite(timeout_seconds)
                    or not 0 < timeout_seconds <= MAX_SECONDS):
                raise Stop("native_fixture_deadline")
            _raw_peer(control, expected_control_port)
            _context_policy(context)
            self._reader = reader_lib.ControlReader(control)
            self._reader._end = min(self._reader._end, time.monotonic() + timeout_seconds)
            self._phase = "ready"
        except Exception:
            self._fail("native_fixture_init")

    def _adopt(self, stream):
        if not any(stream is s for s in self._handles):
            self._handles.append(stream)

    def close(self):
        if self._closed:
            return
        self._closed = True
        self._phase = "closed"
        failed = False
        for stream in reversed(self._handles):
            try:
                stream.close()
                if stream.fileno() != -1:
                    failed = True
            except Exception:
                failed = True
        self._handles.clear()
        if failed:
            raise Stop("native_fixture_cleanup")

    def _fail(self, reason):
        self.close()
        raise Stop(reason) from None

    def _require(self, phase):
        if self._phase != phase or self._closed:
            self._fail("native_fixture_phase")

    def _remaining(self):
        return self._reader._remaining()

    def _wrap(self, raw, port, session=None):
        _raw_peer(raw, port)
        _context_policy(self._ctx)
        raw.settimeout(self._remaining())
        secured = self._ctx.wrap_socket(
            raw, server_hostname=FIXTURE_NAME, session=session,
            do_handshake_on_connect=False, suppress_ragged_eofs=False)
        self._adopt(secured)
        secured.settimeout(self._remaining())
        secured.do_handshake()
        self._remaining()
        if (type(secured) is not ssl.SSLSocket or secured.context is not self._ctx
                or secured.server_hostname != FIXTURE_NAME
                or secured.getpeername() != (FIXTURE_IP, port)
                or secured.version() not in ("TLSv1.2", "TLSv1.3")
                or not secured.getpeercert()
                or secured.session_reused is not (session is not None)):
            raise Stop("native_fixture_tls")
        return secured

    def _step(self, index):
        command, codes = connected.COMMANDS[index]
        stream = self._reader._stream
        if (index == 0 and type(stream) is not socket.socket
                or index != 0 and type(stream) is not ssl.SSLSocket):
            raise Stop("native_fixture_command_phase")
        stream.settimeout(self._remaining())
        self._attempts += 1
        if stream.sendall(command) is not None:
            raise Stop("native_fixture_send")
        self._remaining()
        code, port = self._reader.receive()
        if code not in codes or ((index == 6) != (port is not None)):
            raise Stop("native_fixture_reply")
        return port

    def prepare(self):
        """Return synthetic EPSV port only after the fixed first seven commands."""
        self._require("ready")
        try:
            if self._reader.receive() != (220, None):
                raise Stop("native_fixture_greeting")
            self._step(0)
            self._reader._stream = self._wrap(self._reader._stream, self._control_port)
            for index in range(1, 7):
                port = self._step(index)
            if not _port(port) or port == self._control_port:
                raise Stop("native_fixture_epsv")
            self._data_port = port
            self._phase = "data_expected"
            return port
        except Exception:
            self._fail("native_fixture_prepare_failed")

    def _finish_tls(self, secured):
        secured.settimeout(self._remaining())
        plain = secured.unwrap()
        self._adopt(plain)
        plain.close()
        if plain.fileno() != -1:
            raise Stop("native_fixture_cleanup")
        self._remaining()

    def complete(self, data, expected_fixture_port):
        """Consume exactly one data socket only after verified EPSV.

        The expected fixture port is supplied independently by the synthetic
        listener owner, not inferred from the reply. No connection is opened.
        """
        self._require("data_expected")
        if type(data) is not socket.socket:
            self._fail("native_fixture_socket_required")
        self._adopt(data)
        try:
            if not _port(expected_fixture_port) or expected_fixture_port != self._data_port:
                raise Stop("native_fixture_epsv_binding")
            _raw_peer(data, self._data_port)
            control = self._reader._stream
            if type(control) is not ssl.SSLSocket or control.context is not self._ctx:
                raise Stop("native_fixture_control")
            self._step(7)
            session = control.session
            if type(session) is not ssl.SSLSession:
                raise Stop("native_fixture_session")
            secured = self._wrap(data, self._data_port, session)
            if secured.version() != control.version():
                raise Stop("native_fixture_tls_version")
            self._resumed = True
            raw = self._reader.receive_listing_bytes(secured)
            self._finish_tls(secured)
            if self._reader.receive() != (226, None):
                raise Stop("native_fixture_completion")
            self._step(8)
            self._finish_tls(control)
            census = wire._parse_wire(raw)
            digest = hashlib.sha256(raw).hexdigest()
            self.close()
            self._remaining()
        except Exception:
            self._fail("native_fixture_complete_failed")
        return {
            "status": "blocked", "reason": "synthetic_native_connected_complete",
            "synthetic_census": census, "synthetic_listing_sha256": digest,
            "synthetic_command_attempts": self._attempts,
            "synthetic_data_session_reused": self._resumed,
            "synthetic_client_handles_closed": True,
            "actual_provider_requests": 0, "actual_credentials_accessed": False,
            "listing_authorized": False, "download_authorized": False,
        }
