"""Synthetic two-file checkpoint custody with recoverable pending intent.

The separate custody DB is trusted by assumption. Only cooperating writers
using this adapter are supported, not adversarial file replacement/rollback,
authenticated custody, distributed transactions or real evaluation.
"""
from dataclasses import dataclass
from pathlib import Path

from scripts import sentinel_reference_lock_ledger as ledger
from scripts import sentinel_reference_lock_store as store

SCHEMA = "sentinel-synthetic-checkpoint-custody-v1"
GENESIS = ledger.Checkpoint(0, ledger.GENESIS)


@dataclass(frozen=True)
class Intent:
    intent_id: str
    kind: str
    prior: ledger.Checkpoint
    successor: ledger.Checkpoint


@dataclass(frozen=True)
class CustodyState:
    confirmed: ledger.Checkpoint
    pending: Intent | None


def _validate_intent(intent):
    if type(intent) is not Intent:
        raise ValueError("invalid intent")
    ledger._token(intent.intent_id)
    if type(intent.kind) is not str or intent.kind not in ("lock", "result"):
        raise ValueError("invalid intent kind")
    ledger._validate_checkpoint(intent.prior)
    ledger._validate_checkpoint(intent.successor)
    if (intent.successor.count != intent.prior.count + 1
            or intent.successor.head_sha256 == intent.prior.head_sha256):
        raise ValueError("invalid successor")


def _fields(intent):
    return (intent.intent_id, intent.kind, intent.prior.count, intent.prior.head_sha256,
            intent.successor.count, intent.successor.head_sha256)


def _intent(record):
    identity, kind, before_count, before_head, after_count, after_head = record
    result = Intent(identity, kind, ledger.Checkpoint(before_count, before_head),
                    ledger.Checkpoint(after_count, after_head))
    _validate_intent(result)
    return result


def _paths(custody_path, data_path):
    if type(custody_path) is not type(Path()) or type(data_path) is not type(Path()):
        raise ValueError("expected local fixture Paths")
    if custody_path.resolve() == data_path.resolve():
        raise ValueError("custody and data paths must be separate")
    if custody_path.exists() and data_path.exists() and custody_path.samefile(data_path):
        raise ValueError("custody and data must not alias")


def initialize_synthetic_custody(custody_path, data_path, *, confirm_synthetic):
    """Create-only trusted-local fixture, only for an externally known genesis."""
    store._confirm(confirm_synthetic)
    _paths(custody_path, data_path)
    store.read_synthetic_history(data_path, trusted_checkpoint=GENESIS, confirm_synthetic=True)
    with custody_path.open("xb"):
        pass
    conn = store._connect(custody_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), "
                     "schema_id TEXT NOT NULL, count INTEGER NOT NULL, head TEXT NOT NULL)")
        columns = "(intent_id TEXT PRIMARY KEY, kind TEXT NOT NULL, prior_count INTEGER NOT NULL, "
        columns += "prior_head TEXT NOT NULL, next_count INTEGER NOT NULL UNIQUE, next_head TEXT NOT NULL)"
        conn.execute("CREATE TABLE completed " + columns)
        conn.execute("CREATE TABLE pending " + columns)
        conn.execute("INSERT INTO state VALUES (1, ?, 0, ?)", (SCHEMA, ledger.GENESIS))
        conn.commit()
        return CustodyState(GENESIS, None)
    finally:
        conn.close()


def _load(conn):
    records = conn.execute("SELECT id,schema_id,count,head FROM state LIMIT 2").fetchall()
    if len(records) != 1 or records[0][:2] != (1, SCHEMA):
        raise ValueError("invalid custody state")
    confirmed = ledger.Checkpoint(records[0][2], records[0][3])
    ledger._validate_checkpoint(confirmed)
    rows = conn.execute("SELECT * FROM completed ORDER BY next_count LIMIT ?",
                        (ledger.MAX_ENTRIES + 1,)).fetchall()
    if len(rows) != confirmed.count:
        raise ValueError("invalid completed history length")
    current = GENESIS
    used_ids = set()
    for row in rows:
        item = _intent(row)
        if item.prior != current or item.intent_id in used_ids:
            raise ValueError("invalid completed chain")
        used_ids.add(item.intent_id)
        current = item.successor
    if current != confirmed:
        raise ValueError("completed chain differs from confirmed head")
    pending_rows = conn.execute("SELECT * FROM pending LIMIT 2").fetchall()
    if len(pending_rows) > 1:
        raise ValueError("multiple pending intents")
    pending = _intent(pending_rows[0]) if pending_rows else None
    if pending and (pending.prior != confirmed or pending.intent_id in used_ids):
        raise ValueError("invalid pending history")
    return CustodyState(confirmed, pending), used_ids


def read_synthetic_custody(custody_path, *, confirm_synthetic):
    """Read trusted-fixture custody, never discover a pin from the data store."""
    store._confirm(confirm_synthetic)
    conn = store._connect(custody_path, read_only=True)
    try:
        conn.execute("BEGIN")
        return _load(conn)[0]
    finally:
        conn.close()


def _preview(history, expected, transition):
    updated, successor, *receipt = transition(history)
    if updated[:-1] != history or successor.count != expected.count + 1:
        raise ValueError("non-append prediction")
    ledger._scan(updated, successor, True)
    return successor


def _prepare(custody_path, data_path, expected, identity, kind, transition, confirm):
    store._confirm(confirm)
    _paths(custody_path, data_path)
    ledger._validate_checkpoint(expected)
    ledger._token(identity)
    conn = store._connect(custody_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        state, used = _load(conn)
        if state.confirmed != expected or state.pending is not None or identity in used:
            raise ValueError("stale, pending or replayed custody intent")
        history = store.read_synthetic_history(data_path, trusted_checkpoint=expected,
                                              confirm_synthetic=True)
        successor = _preview(history, expected, transition)
        intent = Intent(identity, kind, expected, successor)
        _validate_intent(intent)
        conn.execute("INSERT INTO pending VALUES (?,?,?,?,?,?)", _fields(intent))
        conn.commit()  # Pending intent survives before either data-store write.
        return intent
    finally:
        conn.close()


def prepare_synthetic_lock(custody_path, data_path, *, expected_checkpoint, intent_id,
                           confirm_synthetic, **lock_args):
    return _prepare(custody_path, data_path, expected_checkpoint, intent_id, "lock",
                    lambda history: ledger.append_synthetic_lock(
                        history, trusted_checkpoint=expected_checkpoint,
                        confirm_synthetic=True, **lock_args), confirm_synthetic)


def prepare_synthetic_result(custody_path, data_path, *, expected_checkpoint, intent_id,
                             claim, result_id, payload, confirm_synthetic):
    return _prepare(custody_path, data_path, expected_checkpoint, intent_id, "result",
                    lambda history: ledger.append_synthetic_result(
                        history, trusted_checkpoint=expected_checkpoint, claim=claim,
                        result_id=result_id, payload=payload, confirm_synthetic=True),
                    confirm_synthetic)


def _require_pending(conn, intent):
    _validate_intent(intent)
    state, _ = _load(conn)
    if state.pending != intent:
        raise ValueError("unknown, replaced or completed intent")


def _finish(conn, intent):
    conn.execute("INSERT INTO completed VALUES (?,?,?,?,?,?)", _fields(intent))
    changed = conn.execute("UPDATE state SET count=?,head=? WHERE id=1 AND count=? AND head=?",
                           (intent.successor.count, intent.successor.head_sha256,
                            intent.prior.count, intent.prior.head_sha256))
    removed = conn.execute("DELETE FROM pending WHERE intent_id=?", (intent.intent_id,))
    if changed.rowcount != 1 or removed.rowcount != 1:
        raise ValueError("custody CAS failed")


def _commit_confirmation(conn):
    conn.commit()


def _apply(custody_path, data_path, intent, kind, transition, confirm):
    store._confirm(confirm)
    _paths(custody_path, data_path)
    _validate_intent(intent)
    if intent.kind != kind:
        raise ValueError("intent kind mismatch")
    conn = store._connect(custody_path)
    try:
        # All cooperative apply/recovery writers hold this reservation through
        # the data transaction and confirmation. No distributed atomic commit.
        conn.execute("BEGIN IMMEDIATE")
        _require_pending(conn, intent)

        def checked(history):
            outcome = transition(history)
            if outcome[1] != intent.successor:
                raise ValueError("operation differs from prepared successor")
            return outcome

        checkpoint, *receipt = store._append(data_path, intent.prior, checked, True)
        if checkpoint != intent.successor:
            raise ValueError("unexpected data commit")
        store.read_synthetic_history(data_path, trusted_checkpoint=intent.successor,
                                     confirm_synthetic=True)
        _finish(conn, intent)
        _commit_confirmation(conn)
        return checkpoint, *receipt
    finally:
        conn.close()


def apply_synthetic_lock(custody_path, data_path, *, intent, confirm_synthetic, **lock_args):
    _validate_intent(intent)
    checkpoint, claim = _apply(custody_path, data_path, intent, "lock",
        lambda history: ledger.append_synthetic_lock(history, trusted_checkpoint=intent.prior,
                                                       confirm_synthetic=True, **lock_args),
        confirm_synthetic)
    return checkpoint, claim


def apply_synthetic_result(custody_path, data_path, *, intent, claim, result_id,
                           payload, confirm_synthetic):
    _validate_intent(intent)
    (checkpoint,) = _apply(custody_path, data_path, intent, "result",
        lambda history: ledger.append_synthetic_result(history, trusted_checkpoint=intent.prior,
            claim=claim, result_id=result_id, payload=payload, confirm_synthetic=True),
        confirm_synthetic)
    return checkpoint


def reconcile_synthetic_pending(custody_path, data_path, *, intent, confirm_synthetic):
    """Only recognize previously pinned states. Prior state stays pending for exact retry."""
    store._confirm(confirm_synthetic)
    _paths(custody_path, data_path)
    conn = store._connect(custody_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        _require_pending(conn, intent)
        # Writer reservation also allows recovery of a hot rollback journal.
        primary = store._connect(data_path)
        try:
            primary.execute("BEGIN IMMEDIATE")
            try:
                store._load(primary, intent.prior)
            except store.StaleCheckpoint:
                store._load(primary, intent.successor)
            else:
                return "pending_not_committed"
            # Exact successor chain verified; do not adopt an arbitrary DB head.
            _finish(conn, intent)
            _commit_confirmation(conn)
            return "confirmed_prepared_successor"
        finally:
            primary.close()
    finally:
        conn.close()


def read_confirmed_synthetic_history(custody_path, data_path, *, confirm_synthetic):
    """Read only a confirmed, non-pending history from the two-file fixture."""
    store._confirm(confirm_synthetic)
    _paths(custody_path, data_path)
    conn = store._connect(custody_path, read_only=True)
    try:
        conn.execute("BEGIN")
        state, _ = _load(conn)
        if state.pending is not None:
            raise ValueError("pending intent must be reconciled before confirmed read")
        history = store.read_synthetic_history(data_path, trusted_checkpoint=state.confirmed,
                                              confirm_synthetic=True)
        return state.confirmed, history
    finally:
        conn.close()


def read_confirmed_synthetic_lock_claim(custody_path, data_path, *, lock_id, confirm_synthetic):
    """Reconstruct a lost synthetic lock receipt from a confirmed pinned history."""
    ledger._token(lock_id)
    checkpoint, history = read_confirmed_synthetic_history(
        custody_path, data_path, confirm_synthetic=confirm_synthetic)
    locks, _, _, _, _, _ = ledger._scan(history, checkpoint, True)
    if lock_id not in locks:
        raise ValueError("unknown confirmed lock")
    return ledger._claim(*locks[lock_id])
