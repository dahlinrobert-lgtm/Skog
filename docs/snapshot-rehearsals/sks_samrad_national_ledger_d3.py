"""Local synthetic-only SQLite ledger: no provider, production or original custody."""
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
import hashlib
import os
from pathlib import Path
import sqlite3

import sks_samrad_national_checkpoint_d2 as d2
import sks_samrad_national_delta_d1 as d1
from sks_daily_semantic_parity_f3 import Hold, need

MAX_TOTAL = 16 * 1024 * 1024
FORMAT = "samrad-fixture-ledger-v1"


@dataclass(frozen=True)
class Anchor:
    interval: int
    seq: int
    sha256: str
    checkpoint_day: str


@dataclass(frozen=True)
class Receipt:
    anchor: Anchor
    latest: d1.Snapshot | None


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def genesis(interval=7):
    need(type(interval) is int and 1 <= interval <= d2.MAX_DAYS, "interval")
    return Anchor(interval, 0, _sha(d2._json([FORMAT, interval])), "")


@contextmanager
def _connection(path):
    # Existing fixture DB only. Never initialize or repair missing/corrupt state.
    conn = None
    try:
        conn = sqlite3.connect(Path(path).resolve().as_uri()+"?mode=rw", uri=True,
                               timeout=1.0, isolation_level=None)
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=FULL")
        need(conn.execute("PRAGMA journal_mode").fetchone()[0] == "delete", "journal_mode")
        yield conn
    except sqlite3.Error:
        raise Hold("sqlite_hold") from None
    finally:
        if conn is not None:
            conn.close()


def create(path, *, interval=7):
    """Exclusive NEW disposable synthetic database; existing files untouched."""
    anchor = genesis(interval)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with _connection(path) as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("CREATE TABLE pointer (id INTEGER PRIMARY KEY CHECK(id=1), "
                  "interval INTEGER NOT NULL, seq INTEGER NOT NULL, tip TEXT NOT NULL, "
                  "checkpoint_day TEXT NOT NULL)")
        c.execute("CREATE TABLE blobs (sha TEXT PRIMARY KEY, payload BLOB NOT NULL)")
        c.execute("CREATE TABLE ledger (seq INTEGER PRIMARY KEY, day TEXT UNIQUE NOT NULL, "
                  "snapshot_sha TEXT NOT NULL, kind TEXT NOT NULL, blob_sha TEXT UNIQUE NOT NULL "
                  "REFERENCES blobs(sha), previous TEXT NOT NULL, tip TEXT UNIQUE NOT NULL)")
        c.execute("INSERT INTO pointer VALUES (1,?,?,?,?)",
                  (anchor.interval, anchor.seq, anchor.sha256, anchor.checkpoint_day))
        c.commit()
    return anchor


def _advance(anchor, witness, entry):
    blob_sha = _sha(entry.data)
    tip = _sha(d2._json([FORMAT, anchor.interval, anchor.seq+1, anchor.sha256,
                        witness.day, witness.sha256, entry.kind, blob_sha]))
    return Anchor(anchor.interval, anchor.seq+1, tip,
                  witness.day if entry.kind == "full" else anchor.checkpoint_day)


def _kind(anchor, day):
    return ("full" if not anchor.checkpoint_day or
            (date.fromisoformat(day)-date.fromisoformat(anchor.checkpoint_day)).days
            >= anchor.interval else "delta")


def _expected(expected):
    need(type(expected) is tuple, "witnesses")
    if expected:
        d2._check_witnesses(expected)


def _audit(c, expected, trusted):
    """Audit every ledger member from genesis; trusted external anchor may be a prefix."""
    _expected(expected)
    need(type(trusted) is Anchor and type(trusted.seq) is int
         and 0 <= trusted.seq <= len(expected), "anchor")
    anchor = genesis(trusted.interval)
    if trusted.seq == 0:
        need(anchor == trusted, "trusted_prefix")
    pointer = c.execute("SELECT id,interval,seq,tip,checkpoint_day FROM pointer LIMIT 2").fetchall()
    counts = c.execute("SELECT (SELECT count(*) FROM ledger), (SELECT count(*) FROM blobs), "
                       "(SELECT coalesce(sum(length(payload)),0) FROM blobs)").fetchone()
    need(counts[0] == counts[1] == len(expected) and counts[2] <= MAX_TOTAL, "membership")
    rows = c.execute("SELECT seq,day,snapshot_sha,kind,blob_sha,previous,tip "
                     "FROM ledger ORDER BY seq LIMIT ?", (d2.MAX_DAYS+1,)).fetchall()
    state = None
    for row,witness in zip(rows,expected):
        seq,day,sha,kind,blob_sha,previous,tip = row
        need((seq,day,sha,kind,previous) == (anchor.seq+1,witness.day,witness.sha256,
                                            _kind(anchor,witness.day),anchor.sha256), "ledger_binding")
        size = c.execute("SELECT length(payload) FROM blobs WHERE sha=?", (blob_sha,)).fetchone()
        need(size is not None and 0 < size[0] <= d2.MAX_COMPRESSED, "blob_size")
        data = c.execute("SELECT payload FROM blobs WHERE sha=?", (blob_sha,)).fetchone()[0]
        need(type(data) is bytes and _sha(data) == blob_sha, "blob_digest")
        entry = d2.Entry(kind,data)
        payload = d2.decode(entry)
        if kind == "full":
            target = payload
            d1._validate(target)
            if state is not None:
                d2.guarded_plan(state,target)
        else:
            target = d1.replay(state,payload,expected_target_sha256=witness.sha256)
            need(d2.guarded_plan(state,target) == payload, "delta_guard")
        need(d2.Witness(target.context.delivery_day,target.sha256) == witness, "witness_binding")
        anchor = _advance(anchor,witness,entry)
        need(anchor.sha256 == tip, "ledger_tip")
        if anchor.seq == trusted.seq:
            need(anchor == trusted, "trusted_prefix")
        state = target
    need(pointer == [(1,anchor.interval,anchor.seq,anchor.sha256,anchor.checkpoint_day)],
         "pointer_binding")
    return Receipt(anchor,state)


def audit(path, expected, trusted):
    """Read transaction with full independent expected membership and prior anchor."""
    with _connection(path) as c:
        c.execute("BEGIN")
        result = _audit(c,expected,trusted)
        c.rollback()
        return result


def append(path, expected, anchor, target, witness, *, fault=None):
    """CAS from independently held committed prefix; fault hook is synthetic test seam."""
    _expected(expected)
    need(type(anchor) is Anchor and anchor.seq == len(expected), "cas_anchor")
    extended = expected+(witness,)
    d2._check_witnesses(extended)
    d1._validate(target)
    need(d2.Witness(target.context.delivery_day,target.sha256) == witness, "target_binding")
    with _connection(path) as c:
        c.execute("BEGIN IMMEDIATE")
        prior = _audit(c,expected,anchor)
        delta = d2.guarded_plan(prior.latest,target) if prior.latest is not None else None
        kind = _kind(anchor,witness.day)
        entry = d2.encode(kind,target if kind == "full" else delta)
        next_anchor = _advance(anchor,witness,entry)
        blob_sha = _sha(entry.data)
        c.execute("INSERT INTO blobs VALUES (?,?)", (blob_sha,entry.data))
        if fault is not None:
            fault("after_blob")
        c.execute("INSERT INTO ledger VALUES (?,?,?,?,?,?,?)",
                  (next_anchor.seq,witness.day,witness.sha256,kind,blob_sha,
                   anchor.sha256,next_anchor.sha256))
        changed = c.execute("UPDATE pointer SET seq=?,tip=?,checkpoint_day=? "
                            "WHERE id=1 AND interval=? AND seq=? AND tip=? AND checkpoint_day=?",
                            (next_anchor.seq,next_anchor.sha256,next_anchor.checkpoint_day,
                             anchor.interval,anchor.seq,anchor.sha256,anchor.checkpoint_day)).rowcount
        need(changed == 1, "cas_lost")
        readback = _audit(c,extended,next_anchor)
        need(readback.latest == target, "readback")
        if fault is not None:
            fault("before_commit")
        c.commit()
        if fault is not None:
            fault("after_commit")
    # Independent new connection readback. A subsequent writer may have advanced
    # state; HOLD rather than claiming exact receipt from a different membership.
    result = audit(path,extended,next_anchor)
    need(result.latest == target, "committed_readback")
    return result
