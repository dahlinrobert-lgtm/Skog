"""Disposable SQLite rehearsal for the synthetic continuity contract only.

No CLI, live adapter, cloud or collector integration. The test hook is a
private seam for fault injection in isolated fixtures, not a production API.
"""
from contextlib import closing
import os
from pathlib import Path
import sqlite3

from scripts.nature_snapshot_continuity_rehearsal import (
    Intent, Decision, SOURCES, new_ledger, propose,
)

NAME = "synthetic-nature-continuity.sqlite3"
APP_ID = 0x534B4F47
VERSION = 1
MAX_RECEIPTS = 128
MAX_DB_BYTES = 16 * 1024 * 1024
SCHEMA = """
CREATE TABLE meta (
  singleton INTEGER PRIMARY KEY CHECK(singleton=1), source TEXT NOT NULL,
  revision INTEGER NOT NULL, baseline INTEGER NOT NULL CHECK(baseline IN (0,1))
);
CREATE TABLE receipts (
  revision INTEGER PRIMARY KEY, source TEXT NOT NULL, run_id TEXT NOT NULL UNIQUE,
  observed_at TEXT NOT NULL, digest TEXT NOT NULL, expected_revision INTEGER NOT NULL,
  raw BLOB NOT NULL, disposition TEXT NOT NULL
);
CREATE TABLE current_state (key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL);
CREATE TABLE transitions (
  seq INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES receipts(run_id),
  observed_at TEXT NOT NULL, key TEXT NOT NULL, kind TEXT NOT NULL,
  before_value TEXT, after_value TEXT
);
"""


class IntegrityHold(RuntimeError):
    """Malformed or divergent rehearsal evidence; do not repair automatically."""


def _check_path(path):
    path = Path(path)
    if path.name != NAME or not path.is_absolute() or path.parent.is_symlink():
        raise ValueError("fixed absolute synthetic fixture path required")
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_DB_BYTES:
        raise IntegrityHold("invalid synthetic fixture file")
    return path


def _connect(path, *, create=False):
    path = _check_path(path)
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5,
                         isolation_level=None)
    try:
        # Do not silently adopt a different journal format.
        mode = db.execute("PRAGMA journal_mode").fetchone()[0]
        if mode != "delete":
            raise IntegrityHold("unexpected journal mode")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        if not create:
            if (db.execute("PRAGMA application_id").fetchone()[0] != APP_ID
                    or db.execute("PRAGMA user_version").fetchone()[0] != VERSION):
                raise IntegrityHold("wrong synthetic database format")
        return db
    except BaseException:
        db.close()
        raise


def create_fixture(directory, source):
    """Create exactly one fresh file in a caller-owned disposable directory."""
    if source not in SOURCES:
        raise ValueError("synthetic source required")
    directory = Path(directory)
    if not directory.is_absolute() or directory.is_symlink() or not directory.is_dir():
        raise ValueError("absolute disposable directory required")
    path = directory / NAME
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(_connect(path, create=True)) as db:
        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        db.execute(f"PRAGMA application_id={APP_ID}")
        db.execute(f"PRAGMA user_version={VERSION}")
        db.execute("INSERT INTO meta VALUES (1, ?, 0, 0)", (source,))
        db.commit()
    return path


def _transition_row(seq, t):
    return (seq, t.run_id, t.observed_at, t.key, t.kind, t.before, t.after)


def _rebuild(db):
    """Replay exact journal bytes and compare both materializations, not trust them."""
    meta = db.execute("SELECT singleton,source,revision,baseline FROM meta").fetchall()
    if len(meta) != 1 or meta[0][0] != 1 or meta[0][1] not in SOURCES:
        raise IntegrityHold("invalid meta")
    _, source, revision, baseline = meta[0]
    if type(revision) is not int or not 0 <= revision <= MAX_RECEIPTS or baseline not in (0, 1):
        raise IntegrityHold("invalid revision/baseline")
    ledger = new_ledger(source)
    rows = db.execute(
        "SELECT revision,source,run_id,observed_at,digest,expected_revision,raw,disposition "
        "FROM receipts ORDER BY revision LIMIT ?", (MAX_RECEIPTS + 1,)
    ).fetchall()
    if len(rows) != revision or len(rows) > MAX_RECEIPTS:
        raise IntegrityHold("journal cardinality mismatch")
    for seq, src, run, stamp, digest, expected, raw, disposition in rows:
        if seq != ledger.revision + 1:
            raise IntegrityHold("journal sequence mismatch")
        decision = propose(ledger, Intent(src, run, stamp, digest, expected), raw)
        if (decision.code not in ("BASELINE", "OBSERVED", "QUARANTINED_INCOMPLETE")
                or decision.code != disposition or decision.ledger.revision != seq):
            raise IntegrityHold("journal receipt mismatch")
        ledger = decision.ledger
    if int(ledger.baseline_exists) != baseline:
        raise IntegrityHold("baseline materialization mismatch")
    state = db.execute("SELECT key,value FROM current_state ORDER BY key").fetchall()
    if tuple(state) != ledger.state:
        raise IntegrityHold("state materialization mismatch")
    transitions = db.execute(
        "SELECT seq,run_id,observed_at,key,kind,before_value,after_value FROM transitions ORDER BY seq"
    ).fetchall()
    if transitions != [_transition_row(i, t) for i, t in enumerate(ledger.transitions, 1)]:
        raise IntegrityHold("transition materialization mismatch")
    return ledger


def read_fixture(path):
    with closing(_connect(path)) as db:
        db.execute("BEGIN")
        ledger = _rebuild(db)
        db.commit()
        return ledger


def commit_fixture(path, intent, raw, *, _test_hook=None):
    """One serialized writer transaction; replay/hold never mutates the journal."""
    hook = _test_hook if _test_hook is not None else lambda _: None
    with closing(_connect(path)) as db:
        try:
            db.execute("BEGIN IMMEDIATE")
            old = _rebuild(db)
            decision = propose(old, intent, raw)
            if decision.ledger is old:
                db.rollback()
                return decision
            if old.revision >= MAX_RECEIPTS:
                db.rollback()
                return Decision("HOLD_CAPACITY", old)
            new = decision.ledger
            hook("before_receipt")
            receipt = new.observations[-1]
            i = receipt.intent
            db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", (
                new.revision, i.source, i.run_id, i.observed_at, i.sha256,
                i.expected_revision, receipt.raw, receipt.disposition,
            ))
            hook("after_receipt")
            db.execute("DELETE FROM current_state")
            db.executemany("INSERT INTO current_state VALUES (?,?)", new.state)
            hook("after_state")
            db.executemany("INSERT INTO transitions VALUES (?,?,?,?,?,?,?)", (
                _transition_row(seq, t)
                for seq, t in enumerate(decision.new_transitions, len(old.transitions) + 1)
            ))
            hook("after_transitions")
            changed = db.execute(
                "UPDATE meta SET revision=?,baseline=? WHERE singleton=1 AND revision=?",
                (new.revision, int(new.baseline_exists), old.revision),
            ).rowcount
            if changed != 1 or _rebuild(db) != new:
                raise IntegrityHold("transaction verification failed")
            hook("before_commit")
            db.commit()
        except BaseException:
            if db.in_transaction:
                db.rollback()
            raise
        # Failure here is an uncertain acknowledgement; retry exact intent only.
        hook("after_commit")
        return decision
