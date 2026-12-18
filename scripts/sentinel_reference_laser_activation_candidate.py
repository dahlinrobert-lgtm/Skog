"""Owner one-shot root metadata candidate. No approval file is supplied here.

No network path on default invocation. A separately delivered owner approval
record and explicit CLI confirmation are required. No live CI workflow.
"""
import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import stat
import sys

INTENT = "laser-two-root-metadata-20261219-v1"
CONTRACT = "laser-two-root-owner-v1"
CONFIRM = "--confirm-owner-one-shot-root-metadata-only"
PINS = {
    "sentinel_reference_laser_composed.py": "fd4d268e164ef7751643130a3d40707b4509adf95fe237921c9cc2106da3c390",
    "sentinel_reference_laser_https_transport.py": "fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9",
    "sentinel_reference_laser_service_metadata.py": "c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080",
}
MAX_RECORD = 4096
MAX_CODE = 65536
MAX_AGE = datetime.timedelta(hours=2)
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized")
ATTR_BLOCK = 0x441400  # offline, recall, reparse


class Stop(ValueError):
    pass


def _report(status, reason, attempts=0, services=None, consumed=False):
    return {"status": status, "reason": reason, "request_attempts_upper_bound": attempts,
            "approval_consumed": consumed, "services": services or [],
            **dict.fromkeys(FLAGS, False)}


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _is_digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Stop("approval_record")
        result[key] = value
    return result


def _parse_approval(raw, expected_digest, code_digest, now):
    if (type(raw) is not bytes or not 0 < len(raw) <= MAX_RECORD or not _is_digest(expected_digest)
            or not secrets.compare_digest(_digest(raw), expected_digest) or not _is_digest(code_digest)):
        raise Stop("approval_digest")
    try:
        record = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
        keys = {"intent", "owner_confirmed", "activation_sha256", "dependency_sha256", "expires_utc"}
        if (type(record) is not dict or set(record) != keys or record["intent"] != INTENT
                or record["owner_confirmed"] is not True or record["activation_sha256"] != code_digest
                or record["dependency_sha256"] != PINS or type(record["expires_utc"]) is not str):
            raise Stop("approval_record")
        expires = datetime.datetime.strptime(record["expires_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        if not now < expires <= now + MAX_AGE:
            raise Stop("approval_expiry")
    except Stop:
        raise
    except (ValueError, TypeError, RecursionError):
        raise Stop("approval_record")
    return True


def _safe_info(path, is_dir):
    info = path.lstat()
    if (getattr(info, "st_file_attributes", 0) & ATTR_BLOCK
            or (not stat.S_ISDIR(info.st_mode) if is_dir else not stat.S_ISREG(info.st_mode))):
        raise Stop("unsafe_local_path")
    return info


def _directory_chain(path):
    if not path.is_absolute():
        raise Stop("unsafe_local_path")
    for item in (path, *path.parents):
        _safe_info(item, True)


def _read_bounded(path, cap):
    before = _safe_info(path, False)
    if not 0 < before.st_size <= cap:
        raise Stop("local_file_budget")
    with path.open("rb") as stream:
        raw = stream.read(cap + 1)
    after = _safe_info(path, False)
    if (len(raw) != before.st_size or len(raw) > cap or
            (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) !=
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)):
        raise Stop("local_file_changed")
    return raw


def _verify_code(directory, activation_name):
    _directory_chain(directory)
    if {p.name for p in directory.iterdir()} != set(PINS) | {activation_name}:
        raise Stop("code_directory_contract")
    for name, pin in PINS.items():
        if _digest(_read_bounded(directory / name, MAX_CODE)) != pin:
            raise Stop("code_digest")
    return _digest(_read_bounded(directory / activation_name, MAX_CODE))


def _consume_marker(marker):
    # Create-only before dispatch. Never delete or retry this marker.
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise Stop("approval_already_consumed")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(b"consumed\n")
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        raise Stop("marker_write_failed")


def _live_worker(index, deadline, *, nonce):
    from scripts import sentinel_reference_laser_https_transport as transport
    receipt = transport._exchange(index, deadline)
    return {"contract": CONTRACT, "index": index, "nonce": nonce, "receipt": receipt}


def _run_plan(supervisor, worker, composed):
    import functools
    attempts = 0
    services = []
    for index in (0, 1):
        nonce = secrets.token_hex(16)
        attempts += 1
        try:
            raw = supervisor(functools.partial(worker, nonce=nonce), index, 15)
        except RuntimeError:
            return _report("blocked", "worker_cleanup_unverified", attempts, services, True)
        if (composed._exact(raw, ("contract", "index", "nonce", "receipt"))
                and raw["contract"] == CONTRACT and type(raw["index"]) is int and raw["index"] == index
                and type(raw["nonce"]) is str and raw["nonce"].isascii()
                and secrets.compare_digest(raw["nonce"], nonce)):
            bound = composed._receipt(raw["receipt"], index)
            if bound and bound[0] == "schema_observed":
                services.append(bound[2])
                continue
            if bound and bound[0] == "blocked":
                return _report("blocked", bound[1], attempts, services, True)
        local = composed._receipt(raw, index)
        if local and local[0] == "blocked":
            return _report("blocked", local[1], attempts, services, True)
        return _report("blocked", "untrusted_receipt", attempts, services, True)
    return _report("live_root_schema_observed", None, attempts, services, True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    result = _report("blocked", "confirmation_required")
    if len(argv) != 2 or argv[0] != CONFIRM or not _is_digest(argv[1]):
        print(json.dumps(result, sort_keys=True))
        return 2
    consumed = False
    try:
        if os.name != "nt" or not sys.flags.isolated or not sys.flags.no_site or not sys.dont_write_bytecode:
            raise Stop("owner_windows_isolation_required")
        # Trusted local Windows host and fixed-drive/ancestor checks must also
        # be performed by the owner runbook before invocation.
        directory = Path(__file__).absolute().parent
        code_digest = _verify_code(directory, Path(__file__).name)
        custody = Path(os.environ["LOCALAPPDATA"]) / "Skogssikt" / "LaserMetadataOneShot"
        _directory_chain(custody)
        approval = _read_bounded(custody / (INTENT + ".approval.json"), MAX_RECORD)
        _parse_approval(approval, argv[1], code_digest, datetime.datetime.now(datetime.timezone.utc))
        # Verify exact repository namespace before dispatch; no site imports.
        sys.path.insert(0, str(directory.parent))
        from scripts import sentinel_reference_laser_https_transport as transport
        from scripts import sentinel_reference_laser_composed as composed
        from scripts import sentinel_reference_laser_service_metadata as schema
        for module in (transport, composed, schema):
            if Path(module.__file__).absolute().parent != directory:
                raise Stop("code_import_origin")
        _consume_marker(custody / (INTENT + ".consumed"))
        consumed = True
        result = _run_plan(transport._supervise, _live_worker, composed)
    except Stop as exc:
        reason = str(exc)
        result = _report("blocked", reason, 2 if consumed else 0,
                         consumed=consumed or reason in ("marker_write_failed", "approval_already_consumed"))
    except (OSError, KeyError, ImportError, ValueError, RuntimeError):
        result = _report("blocked", "local_preflight_failure", 2 if consumed else 0, consumed=consumed)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "live_root_schema_observed" else 2


if __name__ == "__main__":
    sys.exit(main())
