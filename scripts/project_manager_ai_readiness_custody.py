"""SQLite synthetic readiness custody, with caller-retained intent/head.

No actual activation or authority. The caller must retain the anchor independently
and durably; a database cannot attest its own freshness.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import os
from pathlib import Path
import sqlite3

import project_manager_ai_activation as activation
import project_manager_ai_evidence as evidence
from project_manager_ai_routing import _check, _sha

MAX_EVENTS = len(activation.REQUIRED) + 2
EVENT_TYPES = {"attestation": activation.Attestation, "owner": activation.OwnerDecision,
               "revocation": activation.Revocation}


@dataclass(frozen=True)
class Head:
    count: int
    sha256: str


@dataclass(frozen=True)
class Pending:
    previous: Head
    candidate: Head
    record: bytes


@dataclass(frozen=True)
class Snapshot:
    head: Head
    readiness: activation.State
    owner: activation.OwnerDecision | None
    records: tuple[bytes, ...]


def _head_valid(h):
    return type(h) is Head and type(h.count) is int and 0 <= h.count <= MAX_EVENTS and _sha(h.sha256)


def _genesis(pin):
    return Head(0, evidence._digest(evidence._canonical(
        {"schema": 1, "kind": "readiness_genesis", "manifest_sha256": pin})))


def _row(previous, kind, event, now):
    return evidence._canonical({"schema": 1, "sequence": previous.count + 1,
        "previous_sha256": previous.sha256, "kind": kind, "payload": asdict(event),
        "observed_at": now})


class Custody:
    """One trusted-directory local database, independent caller anchor.

    prepare -> caller retains Pending -> commit -> explicit finalize ->
    caller retains Head. A pending anchor is never eligible for assessment.
    A mismatched disk/anchor is not repaired, reset or silently adopted.
    """

    def __init__(self, path, manifest, manifest_pin, rehearsal):
        _check(activation.manifest_sha256(manifest) == manifest_pin, "manifest pin")
        self._path = Path(path).absolute()
        self._manifest, self._pin, self._rehearsal = manifest, manifest_pin, rehearsal
        # Validate the injected rehearsal type, without trusting any result.
        activation.ReadinessFixture(manifest, manifest_pin, rehearsal)

    @contextmanager
    def _connection(self, write=False):
        db = None
        try:
            db = sqlite3.connect(self._path.as_uri() + ("?mode=rw" if write else "?mode=ro"),
                                 uri=True, timeout=2, isolation_level=None)
            db.execute("PRAGMA trusted_schema=OFF")
            if write:
                _check(db.execute("PRAGMA journal_mode").fetchone() == ("delete",),
                       "unexpected journal mode")
                db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
        except sqlite3.Error as exc:
            raise evidence.LedgerError("custody storage hold") from exc
        finally:
            if db is not None:
                db.close()  # Rolls back an uncommitted transaction, never auto-commits.

    def initialize(self):
        """Explicit exclusive bootstrap. Never recreate an absent DB on read."""
        try:
            fd = os.open(self._path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except OSError as exc:
            raise evidence.LedgerError("exclusive initialization denied") from exc
        with self._connection(write=True) as db:
            db.execute("CREATE TABLE metadata (manifest_sha256 TEXT NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?)", (self._pin,))
            db.execute("CREATE TABLE records (sequence INTEGER PRIMARY KEY, payload BLOB NOT NULL)")
            db.commit()
        return _genesis(self._pin)

    def _replay(self, records):
        h = _genesis(self._pin)
        f = activation.ReadinessFixture(self._manifest, self._pin, self._rehearsal)
        owner = None
        _check(type(records) is tuple and len(records) <= MAX_EVENTS, "bounded history")
        for raw in records:
            r = evidence._decode(raw)
            _check(set(r) == {"schema", "sequence", "previous_sha256", "kind", "payload", "observed_at"}
                   and type(r["schema"]) is int and r["schema"] == 1
                   and type(r["sequence"]) is int and r["sequence"] == h.count + 1
                   and r["previous_sha256"] == h.sha256 and type(r["kind"]) is str
                   and r["kind"] in EVENT_TYPES and type(r["payload"]) is dict,
                   "record chain/schema")
            kind = r["kind"]
            try:
                event = EVENT_TYPES[kind](**r["payload"])
            except TypeError as exc:
                raise evidence.LedgerError("record payload schema") from exc
            state, readiness_head = f.snapshot()
            if kind == "attestation":
                _check(owner is None and r["observed_at"] is None, "attestation after decision")
                f.append(readiness_head, event)
            elif kind == "revocation":
                _check(r["observed_at"] is None, "revocation clock field")
                f.revoke(readiness_head, event)
            else:
                _check(owner is None and activation.assess_evidence(self._manifest, state,
                       readiness_head, r["observed_at"], event).simulated_ready,
                       "historical owner decision invalid")
                owner = event
            h = Head(h.count + 1, evidence._digest(raw))
        return f, Snapshot(h, f.snapshot()[0], owner, records)

    def _load(self, db, expected):
        _check(_head_valid(expected), "independent stable anchor required")
        _check(db.execute("SELECT manifest_sha256 FROM metadata LIMIT 2").fetchall() == [(self._pin,)],
               "stored manifest mismatch")
        rows = db.execute("SELECT sequence, length(payload), substr(payload,1,?) "
                          "FROM records ORDER BY sequence LIMIT ?",
                          (evidence.MAX_BYTES + 1, MAX_EVENTS + 1)).fetchall()
        _check(len(rows) <= MAX_EVENTS and all(
            type(seq) is int and seq == i and type(raw) is bytes and
            type(size) is int and 0 < size <= evidence.MAX_BYTES and len(raw) == size
            for i, (seq, size, raw) in enumerate(rows, 1)),
            "stored record bounds or sequence")
        f, snap = self._replay(tuple(raw for _, _, raw in rows))
        _check(snap.head == expected, "rollback, unacknowledged append or tamper")
        return f, snap

    def inspect(self, anchor):
        with self._connection() as db:
            return self._load(db, anchor)[1]

    def _validate_pending(self, pending):
        _check(type(pending) is Pending and _head_valid(pending.previous)
               and _head_valid(pending.candidate)
               and pending.candidate.count == pending.previous.count + 1
               and type(pending.record) is bytes and 0 < len(pending.record) <= evidence.MAX_BYTES
               and pending.candidate.sha256 == evidence._digest(pending.record),
               "pending intent schema")
        r = evidence._decode(pending.record)
        _check(r.get("previous_sha256") == pending.previous.sha256
               and type(r.get("sequence")) is int and r["sequence"] == pending.candidate.count,
               "pending predecessor binding")
        return r

    def _candidate(self, f, snap, raw):
        _check(len(snap.records) < MAX_EVENTS, "event capacity")
        r = evidence._decode(raw)
        _, successor = self._replay(snap.records + (raw,))
        if r["kind"] == "owner":
            _check(f.assess(f.snapshot()[1], r["observed_at"], successor.owner).simulated_ready,
                   "live readiness hold at owner recording")
        return successor

    def prepare(self, anchor, event, *, now=None):
        kinds = [k for k, t in EVENT_TYPES.items() if type(event) is t]
        _check(len(kinds) == 1, "event type")
        with self._connection() as db:
            f, snap = self._load(db, anchor)
            raw = _row(anchor, kinds[0], event, now)
            candidate = self._candidate(f, snap, raw)
            return Pending(anchor, candidate.head, raw)

    def _checkpoint(self, stage):
        """No-op; overridden only by subprocess crash fixtures."""

    def commit(self, pending):
        """Commit exact successor; returned value is not a stable anchor."""
        self._validate_pending(pending)
        with self._connection(write=True) as db:
            f, snap = self._load(db, pending.previous)
            successor = self._candidate(f, snap, pending.record)
            _check(successor.head == pending.candidate, "candidate head mismatch")
            db.execute("INSERT INTO records(sequence,payload) VALUES (?,?)",
                       (pending.candidate.count, pending.record))
            self._checkpoint("before_commit")
            db.commit()
            self._checkpoint("after_commit")
        return pending.candidate

    def finalize(self, pending):
        """Explicit acknowledgment, never invoked by inspect or assess.

        Exact committed successor only; a rolled-back/pre-commit intent holds.
        Caller must retain returned head independently before using it.
        """
        self._validate_pending(pending)
        with self._connection() as db:
            _, snap = self._load(db, pending.candidate)
            _check(snap.records[-1] == pending.record and
                   self._replay(snap.records[:-1])[1].head == pending.previous,
                   "acknowledgment mismatch")
        return pending.candidate

    def assess(self, anchor, now):
        if type(anchor) is Pending:
            return activation.Result("pending_hold")
        try:
            with self._connection() as db:
                f, snap = self._load(db, anchor)
                return f.assess(f.snapshot()[1], now, snap.owner)
        except evidence.LedgerError:
            return activation.Result("custody_hold")
