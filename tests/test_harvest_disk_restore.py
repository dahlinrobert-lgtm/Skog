import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from harvest_disk_restore import DATASETS, verify


def make_layer(root, dataset, refs, payloads):
    p = root / (dataset + ".sqlite")
    with closing(sqlite3.connect(p)) as db, db:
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

    def test_partial_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, delta = self.fixture(Path(tmp))
            p = delta / "report.json"
            report = json.loads(p.read_text(encoding="utf-8"))
            report["status"] = "partial"
            p.write_text(json.dumps(report), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "complete v1 report"):
                verify(base, delta)

    def test_unchanged_geometry_attribute_and_returning_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, delta = root / "base", root / "delta"
            base.mkdir()
            delta.mkdir()
            a = dict(status="complete", version=1, retrieved_at_utc="a", layers=[])
            d = dict(status="complete", version=1, base_observation="a", target_observation="b", layers=[])
            bodies = [b'{"geometry":"A","attribute":1}', b'{"geometry":"B","attribute":1}', b'{"geometry":"A","attribute":2}']
            x, y, z = [hashlib.sha256(v).hexdigest() for v in bodies]
            old = [(1, 1, x), (2, 2, x), (3, 3, x), (4, 4, x)]
            new = [(1, 1, x), (2, 2, y), (3, 3, z), (5, 5, x)]
            for dataset in DATASETS:
                p = make_layer(base, dataset, old, [(x, zlib.compress(bodies[0]))])
                q = make_layer(delta, dataset, new, [(y, zlib.compress(bodies[1])), (z, zlib.compress(bodies[2]))])
                a["layers"].append(dict(dataset=dataset, rows=len(old), sqlite_bytes=p.stat().st_size, sqlite_sha256=sha(p), restored_reference_sha256=refhash(old)))
                d["layers"].append(dict(dataset=dataset, rows=len(new), new_payloads=2, delta_bytes=q.stat().st_size, delta_sha256=sha(q), base_sha256=sha(p), target_reference_sha256=refhash(new)))
            for folder, report in ((base, a), (delta, d)):
                (folder / "report.json").write_text(json.dumps(report), encoding="utf-8")
            result = verify(base, delta)
            self.assertEqual(result["status"], "verified")
            self.assertTrue(all(x["reference_sha256"] == refhash(new) for x in result["layers"]))
            # A later observation restores the previously absent fid 4 using base payload.
            for layer in d["layers"]:
                q = delta / (layer["dataset"] + ".sqlite")
                with closing(sqlite3.connect(q)) as db, db:
                    db.execute("INSERT INTO refs VALUES (?,?,?)", (4, 4, x))
                layer.update(rows=5, delta_bytes=q.stat().st_size, delta_sha256=sha(q),
                             target_reference_sha256=refhash(sorted(new + [(4, 4, x)])))
            d["target_observation"] = "c"
            (delta / "report.json").write_text(json.dumps(d), encoding="utf-8")
            self.assertTrue(all(layer["rows"] == 5 for layer in verify(base, delta)["layers"]))


if __name__ == "__main__":
    unittest.main()
