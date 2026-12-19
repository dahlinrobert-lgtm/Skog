"""Offline-only trusted third-store high-water anchor.

A separate SQLite file models an independently retained rollback domain.
Append one exact witness-history checkpoint before the witness commits.
An uncertain cross-store write blocks forever until a separately designed
reconciliation; never initialize/catch up from an existing witness.
No actual independence, remote CAS, trusted clock or production authority.
"""
from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3

from scripts.lantmateriet_pinned_activation import ActivationRejected, _canonical, _hash, _json
from scripts.lantmateriet_signed_activation import _hex
try:
    import fcntl
except ImportError:
    fcntl = None
import sys

MAX_ANCHOR_STEPS = 8192
_META = "CREATE TABLE identity (binding BLOB NOT NULL)"
_EVENTS = ("CREATE TABLE anchor (seq INTEGER PRIMARY KEY, digest TEXT NOT NULL, "
           "previous TEXT NOT NULL)")
_SCHEMA = {"identity": _META, "anchor": _EVENTS}


def witness_genesis(binding):
    return _hash(b"skog/witness-history-anchor/v1\x00" + binding)


def witness_extend(head, row, recovery):
    return _hash(_canonical({"domain": "skog/witness-history-step/v1",
                            "previous": head, "checkpoint": list(row),
                            "recovery_sha256": None if recovery is None else _hash(recovery)}))


def require_distinct(*paths):
    resolved = [Path(p).resolve() for p in paths]
    if len(set(resolved)) != len(resolved):
        raise ActivationRejected("anchor stores must be distinct")
    identities = [(s.st_dev, s.st_ino) for s in (p.stat() for p in resolved)]
    if len(set(identities)) != len(identities):
        raise ActivationRejected("anchor stores must not alias an inode")


def reject_sqlite_sidecars(path):
    """Observation must not trigger recovery or create SQLite sidecars."""
    for suffix in ("-journal","-wal","-shm"):
        if os.path.lexists(str(Path(path).resolve())+suffix):
            raise ActivationRejected("observation requires clean SQLite files")


def provision_anchor(path, binding):
    if not _hex(_json(binding).get("head_anchor_id"), 64):
        raise ActivationRejected("explicit anchor identity required")
    with Path(path).open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        with db:
            for sql in _SCHEMA.values():
                db.execute(sql)
            db.execute("INSERT INTO identity VALUES (?)", (binding,))


class HeadAnchor:
    def __init__(self, path, binding, *, observation_only=False):
        if sys.platform != "linux" or fcntl is None:
            raise ActivationRejected("Linux flock required for anchor")
        if not _hex(_json(binding).get("head_anchor_id"), 64):
            raise ActivationRejected("anchor identity required")
        self.path, self.binding = Path(path), binding
        self.observation_only=observation_only
        self.file = self.path.open("rb" if observation_only else "r+b")
        try:
            fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.transaction() as db:
                self.scan(db)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.file.close()

    @contextmanager
    def transaction(self):
        if self.file.closed:
            raise ActivationRejected("anchor closed")
        st, opened = self.path.stat(), os.fstat(self.file.fileno())
        if (st.st_dev, st.st_ino) != (opened.st_dev, opened.st_ino):
            raise ActivationRejected("anchor inode changed")
        if self.observation_only:
            reject_sqlite_sidecars(self.path)
        mode="?mode=ro" if self.observation_only else "?mode=rw"
        with closing(sqlite3.connect(self.path.resolve().as_uri() + mode,
                                     uri=True, timeout=5, isolation_level=None)) as db:
            if db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
                raise ActivationRejected("anchor journal mode")
            if self.observation_only:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
            else:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
            try:
                actual = {name: (kind, sql) for name, kind, sql in db.execute(
                    "SELECT name,type,sql FROM sqlite_master WHERE name NOT GLOB 'sqlite_*'")}
                if (actual != {k: ("table", v) for k, v in _SCHEMA.items()}
                        or db.execute("SELECT binding FROM identity LIMIT 2").fetchall() != [(self.binding,)]
                        or db.execute("PRAGMA quick_check(1)").fetchone() != ("ok",)):
                    raise ActivationRejected("anchor identity/schema")
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def scan(self, db):
        rows = db.execute("SELECT seq,CASE WHEN length(digest)=64 THEN digest END,"
                          "CASE WHEN length(previous)=64 THEN previous END "
                          "FROM anchor ORDER BY seq LIMIT ?", (MAX_ANCHOR_STEPS+1,)).fetchall()
        if len(rows) > MAX_ANCHOR_STEPS:
            raise ActivationRejected("anchor capacity")
        head = witness_genesis(self.binding)
        for expected, (seq, digest, previous) in enumerate(rows, 1):
            if seq != expected or not _hex(digest, 64) or previous != head or digest == head:
                raise ActivationRejected("invalid anchor history")
            head = digest
        return len(rows), head

    def verify(self, state):
        with self.transaction() as db:
            if self.scan(db) != state:
                raise ActivationRejected("witness and independent anchor mismatch")

    def advance(self, before, after):
        if self.observation_only:
            raise ActivationRejected("read-only anchor observation")
        # Trusted cooperating provider; compare-and-append, never overwrite.
        with self.transaction() as db:
            if (self.scan(db) != before or after[0] != before[0]+1
                    or after[0] > MAX_ANCHOR_STEPS or not _hex(after[1], 64)
                    or after[1] == before[1]):
                raise ActivationRejected("anchor compare-and-append rejected")
            db.execute("INSERT INTO anchor VALUES (?,?,?)", (after[0], after[1], before[1]))
            if self.scan(db) != after:
                raise ActivationRejected("anchor append mismatch")
