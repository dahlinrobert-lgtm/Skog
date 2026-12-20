"""Fixed command/reader/TLS composition for synthetic connected streams only.

No socket creation, DNS, connect, real credential parameter, directory choice,
or activation entry point. The caller supplies both artificial streams; native
TLS and the actual server's mode/port are not proven by this rehearsal.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import hashlib
import time

from . import sentinel_reference_laser_ftps_control_candidate as candidate
from . import sentinel_reference_laser_ftps_directory_discovery as discovery
from . import sentinel_reference_laser_ftps_mlsd_rehearsal as wire
from .sentinel_reference_laser_ftps_control_reader import Stop
from .sentinel_reference_laser_ftps_tls_peer import TLSBoundary, _peer, HOST

# Literal artificial credential strings only. Never pass actual secrets here.
COMMANDS = (
    (b"AUTH TLS\r\n", (234,)),
    (b"USER SYNTHETIC-FIXTURE\r\n", (331,)),
    (b"PASS SYNTHETIC-FIXTURE\r\n", (230,)),
    (b"PBSZ 0\r\n", (200,)),
    (b"PROT P\r\n", (200,)),
    (b"TYPE I\r\n", (200,)),
    (b"EPSV\r\n", (229,)),
    (b"MLSD\r\n", (125, 150)),
    (b"QUIT\r\n", (221,)),
)


class FixtureStream:
    """In-memory stream, never a socket; only exact instances are accepted."""
    def __init__(self, chunks, peer=("192.0.2.1", 21)):
        self.chunks = list(chunks)
        self.peer = peer
        self.secured = None
        self.sent = []
        self.closed = 0
        self.timeout = None
        self.tls_version = "TLSv1.3"
        self.cert = {"fixture": True}

    def getpeername(self):
        return self.peer

    def recv(self, cap):
        return self.chunks.pop(0)

    def sendall(self, value):
        self.sent.append(value)

    def settimeout(self, value):
        self.timeout = value

    def do_handshake(self):
        pass

    def version(self):
        return self.tls_version

    def getpeercert(self):
        return self.cert

    def close(self):
        self.closed += 1


class _FixtureContext:
    def wrap_socket(self, raw, **options):
        if (type(raw) is not FixtureStream or type(raw.secured) is not FixtureStream
                or options != {"server_hostname": HOST,
                               "do_handshake_on_connect": False,
                               "suppress_ragged_eofs": False}):
            raise Stop("fixture_wrap")
        return raw.secured


class _FixtureBoundary(TLSBoundary):
    def _make_context(self):
        # Never construct a native SSLContext or load actual trust roots.
        return _FixtureContext()


def _report(reason, attempts, census=None, digest=None):
    return {**candidate._report(reason, census, digest),
            "synthetic_command_attempts": attempts,
            "actual_command_execution_authorized": False}


def rehearse_connected(scope, control, data, clock=time.monotonic):
    """Compose the prior boundaries on supplied synthetic stream doubles.

    Custody of supplied streams transfers only for an exact synthetic scope.
    No aggregate leaves the function before 226, 221, cleanup and deadline.
    A future real adapter must establish data connection after EPSV, native TLS,
    secret capture, a hard supervisor deadline and fresh authorization.
    """
    if not discovery._exact(scope, discovery.SCOPE):
        return _report("synthetic_scope_mismatch", 0)

    if type(control) is not FixtureStream or type(data) is not FixtureStream:
        return _report("synthetic_stream_required", 0)

    boundary = None
    attempts = 0
    payload = None
    reason = "synthetic_connected_failed"
    stage = "synthetic_connected_init"
    data_adopted = False
    try:
        if data is control:
            raise Stop("alias")
        boundary = _FixtureBoundary(control, clock)
        # Register already-supplied fixture data now, including early stops.
        boundary._streams.append(data)
        data_adopted = True
        handles = (control, data, control.secured, data.secured)
        if any(type(handle) is not FixtureStream for handle in handles) or len({id(handle) for handle in handles}) != 4:
            raise Stop("fixture_handles")
        stage = "synthetic_greeting_failed"
        if boundary.receive_control() != (220, None):
            raise Stop("greeting")
        for index, (command, codes) in enumerate(COMMANDS):
            stage = "synthetic_command_phase_failed"
            if boundary._closed or boundary._protected != (index != 0):
                raise Stop("phase")
            if index == 7:
                stage = "synthetic_data_peer_failed"
                if _peer(data) != (boundary._peer[0], boundary._port):
                    raise Stop("data_peer")
            reader = boundary._reader
            stream = reader._stream
            # One sendall invocation per fixed command; never resend ambiguous
            # writes. A raised exception or unexpected return blocks.
            stream.settimeout(reader._remaining())
            stage = "synthetic_command_send_failed"
            attempts += 1
            if stream.sendall(command) is not None:
                raise Stop("send")
            reader._remaining()
            stage = "synthetic_command_reply_failed"
            code, port = boundary.receive_control()
            if code not in codes or ((index == 6) != (port is not None)):
                raise Stop("reply")
            if index == 0:
                stage = "synthetic_control_tls_failed"
                boundary.upgrade_control()
            elif index == 7:
                stage = "synthetic_data_failed"
                payload = boundary.receive_listing(data)
                stage = "synthetic_transfer_incomplete"
                if boundary.receive_control() != (226, None):
                    raise Stop("completion")
        stage = "synthetic_terminal_deadline"
        boundary._reader._remaining()
        reason = None
    except Exception:
        # Never publish wire data, exception text, paths or credential bytes.
        reason = stage
    finally:
        try:
            if boundary is not None:
                boundary.close()
            elif data is control:
                control.close()
            # TLSBoundary constructor owns/cleans control on its own failure.
        except Exception:
            reason = "synthetic_cleanup_failed"
        if not data_adopted and data is not control:
            try:
                data.close()
            except Exception:
                reason = "synthetic_cleanup_failed"
        if boundary is not None:
            try:
                boundary._reader._remaining()
            except Exception:
                if reason is None:
                    reason = "synthetic_terminal_deadline"

    if reason is not None:
        return _report(reason, attempts)
    try:
        census = wire._parse_wire(payload)
        digest = hashlib.sha256(payload).hexdigest()
        boundary._reader._remaining()
    except Exception:
        return _report("synthetic_projection_failed", attempts)
    return _report("synthetic_connected_rehearsal_complete", attempts, census, digest)
