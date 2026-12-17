"""One frozen post-review intent per trusted local fixture database.

Separate from result artifacts and the pre-review ledger. Cooperating callers
must use the same private path, independently pinned inputs and fixture key.
No hostile filesystem/rollback protection, actual execution or authorization.
"""
from pathlib import Path
import sqlite3

from scripts.sentinel_reference_blind_batch import _pinned_exact
from scripts.sentinel_reference_blind_review import _canonical, _digest, _sha
from scripts.sentinel_reference_scoped_result import (
    freeze_synthetic_result_scope, verify_synthetic_scoped_result,
)

SCHEMA = "sentinel-post-review-result-custody-fixture-v1"
MAX_RECEIPT_BYTES = 2048


def _confirm(value):
    if value is not True:
        raise ValueError("synthetic fixture confirmation required")


def _connect(path, read_only=False):
    if type(path) is not type(Path()):
        raise ValueError("local fixture Path required")
    conn = sqlite3.connect(path.absolute().as_uri() + ("?mode=ro" if read_only else "?mode=rw"),
                           uri=True, timeout=3, isolation_level=None)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON" if read_only else "PRAGMA synchronous=FULL")
        if conn.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
            raise ValueError("unexpected fixture journal mode")
        if not read_only and conn.execute("PRAGMA synchronous").fetchone()[0] != 2:
            raise ValueError("unexpected fixture synchronous mode")
        return conn
    except BaseException:
        conn.close()
        raise


def _receipt(intent_pin, scope_pin, claim_pin):
    return _canonical({"schema": SCHEMA, "synthetic_only": True,
                       "intent_sha256": _digest(intent_pin),
                       "scope_sha256": _digest(scope_pin),
                       "claim_sha256": _digest(claim_pin),
                       "fixture_result_committed": True,
                       "actual_model_execution_verified": False,
                       "model_evaluation_authorized": False,
                       "real_reference_verified": False})


def _load(conn, intent_pin, scope_pin):
    _digest(intent_pin)
    _digest(scope_pin)
    rows = conn.execute("SELECT id, schema_id, intent_pin, scope_pin, claim_pin, "
                        "length(receipt) FROM custody LIMIT 2").fetchall()
    if len(rows) != 1 or rows[0][:4] != (1, SCHEMA, intent_pin, scope_pin):
        raise ValueError("stale or foreign custody reservation")
    claim_pin, size = rows[0][4:]
    if claim_pin is None and size is None:
        return None
    if type(size) is not int or not 1 <= size <= MAX_RECEIPT_BYTES:
        raise ValueError("invalid bounded receipt")
    raw = conn.execute("SELECT receipt FROM custody WHERE id=1").fetchone()[0]
    if type(raw) is not bytes or raw != _receipt(intent_pin, scope_pin, claim_pin):
        raise ValueError("corrupt custody receipt")
    return raw


def initialize_synthetic_result_custody(path, *, scope, expected_scope_sha256,
                                        frozen_intent, expected_intent_sha256,
                                        fixture_scope_key, confirm_synthetic, **intent_inputs):
    """Create-only reservation, prior to accepting any dummy result claim."""
    _confirm(confirm_synthetic)
    rebuilt = freeze_synthetic_result_scope(
        frozen_intent, expected_intent_sha256=expected_intent_sha256,
        fixture_scope_key=fixture_scope_key, confirm_synthetic=True, **intent_inputs)
    _pinned_exact(scope, expected_scope_sha256, rebuilt)
    if type(path) is not type(Path()):
        raise ValueError("local fixture Path required")
    with path.open("xb"):
        pass
    conn = _connect(path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE custody (id INTEGER PRIMARY KEY CHECK(id=1), "
                     "schema_id TEXT NOT NULL, intent_pin TEXT NOT NULL, "
                     "scope_pin TEXT NOT NULL, claim_pin TEXT, receipt BLOB, "
                     "CHECK ((claim_pin IS NULL) = (receipt IS NULL)))")
        conn.execute("INSERT INTO custody VALUES (1, ?, ?, ?, NULL, NULL)",
                     (SCHEMA, expected_intent_sha256, expected_scope_sha256))
        conn.commit()
    finally:
        conn.close()


def _commit(conn):
    """Private fault-injection seam; not a public retry hook."""
    conn.commit()


def consume_synthetic_result(path, *, confirm_synthetic, **claim_inputs):
    """Rebuild the whole chain before atomically consuming the reservation.

    Repeated identical submissions are rejected, not silently reported as a
    second success. A lost response must use the separate read-only recovery.
    """
    _confirm(confirm_synthetic)
    verify_synthetic_scoped_result(confirm_synthetic=True, **claim_inputs)
    intent_pin = claim_inputs["expected_intent_sha256"]
    scope_pin = claim_inputs["expected_scope_sha256"]
    claim_pin = claim_inputs["expected_claim_sha256"]
    receipt = _receipt(intent_pin, scope_pin, claim_pin)
    conn = _connect(path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if _load(conn, intent_pin, scope_pin) is not None:
            raise ValueError("fixture reservation already consumed")
        updated = conn.execute("UPDATE custody SET claim_pin=?, receipt=? WHERE id=1 "
                               "AND schema_id=? AND intent_pin=? AND scope_pin=? "
                               "AND claim_pin IS NULL AND receipt IS NULL",
                               (claim_pin, receipt, SCHEMA, intent_pin, scope_pin))
        if updated.rowcount != 1:
            raise ValueError("fixture reservation compare-and-swap failed")
        _commit(conn)
        return receipt
    finally:
        conn.close()


def recover_synthetic_result_receipt(path, *, confirm_synthetic, **claim_inputs):
    """Read only; independently rebuild expected claim, never trust discovered pins.

    Returns None only for the exact unconsumed reservation. A different
    committed claim or corrupt receipt fails closed; does not consume/retry.
    """
    _confirm(confirm_synthetic)
    verify_synthetic_scoped_result(confirm_synthetic=True, **claim_inputs)
    intent_pin = claim_inputs["expected_intent_sha256"]
    scope_pin = claim_inputs["expected_scope_sha256"]
    claim_pin = claim_inputs["expected_claim_sha256"]
    conn = _connect(path, read_only=True)
    try:
        conn.execute("BEGIN")
        raw = _load(conn, intent_pin, scope_pin)
        if raw is not None and raw != _receipt(intent_pin, scope_pin, claim_pin):
            raise ValueError("committed claim differs from independently expected claim")
        return raw
    finally:
        conn.close()
