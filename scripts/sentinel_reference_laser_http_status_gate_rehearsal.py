"""Synthetic rehearsal of a distinct, first-root status-only owner gate.

No live factory, real owner approval, local owner custody path or activation CLI.
The synthetic marker must never be treated as a real authorization. Private
test seams are not an OS sandbox or proof of authenticity of a live worker.
"""
import datetime as dt
import functools
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import sys

INTENT = "synthetic-laser-first-root-status-only-v1"
CONTRACT = "laser-first-root-status-gate-rehearsal-v1"
MARKER = INTENT + ".consumed"
PINS = {
    "sentinel_reference_laser_http_status_probe_candidate.py": "fa8fcb47106472d655c51f6db44e0c5322e75f4ad8d17e00c63b7a1cd0ca85c8",
    "sentinel_reference_laser_http_status_contract.py": "a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b",
    "sentinel_reference_laser_https_transport.py": "fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9",
    "sentinel_reference_laser_service_metadata.py": "c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080"
}
SCOPE = {"role": "tree_height", "index": 0, "method": "GET",
         "url": "https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json",
         "max_attempts": 1, "status_only": True}
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized", "live_execution_authorized", "root_schema_observed")
FAILURES = ("deadline", "deadline_or_io_timeout", "transport_error", "tls_context",
            "invalid_http_status", "cleanup_unverified", "request_outside_plan")
LOCAL_FAILURES = ("deadline", "deadline_or_receipt", "worker_failure",
                  "worker_cleanup_unverified", "request_outside_plan")
MAX_RECORD = 4096
MAX_CODE = 65536
MAX_AGE = dt.timedelta(minutes=30)
ATTR_BLOCK = 0x441400


class Stop(ValueError):
    pass


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _is_digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _exact(value, keys):
    return type(value) is dict and all(type(k) is str for k in value) and set(value) == set(keys)


def _same(value, expected):
    return (type(value) is type(expected) and (_exact(value, expected) and
            all(_same(value[k], v) for k, v in expected.items()) if type(expected) is dict else value == expected))


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Stop("approval_record")
        result[key] = value
    return result


def _utc(text):
    if type(text) is not str:
        raise Stop("approval_record")
    stamp = dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    if stamp.strftime("%Y-%m-%dT%H:%M:%SZ") != text:
        raise Stop("approval_record")
    return stamp


def _approval(raw, expected_digest, self_digest, now):
    if (type(raw) is not bytes or not 0 < len(raw) <= MAX_RECORD
            or not _is_digest(expected_digest) or not _is_digest(self_digest)
            or not secrets.compare_digest(_digest(raw), expected_digest)):
        raise Stop("approval_digest")
    try:
        record = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        static = {"intent": INTENT, "synthetic_confirmation": True,
                  "live_execution_authorized": False, "scope": SCOPE,
                  "gate_sha256": self_digest, "dependency_sha256": PINS}
        if not _exact(record, (*static, "issued_utc", "expires_utc")) or any(
                not _same(record[k], v) for k, v in static.items()):
            raise Stop("approval_record")
        issued, expires = _utc(record["issued_utc"]), _utc(record["expires_utc"])
        if (type(now) is not dt.datetime or now.tzinfo is not dt.timezone.utc
                or not issued <= now < expires <= issued + MAX_AGE):
            raise Stop("approval_expiry")
    except Stop:
        raise
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise Stop("approval_record") from None


def _safe_info(path, is_dir):
    info = path.lstat()
    if (getattr(info, "st_file_attributes", 0) & ATTR_BLOCK
            or not (stat.S_ISDIR(info.st_mode) if is_dir else stat.S_ISREG(info.st_mode))):
        raise Stop("unsafe_local_path")
    return info


def _directory(path):
    if not path.is_absolute():
        raise Stop("unsafe_local_path")
    for item in (path, *path.parents):
        _safe_info(item, True)


def _bounded(path):
    before = _safe_info(path, False)
    if not 0 < before.st_size <= MAX_CODE:
        raise Stop("code_budget")
    with path.open("rb") as stream:
        raw = stream.read(MAX_CODE + 1)
    after = _safe_info(path, False)
    if (len(raw) != before.st_size or len(raw) > MAX_CODE or
            (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) !=
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)):
        raise Stop("code_changed")
    return raw


def _verify_code(directory, name):
    _directory(directory)
    for dependency, pin in PINS.items():
        if _digest(_bounded(directory / dependency)) != pin:
            raise Stop("code_digest")
    return _digest(_bounded(directory / name))


def _consume(custody, digest):
    # Synthetic test custody only; no lookup or modification of real owner files.
    _directory(custody)
    try:
        fd = os.open(custody / MARKER, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise Stop("approval_already_consumed") from None
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write((digest + "\n").encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        raise Stop("marker_write_failed") from None


class _FakeResponse:
    def __init__(self, numeric):
        self.status = numeric

    def close(self):
        pass


class _FakeConnection:
    def __init__(self, numeric):
        self.numeric = numeric
        self.sock = self
        self.requests = 0

    def connect(self):
        if self.numeric is None:
            raise OSError("synthetic_fixture")

    def settimeout(self, value):
        pass

    def request(self, method, path, headers):
        self.requests += 1
        if self.requests != 1 or method != "GET":
            raise AssertionError("outside_synthetic_plan")

    def getresponse(self):
        if self.requests != 1:
            raise AssertionError("outside_synthetic_plan")
        return _FakeResponse(self.numeric)

    def close(self):
        pass


def _worker(index, deadline, *, numeric, nonce, approval_digest):
    from scripts import sentinel_reference_laser_http_status_probe_candidate as probe
    if type(index) is not int or index != 0:
        raise Stop("request_outside_plan")
    receipt = probe._capture(index, deadline, connection_factory=lambda *a, **k: _FakeConnection(numeric))
    return {"contract": CONTRACT, "index": index, "nonce": nonce,
            "approval_digest": approval_digest, "receipt": receipt}


def _bound(envelope, nonce, digest, numeric):
    from scripts import sentinel_reference_laser_http_status_contract as status
    from scripts import sentinel_reference_laser_http_status_probe_candidate as probe
    if not _exact(envelope, ("contract", "index", "nonce", "approval_digest", "receipt")):
        return None
    if (not _same(envelope["contract"], CONTRACT) or not _same(envelope["index"], 0)
            or type(envelope["nonce"]) is not str or not envelope["nonce"].isascii()
            or not secrets.compare_digest(envelope["nonce"], nonce)
            or not _is_digest(envelope["approval_digest"])
            or not secrets.compare_digest(envelope["approval_digest"], digest)):
        return None
    r = envelope["receipt"]
    if (not _exact(r, ("contract", "status", "reason", "request_attempts_upper_bound", "diagnostic", *FLAGS))
            or not _same(r["contract"], probe.CONTRACT) or not _same(r["status"], "blocked")
            or any(r[k] is not False for k in FLAGS)
            or type(r["request_attempts_upper_bound"]) is not int
            or r["request_attempts_upper_bound"] not in (0, 1)
            or type(r["reason"]) is not str):
        return None
    if r["diagnostic"] is None:
        return (r["reason"], None) if r["reason"] in FAILURES else None
    try:
        observed = status.validate_receipt(r["diagnostic"], 0)
    except status.Blocked:
        return None
    if (type(observed["http_status"]) is not int or observed["http_status"] != numeric
            or r["request_attempts_upper_bound"] != 1 or r["reason"] != observed["reason"]):
        return None
    return r["reason"], observed


def _report(reason, consumed=False, started=0, diagnostic=None):
    return {"status": "blocked", "reason": reason, "synthetic_marker_consumed": consumed,
            "synthetic_workers_started": started, "request_attempts_upper_bound": started,
            "network_requests": 0, "diagnostic": diagnostic, **dict.fromkeys(FLAGS, False)}


def _run(raw, expected_digest, now, custody, numeric, supervisor):
    """Private synthetic seam; caller must use disposable test custody only."""
    consumed = False
    started = 0
    try:
        if numeric is not None and (type(numeric) is not int or not 100 <= numeric <= 599):
            raise Stop("outside_synthetic_plan")
        directory = Path(__file__).absolute().parent
        code = _verify_code(directory, Path(__file__).name)
        _approval(raw, expected_digest, code, now)
        _consume(custody, expected_digest)
        consumed = True
        nonce = secrets.token_hex(16)
        started = 1
        worker = functools.partial(_worker, numeric=numeric, nonce=nonce, approval_digest=expected_digest)
        raw_receipt = supervisor(worker, 0, 15)
        bound = _bound(raw_receipt, nonce, expected_digest, numeric)
        if bound is not None:
            return _report(bound[0], True, 1, bound[1])
        # Only known process-supervisor failures may pass without child binding.
        if (_exact(raw_receipt, ("status", "reason", "service",
                               "actual_historical_coverage_verified", "actual_reference_verified",
                               "model_evaluation_authorized"))
                and _same(raw_receipt["status"], "blocked") and raw_receipt["service"] is None
                and all(raw_receipt[k] is False for k in FLAGS[:3])
                and type(raw_receipt["reason"]) is str and raw_receipt["reason"] in LOCAL_FAILURES):
            return _report(raw_receipt["reason"], True, 1)
        return _report("untrusted_receipt", True, 1)
    except Stop as exc:
        fixed = ("outside_synthetic_plan", "unsafe_local_path", "code_budget", "code_changed",
                 "code_digest", "approval_digest", "approval_record", "approval_expiry",
                 "approval_already_consumed", "marker_write_failed")
        reason = exc.args[0] if len(exc.args) == 1 and type(exc.args[0]) is str and exc.args[0] in fixed else "local_preflight_failure"
        return _report(reason, consumed or reason in ("approval_already_consumed", "marker_write_failed"), started)
    except RuntimeError:
        return _report("worker_cleanup_unverified" if started else "local_preflight_failure", consumed, started)
    except (OSError, ValueError, TypeError, AttributeError):
        return _report("local_preflight_failure", consumed, started)


def main():
    # No CLI argument can run even the synthetic gate, much less a live one.
    print(json.dumps(_report("activation_not_implemented"), sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
