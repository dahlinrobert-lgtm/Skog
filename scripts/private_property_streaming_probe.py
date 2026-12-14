"""Synthetic-only streaming integrity experiment; external pin is not production attestation."""
import hashlib
import tempfile
import shutil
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
        from scripts.private_property_search_index import normalize
        from scripts.private_property_offline_api import MAX_CANDIDATES, MAX_REPRESENTATIONS
        if type(store) is not SyntheticIndexStore or type(designation) is not dict or set(designation) != {"kommunkod","trakt","block","enhet"}:
            return blocked
        code, unit = designation["kommunkod"], designation["enhet"]
        if type(code) is not str or len(code) != 4 or not code.isascii() or not code.isdigit() or type(unit) is not int or unit < 0:
            return blocked
        normalize(designation["trakt"])
        normalize(designation["block"])
        # Pin is passed by trusted test harness, never loaded from mutable sidecar.
        if digest(store.root/"active.json") != pin[0]:
            raise ValueError("pointer mismatch")
        folder = store.root/"versions"/pin[4]
        if digest(folder/"manifest.json") != pin[1] or digest(folder/"catalog.json") != pin[2]:
            raise ValueError("original mismatch")
        raw_manifest = (folder/"manifest.json").read_bytes()
        if hashlib.sha256(raw_manifest).hexdigest() != pin[1]:
            raise ValueError("manifest read mismatch")
        m = json.loads(raw_manifest)
        path = folder/"experimental-selective.sqlite3"
        if digest(path) != pin[3]:
            raise ValueError("projection mismatch")
        # Private snapshot: hash the exact copied bytes before SQLite opens them.
        # Assumes the reader process and its private directory are trusted.
        custody = tempfile.TemporaryDirectory(prefix="synthetic-reader-")
        db = None
        try:
            snapshot = Path(custody.name)/"verified.sqlite3"
            with path.open("rb") as source, snapshot.open("xb") as target:
                shutil.copyfileobj(source, target, length=65536)
            if digest(snapshot) != pin[3]:
                raise ValueError("snapshot mismatch")
            db = sqlite3.connect(snapshot.as_uri()+"?mode=ro&immutable=1", uri=True)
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
            if (len(result["candidates"]) > MAX_CANDIDATES or len(result["unresolved_matching_features"]) > MAX_REPRESENTATIONS or sum(len(c["representations"]) for c in result["candidates"]) > MAX_REPRESENTATIONS):
                return blocked
            return result
        finally:
            if db is not None:
                db.close()
            custody.cleanup()
    except (ValueError, TypeError, KeyError, IndexError, OSError, UnicodeError, RecursionError, sqlite3.Error):
        return blocked
