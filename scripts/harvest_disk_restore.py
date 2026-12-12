"""Read-only logical restore audit for experimental disk delta v1."""
import argparse
import hashlib
import json
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path

DATASETS = ("planned_harvest_notifications", "completed_harvest_areas")


def load_report(root):
    r = json.loads((root / "report.json").read_text(encoding="utf-8"))
    if r["status"] != "complete" or r["version"] != 1 or sorted(
        x["dataset"] for x in r["layers"]
    ) != sorted(DATASETS):
        raise ValueError("complete v1 report required")
    return r


def checked(path, size, expected):
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if path.stat().st_size != size or digest != expected:
        raise ValueError("file identity mismatch")
    return path.resolve().as_uri() + "?mode=ro"


def audit_refs(db, sql, lookup, count, expected):
    h = hashlib.sha256()
    rows = 0
    for fid, oid, key in db.execute(sql):
        bodies = db.execute(lookup, (key,)).fetchall()
        if len(bodies) != 1 or hashlib.sha256(zlib.decompress(bodies[0][0])).hexdigest() != key:
            raise ValueError("missing, duplicate or corrupt payload")
        h.update(json.dumps([fid, oid, key], ensure_ascii=True, sort_keys=True,
                            separators=(",", ":"), allow_nan=False).encode("ascii") + b"\n")
        rows += 1
    if rows != count or h.hexdigest() != expected:
        raise ValueError("reference mismatch")
    return rows


def verify(base, delta):
    a, d = load_report(base), load_report(delta)
    if a["retrieved_at_utc"] != d["base_observation"]:
        raise ValueError("base observation mismatch")
    results = []
    for dataset in DATASETS:
        old = next(x for x in a["layers"] if x["dataset"] == dataset)
        new = next(x for x in d["layers"] if x["dataset"] == dataset)
        if old["sqlite_sha256"] != new["base_sha256"]:
            raise ValueError("base binding mismatch")
        filename = dataset + ".sqlite"
        bu = checked(base / filename, old["sqlite_bytes"], old["sqlite_sha256"])
        du = checked(delta / filename, new["delta_bytes"], new["delta_sha256"])
        with closing(sqlite3.connect(du, uri=True)) as db:
            db.execute("ATTACH DATABASE ? AS base", (bu,))
            db.execute("PRAGMA query_only=ON")
            for alias in ("main", "base"):
                if db.execute(f"PRAGMA {alias}.quick_check").fetchall() != [("ok",)]:
                    raise ValueError("SQLite integrity failure")
            metadata = []
            for alias in ("main", "base"):
                records = db.execute(f"SELECT body FROM {alias}.metadata").fetchall()
                if len(records) != 1:
                    raise ValueError("metadata count mismatch")
                metadata.append(json.loads(records[0][0]))
            if any(metadata[0][k] != metadata[1][k] for k in ("schema", "layer", "geometry_column", "crs")):
                raise ValueError("schema mismatch")
            audit_refs(db, "SELECT * FROM base.refs ORDER BY fid",
                       "SELECT body FROM base.payload WHERE hash=?", old["rows"],
                       old["restored_reference_sha256"])
            if db.execute("SELECT count(*) FROM main.payload").fetchone()[0] != new["new_payloads"]:
                raise ValueError("payload count mismatch")
            if db.execute("SELECT 1 FROM main.payload p WHERE EXISTS (SELECT 1 FROM base.payload b WHERE b.hash=p.hash) OR NOT EXISTS (SELECT 1 FROM main.refs r WHERE r.hash=p.hash) LIMIT 1").fetchone():
                raise ValueError("unexpected delta payload")
            rows = audit_refs(db, "SELECT * FROM main.refs ORDER BY fid",
                              "SELECT body FROM main.payload WHERE hash=?1 UNION ALL SELECT body FROM base.payload WHERE hash=?1",
                              new["rows"], new["target_reference_sha256"])
        results.append({"dataset": dataset, "rows": rows, "reference_sha256": new["target_reference_sha256"]})
    return {"status": "verified", "version": 1, "target_observation": d["target_observation"], "layers": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", type=Path, required=True)
    parser.add_argument("--delta-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.base_dir, args.delta_dir), indent=2))
