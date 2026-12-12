#!/usr/bin/env python3
"""Offline aggregate key census of verified harvest backup ZIPs."""
import argparse
import json
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from download_skogsstyrelsen_harvest_backups import SOURCES, sha256_file, quote_identifier, MAX_GPKG_UNCOMPRESSED_BYTES

def census(db, table, keys):
    cols = ", ".join(quote_identifier(k) for k in keys)
    missing = " OR ".join(f"({quote_identifier(k)} IS NULL OR trim(CAST({quote_identifier(k)} AS TEXT)) = '')" for k in keys)
    t = quote_identifier(table)
    total = db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
    absent = db.execute(f"SELECT count(*) FROM {t} WHERE {missing}").fetchone()[0]
    distinct = db.execute(f"SELECT count(*) FROM (SELECT {cols} FROM {t} WHERE NOT ({missing}) GROUP BY {cols})").fetchone()[0]
    return {"keys": keys, "rows": total, "missing": absent, "distinct_nonmissing": distinct,
            "duplicate_excess": total - absent - distinct,
            "unique_complete": total > 0 and absent == 0 and distinct == total}

def analyze(root):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("status") != "complete" or manifest.get("schema_version") != 1:
        raise ValueError("complete v1 manifest required")
    records = manifest["sources"]
    if len(records) != len(SOURCES) or {r["dataset"] for r in records} != {s["dataset"] for s in SOURCES}:
        raise ValueError("unexpected source set")
    result = []
    for source in SOURCES:
        record = next(r for r in records if r["dataset"] == source["dataset"])
        path = root / source["filename"]
        if record["status"] != "verified" or path.stat().st_size != record["bytes"] or sha256_file(path) != record["sha256"]:
            raise ValueError("ZIP identity mismatch")
        inspection = record["inspection"]
        if inspection["status"] != "verified":
            raise ValueError("inspection not verified")
        with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory(prefix="harvest-census-") as tmp:
            member = archive.getinfo(inspection["geopackage_member"])
            if member.file_size != inspection["geopackage_bytes"] or not 0 < member.file_size <= MAX_GPKG_UNCOMPRESSED_BYTES:
                raise ValueError("GeoPackage size mismatch")
            target = Path(tmp) / "source.gpkg"
            with archive.open(member) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
            if sha256_file(target) != inspection["geopackage_sha256"]:
                raise ValueError("GeoPackage identity mismatch")
            db = sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)
            try:
                for layer in inspection["feature_layers"]:
                    table = layer["table_name"]
                    schema = db.execute(f"PRAGMA table_info({quote_identifier(table)})").fetchall()
                    names = {r[1] for r in schema}
                    count = db.execute(f"SELECT count(*) FROM {quote_identifier(table)}").fetchone()[0]
                    if count != layer["feature_count"] or layer["srs_id"] != 3006:
                        raise ValueError("layer metadata mismatch")
                    candidates = [["fid"], ["OBJECTID"], ["Beteckn"], ["Kommunnr", "Beteckn"]]
                    result.append({"dataset": source["dataset"], "layer": table, "rows": count,
                                   "schema": [{"name": r[1], "type": r[2], "primary_key": bool(r[5])} for r in schema],
                                   "candidates": [census(db, table, k) for k in candidates if set(k) <= names]})
            finally:
                db.close()
    return {"status": "census_complete", "retrieved_at_utc": manifest["retrieved_at_utc"],
            "cross_snapshot_stability_verified": False, "layers": result}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(analyze(args.backup_dir.resolve()), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
