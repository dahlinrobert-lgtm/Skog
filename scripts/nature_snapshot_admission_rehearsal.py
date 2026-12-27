"""Disposable B4 journal: only B3-validated evidence can advance B.

Distinct file/format from B2; trusted local fixture paths and processes only.
No authority, collector integration, production storage or live I/O.
"""
from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3

from scripts.nature_snapshot_continuity_rehearsal import (
    Intent, Ledger, SOURCES, MAX_RECORDS, new_ledger,
)
from scripts.nature_snapshot_coverage_rehearsal import (
    Plan, Unit, Page, assess, plan_bytes,
)
from scripts.nature_snapshot_durable_rehearsal import IntegrityHold, _transition_row

NAME = "synthetic-nature-admission.sqlite3"
APP_ID = 0x534B4F48
VERSION = 1
MAX_RECEIPTS = 32
MAX_PAYLOAD = 5 * 1024 * 1024
MAX_JOURNAL = 16 * 1024 * 1024
MAX_DB_BYTES = 32 * 1024 * 1024
QUARANTINE = ("QUARANTINE_COVERAGE", "QUARANTINE_COUNTS")
SCHEMA = """
CREATE TABLE meta (singleton INTEGER PRIMARY KEY CHECK(singleton=1),
 source TEXT NOT NULL, seq INTEGER NOT NULL, revision INTEGER NOT NULL,
 baseline INTEGER NOT NULL CHECK(baseline IN (0,1)));
CREATE TABLE evidence (seq INTEGER PRIMARY KEY, run_id TEXT NOT NULL UNIQUE,
 stamp TEXT NOT NULL, digest TEXT NOT NULL, payload BLOB NOT NULL,
 disposition TEXT NOT NULL);
CREATE TABLE current_state (key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL);
CREATE TABLE transitions (seq INTEGER PRIMARY KEY,
 run_id TEXT NOT NULL REFERENCES evidence(run_id), observed_at TEXT NOT NULL,
 key TEXT NOT NULL, kind TEXT NOT NULL, before_value TEXT, after_value TEXT);
"""


@dataclass(frozen=True)
class Receipt:
    run_id: str
    stamp: str
    digest: str
    payload: bytes
    disposition: str


@dataclass(frozen=True)
class Snapshot:
    ledger: Ledger
    receipts: tuple[Receipt, ...] = ()


@dataclass(frozen=True)
class Admission:
    code: str
    snapshot: Snapshot


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _pack(intent, raw, plan, pin, pages):
    # Called only after B3 validates the bounded exact bytes. Ordering of the
    # page set is not part of identity; every page's original bytes are.
    return _json({"schema": 1, "intent": [intent.source, intent.run_id,
                  intent.observed_at, intent.sha256, intent.expected_revision],
                  "raw": raw.hex(), "plan": plan_bytes(plan).hex(), "pin": pin,
                  "pages": sorted((p.sha256, p.raw.hex()) for p in pages)})


def _unpack(payload):
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_PAYLOAD:
        raise ValueError("payload bound")
    body = json.loads(payload)
    p = json.loads(bytes.fromhex(body["plan"]))
    plan = Plan(p["source"], p["run_id"], p["observed_at"], p["expected_revision"],
                tuple(p["counties"]), tuple(p["queries"]),
                tuple(Unit(*u) for u in p["units"]), p["unique_count"])
    args = (Intent(*body["intent"]), bytes.fromhex(body["raw"]), plan,
            body["pin"], tuple(Page(d, bytes.fromhex(r)) for d, r in body["pages"]))
    if _pack(*args) != payload:
        raise ValueError("noncanonical receipt")
    return args


def _admit(old, intent, raw, plan, pin, pages):
    result = assess(old.ledger, intent, raw, plan, pin, pages)
    if result.code not in ("COMPLETE_SYNTHETIC", *QUARANTINE):
        return Admission(result.code, old)
    payload = _pack(intent, raw, plan, pin, pages)
    digest = _digest(payload)
    for prior in old.receipts:
        if prior.run_id == intent.run_id:
            return Admission("REPLAY" if prior.payload == payload else "HOLD_RUN_CONFLICT", old)
    # Quarantine has its own sequence and consumes the run ID, but never changes
    # the B revision. Enforce ordering and CAS on both paths.
    if intent.expected_revision != old.ledger.revision:
        return Admission("HOLD_STALE_REVISION", old)
    if old.receipts and intent.observed_at <= old.receipts[-1].stamp:
        return Admission("HOLD_LATE_OBSERVATION", old)
    if (len(old.receipts) >= MAX_RECEIPTS or len(payload) > MAX_PAYLOAD
            or sum(len(r.payload) for r in old.receipts) + len(payload) > MAX_JOURNAL):
        return Admission("HOLD_CAPACITY", old)
    if result.code in QUARANTINE:
        ledger, code = old.ledger, result.code
    else:
        if result.decision.code not in ("BASELINE", "OBSERVED"):
            return Admission("HOLD_EVIDENCE", old)
        ledger, code = result.decision.ledger, result.decision.code
    receipt = Receipt(intent.run_id, intent.observed_at, digest, payload, code)
    return Admission(code, Snapshot(ledger, old.receipts + (receipt,)))


def _connect(path, create=False):
    path = Path(path)
    if (not path.is_absolute() or path.name != NAME or path.parent.is_symlink()
            or path.is_symlink() or not path.is_file()
            or path.stat().st_size > MAX_DB_BYTES):
        raise IntegrityHold("invalid synthetic B4 fixture path")
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5,
                         isolation_level=None)
    try:
        if db.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
            raise IntegrityHold("wrong journal mode")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        if not create and (db.execute("PRAGMA application_id").fetchone()[0] != APP_ID
                           or db.execute("PRAGMA user_version").fetchone()[0] != VERSION):
            raise IntegrityHold("wrong B4 format")
        return db
    except BaseException:
        db.close()
        raise


def create_fixture(directory, source):
    directory = Path(directory)
    if (source not in SOURCES or not directory.is_absolute()
            or directory.is_symlink() or not directory.is_dir()):
        raise ValueError("synthetic disposable directory/source required")
    path = directory / NAME
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(_connect(path, create=True)) as db:
        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        db.execute(f"PRAGMA application_id={APP_ID}")
        db.execute(f"PRAGMA user_version={VERSION}")
        db.execute("INSERT INTO meta VALUES (1,?,0,0,0)", (source,))
        db.commit()
    return path


def _rebuild(db):
    try:
        meta = db.execute("SELECT singleton,source,seq,revision,baseline FROM meta LIMIT 2").fetchall()
        if len(meta) != 1 or meta[0][0] != 1 or meta[0][1] not in SOURCES:
            raise IntegrityHold("meta")
        _, source, seq, revision, baseline = meta[0]
        if (type(seq) is not int or type(revision) is not int
                or not 0 <= revision <= seq <= MAX_RECEIPTS or baseline not in (0, 1)):
            raise IntegrityHold("meta bounds")
        sizes = db.execute("SELECT seq,length(payload),typeof(payload) FROM evidence "
                           "ORDER BY seq LIMIT ?", (MAX_RECEIPTS + 1,)).fetchall()
        if (len(sizes) != seq or any(i != n or t != "blob" or not 1 <= s <= MAX_PAYLOAD
                                   for n, (i, s, t) in enumerate(sizes, 1))
                or sum(s for _, s, _ in sizes) > MAX_JOURNAL):
            raise IntegrityHold("journal bounds")
        old = Snapshot(new_ledger(source))
        for i, run, stamp, digest, payload, disposition in db.execute(
                "SELECT seq,run_id,stamp,digest,payload,disposition FROM evidence ORDER BY seq"):
            if _digest(payload) != digest:
                raise IntegrityHold("evidence digest")
            args = _unpack(payload)
            decision = _admit(old, *args)
            if (decision.code != disposition or len(decision.snapshot.receipts) != i
                    or decision.snapshot.receipts[-1] != Receipt(run, stamp, digest, payload, disposition)):
                raise IntegrityHold("evidence replay mismatch")
            old = decision.snapshot
        l = old.ledger
        if (l.revision, int(l.baseline_exists)) != (revision, baseline):
            raise IntegrityHold("revision or baseline")
        state = db.execute("SELECT key,value FROM current_state ORDER BY key LIMIT ?",
                           (MAX_RECEIPTS * MAX_RECORDS + 1,)).fetchall()
        if tuple(state) != l.state:
            raise IntegrityHold("materialized state")
        events = db.execute("SELECT seq,run_id,observed_at,key,kind,before_value,after_value "
                            "FROM transitions ORDER BY seq LIMIT ?",
                            (2 * MAX_RECEIPTS * MAX_RECORDS + 1,)).fetchall()
        if events != [_transition_row(i, t) for i, t in enumerate(l.transitions, 1)]:
            raise IntegrityHold("materialized transitions")
        return old
    except (ValueError, TypeError, KeyError, IndexError, RecursionError, OverflowError,
            sqlite3.DatabaseError) as error:
        raise IntegrityHold("invalid B4 journal") from error


def read_fixture(path):
    with closing(_connect(path)) as db:
        db.execute("BEGIN")
        old = _rebuild(db)
        db.commit()
        return old


def commit_fixture(path, intent, raw, plan, pin, pages, *, _test_hook=None):
    """Single serialized entry point; no complete path without B3 evidence."""
    hook = _test_hook or (lambda _: None)
    with closing(_connect(path)) as db:
        try:
            db.execute("BEGIN IMMEDIATE")
            old = _rebuild(db)
            result = _admit(old, intent, raw, plan, pin, pages)
            new = result.snapshot
            if new is old:
                db.rollback()
                return result
            r = new.receipts[-1]
            hook("before_evidence")
            db.execute("INSERT INTO evidence VALUES (?,?,?,?,?,?)",
                       (len(new.receipts), r.run_id, r.stamp, r.digest, r.payload, r.disposition))
            hook("after_evidence")
            if new.ledger is not old.ledger:
                db.execute("DELETE FROM current_state")
                db.executemany("INSERT INTO current_state VALUES (?,?)", new.ledger.state)
                hook("after_state")
                db.executemany("INSERT INTO transitions VALUES (?,?,?,?,?,?,?)", (
                    _transition_row(i, t) for i, t in enumerate(
                        new.ledger.transitions[len(old.ledger.transitions):],
                        len(old.ledger.transitions) + 1)))
                hook("after_transitions")
            changed = db.execute(
                "UPDATE meta SET seq=?,revision=?,baseline=? WHERE singleton=1 AND seq=? AND revision=?",
                (len(new.receipts), new.ledger.revision, int(new.ledger.baseline_exists),
                 len(old.receipts), old.ledger.revision)).rowcount
            if changed != 1 or _rebuild(db) != new:
                raise IntegrityHold("transaction replay mismatch")
            hook("before_commit")
            db.commit()
        except BaseException:
            if db.in_transaction:
                db.rollback()
            raise
        hook("after_commit")
        return result
