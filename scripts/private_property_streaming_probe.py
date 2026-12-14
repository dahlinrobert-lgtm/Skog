"""Synthetic-only streaming integrity experiment; external pin is not production attestation."""
import hashlib
import json
import sqlite3
from pathlib import Path
from scripts.private_property_sqlite_selective_probe import selective_lookup, KEYS
from scripts.private_property_perf_probe import invoke
from scripts.private_property_versioned_index import SyntheticIndexStore

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def freeze(store):
    """Trusted synthetic builder: verify every projected row against original."""
    active = store.current()
    m, c = active["manifest"], active["catalog"]
    folder = store.root / "versions" / m["version_id"]
    path = folder / "experimental-selective.sqlite3"
    from scripts.private_property_sqlite_selective_probe import insert, SCHEMA
    # Rebuild expected logical rows independently from validated original.
    with sqlite3.connect(":memory:") as expected:
        expected.executescript(SCHEMA)
        i = 0
        for ref, rows in c["references"].items():
            for row in rows:
                insert(expected, i, ref, row)
                i += 1
        for row in c["unresolved"]:
            insert(expected, i, None, row)
            i += 1
        db = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
        try:
            from itertools import zip_longest
            for a,b in zip_longest(expected.execute("SELECT * FROM entries ORDER BY ordinal"),
                                   db.execute("SELECT * FROM entries ORDER BY ordinal")):
                if a != b:
                    raise ValueError("projection mismatch")
        finally:
            db.close()
    return (digest(store.root/"active.json"), digest(folder/"manifest.json"),
            digest(folder/"catalog.json"), digest(path), m["version_id"])

def search(store, designation, *, pin, authorized=False):
    blocked = dict(status="blocked", candidates=[], unresolved_matching_features=[], ambiguous_reasons=[])
    if authorized is not True:
        return blocked
    try:
        # Pin is passed by trusted test harness, never loaded from mutable sidecar.
        if digest(store.root/"active.json") != pin[0]:
            raise ValueError("pointer mismatch")
        folder = store.root/"versions"/pin[4]
        if digest(folder/"manifest.json") != pin[1] or digest(folder/"catalog.json") != pin[2]:
            raise ValueError("original mismatch")
        m = json.loads((folder/"manifest.json").read_bytes())
        path = folder/"experimental-selective.sqlite3"
        if digest(path) != pin[3]:
            raise ValueError("projection mismatch")
        db = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
        try:
            db.execute("PRAGMA query_only=ON")
            if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("integrity")
            counts = dict(db.execute("SELECT package,count(*) FROM entries GROUP BY package"))
            if counts != {k:v["source_row_count"] for k,v in m["packages"].items() if v["source_row_count"]}:
                raise ValueError("census")
            if sum(counts.values()) != m["source_row_count"]:
                raise ValueError("total")
            for pkg, archive in db.execute("SELECT DISTINCT package,archive FROM entries"):
                if archive != m["packages"][pkg]["archive_sha256"]:
                    raise ValueError("provenance")
            result = selective_lookup(db, {"packages":m["packages"]}, designation)
            # Detect ordinary changes during read; not a hostile concurrent writer proof.
            if (digest(path) != pin[3] or digest(store.root/"active.json") != pin[0]
                    or digest(folder/"manifest.json") != pin[1] or digest(folder/"catalog.json") != pin[2]):
                raise ValueError("changed during read")
            return result
        finally:
            db.close()
    except (ValueError, TypeError, KeyError, IndexError, OSError, sqlite3.Error):
        return blocked
