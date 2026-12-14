"""Synthetic managed ledger CAS; trusted local storage and caller assumed."""
import sqlite3
from contextlib import closing
from pathlib import Path
from scripts.private_property_admin_intent import body, verify, digest
from scripts.private_property_issuer_lifecycle import fingerprint


def apply(path, envelope, *, trusted_admin, ledger_id, replacement=None):
    admin = fingerprint(trusted_admin)
    digest(ledger_id)
    new = fingerprint(replacement) if replacement is not None else None
    if new == admin:
        raise ValueError("separate issuer required")
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw",
                                 uri=True, timeout=5)) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        with db:
            rows = db.execute("SELECT ledger_id,epoch,fingerprint FROM admin_state").fetchall()
            if len(rows) != 1 or rows[0][0] != ledger_id or rows[0][2] != admin:
                raise ValueError("admin binding")
            epoch = rows[0][1]
            state = db.execute("SELECT id,generation FROM state").fetchall()
            if len(state) != 1 or state[0][0] != 1:
                raise ValueError("state")
            generation = state[0][1]
            issuers = db.execute("SELECT fingerprint FROM issuer").fetchall()
            if len(issuers) > 1:
                raise ValueError("issuer state")
            current = digest(issuers[0][0]) if issuers else None
            floor = db.execute("SELECT generation FROM rotation_floor").fetchall()
            if len(floor) != 1 or type(floor[0][0]) is not int or not -1 <= floor[0][0] <= generation:
                raise ValueError("rotation floor")
            action = "recover" if current is None else ("revoke" if new is None else "rotate")
            expected = body(ledger_id, epoch, generation, current, new, action)
            verify(envelope, trusted_admin=trusted_admin, expected_intent=expected)
            if new is not None and db.execute("SELECT 1 FROM revoked WHERE fingerprint=?", (new,)).fetchone():
                raise ValueError("revoked issuer")
            if current is not None:
                db.execute("INSERT INTO revoked VALUES (?)", (current,))
            db.execute("DELETE FROM issuer")
            if new is not None:
                db.execute("INSERT INTO issuer VALUES (?)", (new,))
            db.execute("UPDATE rotation_floor SET generation=?", (generation,))
            result = db.execute("UPDATE admin_state SET epoch=? WHERE ledger_id=? AND epoch=? AND fingerprint=?",
                                (epoch + 1, ledger_id, epoch, admin))
            if result.rowcount != 1:
                raise ValueError("admin CAS")
    return epoch + 1
