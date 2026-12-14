"""Synthetic durable generation ledger in a trusted local directory.

Explicit provisioning only. Protects against replay of envelopes, not rollback
or replacement of the trusted ledger itself. Admission is not activation.
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from scripts.private_property_ed25519_pin import verify
import hashlib


def provision(path, *, trusted_key, admin_key=None, ledger_id=None):
    if type(trusted_key) is not bytes or len(trusted_key) != 32:
        raise ValueError('public key')
    if admin_key is not None or ledger_id is not None:
        from scripts.private_property_admin_intent import digest
        digest(ledger_id)
        if type(admin_key) is not bytes or len(admin_key) != 32 or admin_key == trusted_key:
            raise ValueError('separate admin key required')
    path = Path(path)
    with path.open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA synchronous=FULL")
        with db:
            db.execute("CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), generation INTEGER NOT NULL, pin TEXT NOT NULL)")
            db.execute("INSERT INTO state VALUES (1, 0, '')")
            db.execute('CREATE TABLE rotation_floor (generation INTEGER NOT NULL)')
            db.execute('INSERT INTO rotation_floor VALUES (-1)')
            db.execute('CREATE TABLE issuer (fingerprint TEXT NOT NULL)')
            db.execute('INSERT INTO issuer VALUES (?)', (hashlib.sha256(trusted_key).hexdigest(),))
            if admin_key is not None:
                db.execute('CREATE TABLE admin_state (ledger_id TEXT NOT NULL, epoch INTEGER NOT NULL, fingerprint TEXT NOT NULL)')
                db.execute('INSERT INTO admin_state VALUES (?,0,?)', (ledger_id, hashlib.sha256(admin_key).hexdigest()))
                db.execute('CREATE TABLE revoked (fingerprint TEXT PRIMARY KEY)')


def _commit(db):
    db.commit()


def accept(path, envelope, *, trusted_key, expected_generation):
    # Expected generation remains independently supplied by the trusted caller.
    pin = verify(envelope, trusted_key=trusted_key,
                 expected_generation=expected_generation)
    encoded = json.dumps(pin, separators=(",", ":"))
    uri = Path(path).resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        try:
            if db.execute("SELECT fingerprint FROM issuer").fetchall() != [(hashlib.sha256(trusted_key).hexdigest(),)]:
                raise ValueError("issuer mismatch")
            floor = db.execute('SELECT generation FROM rotation_floor').fetchall()
            if len(floor) != 1 or type(floor[0][0]) is not int or not -1 <= floor[0][0] < expected_generation:
                raise ValueError('rotation floor')
            rows = db.execute("SELECT id,generation,pin FROM state").fetchall()
            if len(rows) != 1 or rows[0][0] != 1:
                raise ValueError("missing or invalid state")
            _, generation, previous = rows[0]
            if type(generation) is not int or not 0 <= generation < 2**63:
                raise ValueError("invalid generation state")
            if generation == 0:
                if previous != "":
                    raise ValueError("invalid initial state")
            else:
                from scripts.private_property_authenticated_pin import payload
                if type(previous) is not str:
                    raise ValueError("invalid stored pin")
                payload(json.loads(previous), generation)
            if expected_generation < generation:
                raise ValueError("rollback")
            if expected_generation == generation:
                if previous != encoded:
                    raise ValueError("generation conflict")
            else:
                db.execute("UPDATE state SET generation=?,pin=? WHERE id=1",
                           (expected_generation, encoded))
            _commit(db)
        except BaseException:
            db.rollback()
            raise
    return pin
