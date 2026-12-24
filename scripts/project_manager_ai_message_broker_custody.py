"""Disposable synthetic broker journal rehearsal; no operational authority.

Caller owns an isolated temporary directory and separately retained exact pins.
No real receipts, network, authenticated actors, durable witness or project writes.
"""
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3

from project_manager_ai_message_broker_fixture import (
    ActorContext, BrokerFixture, OWNER, Result, Revocation, Snapshot, _ident, _time,
)
from project_manager_ai_message_text_view import DISPLAY_ID, MESSAGE_ID, WORK_ID

PILOT = "PM-036-PCP-BROKER-CUSTODY-001"
FILENAME = "synthetic-broker-custody.sqlite3"
MAX_ROWS = 16
MAX_ROW_BYTES = 4096
_SHA = re.compile(r"[a-f0-9]{64}")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _sha(value):
    return type(value) is str and _SHA.fullmatch(value) is not None


# A closed synthetic corpus. The journal stores exact bytes of these fixtures,
# not arbitrary external replies or user data.
_MATCH = dict(status="UTKAST", work_id=WORK_ID, message_id=MESSAGE_ID,
              display_id=DISPLAY_ID, challenge="A1E2E7946975",
              reception_mode="text_only_or_summary")
RECEIPTS = (
    canonical(_MATCH),
    canonical(dict(_MATCH, challenge="unknown")),
    canonical(dict(_MATCH, challenge="000000000000")),
    b'{"synthetic-malformed":',
    canonical(_MATCH) + b"\n",
)


class CustodyError(ValueError):
    """HOLD: no usable exact journal evidence."""


def require(condition, reason):
    if not condition:
        raise CustodyError(reason)


@dataclass(frozen=True)
class JournalHead:
    count: int
    sha256: str


@dataclass(frozen=True)
class Submit:
    actor: ActorContext
    now: int
    request_id: str
    receipt: bytes


@dataclass(frozen=True)
class Revoke:
    owner: Revocation
    now: int


@dataclass(frozen=True)
class Stop:
    owner_id: str
    genesis_sha256: str
    now: int


@dataclass(frozen=True)
class Inspection:
    head: JournalHead
    broker: Snapshot
    stopped: bool
    last_audit_time: int
    reasons: tuple
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False


def _command(command):
    """Exact typed, bounded fixture command serialization."""
    require(type(command) in (Submit, Revoke, Stop) and _time(command.now), "command_scope")
    if type(command) is Submit:
        a = command.actor
        require(type(a) is ActorContext and _ident(a.grant_id) and _ident(a.actor_id)
                and type(a.slot) is str and a.slot in ("main_ai", "reserve_ai")
                and _ident(command.request_id)
                and type(command.receipt) is bytes and command.receipt in RECEIPTS, "submit_scope")
        return {"kind": "submit", "actor": asdict(a), "now": command.now,
                "request_id": command.request_id, "receipt_hex": command.receipt.hex()}
    if type(command) is Revoke:
        o = command.owner
        require(type(o) is Revocation and _ident(o.owner_id) and _sha(o.grant_sha256), "revoke_scope")
        return {"kind": "revoke", "owner": asdict(o), "now": command.now}
    require(_ident(command.owner_id) and _sha(command.genesis_sha256), "stop_scope")
    return {"kind": "stop", **asdict(command)}


def _decode(obj):
    try:
        if obj["kind"] == "submit":
            c = Submit(ActorContext(**obj["actor"]), obj["now"], obj["request_id"],
                       bytes.fromhex(obj["receipt_hex"]))
        elif obj["kind"] == "revoke":
            c = Revoke(Revocation(**obj["owner"]), obj["now"])
        elif obj["kind"] == "stop":
            c = Stop(obj["owner_id"], obj["genesis_sha256"], obj["now"])
        else:
            raise CustodyError("unknown_command")
        require(canonical(_command(c)) == canonical(obj), "noncanonical_command")
        return c
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise CustodyError("invalid_command") from error


def _pin(expected):
    require(type(expected) is JournalHead and type(expected.count) is int
            and 0 <= expected.count <= MAX_ROWS and _sha(expected.sha256), "missing_or_invalid_pin")


class CustodyFixture:
    """Single fresh SQLite file per test; replay requires an external exact pin."""

    def __init__(self, path, raw, view, grants, consents):
        self._path = Path(path).absolute()
        require(self._path.name == FILENAME and self._path.parent.is_dir(), "disposable_path_required")
        self._args = (raw, view, grants, consents)
        initial = self._broker().snapshot()
        self.genesis = JournalHead(0, digest(canonical({
            "pilot": PILOT, "broker_head": asdict(initial.head),
            "corpus": [digest(r) for r in RECEIPTS],
        })))

    def _broker(self):
        return BrokerFixture(*self._args)

    @contextmanager
    def _connection(self, write=False):
        require(not self._path.is_symlink() and self._path.is_file(), "journal_missing")
        try:
            with closing(sqlite3.connect(self._path.as_uri() + ("?mode=rw" if write else "?mode=ro"),
                                         uri=True, timeout=1, isolation_level=None)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield db
        except sqlite3.Error as error:
            raise CustodyError("sqlite_unavailable_or_invalid") from error

    def initialize(self, expected):
        """Exclusive creation; never migrate, overwrite or silently recreate."""
        _pin(expected)
        require(expected == self.genesis, "genesis_pin_mismatch")
        try:
            fd = os.open(self._path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        except OSError as error:
            raise CustodyError("exclusive_creation_failed") from error
        # A failed initialization stays unusable; no automatic deletion/retry.
        with self._connection(write=True) as db:
            db.execute("CREATE TABLE journal(seq INTEGER PRIMARY KEY, payload BLOB NOT NULL)")
            db.commit()
        return self.inspect(expected)

    def _step(self, broker, state, command):
        require(not state.stopped, "terminal_stop")
        obj = _command(command)
        require(state.head.count < MAX_ROWS, "audit_capacity")
        require(command.now >= state.last_audit_time, "audit_clock_rollback")
        stopped = False
        head = broker.snapshot().head
        if type(command) is Submit:
            result = broker.submit(head, command.actor, command.now, command.request_id, command.receipt)
        elif type(command) is Revoke:
            result = broker.revoke(head, command.owner, command.now)
        else:
            stopped = command.owner_id == OWNER and command.genesis_sha256 == self.genesis.sha256
            result = Result("synthetic_stopped" if stopped else "stop_scope_mismatch", head)
        require(result.status == "HOLD" and result.content is None and
                all(getattr(result, flag) is False for flag in (
                    "execution_allowed", "identity_verified", "provenance_verified",
                    "model_bytes_verified", "mutation_authorized")), "unexpected_authority")
        record = canonical({
            "previous": asdict(state.head), "command": obj,
            "result": asdict(result), "stopped": stopped,
        })
        require(len(record) <= MAX_ROW_BYTES, "row_capacity")
        updated = Inspection(JournalHead(state.head.count + 1, digest(record)),
                             broker.snapshot(), stopped, command.now,
                             state.reasons + (result.reason,))
        return record, updated

    def _replay(self, db, expected):
        _pin(expected)
        # Exact schema expected; no migration or best-effort historical replay.
        schema = db.execute("SELECT type,name,sql FROM sqlite_schema ORDER BY name").fetchall()
        require(schema == [("table", "journal",
                            "CREATE TABLE journal(seq INTEGER PRIMARY KEY, payload BLOB NOT NULL)")],
                "journal_schema")
        count, largest = db.execute("SELECT count(*), coalesce(max(length(payload)),0) FROM journal").fetchone()
        require(count == expected.count and count <= MAX_ROWS and largest <= MAX_ROW_BYTES, "journal_extent")
        broker = self._broker()
        initial = broker.snapshot()
        state = Inspection(self.genesis, initial, False, initial.last_write_time, ())
        for seq, payload in db.execute("SELECT seq,payload FROM journal ORDER BY seq"):
            require(seq == state.head.count + 1 and type(payload) is bytes and
                    1 <= len(payload) <= MAX_ROW_BYTES, "journal_row")
            try:
                obj = json.loads(payload)
                command = _decode(obj["command"])
            except (ValueError, KeyError, TypeError, RecursionError) as error:
                raise CustodyError("journal_decode") from error
            record, state = self._step(broker, state, command)
            # Byte equality rejects duplicate fields, alternate serialization,
            # altered result/classification, broken parent, and unknown fields.
            require(record == payload, "journal_replay_mismatch")
        require(state.head == expected, "external_pin_mismatch")
        return broker, state

    def inspect(self, expected):
        with self._connection() as db:
            return self._replay(db, expected)[1]

    def read(self, expected, actor, now):
        with self._connection() as db:
            broker, state = self._replay(db, expected)
            if state.stopped:
                return Result("synthetic_stopped", state.broker.head)
            if not _time(now) or now < state.last_audit_time:
                return Result("audit_clock_rollback", state.broker.head)
            return broker.read(state.broker.head, actor, now)

    def preview(self, expected, command):
        """Caller can separately retain exact candidate before database write."""
        with self._connection() as db:
            broker, state = self._replay(db, expected)
            return self._step(broker, state, command)[1].head

    @staticmethod
    def _insert(db, seq, record):
        db.execute("INSERT INTO journal(seq,payload) VALUES (?,?)", (seq, record))

    def append(self, expected, candidate, command):
        """Recompute under SQLite write lock; one exact append or no commit."""
        _pin(candidate)
        with self._connection(write=True) as db:
            broker, state = self._replay(db, expected)
            record, after = self._step(broker, state, command)
            require(after.head == candidate, "candidate_pin_mismatch")
            self._insert(db, after.head.count, record)
            db.commit()
            return after
