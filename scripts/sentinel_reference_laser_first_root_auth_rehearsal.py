"""Offline Basic-auth candidate for the fixed first-root status probe.

Basic is a hypothesis, not verified support by the tested REST service. No live
factory, real credential input CLI, real approval or owner custody. Private
seams are for synthetic tests only, not a network sandbox.
"""
import base64
import getpass
import json
import ssl
import sys
import warnings

HOST = "geodata.skogsstyrelsen.se"
PATH = "/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json"
HEADERS = {"Accept": "application/json", "Accept-Encoding": "identity",
           "Connection": "close", "User-Agent": "Skogssikt-metadata-status/1"}
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized", "live_execution_authorized", "root_schema_observed")


class Stop(ValueError):
    pass


def _validate(username, password):
    # Conservative ASCII subset until server charset is established. Do not
    # trim, normalize or transform an actual account's credentials.
    def printable(value, maximum):
        return (type(value) is str and 0 < len(value) <= maximum and
                all(32 <= ord(ch) <= 126 for ch in value) and bool(value.strip()))
    if (not printable(username, 128) or not printable(password, 256)
            or ":" in username or any(ch.isspace() for ch in username)):
        raise Stop("credential_format")


class _Secret:
    __slots__ = ("_raw", "_used")

    def __init__(self, username, password):
        _validate(username, password)
        self._raw = bytearray((username + ":" + password).encode("ascii"))
        self._used = False

    def __repr__(self):
        return "<redacted credential>"

    def __reduce__(self):
        raise Stop("credential_serialization")

    def _header_once(self):
        if self._used:
            raise Stop("credential_reuse")
        self._used = True
        try:
            return "Basic " + base64.b64encode(self._raw).decode("ascii")
        finally:
            self.clear()

    def clear(self):
        self._used = True
        for i in range(len(self._raw)):
            self._raw[i] = 0


def _masked_input():
    """Private future owner input seam; not reachable from CLI or rehearsal.

    Require interactive console and turn fallback warnings into errors before
    an echoed read can occur. Python/OS copies cannot be guaranteed erased.
    """
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise Stop("interactive_console_required")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            username = getpass.getpass("Account (hidden): ")
            password = getpass.getpass("Password (hidden): ")
        return _Secret(username, password)
    except Stop:
        raise
    except (Exception, KeyboardInterrupt):
        raise Stop("credential_input_blocked") from None


class _ScopedConnection:
    """One exact authenticated request; use only with trusted fake I/O here."""
    def __init__(self, connection, secret):
        self._connection = connection
        self._secret = secret
        self._connected = False
        self._connect_attempted = False
        self._sent = False
        self._response_read = False

    @property
    def sock(self):
        return self._connection.sock

    @property
    def auto_open(self):
        return self._connection.auto_open

    @auto_open.setter
    def auto_open(self, value):
        if type(value) is not int or value != 0:
            raise Stop("request_outside_scope")
        self._connection.auto_open = 0

    def connect(self):
        if self._connect_attempted or self._sent:
            raise Stop("request_outside_scope")
        self._connect_attempted = True
        self._connection.connect()
        self._connected = True

    def request(self, method, path, headers):
        if (not self._connected or self._sent or self.auto_open != 0
                or type(method) is not str or method != "GET"
                or type(path) is not str or path != PATH or type(headers) is not dict
                or headers != HEADERS):
            raise Stop("request_outside_scope")
        self._sent = True
        # Credential may exist transiently in Python/http buffers; never log.
        wire_headers = {**HEADERS, "Authorization": self._secret._header_once()}
        try:
            self._connection.request(method, path, headers=wire_headers)
        finally:
            wire_headers.clear()

    def getresponse(self):
        if not self._sent or self._response_read:
            raise Stop("request_outside_scope")
        self._response_read = True
        return self._connection.getresponse()

    def close(self):
        self._secret.clear()
        self._connection.close()


def _capture_synthetic(secret, deadline, fake_factory):
    """Private injected factory seam; tests must never supply real transport."""
    from scripts import sentinel_reference_laser_http_status_probe_candidate as probe
    from scripts import sentinel_reference_laser_http_status_contract as status
    created = False
    def scoped_factory(host, port, *, timeout, context):
        nonlocal created
        if (created or type(host) is not str or host != HOST or type(port) is not int or port != 443
                or type(context) is not ssl.SSLContext or not context.check_hostname
                or context.verify_mode != ssl.CERT_REQUIRED or context.minimum_version < ssl.TLSVersion.TLSv1_2):
            raise Stop("request_outside_scope")
        created = True
        return _ScopedConnection(fake_factory(host, port, timeout=timeout, context=context), secret)
    try:
        result = probe._capture(0, deadline, connection_factory=scoped_factory)
        # Reconstruct only a canonical diagnostic: never relay arbitrary text.
        if (type(result) is not dict or result.get("contract") != probe.CONTRACT
                or result.get("status") != "blocked" or any(result.get(k) is not False for k in FLAGS)
                or type(result.get("request_attempts_upper_bound")) is not int
                or result["request_attempts_upper_bound"] not in (0, 1)):
            return _report("untrusted_receipt", int(created))
        diagnostic = result.get("diagnostic")
        if diagnostic is not None:
            canonical = status.validate_receipt(diagnostic, 0)
            if (type(canonical["http_status"]) is not int or result["request_attempts_upper_bound"] != 1
                    or result.get("reason") != canonical["reason"]):
                return _report("untrusted_receipt", int(created))
            return _report(canonical["reason"], 1, canonical)
        reason = result.get("reason")
        if type(reason) is str and reason in ("deadline", "deadline_or_io_timeout", "transport_error",
                                               "tls_context", "invalid_http_status", "cleanup_unverified",
                                               "request_outside_plan"):
            return _report(reason, result["request_attempts_upper_bound"])
        return _report("untrusted_receipt", int(created))
    except Exception:
        return _report("synthetic_capture_blocked", int(created))
    finally:
        secret.clear()


def _report(reason, attempts=0, diagnostic=None):
    return {"status": "blocked", "reason": reason, "synthetic_request_attempts_upper_bound": attempts,
            "network_requests": 0, "authentication_scheme_verified": False, "diagnostic": diagnostic,
            **dict.fromkeys(FLAGS, False)}


def main():
    # No flags, environment, file, prompt or network activity on CLI.
    print(json.dumps(_report("authentication_activation_not_implemented"), sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
