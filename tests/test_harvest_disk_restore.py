import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from harvest_disk_restore import DATASETS, verify


def make_layer(root, dataset, refs, payloads):
    p = root / (dataset + ".sqlite")
    with sqlite3.connect(p) as db:
        db.execute("CREATE TABLE refs (fid INTEGER PRIMARY KEY, oid INTEGER, hash TEXT)")
        db.execute("CREATE TABLE payload (hash TEXT PRIMARY KEY, body BLOB)")
        db.execute("CREATE TABLE metadata (body TEXT)")
        db.execute("INSERT INTO metadata VALUES (?)", (json.dumps(dict(schema=[], layer=dataset, geometry_column="geom", crs=3006)),))
        db.executemany("INSERT INTO refs VALUES (?,?,?)", refs)
        db.executemany("INSERT INTO payload VALUES (?,?)", payloads)
    return p


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def refhash(refs):
    return hashlib.sha256(b"".join(json.dumps(list(r), separators=(",", ":")).encode() + b"\n" for r in refs)).hexdigest()


class RestoreTest(unittest.TestCase):
    def fixture(self, root, corrupt=False, missing=False):
        base, delta = root / "base space", root / "delta space"
        base.mkdir()
        delta.mkdir()
        a = dict(status="complete", version=1, retrieved_at_utc="a", layers=[])
        d = dict(status="complete", version=1, base_observation="a", target_observation="b", layers=[])
        x, y = (hashlib.sha256(v).hexdigest() for v in (b"old", b"new"))
        old = [(1, 1, x), (2, 2, x)]
        new = [(1, 1, y), (3, 3, x)]
        for dataset in DATASETS:
            p = make_layer(base, dataset, old, [(x, zlib.compress(b"old"))])
            q = make_layer(delta, dataset, new, [] if missing else [(y, zlib.compress(b"bad" if corrupt else b"new"))])
            a["layers"].append(dict(dataset=dataset, rows=2, sqlite_bytes=p.stat().st_size, sqlite_sha256=sha(p), restored_reference_sha256=refhash(old)))
            d["layers"].append(dict(dataset=dataset, rows=2, new_payloads=0 if missing else 1, delta_bytes=q.stat().st_size, delta_sha256=sha(q), base_sha256=sha(p), target_reference_sha256=refhash(new)))
        for folder, report in ((base, a), (delta, d)):
            (folder / "report.json").write_text(json.dumps(report), encoding="utf-8")
        return base, delta

    def test_changed_added_removed_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, delta = self.fixture(Path(tmp))
            before = {p: sha(p) for p in Path(tmp).rglob("*") if p.is_file()}
            self.assertEqual(verify(base, delta)["status"], "verified")
            self.assertEqual(before, {p: sha(p) for p in Path(tmp).rglob("*") if p.is_file()})

    def test_corrupt_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                verify(*self.fixture(Path(tmp), corrupt=True))

    def test_missing_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                verify(*self.fixture(Path(tmp), missing=True))

    def test_interrupted_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, delta = self.fixture(Path(tmp))
            (delta / "report.json").rename(delta / "report.pending")
            with self.assertRaises(FileNotFoundError):
                verify(base, delta)

    def test_wrong_file_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, delta = self.fixture(Path(tmp))
            with (delta / (DATASETS[0] + ".sqlite")).open("ab") as f:
                f.write(b"x")
            with self.assertRaises(ValueError):
                verify(base, delta)


if __name__ == "__main__":
    unittest.main()
