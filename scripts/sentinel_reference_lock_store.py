"""Local synthetic-only SQLite transaction adapter for the existing lock ledger.

Requires a caller-owned private fixture directory and separately retained
expected checkpoint. No production path, external anchor, trusted clock,
authentication, adversarial filesystem protection or power-loss certification.
"""
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3

from scripts import sentinel_reference_lock_ledger as ledger

MAX_ENTRY_BYTES = 4096
BUSY_SECONDS = 3
STORE_SCHEMA = "sentinel-synthetic-lock-store-v1"


class StaleCheckpoint(ValueError):
    """The persisted head does not match the caller's expected head."""


def _confirm(value):
    if value is not True:
        raise ValueError("synthetic fixture confirmation required")


def _connect(path, *, read_only=False):
    if type(path) is not type(Path()):
        raise ValueError("expected local fixture Path")
    # The fixture directory is trusted by assumption. Never implicitly create
    # a database while opening an existing path; no pathname security claim.
    uri = path.absolute().as_uri() + ("?mode=ro" if read_only else "?mode=rw")
    conn = sqlite3.connect(uri, uri=True, timeout=BUSY_SECONDS, isolation_level=None)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON" if read_only else "PRAGMA synchronous=FULL")
        if conn.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
            raise ValueError("unexpected journal mode")
        if not read_only and conn.execute("PRAGMA synchronous").fetchone()[0] != 2:
            raise ValueError("unexpected synchronous mode")
        return conn
    except BaseException:
        conn.close()
        raise


def initialize_synthetic_store(path, *, confirm_synthetic):
    """Explicit create-only fixture initialization; never overwrite/reinitialize."""
    _confirm(confirm_synthetic)
    if type(path) is not type(Path()):
        raise ValueError("expected local fixture Path")
    with path.open("xb"):
        pass
    conn = _connect(path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), "
                     "schema_id TEXT NOT NULL, count INTEGER NOT NULL, head TEXT NOT NULL)")
        conn.execute("CREATE TABLE entries (sequence INTEGER PRIMARY KEY, entry BLOB NOT NULL)")
        conn.execute("INSERT INTO state VALUES (1, ?, 0, ?)", (STORE_SCHEMA, ledger.GENESIS))
        conn.commit()
        return ledger.Checkpoint(0, ledger.GENESIS)
    finally:
        conn.close()


def _encode(entry):
    kind = "lock" if type(entry) is ledger.Lock else "result"
    return json.dumps({"kind": kind, "entry": asdict(entry)}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def _decode(raw):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_ENTRY_BYTES:
        raise ValueError("invalid bounded stored entry")
    try:
        decoded = json.loads(raw)
        if type(decoded) is not dict or set(decoded) != {"kind", "entry"}:
            raise ValueError("invalid stored record")
        fields = decoded["entry"]
        if type(fields) is not dict:
            raise ValueError("invalid stored fields")
        if decoded["kind"] == "lock":
            entry = ledger.Lock(**fields)
        elif decoded["kind"] == "result":
            fields = dict(fields)
            fields["claim"] = ledger.ResultClaim(**fields["claim"])
            entry = ledger.Result(**fields)
        else:
            raise ValueError("unknown stored entry type")
        if _encode(entry) != raw:
            raise ValueError("noncanonical stored record")
        return entry
    except (TypeError, KeyError, UnicodeError, RecursionError) as exc:
        raise ValueError("invalid stored record") from exc


def _load(conn, expected):
    ledger._validate_checkpoint(expected)
    state = conn.execute("SELECT id, schema_id, count, head FROM state LIMIT 2").fetchall()
    if len(state) != 1 or state[0][:2] != (1, STORE_SCHEMA):
        raise ValueError("invalid store state")
    checkpoint = ledger.Checkpoint(state[0][2], state[0][3])
    ledger._validate_checkpoint(checkpoint)
    if checkpoint != expected:
        raise StaleCheckpoint("persisted checkpoint mismatch")
    # Bound count and per-entry length before loading any entry bytes.
    sizes = conn.execute("SELECT sequence, length(entry) FROM entries ORDER BY sequence LIMIT ?",
                         (ledger.MAX_ENTRIES + 1,)).fetchall()
    if len(sizes) != expected.count or any(
        sequence != i or type(size) is not int or not 1 <= size <= MAX_ENTRY_BYTES
        for i, (sequence, size) in enumerate(sizes, 1)
    ):
        raise ValueError("invalid stored entry count or length")
    entries = conn.execute("SELECT sequence, entry FROM entries ORDER BY sequence LIMIT ?",
                           (ledger.MAX_ENTRIES + 1,)).fetchall()
    history = tuple(_decode(raw) for _, raw in entries)
    ledger._scan(history, expected, True)
    return history


def read_synthetic_history(path, *, trusted_checkpoint, confirm_synthetic):
    """Read an exactly pinned history in one consistent read transaction."""
    _confirm(confirm_synthetic)
    conn = _connect(path, read_only=True)
    try:
        conn.execute("BEGIN")
        return _load(conn, trusted_checkpoint)
    finally:
        conn.close()


def verify_stored_synthetic_result(path, *, trusted_checkpoint, claim, result_id,
                                   payload, confirm_synthetic):
    history = read_synthetic_history(path, trusted_checkpoint=trusted_checkpoint,
                                     confirm_synthetic=confirm_synthetic)
    return ledger.verify_synthetic_result(history, trusted_checkpoint=trusted_checkpoint,
                                          claim=claim, result_id=result_id, payload=payload,
                                          confirm_synthetic=confirm_synthetic)


def _commit(conn):
    # Private boundary for process-termination fault tests.
    conn.commit()


def _append(path, expected, transition, confirm_synthetic):
    _confirm(confirm_synthetic)
    conn = _connect(path)
    try:
        # Acquire write reservation before checking the expected checkpoint.
        conn.execute("BEGIN IMMEDIATE")
        history = _load(conn, expected)
        updated, checkpoint, *receipt = transition(history)
        if updated[:-1] != history or checkpoint.count != expected.count + 1:
            raise ValueError("non-append transition")
        ledger._scan(updated, checkpoint, True)
        raw = _encode(updated[-1])
        if len(raw) > MAX_ENTRY_BYTES:
            raise ValueError("stored entry exceeds bound")
        conn.execute("INSERT INTO entries VALUES (?, ?)", (checkpoint.count, raw))
        changed = conn.execute("UPDATE state SET count=?, head=? WHERE id=1 AND schema_id=? "
                               "AND count=? AND head=?",
                               (checkpoint.count, checkpoint.head_sha256, STORE_SCHEMA,
                                expected.count, expected.head_sha256))
        if changed.rowcount != 1:
            raise StaleCheckpoint("compare-and-swap failed")
        _commit(conn)
        return (checkpoint, *receipt)
    finally:
        # An open uncommitted transaction is rolled back on close.
        conn.close()


def append_stored_synthetic_lock(path, *, trusted_checkpoint, confirm_synthetic, **lock_args):
    checkpoint, claim = _append(
        path, trusted_checkpoint,
        lambda history: ledger.append_synthetic_lock(history, trusted_checkpoint=trusted_checkpoint,
                                                       confirm_synthetic=True, **lock_args),
        confirm_synthetic)
    return checkpoint, claim


def append_stored_synthetic_result(path, *, trusted_checkpoint, claim, result_id,
                                   payload, confirm_synthetic):
    (checkpoint,) = _append(
        path, trusted_checkpoint,
        lambda history: ledger.append_synthetic_result(history, trusted_checkpoint=trusted_checkpoint,
                                                         claim=claim, result_id=result_id,
                                                         payload=payload, confirm_synthetic=True),
        confirm_synthetic)
    return checkpoint
