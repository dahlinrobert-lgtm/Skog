"""Read-only comparison of complete experimental v1 hash indexes."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import tempfile

DATASETS = ("planned_harvest_notifications", "completed_harvest_areas")

def load(db, root, dataset, side):
    report = json.loads((root / "report.json").read_text(encoding="utf-8"))
    if report["status"] != "complete" or report["version"] != 1 or sorted(r["dataset"] for r in report["layers"]) != sorted(DATASETS):
        raise ValueError("complete v1 report required")
    r = next(r for r in report["layers"] if r["dataset"] == dataset)
    path = root / (dataset + ".jsonl.gz")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != r["gzip_sha256"] or path.stat().st_size != r["compressed_bytes"]:
            raise ValueError("compressed identity mismatch")
    db.execute(f"CREATE TABLE {side} (fid INTEGER PRIMARY KEY, oid INTEGER UNIQUE NOT NULL, raw TEXT, norm TEXT, attr TEXT, content TEXT, canonical TEXT)")
    h = hashlib.sha256()
    size = count = 0
    with gzip.open(path, "rb") as f:
        line = f.readline()
        header = json.loads(line)
        if header["version"] != 1 or header["dataset"] != dataset or header["crs"] != 3006:
            raise ValueError("unexpected header")
        h.update(line)
        size += len(line)
        for line in f:
            row = json.loads(line)
            if len(row) != 7 or any(type(x) is not int for x in row[:2]) or any(not isinstance(x,str) or not re.fullmatch("[0-9a-f]{64}",x) for x in row[2:]):
                raise ValueError("invalid index row")
            db.execute(f"INSERT INTO {side} VALUES (?,?,?,?,?,?,?)", row)
            h.update(line)
            size += len(line)
            count += 1
    if count <= 0 or count != r["rows"] or size != r["uncompressed_bytes"] or h.hexdigest() != r["stream_sha256"]:
        raise ValueError("stream identity mismatch")
    return header, report["retrieved_at_utc"], count

def metrics(db):
    def scalar(sql):
        return db.execute(sql).fetchone()[0]
    result = {"old_rows": scalar("SELECT count(*) FROM old"), "new_rows": scalar("SELECT count(*) FROM new")}
    result["shared_oid"] = scalar("SELECT count(*) FROM old a JOIN new b USING(oid)")
    result["shared_oid_raw_content_equal"] = scalar("SELECT count(*) FROM old a JOIN new b USING(oid) WHERE a.content=b.content")
    result["shared_oid_attribute_changed"] = scalar("SELECT count(*) FROM old a JOIN new b USING(oid) WHERE a.attr!=b.attr")
    result["shared_oid_raw_geometry_changed"] = scalar("SELECT count(*) FROM old a JOIN new b USING(oid) WHERE a.raw!=b.raw")
    result["shared_oid_normalized_geometry_changed"] = scalar("SELECT count(*) FROM old a JOIN new b USING(oid) WHERE a.norm!=b.norm")
    for col in ("content", "canonical"):
        matched = scalar(f"""WITH a AS (SELECT {col} k,count(*) n FROM old GROUP BY {col}),
        b AS (SELECT {col} k,count(*) n FROM new GROUP BY {col})
        SELECT coalesce(sum(min(a.n,b.n)),0) FROM a JOIN b USING(k)""")
        result[col] = {"matched_occurrences": matched, "old_unmatched": result["old_rows"]-matched, "new_unmatched": result["new_rows"]-matched}
    return result

def compare(old, new):
    results = []
    for dataset in DATASETS:
        with tempfile.TemporaryDirectory(prefix="harvest-compare-") as tmp:
            db = sqlite3.connect(Path(tmp)/"index.sqlite")
            try:
                a, at, ac = load(db, old, dataset, "old")
                b, bt, bc = load(db, new, dataset, "new")
                if any(a[k]!=b[k] for k in ("version","dataset","layer","crs","schema","shapely","geos")):
                    raise ValueError("incompatible indexes")
                results.append({"dataset":dataset,"same_source_zip":a["zip_sha256"]==b["zip_sha256"],"old_observation":at,"new_observation":bt,**metrics(db)})
            finally:
                db.close()
    return {"status":"comparison_complete","interpretation":"observed index differences only; no deletion, identity stability or coverage assertion","layers":results}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--old-index",type=Path,required=True)
    p.add_argument("--new-index",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(compare(a.old_index,a.new_index),indent=2))

if __name__=="__main__":
    main()
