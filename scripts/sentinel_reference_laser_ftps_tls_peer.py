"""Staged connected-stream TLS boundary, not a connection/activation program.

The caller must separately establish authorization, DNS/port/mode, command
sequencing, custody, and hard process deadline. No socket creation or sending.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

import ipaddress
import os
import ssl
import time
from scripts.sentinel_reference_laser_ftps_control_reader import ControlReader, Stop

HOST = "ftpsks.skogsstyrelsen.se"


def _peer(stream):
    value = stream.getpeername()
    if type(value) is not tuple or len(value) not in (2, 4):
        raise Stop("tls_peer_shape")
    if type(value[0]) is not str or "%" in value[0] or type(value[1]) is not int:
        raise Stop("tls_peer_shape")
    address = ipaddress.ip_address(value[0])
    if (address.version == 4 and len(value) != 2 or
            address.version == 6 and (len(value) != 4 or value[2:] != (0, 0)) or
            not 1 <= value[1] <= 65535):
        raise Stop("tls_peer_shape")
    return address, value[1]


def _validate_context(ctx):
    if (ctx.verify_mode != ssl.CERT_REQUIRED or ctx.check_hostname is not True
            or ctx.hostname_checks_common_name is not False
            or ctx.keylog_filename is not None
            or ctx.minimum_version != ssl.TLSVersion.TLSv1_2
            or ctx.maximum_version != ssl.TLSVersion.TLSv1_3):
        raise Stop("tls_context")


def _client_context():
    """Unpopulated native client policy; no trust roots loaded here."""
    if any(os.environ.get(key) for key in ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE")):
        raise Stop("tls_environment")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.maximum_version = ssl.TLSVersion.TLSv1_3
    ctx.hostname_checks_common_name = False
    _validate_context(ctx)
    return ctx


def _context():
    # Production candidate still loads system trust only when explicitly used.
    ctx = _client_context()
    ctx.load_default_certs(ssl.Purpose.SERVER_AUTH)
    _validate_context(ctx)
    return ctx


class TLSBoundary:
    """Owns supplied connected streams. No successful listing verdict here.

    Only explicit TLS after a numeric 234, with one EPSV-bound data stream.
    External command sender and full sequencing are deliberately absent.
    """
    def __init__(self, control, clock=time.monotonic):
        self._streams = [control]
        self._closed = False
        self._control = control
        self._protected = False
        self._port = None
        self._data_attempted = False
        try:
            self._reader = ControlReader(control, clock)
            self._peer = _peer(control)
        except Exception:
            self.close()
            raise Stop("tls_control_init") from None

    def close(self):
        if self._closed:
            return
        self._closed = True
        failed = False
        for stream in reversed(self._streams):
            try:
                stream.close()
            except Exception:
                failed = True
        self._streams.clear()
        if failed:
            raise Stop("tls_cleanup")

    def _abort(self, reason):
        self.close()
        raise Stop(reason) from None

    def _make_context(self):
        return _context()

    def _wrap(self, raw, expected):
        if _peer(raw) != expected:
            raise Stop("tls_peer_mismatch")
        self._reader._remaining()
        ctx = self._make_context()
        raw.settimeout(self._reader._remaining())
        secured = ctx.wrap_socket(
            raw, server_hostname=HOST, do_handshake_on_connect=False,
            suppress_ragged_eofs=False)
        if secured is not raw:
            self._streams.append(secured)
        secured.settimeout(self._reader._remaining())
        secured.do_handshake()
        self._reader._remaining()
        if (_peer(secured) != expected or secured.version() not in ("TLSv1.2", "TLSv1.3")
                or not secured.getpeercert()):
            raise Stop("tls_peer_verification")
        return secured

    def receive_control(self):
        if self._closed:
            raise Stop("tls_closed")
        try:
            result = self._reader.receive()
            if result[0] == 229:
                if not self._protected or self._port is not None:
                    raise Stop("tls_epsv_phase")
                self._port = result[1]
            return result
        except Stop:
            self._abort("tls_boundary_rejected")
        except Exception:
            self._abort("tls_control_failed")

    def upgrade_control(self):
        if self._closed:
            raise Stop("tls_closed")
        try:
            if self._protected or self._reader._last_code != 234:
                raise Stop("tls_upgrade_phase")
            secured = self._wrap(self._control, self._peer)
            self._reader._stream = secured
            self._protected = True
        except Stop:
            self._abort("tls_boundary_rejected")
        except Exception:
            self._abort("tls_handshake_failed")

    def receive_listing(self, data):
        if self._closed:
            # Closed boundary never accepts custody of a new stream.
            raise Stop("tls_closed")
        if not any(data is stream for stream in self._streams):
            self._streams.append(data)
        try:
            if (not self._protected or self._port is None or self._data_attempted
                    or self._reader._last_code not in (125, 150)
                    or data is self._control or data is self._reader._stream):
                raise Stop("tls_data_phase")
            self._data_attempted = True
            secured = self._wrap(data, (self._peer[0], self._port))
            raw = self._reader.receive_listing_bytes(secured)
            # Do not expose bytes until both data handles have closed.
            for stream in (secured, data) if secured is not data else (data,):
                stream.close()
                self._streams = [s for s in self._streams if s is not stream]
            self._reader._remaining()
            return raw
        except Stop:
            self._abort("tls_boundary_rejected")
        except Exception:
            self._abort("tls_data_failed")
