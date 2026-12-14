"""Synthetic administrator-only issuer lifecycle in a trusted local directory.

Caller must independently authenticate the administrator. This module is not
an authorization service. Revocation is permanent within this ledger history.
"""
import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path


def fingerprint(key):
    if type(key) is not bytes or len(key) != 32:
        raise ValueError("public key")
    return hashlib.sha256(key).hexdigest()


def change_issuer(path, *, expected_current, replacement=None):
    """Atomically revoke current issuer, optionally install a new issuer.

    Preserve the generation floor. Require a strictly newer generation for
    the replacement via a separate minimum-generation check in admission and serving.
    """
    old = fingerprint(expected_current)
    new = fingerprint(replacement) if replacement is not None else None
    if new == old:
        raise ValueError("same issuer")
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw",
                                 uri=True, timeout=5)) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        with db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='admin_state'").fetchone():
                raise ValueError("signed administrative instruction required")
            if db.execute("SELECT fingerprint FROM issuer").fetchall() != [(old,)]:
                raise ValueError("issuer mismatch")
            db.execute("CREATE TABLE IF NOT EXISTS revoked (fingerprint TEXT PRIMARY KEY)")
            if new is not None and db.execute("SELECT 1 FROM revoked WHERE fingerprint=?", (new,)).fetchone():
                raise ValueError("revoked issuer")
            db.execute("INSERT INTO revoked VALUES (?)", (old,))
            db.execute("DELETE FROM issuer")
            if new is not None:
                db.execute("INSERT INTO issuer VALUES (?)", (new,))
            # Retain generation and pin; reader/admission must enforce rotation floor.
            db.execute("CREATE TABLE IF NOT EXISTS rotation_floor (generation INTEGER NOT NULL)")
            rows = db.execute("SELECT generation FROM state WHERE id=1").fetchall()
            if len(rows) != 1 or type(rows[0][0]) is not int or not 0 <= rows[0][0] < 2**63:
                raise ValueError("invalid generation")
            db.execute("DELETE FROM rotation_floor")
            db.execute("INSERT INTO rotation_floor VALUES (?)", rows[0])
