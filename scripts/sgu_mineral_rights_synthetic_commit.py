"""MRR-006a3: disposable SQLite synthetic append/CAS and recovery rehearsal."""
from contextlib import closing
import gzip
import os
from pathlib import Path
import sqlite3
import stat

from scripts import sgu_mineral_rights_synthetic_capacity as c

d = c.d
NAME = "synthetic-mrr006a3.sqlite3"
PREFIX = "mrr006a3-synthetic-"
APP = 0x534D5233
GENESIS = "0" * 64
MAX_DB = 32 * 1024 * 1024
MODES = ("checkpoint7", "checkpoint30")


def _need(ok, reason):
    c.need(ok, reason)


def _path(path):
    path = Path(path)
    _need(path.is_absolute() and path.name == NAME and
          path.parent.name.startswith(PREFIX), "fixture path")
    directory = path.parent.lstat()
    _need(stat.S_ISDIR(directory.st_mode) and not path.parent.is_symlink(),
          "fixture directory")
    return path


def create(directory, mode):
    """Create-only database in a caller-created disposable synthetic directory."""
    _need(mode in MODES, "mode")
    path = _path(Path(directory) / NAME)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        _need(db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete", "journal")
        db.execute("PRAGMA synchronous=FULL")
        db.execute(f"PRAGMA application_id={APP}")
        db.executescript("""
        BEGIN IMMEDIATE;
        CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1), mode TEXT NOT NULL,
            revision INTEGER NOT NULL, head TEXT NOT NULL,
            accepted_index INTEGER, accepted_sha TEXT);
        CREATE TABLE attempts (seq INTEGER PRIMARY KEY, prev TEXT NOT NULL,
            commit_sha TEXT NOT NULL UNIQUE, source_pin TEXT NOT NULL,
            frame BLOB NOT NULL);
        COMMIT;
        """)
        db.execute("INSERT INTO meta VALUES (1, ?, 0, ?, NULL, NULL)", (mode, GENESIS))
    return path


def _connect(path):
    path = _path(path)
    info = path.lstat()
    _need(stat.S_ISREG(info.st_mode) and not path.is_symlink() and
          0 < info.st_size <= MAX_DB, "fixture file")
    db = sqlite3.connect(path.as_uri()+"?mode=rw", uri=True, isolation_level=None, timeout=2)
    try:
        db.execute("PRAGMA synchronous=FULL")
        _need(db.execute("PRAGMA application_id").fetchone()[0] == APP
              and db.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
              and db.execute("PRAGMA synchronous").fetchone()[0] == 2, "fixture format")
        return db
    except BaseException:
        db.close()
        raise


def _head(mode, seq, previous, pin, frame):
    return c.sha(d._raw(dict(mode=mode, seq=seq, previous=previous,
                             source_pin=pin, frame_sha256=c.sha(frame))))


def _pins(pins):
    _need(type(pins) is tuple and len(pins) <= c.MAX_ATTEMPTS
          and all(d._sha(p) for p in pins), "prefix pins")


def _audit(db, mode, pins, expected_head=None):
    """Require caller's complete ordered input pins; never trust a checkpoint alone."""
    _pins(pins)
    _need(mode in MODES and (expected_head is None or d._sha(expected_head)), "audit scope")
    meta = db.execute("SELECT id,mode,revision,head,accepted_index,accepted_sha FROM meta").fetchall()
    _need(len(meta) == 1 and meta[0][:3] == (1, mode, len(pins)), "meta or prefix length")
    count, largest = db.execute("SELECT count(*), coalesce(max(length(frame)),0) FROM attempts").fetchone()
    _need(count == len(pins) and largest <= c.MAX_FRAME, "attempt bounds")
    rows = db.execute("SELECT seq,prev,commit_sha,source_pin,frame FROM attempts ORDER BY seq").fetchall()
    chain = GENESIS
    frames = []
    accepted_index = accepted_sha = None
    accepted_count = 0
    for i, (seq, prev, commit_sha, pin, frame) in enumerate(rows):
        _need(type(seq) is int and seq == i and prev == chain and pin == pins[i]
              and type(frame) is bytes and 0 < len(frame) <= c.MAX_FRAME
              and commit_sha == _head(mode, i, chain, pin, frame), "chain")
        chain = commit_sha
        frames.append(frame)
        obj = c._decode(c._unzip(frame))
        if obj["kind"] in ("checkpoint", "delta"):
            accepted_index, accepted_sha = i, pin
            accepted_count += 1
    _need(meta[0][3:] == (chain, accepted_index, accepted_sha)
          and (expected_head is None or expected_head == chain), "pointer or caller head")
    if frames:
        witness = d._raw({"sha256": list(pins)})
        restored, stats = c.audit(tuple(frames), mode, witness, c.sha(witness))
        _need(stats["accepted"] == accepted_count, "accepted count")
    else:
        restored = ()
    latest = restored[accepted_index] if accepted_index is not None else None
    return dict(revision=len(pins), head=chain, accepted_index=accepted_index,
                accepted_sha256=accepted_sha, accepted_count=accepted_count,
                latest=latest, restored=restored)


def audit(path, mode, pins, expected_head=None):
    with closing(_connect(path)) as db:
        db.execute("BEGIN")
        try:
            state = _audit(db, mode, pins, expected_head)
        finally:
            db.execute("ROLLBACK")
        return state


def _append(path, mode, prefix, expected_head, current, current_pin, fault=lambda stage: None):
    """Private fault seam. Expected revision = length of caller's prior attempt pins.

    A retry of the latest transaction can prove equality; a stale writer that
    proposes different bytes or an older predecessor cannot advance the chain.
    """
    _pins(prefix)
    _need(len(prefix) < c.MAX_ATTEMPTS and d._sha(expected_head)
          and type(current) is bytes and 0 < len(current) <= d.MAX_BYTES
          and d._sha(current_pin) and c.sha(current) == current_pin, "append input")
    c._decode(current)  # only canonical generated fixtures, including HOLD
    with closing(_connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            n, = db.execute("SELECT count(*) FROM attempts").fetchone()
            if n == len(prefix) + 1:
                state = _audit(db, mode, prefix+(current_pin,))
                prev, = db.execute("SELECT prev FROM attempts WHERE seq=?", (len(prefix),)).fetchone()
                _need(prev == expected_head and state["restored"][-1] == current, "retry conflict")
                db.execute("ROLLBACK")
                return dict(result="COMMIT_REPLAY", head=state["head"],
                            revision=state["revision"], accepted_sha256=state["accepted_sha256"])
            _need(n == len(prefix), "stale revision")
            prior = _audit(db, mode, prefix, expected_head)
            receipt = d.compare(prior["latest"], current)
            frame = gzip.compress(d._raw(c._frame(n, prior["accepted_count"], mode, current, receipt)),
                                  compresslevel=6, mtime=0)
            _need(0 < len(frame) <= c.MAX_FRAME, "frame bound")
            head = _head(mode, n, expected_head, current_pin, frame)
            db.execute("INSERT INTO attempts VALUES (?, ?, ?, ?, ?)",
                       (n, expected_head, head, current_pin, frame))
            fault("after_frame")
            accepted_index, accepted_sha = prior["accepted_index"], prior["accepted_sha256"]
            if receipt["result"] in ("BASELINE", "DELTA"):
                accepted_index, accepted_sha = n, current_pin
            changed = db.execute("""UPDATE meta SET revision=?,head=?,accepted_index=?,accepted_sha=?
                WHERE id=1 AND mode=? AND revision=? AND head=?""",
                (n+1, head, accepted_index, accepted_sha, mode, n, expected_head))
            _need(changed.rowcount == 1, "CAS")
            # Verify new complete prefix inside same write transaction before commit.
            _audit(db, mode, prefix+(current_pin,), head)
            fault("before_commit")
            db.execute("COMMIT")
            fault("after_commit")
            return dict(result=receipt["result"], head=head, revision=n+1,
                        accepted_sha256=accepted_sha)
        finally:
            if db.in_transaction:
                db.execute("ROLLBACK")


def append(path, mode, prefix, expected_head, current, current_pin):
    """Synthetic transaction only; no source, customer output or production authority."""
    return _append(path, mode, prefix, expected_head, current, current_pin)
