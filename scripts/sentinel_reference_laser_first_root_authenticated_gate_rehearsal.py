"""Synthetic two-phase authenticated first-root gate. No real prompt or I/O.

The worker makes its own artificial credential; parent and pipe never hold it.
Temporary synthetic custody only. This is not a secure live console or sandbox.
"""
import base64
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import secrets
import sys
import tempfile
import time

INTENT = "synthetic-first-root-basic-gate-v1"
SCOPE = {"role": "tree_height", "index": 0, "method": "GET",
         "url": "https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json",
         "authentication": "basic", "status_only": True, "max_attempts": 1}
PINS = {
    "sentinel_reference_laser_first_root_auth_rehearsal.py": "aec17a6b320b52e500c5b71da9df342ca764c66ea3308fd212b0d602a18e229d",
    "sentinel_reference_laser_http_status_probe_candidate.py": "fa8fcb47106472d655c51f6db44e0c5322e75f4ad8d17e00c63b7a1cd0ca85c8",
    "sentinel_reference_laser_http_status_contract.py": "a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b",
    "sentinel_reference_laser_service_metadata.py": "c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080",
}
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized", "live_execution_authorized",
         "root_schema_observed", "authentication_scheme_verified")
MODES = ("ok", "cancel", "bad_ready", "bad_result", "input_stall", "network_stall")
AUTH = "approval.json"
MARK = "consumed"
MAX_MESSAGE = 2048


class Stop(ValueError):
    pass


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _pins():
    for name, pin in PINS.items():
        path = Path(__file__).parent / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 65536:
            raise Stop("bundle_digest")
        if _digest(path.read_bytes()) != pin:
            raise Stop("bundle_digest")


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Stop("invalid_message")
        out[key] = value
    return out


def _exact(value, expected):
    return type(value) is type(expected) and (
        value.keys() == expected.keys() and all(_exact(value[k], v) for k,v in expected.items())
        if type(expected) is dict else value == expected)


def _record(nonce):
    return {"intent": INTENT, "scope": SCOPE, "synthetic_only": True,
            "nonce": nonce, "dependency_sha256": PINS}


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _read(path, cap):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= cap:
        raise Stop("invalid_custody")
    with path.open("rb") as f:
        raw = f.read(cap + 1)
    if len(raw) > cap:
        raise Stop("invalid_custody")
    return raw


def _approval(root, nonce, digest):
    raw = _read(root / AUTH, 4096)
    if not secrets.compare_digest(_digest(raw), digest):
        raise Stop("approval_digest")
    value = json.loads(raw, object_pairs_hook=_unique)
    if not _exact(value, _record(nonce)):
        raise Stop("approval_scope")


def _create(path, raw):
    with path.open("xb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def _consume(root, digest):
    try:
        _create(root / MARK, (digest + "\n").encode("ascii"))
    except FileExistsError:
        raise Stop("already_consumed") from None


def _marker(root, digest):
    if _read(root / MARK, 65) != (digest + "\n").encode("ascii"):
        raise Stop("marker_mismatch")


def _message(phase, nonce, digest):
    return {"phase": phase, "intent": INTENT, "nonce": nonce, "approval_digest": digest}


def _send(pipe, value):
    raw = _encode(value)
    if not 0 < len(raw) <= MAX_MESSAGE:
        raise Stop("invalid_message")
    pipe.send_bytes(raw)


def _receive(pipe, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0 or not pipe.poll(remaining):
        raise Stop("phase_timeout")
    try:
        value = json.loads(pipe.recv_bytes(MAX_MESSAGE), object_pairs_hook=_unique)
    except (ValueError, EOFError, OSError):
        raise Stop("invalid_message") from None
    if time.monotonic() >= deadline:
        raise Stop("phase_timeout")
    return value


def _report(reason, consumed=False, permitted=False, diagnostic=None):
    return {"status": "blocked", "reason": reason, "synthetic_marker_consumed": consumed,
            "synthetic_request_attempts_upper_bound": int(permitted),
            "network_requests": 0, "diagnostic": diagnostic, **dict.fromkeys(FLAGS, False)}


class _FakeResponse:
    def __init__(self, status):
        self.status = status

    def close(self):
        pass


class _FakeConnection:
    """Fixed artificial transport. No socket, file, URL or callback input."""
    auto_open = 1

    def __init__(self, status, expected, stall):
        self.status, self.expected, self.stall = status, expected, stall
        self.sock = self
        self.sent = False

    def connect(self):
        pass

    def settimeout(self, seconds):
        if not 0 < seconds <= 15:
            raise Stop("fake_timeout")

    def request(self, method, path, headers):
        from scripts import sentinel_reference_laser_first_root_auth_rehearsal as auth
        if self.sent or method != "GET" or path != auth.PATH or headers != {**auth.HEADERS, "Authorization": self.expected}:
            raise Stop("fake_scope")
        self.sent = True
        self.expected = None
        if self.stall:
            time.sleep(20)

    def getresponse(self):
        if not self.sent:
            raise Stop("fake_scope")
        return _FakeResponse(self.status)

    def close(self):
        self.expected = None


def _child(pipe, root, nonce, digest, numeric, mode):
    secret = None
    try:
        _pins()
        _approval(root, nonce, digest)
        _marker(root, digest)
        from scripts import sentinel_reference_laser_first_root_auth_rehearsal as auth
        if mode == "cancel":
            return
        if mode == "input_stall":
            time.sleep(20)
        # Simulated human input phase. Random fake password generated in child,
        # not passed from parent, never real getpass. Only a fixed state goes out.
        password = secrets.token_hex(16)
        secret = auth._Secret("synthetic-account", password)
        expected = "Basic " + base64.b64encode(("synthetic-account:" + password).encode("ascii")).decode("ascii")
        del password
        ready = _message("ready", nonce, digest)
        if mode == "bad_ready":
            ready["nonce"] = "wrong"
        _send(pipe, ready)
        if not _exact(_receive(pipe, time.monotonic() + 10), _message("permit", nonce, digest)):
            return
        _pins()
        _approval(root, nonce, digest)
        _marker(root, digest)
        def factory(host, port, *, timeout, context):
            if host != auth.HOST or port != 443:
                raise Stop("fake_scope")
            return _FakeConnection(numeric, expected, mode == "network_stall")
        receipt = auth._capture_synthetic(secret, time.monotonic() + 15, factory)
        result = {**_message("result", nonce, digest), "receipt": receipt}
        if mode == "bad_result":
            result["approval_digest"] = "wrong"
        _send(pipe, result)
    except Exception:
        pass
    finally:
        if secret is not None:
            secret.clear()
        pipe.close()


def _validate_result(value, nonce, digest):
    from scripts import sentinel_reference_laser_http_status_contract as status
    fields = _message("result", nonce, digest)
    if type(value) is not dict or set(value) != {*fields, "receipt"} or not _exact({k:value[k] for k in fields}, fields):
        raise Stop("untrusted_receipt")
    r = value["receipt"]
    required = {"status", "reason", "synthetic_request_attempts_upper_bound", "network_requests", "diagnostic", *FLAGS}
    if (type(r) is not dict or set(r) != required or r["status"] != "blocked"
            or any(r[k] is not False for k in FLAGS)
            or type(r["network_requests"]) is not int or r["network_requests"] != 0
            or type(r["synthetic_request_attempts_upper_bound"]) is not int
            or r["synthetic_request_attempts_upper_bound"] not in (0, 1)):
        raise Stop("untrusted_receipt")
    if r["diagnostic"] is None:
        if type(r["reason"]) is not str or r["reason"] not in (
                "deadline", "deadline_or_io_timeout", "transport_error", "tls_context",
                "invalid_http_status", "cleanup_unverified", "request_outside_plan",
                "untrusted_receipt", "synthetic_capture_blocked"):
            raise Stop("untrusted_receipt")
        return _report(r["reason"], True, True)
    try:
        d = status.validate_receipt(r["diagnostic"], 0)
    except status.Blocked:
        raise Stop("untrusted_receipt") from None
    if type(d["http_status"]) is not int or r["synthetic_request_attempts_upper_bound"] != 1 or r["reason"] != d["reason"]:
        raise Stop("untrusted_receipt")
    return _report(d["reason"], True, True, d)


def rehearse(numeric=401, mode="ok", *, input_seconds=5, network_seconds=15):
    """Fixed fake scenarios only, no caller-supplied path, credentials or factory."""
    if (type(numeric) is not int or numeric not in (200, 302, 401, 403, 503)
            or type(mode) is not str or mode not in MODES
            or type(input_seconds) is not int or not 1 <= input_seconds <= 10
            or type(network_seconds) is not int or not 1 <= network_seconds <= 15):
        return _report("fixture_scope")
    with tempfile.TemporaryDirectory(prefix="synthetic-basic-gate-") as directory:
        root = Path(directory)
        nonce = secrets.token_hex(16)
        raw = _encode(_record(nonce))
        digest = _digest(raw)
        consumed = permitted = started = False
        parent = child = process = None
        try:
            _pins()
            _create(root / AUTH, raw)
            _approval(root, nonce, digest)
            _consume(root, digest)
            consumed = True
            context = mp.get_context("spawn")
            parent, child = context.Pipe()
            process = context.Process(target=_child, args=(child, root, nonce, digest, numeric, mode))
            deadline = time.monotonic() + input_seconds
            process.start()
            started = True
            child.close()
            try:
                ready = _receive(parent, deadline)
            except Stop:
                return _report("input_phase_blocked", consumed)
            if not _exact(ready, _message("ready", nonce, digest)):
                return _report("untrusted_ready", consumed)
            _pins()
            _approval(root, nonce, digest)
            _marker(root, digest)
            deadline = time.monotonic() + network_seconds
            permitted = True  # conservative upper bound even if sending fails
            _send(parent, _message("permit", nonce, digest))
            try:
                result = _receive(parent, deadline)
            except Stop:
                return _report("network_phase_blocked", consumed, permitted)
            process.join(max(0, deadline - time.monotonic()))
            if process.is_alive() or process.exitcode != 0 or time.monotonic() >= deadline:
                return _report("network_phase_blocked", consumed, permitted)
            return _validate_result(result, nonce, digest)
        except Stop as exc:
            reason = exc.args[0]
            if reason not in ("bundle_digest", "approval_digest", "approval_scope", "already_consumed",
                              "marker_mismatch", "untrusted_receipt", "invalid_custody", "invalid_message"):
                reason = "synthetic_gate_blocked"
            return _report(reason, consumed, permitted)
        except (OSError, ValueError, TypeError):
            return _report("synthetic_gate_blocked", consumed, permitted)
        finally:
            if parent is not None:
                parent.close()
            if child is not None:
                child.close()
            if started:
                if process.is_alive():
                    process.kill()
                    process.join(2)
                if process.is_alive():
                    raise RuntimeError("synthetic_worker_cleanup_unverified")
                process.close()


def main():
    print(json.dumps(_report("authenticated_activation_not_implemented"), sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
