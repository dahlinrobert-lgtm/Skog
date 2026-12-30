"""Samråd create-only archive helper and isolated single-pointer state model.

State functions are not wired into the live collector yet. Single writer only;
GitHub cross-run coordination and migration of legacy readers are separate gates.
"""
import gzip
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

if __package__:
    from .samrad_completeness import assess
else:
    from samrad_completeness import assess


def _sync_dir(directory):
    if os.name == "posix":
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _temp_bytes(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        return Path(name)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def archive_bytes(snapshot):
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return gzip.compress(payload, mtime=0)


def create_archive(path, snapshot):
    """Atomic create-only link; identical bytes are an idempotent replay.

    Unsupported hard links fail closed. Never replace a different existing file.
    """
    payload = archive_bytes(snapshot)
    temporary = _temp_bytes(path, payload)
    try:
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != payload:
                raise FileExistsError("Samråd archive collision: existing bytes differ")
        _sync_dir(path.parent)
        return len(payload)
    finally:
        temporary.unlink(missing_ok=True)


def _atomic_json(path, value):
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    temporary = _temp_bytes(path, payload)
    try:
        os.replace(temporary, path)
        _sync_dir(path.parent)
    finally:
        temporary.unlink(missing_ok=True)


def _time(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("timezone required")
    return dt.astimezone(timezone.utc)


def load_state(path):
    if not path.exists():
        return {"schema_version": 1, "last_attempt": None, "last_success": None,
                "last_complete_archive": None}
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or set(state) != {
        "schema_version", "last_attempt", "last_success", "last_complete_archive"
    } or state["schema_version"] != 1:
        raise ValueError("Invalid Samråd state")
    if (state["last_success"] is None) != (state["last_complete_archive"] is None):
        raise ValueError("Inconsistent Samråd receipt")
    return state


def record_attempt(path, attempted_at, status):
    if status not in ("started", "failed", "partial"):
        raise ValueError("Invalid attempt status")
    _time(attempted_at)
    state = load_state(path)
    previous = state["last_attempt"]
    if previous:
        old_time = _time(previous["attempted_at"])
        new_time = _time(attempted_at)
        if new_time < old_time:
            raise ValueError("Stale attempt")
        if new_time == old_time and previous["status"] != "started":
            if previous["status"] == status:
                return state
            raise ValueError("Attempt already terminal")
    if status != "started" and (
        previous is None or previous["attempted_at"] != attempted_at
        or previous["status"] != "started"
    ):
        raise ValueError("No matching started attempt")
    state["last_attempt"] = {"attempted_at": attempted_at, "status": status}
    _atomic_json(path, state)
    return state


def publish_complete(state_path, archive_dir, attempt_at, snapshot, before_commit=None):
    """Stage verified archive, then atomically move the single state pointer.

    A crash before state replacement leaves the old pointer and a retained orphan.
    Recovery is explicit replay of the exact attempt and identical archive bytes.
    """
    reasons = assess(snapshot)
    if reasons:
        raise ValueError("Incomplete Samråd snapshot: " + ", ".join(reasons))
    # Candidate state publication is a package API; live create_archive remains
    # independent. Validate the same native counters/scope as the reader before
    # creating any archive (structural gate is necessary but not sufficient).
    from scripts.samrad_snapshot_reader import validate_complete_payload
    validate_complete_payload(snapshot, snapshot["checked_at"], snapshot["scope_hash"])
    state = load_state(state_path)
    if state["last_attempt"] != {"attempted_at": attempt_at, "status": "started"}:
        raise ValueError("No matching started attempt")
    checked = _time(snapshot["checked_at"])
    if checked < _time(attempt_at):
        raise ValueError("Snapshot predates attempt")
    if state["last_success"] is not None:
        if checked <= _time(state["last_success"]["checked_at"]):
            raise ValueError("Snapshot is not newer")
        if snapshot["scope_hash"] != state["last_success"]["scope_hash"]:
            raise ValueError("Scope changed")
    path = archive_dir / ("samrad_" + checked.strftime("%Y%m%dT%H%M%SZ") + ".json.gz")
    size = create_archive(path, snapshot)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != hashlib.sha256(archive_bytes(snapshot)).hexdigest():
        raise ValueError("Archive verification failed")
    if before_commit is not None:
        before_commit()
    state["last_attempt"] = {"attempted_at": attempt_at, "status": "success"}
    state["last_success"] = {"attempted_at": attempt_at, "checked_at": snapshot["checked_at"],
                             "scope_hash": snapshot["scope_hash"]}
    state["last_complete_archive"] = {"name": path.name, "bytes": size, "sha256": digest}
    _atomic_json(state_path, state)
    return state
