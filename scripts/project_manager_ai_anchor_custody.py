"""Synthetic persistent anchor/intent custody. No runtime authorization.

A separate caller-retained witness pins this journal's latest generation. The
journal cannot establish its own freshness or protect a rolled-back witness.
"""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import sqlite3

import project_manager_ai_activation as activation
import project_manager_ai_evidence as evidence
import project_manager_ai_readiness_custody as ledger
from project_manager_ai_routing import _check, _sha

MAX_GENERATIONS = 2 * ledger.MAX_EVENTS
MAX_ROW = 2 * evidence.MAX_BYTES + 2048


@dataclass(frozen=True)
class Witness:
    generation: int
    sha256: str


@dataclass(frozen=True)
class Snapshot:
    witness: Witness
    stable_head: ledger.Head
    pending: ledger.Pending | None
    records: tuple[bytes, ...]


def _witness_valid(w):
    return (type(w) is Witness and type(w.generation) is int
            and 0 <= w.generation <= MAX_GENERATIONS and _sha(w.sha256))


def _genesis(pin):
    return Witness(0, evidence._digest(evidence._canonical(
        {"schema": 1, "kind": "anchor_genesis", "manifest_sha256": pin})))


def _decode(raw):
    _check(type(raw) is bytes and 0 < len(raw) <= MAX_ROW, "anchor row bounds")
    try:
        row = json.loads(raw.decode("ascii"), object_pairs_hook=evidence._no_duplicates)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise evidence.LedgerError("anchor JSON") from exc
    _check(type(row) is dict and evidence._canonical(row) == raw, "anchor canonical JSON")
    return row


def _head(value):
    _check(type(value) is dict and set(value) == {"count", "sha256"}, "head schema")
    h = ledger.Head(**value)
    _check(ledger._head_valid(h), "ledger head")
    return h


def _pending_payload(p):
    return {"previous": asdict(p.previous), "candidate": asdict(p.candidate),
            "record_hex": p.record.hex()}


class AnchorCustody:
    """One local anchor journal distinct from the readiness SQLite file.

    Lock order: anchor, then readiness. A stable witness is mandatory for each
    operation. A new witness is a candidate until independently retained.
    """

    def __init__(self, path, readiness, manifest_pin):
        _check(isinstance(readiness, ledger.Custody) and _sha(manifest_pin)
               and readiness._pin == manifest_pin, "readiness/manifest binding")
        self._path = Path(path).absolute()
        other = readiness._path
        _check(self._path.resolve() != other.resolve()
               and not (self._path.exists() and other.exists()
                        and self._path.samefile(other)), "distinct custody paths")
        self._readiness, self._pin = readiness, manifest_pin

    @contextmanager
    def _connection(self, write=False):
        db = None
        try:
            db = sqlite3.connect(self._path.as_uri() + ("?mode=rw" if write else "?mode=ro"),
                                 uri=True, timeout=2, isolation_level=None)
            db.execute("PRAGMA trusted_schema=OFF")
            if write:
                _check(db.execute("PRAGMA journal_mode").fetchone() == ("delete",),
                       "unexpected anchor journal mode")
                db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
        except sqlite3.Error as exc:
            raise evidence.LedgerError("anchor storage hold") from exc
        finally:
            if db is not None:
                db.close()

    def initialize(self):
        """Exclusive bootstrap only against an exact empty readiness ledger."""
        self._readiness.inspect(ledger._genesis(self._pin))
        try:
            fd = os.open(self._path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except OSError as exc:
            raise evidence.LedgerError("anchor exclusive initialization denied") from exc
        with self._connection(write=True) as db:
            db.execute("CREATE TABLE metadata (manifest_sha256 TEXT NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?)", (self._pin,))
            db.execute("CREATE TABLE records (generation INTEGER PRIMARY KEY, payload BLOB NOT NULL)")
            db.commit()
        return _genesis(self._pin)

    def _decode_pending(self, payload):
        _check(type(payload) is dict and set(payload) == {"previous", "candidate", "record_hex"}
               and type(payload["record_hex"]) is str
               and 0 < len(payload["record_hex"]) <= 2 * evidence.MAX_BYTES, "intent schema")
        try:
            raw = bytes.fromhex(payload["record_hex"])
        except ValueError as exc:
            raise evidence.LedgerError("intent encoding") from exc
        _check(raw.hex() == payload["record_hex"], "noncanonical intent encoding")
        p = ledger.Pending(_head(payload["previous"]), _head(payload["candidate"]), raw)
        self._readiness._validate_pending(p)
        return p

    def _replay(self, records):
        _check(type(records) is tuple and len(records) <= MAX_GENERATIONS, "anchor history bounds")
        w, stable, pending = _genesis(self._pin), ledger._genesis(self._pin), None
        for raw in records:
            row = _decode(raw)
            _check(set(row) == {"schema", "generation", "previous_sha256", "kind", "payload"}
                   and type(row["schema"]) is int and row["schema"] == 1
                   and type(row["generation"]) is int and row["generation"] == w.generation + 1
                   and row["previous_sha256"] == w.sha256, "anchor chain")
            if row["kind"] == "pending":
                _check(pending is None, "pending already retained")
                pending = self._decode_pending(row["payload"])
                _check(pending.previous == stable, "intent not exact successor")
            elif row["kind"] == "ack":
                payload = row["payload"]
                _check(pending is not None and type(payload) is dict
                       and set(payload) == {"pending_sha256", "head"}
                       and payload["pending_sha256"] == w.sha256
                       and _head(payload["head"]) == pending.candidate, "ack binding")
                stable, pending = pending.candidate, None
            else:
                raise evidence.LedgerError("anchor event")
            w = Witness(w.generation + 1, evidence._digest(raw))
        return Snapshot(w, stable, pending, records)

    def _load(self, db, expected):
        _check(_witness_valid(expected), "independently retained witness required")
        _check(db.execute("SELECT manifest_sha256 FROM metadata LIMIT 2").fetchall() == [(self._pin,)],
               "anchor manifest mismatch")
        rows = db.execute("SELECT generation,length(payload),substr(payload,1,?) "
                          "FROM records ORDER BY generation LIMIT ?",
                          (MAX_ROW + 1, MAX_GENERATIONS + 1)).fetchall()
        _check(len(rows) <= MAX_GENERATIONS and all(
            type(n) is int and n == i and type(raw) is bytes and type(size) is int
            and 0 < size <= MAX_ROW and len(raw) == size
            for i, (n, size, raw) in enumerate(rows, 1)), "anchor record bounds")
        snap = self._replay(tuple(raw for _, _, raw in rows))
        _check(snap.witness == expected, "anchor rollback, tamper or unretained generation")
        return snap

    def inspect(self, witness):
        with self._connection() as db:
            return self._load(db, witness)

    def _checkpoint(self, stage):
        """No-op; overridden by crash tests only."""

    def _append(self, db, snap, kind, payload):
        w = snap.witness
        raw = evidence._canonical({"schema": 1, "generation": w.generation + 1,
                                  "previous_sha256": w.sha256, "kind": kind, "payload": payload})
        successor = self._replay(snap.records + (raw,))
        db.execute("INSERT INTO records(generation,payload) VALUES (?,?)",
                   (successor.witness.generation, raw))
        self._checkpoint("before_anchor_commit")
        db.commit()
        self._checkpoint("after_anchor_commit")
        return successor.witness

    def stage(self, witness, event, *, now=None, expected_pending=None):
        """Retain exact intent before readiness commit; never overwrite pending."""
        with self._connection(write=True) as db:
            s = self._load(db, witness)
            _check(s.pending is None, "pending intent hold")
            p = self._readiness.prepare(s.stable_head, event, now=now)
            _check(expected_pending is None or (type(expected_pending) is ledger.Pending
                   and expected_pending == p), "reserved intent mismatch")
            return self._append(db, s, "pending", _pending_payload(p))

    def commit(self, witness):
        """Commit only the retained pending intent, do not advance anchor."""
        with self._connection(write=True) as db:
            s = self._load(db, witness)
            _check(s.pending is not None, "no retained intent")
            return self._readiness.commit(s.pending)

    def acknowledge(self, witness):
        """Explicitly verify committed candidate, append ack, return new witness."""
        with self._connection(write=True) as db:
            s = self._load(db, witness)
            _check(s.pending is not None, "no retained intent")
            h = self._readiness.finalize(s.pending)
            return self._append(db, s, "ack", {"pending_sha256": witness.sha256,
                                                "head": asdict(h)})

    def assess(self, witness, now):
        try:
            with self._connection() as db:
                s = self._load(db, witness)
                if s.pending is not None:
                    return activation.Result("pending_hold")
                return self._readiness.assess(s.stable_head, now)
        except evidence.LedgerError:
            return activation.Result("anchor_hold")
