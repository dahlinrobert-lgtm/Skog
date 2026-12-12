"""Local create-only feature payload baseline and readback pilot; not a ZIP restore."""
import argparse
import hashlib
import json
import shutil
import sqlite3
import tempfile
import time
import zipfile
import zlib
from pathlib import Path
from itertools import zip_longest
from analyze_harvest_hash_index import encode
from harvest_payload_delta import canonical
from download_skogsstyrelsen_harvest_backups import SOURCES, sha256_file, quote_identifier, MAX_GPKG_UNCOMPRESSED_BYTES

def source_rows(db, table, geom, schema):
    attrs = sorted(r[1] for r in schema if r[1] not in ("fid","OBJECTID",geom))
    cols = ",".join(map(quote_identifier, ["fid","OBJECTID",geom]+attrs))
    for fid, oid, geometry, *values in db.execute(f"SELECT {cols} FROM {quote_identifier(table)} ORDER BY fid"):
        if type(fid) is not int or type(oid) is not int or not isinstance(geometry,bytes):
            raise ValueError("unexpected row types")
        yield fid, oid, canonical({"geom":encode(geometry),"attr":[[k,encode(v)] for k,v in zip(attrs,values)]})

def populate(db, rows, expected):
    with db:
        db.execute("CREATE TABLE payload (hash TEXT PRIMARY KEY, body BLOB NOT NULL)")
        db.execute("CREATE TABLE refs (fid INTEGER PRIMARY KEY, oid INTEGER NOT NULL, hash TEXT NOT NULL REFERENCES payload(hash))")
        count = 0
        for fid, oid, body in rows:
            key = hashlib.sha256(body).hexdigest()
            db.execute("INSERT OR IGNORE INTO payload VALUES (?,?)",(key,zlib.compress(body)))
            db.execute("INSERT INTO refs VALUES (?,?,?)",(fid,oid,key))
            count += 1
        if count != expected or count <= 0:
            raise ValueError("row count mismatch")

def verify(db, rows):
    restored = db.execute("SELECT fid,oid,refs.hash,body FROM refs JOIN payload USING(hash) ORDER BY fid")
    h = hashlib.sha256()
    count = 0
    for original, stored in zip_longest(rows,restored):
        if original is None or stored is None:
            raise ValueError("restore count mismatch")
        fid,oid,key,compressed = stored
        body = zlib.decompress(compressed)
        if hashlib.sha256(body).hexdigest()!=key or original!=(fid,oid,body):
            raise ValueError("restore mismatch")
        h.update(canonical([fid,oid,key])+b"\n")
        count += 1
    return count,h.hexdigest()

def build(root, output):
    started=time.monotonic()
    manifest=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    records=manifest["sources"]
    if manifest.get("schema_version")!=1 or manifest.get("status")!="complete" or sorted(r["dataset"] for r in records)!=sorted(s["dataset"] for s in SOURCES):
        raise ValueError("complete v1 manifest required")
    output.mkdir()
    reports=[]
    for source in SOURCES:
        record=next(r for r in records if r["dataset"]==source["dataset"])
        ins=record["inspection"]
        path=root/source["filename"]
        if record["status"]!="verified" or ins["status"]!="verified" or path.stat().st_size!=record["bytes"] or sha256_file(path)!=record["sha256"]:
            raise ValueError("ZIP identity mismatch")
        with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory(prefix="harvest-payload-") as tmp:
            member=archive.getinfo(ins["geopackage_member"])
            if member.file_size!=ins["geopackage_bytes"] or not 0<member.file_size<=MAX_GPKG_UNCOMPRESSED_BYTES:
                raise ValueError("GeoPackage size mismatch")
            gpkg=Path(tmp)/"source.gpkg"
            with archive.open(member) as src,gpkg.open("xb") as dst:
                shutil.copyfileobj(src,dst,1024*1024)
            if sha256_file(gpkg)!=ins["geopackage_sha256"]:
                raise ValueError("GeoPackage identity mismatch")
            if len(ins["feature_layers"])!=1:
                raise ValueError("expected one layer")
            layer=ins["feature_layers"][0]
            table,geom=layer["table_name"],layer["geometry_column"]
            dest=output/(source["dataset"]+".sqlite")
            with dest.open("xb"):
                pass
            src=sqlite3.connect(gpkg.as_uri()+"?mode=ro",uri=True)
            db=sqlite3.connect(dest)
            try:
                db.execute("PRAGMA foreign_keys=ON")
                schema=src.execute(f"PRAGMA table_info({quote_identifier(table)})").fetchall()
                actual=src.execute("SELECT srs_id FROM gpkg_geometry_columns WHERE table_name=? AND column_name=?",(table,geom)).fetchall()
                if actual!=[(3006,)] or layer["srs_id"]!=3006 or not {"fid","OBJECTID",geom}<={r[1] for r in schema}:
                    raise ValueError("unexpected schema or CRS")
                with db:
                    db.execute("CREATE TABLE metadata (body TEXT NOT NULL)")
                    db.execute("INSERT INTO metadata VALUES (?)",(json.dumps({"schema":schema,"layer":table,"geometry_column":geom,"crs":3006,"zip_sha256":record["sha256"],"retrieved_at_utc":manifest["retrieved_at_utc"]}),))
                populate(db,source_rows(src,table,geom,schema),layer["feature_count"])
            finally:
                db.close()
                src.close()
            src=sqlite3.connect(gpkg.as_uri()+"?mode=ro",uri=True)
            db=sqlite3.connect(dest.as_uri()+"?mode=ro",uri=True)
            try:
                count,digest=verify(db,source_rows(src,table,geom,schema))
                unique=db.execute("SELECT count(*) FROM payload").fetchone()[0]
                if count!=layer["feature_count"]:
                    raise ValueError("readback count mismatch")
            finally:
                db.close()
                src.close()
            reports.append({"dataset":source["dataset"],"rows":count,"unique_payloads":unique,"sqlite_bytes":dest.stat().st_size,"sqlite_sha256":sha256_file(dest),"restored_reference_sha256":digest})
    report={"status":"complete","version":1,"retrieved_at_utc":manifest["retrieved_at_utc"],"layers":reports,"elapsed_seconds":round(time.monotonic()-started,2)}
    pending=output/"report.pending"
    with pending.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
    pending.rename(output/"report.json")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backup-dir",type=Path,required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(build(a.backup_dir.resolve(),a.output_dir.resolve()),indent=2))
