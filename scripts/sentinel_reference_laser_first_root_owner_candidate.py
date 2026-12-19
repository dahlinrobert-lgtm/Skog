"""Offline preflight candidate for a future distinct owner status-only run.

No live factory, dispatch, marker write, approval-file read or activation CLI.
Private validation helpers accept synthetic inputs only in tests. No approval
is issued by this module; the proposed intent is not authorization.
"""
import datetime as dt
import hashlib
import importlib.machinery
import json
import os
from pathlib import Path
import secrets
import stat
import sys

NAME = "sentinel_reference_laser_first_root_owner_candidate.py"
PROPOSED_INTENT = "laser-first-root-status-owner-20261219-v1"
PYTHON_PIN = "4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a"
PINS = {
    "sentinel_reference_laser_http_status_probe_candidate.py": "fa8fcb47106472d655c51f6db44e0c5322e75f4ad8d17e00c63b7a1cd0ca85c8",
    "sentinel_reference_laser_http_status_contract.py": "a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b",
    "sentinel_reference_laser_https_transport.py": "fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9",
    "sentinel_reference_laser_service_metadata.py": "c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080",
}
SCOPE = {"role": "tree_height", "index": 0, "method": "GET",
         "url": "https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json",
         "max_attempts": 1, "status_only": True}
ATTR_BLOCK = 0x441400
ENV_BLOCK = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "SSL_CERT_FILE",
             "SSL_CERT_DIR", "SSLKEYLOGFILE")
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized", "live_execution_authorized", "root_schema_observed")


class Stop(ValueError):
    pass


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _is_digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _exact(value, expected):
    return type(value) is type(expected) and (
        value.keys() == expected.keys() and all(_exact(value[k], v) for k, v in expected.items())
        if type(expected) is dict else value == expected)


def _info(path, directory):
    result = path.lstat()
    if (getattr(result, "st_file_attributes", 0) & ATTR_BLOCK
            or not (stat.S_ISDIR(result.st_mode) if directory else stat.S_ISREG(result.st_mode))):
        raise Stop("unsafe_local_path")
    return result


def _chain(path):
    if not path.is_absolute() or ".." in path.parts:
        raise Stop("unsafe_local_path")
    for item in (path, *path.parents):
        _info(item, True)


def _fixed_windows(path):
    # Only ordinary drive-letter paths are eligible; no UNC/device paths.
    if os.name != "nt" or not path.is_absolute() or len(path.drive) != 2 or path.drive[1] != ":":
        raise Stop("fixed_windows_required")
    import ctypes
    get_type = ctypes.WinDLL("kernel32", use_last_error=True).GetDriveTypeW
    get_type.argtypes = [ctypes.c_wchar_p]
    get_type.restype = ctypes.c_uint
    if get_type(path.anchor) != 3:
        raise Stop("fixed_windows_required")
    _chain(path)


def _read(path, cap):
    before = _info(path, False)
    if not 0 < before.st_size <= cap:
        raise Stop("byte_budget")
    with path.open("rb") as stream:
        raw = stream.read(cap + 1)
    after = _info(path, False)
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    if len(raw) != before.st_size or identity(before) != identity(after):
        raise Stop("file_changed")
    return raw


def _runtime():
    if (os.name != "nt" or sys.version_info[:2] != (3, 12)
            or not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode
            or any(os.environ.get(k, "").strip() for k in ENV_BLOCK)):
        raise Stop("owner_runtime_required")
    exe = Path(sys.executable)
    if exe.name.lower() != "python.exe":
        raise Stop("owner_runtime_required")
    _fixed_windows(exe.parent)
    if not secrets.compare_digest(_digest(_read(exe, 64 * 1024 * 1024)), PYTHON_PIN):
        raise Stop("interpreter_digest")


def _bundle(root, self_pin):
    """Check exact staging contents before any repository import."""
    if not _is_digest(self_pin):
        raise Stop("bundle_digest")
    _chain(root)
    directory = root / "scripts"
    _chain(directory)
    if {p.name for p in root.iterdir()} != {"scripts"}:
        raise Stop("bundle_shape")
    if {p.name for p in directory.iterdir()} != {NAME, *PINS}:
        raise Stop("bundle_shape")
    for name, pin in {NAME: self_pin, **PINS}.items():
        if not secrets.compare_digest(_digest(_read(directory / name, 65536)), pin):
            raise Stop("bundle_digest")
    return directory


def _import_plan(root, directory):
    """Inspect import resolution without executing any repository module.

    Intended for a clean isolated entry process before appending any other
    import roots. Actual imports and spawned-child rechecks remain a later gate.
    """
    if any(n == "scripts" or n.startswith("scripts.") for n in sys.modules):
        raise Stop("import_already_loaded")
    finder = importlib.machinery.PathFinder
    package = finder.find_spec("scripts", [str(root)])
    if (package is None or package.origin is not None
            or list(package.submodule_search_locations or ()) != [str(directory)]):
        raise Stop("import_origin")
    for filename in (NAME, *PINS):
        spec = finder.find_spec("scripts." + filename[:-3], [str(directory)])
        if spec is None or spec.origin != str(directory / filename) or type(spec.loader) is not importlib.machinery.SourceFileLoader:
            raise Stop("import_origin")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Stop("approval_record")
        result[key] = value
    return result


def _utc(value):
    if type(value) is not str:
        raise Stop("approval_record")
    stamp = dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    if stamp.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        raise Stop("approval_record")
    return stamp


def _approval(raw, digest, candidate_pin, now):
    """Validate a proposed real-record format; no record is created or read."""
    if (type(raw) is not bytes or not 0 < len(raw) <= 4096 or not _is_digest(digest)
            or not _is_digest(candidate_pin) or not secrets.compare_digest(_digest(raw), digest)):
        raise Stop("approval_digest")
    static = {"intent": PROPOSED_INTENT, "owner_confirmed": True, "scope": SCOPE,
              "candidate_sha256": candidate_pin, "interpreter_sha256": PYTHON_PIN,
              "dependency_sha256": PINS}
    try:
        record = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        if type(record) is not dict or set(record) != {*static, "issued_utc", "expires_utc"}:
            raise Stop("approval_record")
        if not all(_exact(record[k], v) for k, v in static.items()):
            raise Stop("approval_record")
        issued, expires = _utc(record["issued_utc"]), _utc(record["expires_utc"])
        if (type(now) is not dt.datetime or now.tzinfo is not dt.timezone.utc
                or not issued <= now < expires <= issued + dt.timedelta(minutes=30)):
            raise Stop("approval_expiry")
    except Stop:
        raise
    except (ValueError, TypeError, RecursionError, OverflowError):
        raise Stop("approval_record") from None


def _custody_plan(parent):
    """Read-only proposed layout; require existing safe custody, no creation."""
    _fixed_windows(parent)
    custody = parent / "LaserMetadataFirstRootStatus"
    _fixed_windows(custody)
    marker = custody / (PROPOSED_INTENT + ".consumed")
    try:
        marker.lstat()
    except FileNotFoundError:
        pass
    else:
        raise Stop("approval_already_consumed")
    return custody / (PROPOSED_INTENT + ".approval.json"), marker


def _receipt(envelope, nonce, approval_digest, status_contract):
    """Validate a proposed child envelope; consistency, not worker attestation."""
    def keys(value, fields):
        return type(value) is dict and set(value) == set(fields)
    if not keys(envelope, ("contract", "index", "nonce", "approval_digest", "receipt")):
        raise Stop("untrusted_receipt")
    if (not _exact(envelope["contract"], "laser-first-root-owner-receipt-v1")
            or not _exact(envelope["index"], 0)
            or not _is_digest(approval_digest) or not _is_digest(envelope["approval_digest"])
            or not secrets.compare_digest(envelope["approval_digest"], approval_digest)
            or type(nonce) is not str or len(nonce) != 32 or not nonce.isascii()
            or type(envelope["nonce"]) is not str or not envelope["nonce"].isascii()
            or not secrets.compare_digest(envelope["nonce"], nonce)):
        raise Stop("untrusted_receipt")
    r = envelope["receipt"]
    if (not keys(r, ("contract", "status", "reason", "request_attempts_upper_bound", "diagnostic", *FLAGS))
            or not _exact(r["contract"], "laser-first-root-status-only-candidate-v1")
            or not _exact(r["status"], "blocked") or any(r[k] is not False for k in FLAGS)
            or type(r["request_attempts_upper_bound"]) is not int
            or r["request_attempts_upper_bound"] not in (0, 1)
            or type(r["reason"]) is not str):
        raise Stop("untrusted_receipt")
    if r["diagnostic"] is None:
        if r["reason"] not in ("deadline", "deadline_or_io_timeout", "transport_error",
                               "tls_context", "invalid_http_status", "cleanup_unverified",
                               "request_outside_plan"):
            raise Stop("untrusted_receipt")
        return r["reason"], None
    try:
        diagnostic = status_contract.validate_receipt(r["diagnostic"], 0)
    except status_contract.Blocked:
        raise Stop("untrusted_receipt") from None
    if (type(diagnostic["http_status"]) is not int
            or r["request_attempts_upper_bound"] != 1 or r["reason"] != diagnostic["reason"]):
        raise Stop("untrusted_receipt")
    return r["reason"], diagnostic


def main():
    # No CLI argument accesses the bundle, real custody, process or network.
    print(json.dumps({"status": "blocked", "reason": "activation_not_implemented",
                      "request_attempts_upper_bound": 0, "approval_consumed": False,
                      "network_requests": 0, **dict.fromkeys(FLAGS, False)}, sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
