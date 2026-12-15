"""Synthetic rollback-journal shared-reader experiment, not a production reader.
Only DELETE journal mode is admitted: WAL permits writer commits during reads.
Trusted local SQLite filesystem and cooperating clients required.
"""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from scripts.private_property_ed25519_pin import verify
import hashlib
from scripts.private_property_reusable_snapshot_probe import ReusableSnapshot, blocked, ERRORS


class SharedLedgerReader:
    def __init__(self, path, store, envelope, *, trusted_key, expected_generation):
        self.path = Path(path)
        self.fingerprint = hashlib.sha256(trusted_key).hexdigest()
        self.generation = expected_generation
        self.pin = verify(envelope, trusted_key=trusted_key,
                          expected_generation=expected_generation)
        self.reader = ReusableSnapshot(store, self.pin)

    def close(self):
        self.reader.close()

    def search(self, designation, *, authorized=False):
        if authorized is not True:
            return blocked()
        try:
            # A real read transaction holds a SHARED lock through lookup.
            with closing(sqlite3.connect(self.path.resolve().as_uri() + "?mode=rw",
                                         uri=True, timeout=5)) as db:
                db.execute("BEGIN")
                # Force a real database read before checking journal mode.
                db.execute("SELECT count(*) FROM sqlite_master").fetchone()
                if db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
                    self.close()
                    return blocked()
                if db.execute("SELECT fingerprint FROM issuer").fetchall() != [(self.fingerprint,)]:
                    self.close()
                    return blocked()
                floor = db.execute('SELECT generation FROM rotation_floor').fetchall()
                if len(floor) != 1 or type(floor[0][0]) is not int or not -1 <= floor[0][0] < self.generation:
                    self.close()
                    return blocked()
                rows = db.execute("SELECT id,generation,pin FROM state").fetchall()
                expected = [(1, self.generation, json.dumps(self.pin, separators=(",", ":")))]
                if rows != expected:
                    self.close()
                    return blocked()
                return self.reader.search(designation, authorized=True)
        except ERRORS:
            self.close()
            return blocked()
