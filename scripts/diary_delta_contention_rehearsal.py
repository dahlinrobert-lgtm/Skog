"""D1.4b: cooperative POSIX fixture lock and caller-held catalog-head pin.

Only generated disposable D1.4 archives. No provider, real storage, cleanup,
production or privacy authority. Not an authenticated monotonic head.
"""
from contextlib import contextmanager, closing
import os
import re
import sqlite3

from scripts import diary_delta_durable_compaction_rehearsal as r
from scripts import diary_delta_capacity_rehearsal as c
from scripts import diary_delta_storage_rehearsal as d


class Busy(Exception):
    pass


@contextmanager
def locked(root):
    # Directory inode lock avoids creating a new file in the exact D1.4 inventory.
    # Trusted stable local root, cooperating callers only; not a security sandbox.
    import fcntl
    r.require(os.name == "posix" and root.is_absolute()
              and root.is_dir() and not root.is_symlink(), "fixture directory")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Busy from exc
        yield
    finally:
        os.close(fd)


def _head_locked(root, anchor_pin):
    r.inventory(root)
    anchor = c.anchor_read(root / "external-anchor.json", anchor_pin)
    with closing(r.connect(root)) as db:
        db.execute("BEGIN")
        rows = r.verify_catalog(root, db, anchor_pin, anchor)
        _, original = r.catalog(db, anchor_pin)
        db.execute("COMMIT")
    # Bind entire audited catalog, not just revision or final projection.
    return {
        "revision": rows[-1][0],
        "pin": d.digest({"schema": "d14b-fixture-head-v1", "anchor": anchor_pin,
                         "original": original, "rows": rows}),
    }


def observe(root, anchor_pin):
    """Observation only; caller decides which pin is independently expected."""
    with locked(root):
        return _head_locked(root, anchor_pin)


def _result(status, head=None):
    return {"status": status, "observed_head": head, "production_allowed": False,
            "deletion_allowed": False, "privacy_copy_allowed": False}


def _publish_locked(root, anchor_pin, expected_head, fault=None):
    r.require(isinstance(expected_head, str)
              and bool(re.fullmatch(r"[a-f0-9]{64}", expected_head)), "expected head")
    r.require(fault is None or fault in r.FAULTS, "fault")
    before = _head_locked(root, anchor_pin)
    if before["pin"] != expected_head:
        # Never return a replacement pin that can be automatically adopted.
        return _result("STALE_HOLD")
    if before["revision"] == 1:
        return _result("REPLAY", before)
    # Lock spans inventory, all candidate generation/audit/fsync and commit.
    status = r.publish(root, anchor_pin, fault=fault)
    if status != "PUBLISHED":
        return _result("HOLD")
    after = _head_locked(root, anchor_pin)
    r.require(after["revision"] == 1 and after["pin"] != expected_head,
              "head advancement")
    return _result("PUBLISHED", after)


def attempt(root, anchor_pin, expected_head, fault=None):
    """Explicit cooperative one-shot attempt; no waiting, retry or auto-repin."""
    try:
        with locked(root):
            return _publish_locked(root, anchor_pin, expected_head, fault)
    except Busy:
        return _result("BUSY_HOLD")
    except (ValueError, OSError, sqlite3.Error):
        return _result("HOLD")
