"""Synthetic-only reusable custody experiment; no production trust root.

Keep full byte gates per request. Reuse only the verified private copy and
its admission census. Trusted process/directory and external fixture pin
are assumptions, not protection against hostile same-identity writers.
"""
import hashlib
import json
import shutil
import sqlite3
import tempfile
import threading
from pathlib import Path

from scripts.private_property_streaming_probe import digest
from scripts.private_property_sqlite_selective_probe import selective_lookup
from scripts.private_property_versioned_index import SyntheticIndexStore

ERRORS = (ValueError, TypeError, KeyError, IndexError, OSError, UnicodeError,
          RecursionError, sqlite3.Error)


def blocked():
    return dict(status="blocked", candidates=[], unresolved_matching_features=[],
                ambiguous_reasons=[])


class ReusableSnapshot:
    def __init__(self, store, pin):
        self._store = store
        self._pin = tuple(pin)
        self._lock = threading.RLock()
        self._custody = None
        self._closed = False

    def _gate(self):
        pin = self._pin
        root = self._store.root
        folder = root / "versions" / pin[4]
        path = folder / "experimental-selective.sqlite3"
        for file, expected in zip(
                (root / "active.json", folder / "manifest.json",
                 folder / "catalog.json", path), pin[:4]):
            if digest(file) != expected:
                raise ValueError("version or source changed")
        raw = (folder / "manifest.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != pin[1]:
            raise ValueError("manifest changed")
        return path, json.loads(raw)

    def _open(self, path):
        db = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
        try:
            db.execute("PRAGMA query_only=ON")
            return db
        except BaseException:
            db.close()
            raise

    def _admit(self, source, manifest):
        custody = tempfile.TemporaryDirectory(prefix="synthetic-reusable-")
        try:
            snapshot = Path(custody.name) / "verified.sqlite3"
            with source.open("rb") as src, snapshot.open("xb") as dst:
                shutil.copyfileobj(src, dst, length=65536)
            if digest(snapshot) != self._pin[3]:
                raise ValueError("snapshot mismatch")
            db = self._open(snapshot)
            try:
                if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("integrity")
                counts = dict(db.execute("SELECT package,count(*) FROM entries GROUP BY package"))
                expected = {k:v["source_row_count"] for k,v in manifest["packages"].items()
                            if v["source_row_count"]}
                if counts != expected or sum(counts.values()) != manifest["source_row_count"]:
                    raise ValueError("census")
                for pkg, archive in db.execute("SELECT DISTINCT package,archive FROM entries"):
                    if archive != manifest["packages"][pkg]["archive_sha256"]:
                        raise ValueError("provenance")
            finally:
                db.close()
            self._gate()
            self._custody = custody
        except BaseException:
            custody.cleanup()
            raise

    def close(self):
        with self._lock:
            self._closed = True
            if self._custody is not None:
                self._custody.cleanup()
                self._custody = None

    def search(self, designation, *, authorized=False):
        if authorized is not True:
            return blocked()
        with self._lock:
            if self._closed:
                return blocked()
            try:
                from scripts.private_property_search_index import normalize
                from scripts.private_property_offline_api import MAX_CANDIDATES, MAX_REPRESENTATIONS
                if type(self._store) is not SyntheticIndexStore or type(designation) is not dict or set(designation) != {"kommunkod","trakt","block","enhet"}:
                    return blocked()
                code, unit = designation["kommunkod"], designation["enhet"]
                if type(code) is not str or len(code) != 4 or not code.isascii() or not code.isdigit() or type(unit) is not int or unit < 0:
                    return blocked()
                normalize(designation["trakt"])
                normalize(designation["block"])
                source, manifest = self._gate()
                if self._custody is None:
                    self._admit(source, manifest)
                snapshot = Path(self._custody.name) / "verified.sqlite3"
                if digest(snapshot) != self._pin[3]:
                    raise ValueError("snapshot changed")
                db = self._open(snapshot)
                try:
                    result = selective_lookup(db, {"packages":manifest["packages"]}, designation)
                finally:
                    db.close()
                self._gate()
                if digest(snapshot) != self._pin[3]:
                    raise ValueError("snapshot changed")
                if (len(result["candidates"]) > MAX_CANDIDATES or
                        len(result["unresolved_matching_features"]) > MAX_REPRESENTATIONS or
                        sum(len(c["representations"]) for c in result["candidates"]) > MAX_REPRESENTATIONS):
                    return blocked()
                return result
            except ERRORS:
                self.close()
                return blocked()
