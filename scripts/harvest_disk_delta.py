"""Experimental local SQLite delta between verified payload baselines."""
import argparse
import hashlib
import json
import sqlite3
import zlib
from pathlib import Path
from contextlib import closing
from harvest_payload_delta import canonical
from download_skogsstyrelsen_harvest_backups import sha256_file

DATASETS=("planned_harvest_notifications","completed_harvest_areas")

def report(root):
    r=json.loads((root/"report.json").read_text(encoding="utf-8"))
    if r["status"]!="complete" or r["version"]!=1 or sorted(x["dataset"] for x in r["layers"])!=sorted(DATASETS):
        raise ValueError("complete baseline required")
    return r

def checked(root, layer):
    p=root/(layer["dataset"]+".sqlite")
    if p.stat().st_size!=layer["sqlite_bytes"] or sha256_file(p)!=layer["sqlite_sha256"]:
        raise ValueError("baseline identity mismatch")
    return p.resolve().as_uri()+"?mode=ro"

def audit(db, refs, payload_query, expected):
    h=hashlib.sha256()
    count=0
    for fid,oid,key in db.execute(refs):
        bodies=db.execute(payload_query,(key,)).fetchall()
        if len(bodies)!=1 or hashlib.sha256(zlib.decompress(bodies[0][0])).hexdigest()!=key:
            raise ValueError("missing or corrupt payload")
        h.update(canonical([fid,oid,key])+b"\n")
        count+=1
    if count!=expected["rows"] or h.hexdigest()!=expected["restored_reference_sha256"]:
        raise ValueError("reference mismatch")

def metadata(db, alias):
    rows=db.execute(f"SELECT body FROM {alias}.metadata").fetchall()
    if len(rows)!=1:
        raise ValueError("metadata count mismatch")
    return json.loads(rows[0][0])

def create_layer(db, base, target):
    a,b=metadata(db,"base"),metadata(db,"target")
    if any(a[k]!=b[k] for k in ("schema","layer","geometry_column","crs")):
        raise ValueError("incompatible schema")
    audit(db,"SELECT * FROM base.refs ORDER BY fid","SELECT body FROM base.payload WHERE hash=?",base)
    audit(db,"SELECT * FROM target.refs ORDER BY fid","SELECT body FROM target.payload WHERE hash=?",target)
    with db:
        db.execute("CREATE TABLE refs (fid INTEGER PRIMARY KEY, oid INTEGER NOT NULL, hash TEXT NOT NULL)")
        db.execute("CREATE TABLE payload (hash TEXT PRIMARY KEY, body BLOB NOT NULL)")
        db.execute("CREATE TABLE metadata (body TEXT NOT NULL)")
        db.execute("INSERT INTO metadata VALUES (?)",(json.dumps(b),))
        db.execute("INSERT INTO refs SELECT * FROM target.refs")
        db.execute("INSERT INTO payload SELECT t.hash,t.body FROM target.payload t WHERE NOT EXISTS (SELECT 1 FROM base.payload b WHERE b.hash=t.hash)")
    return db.execute("SELECT count(*) FROM payload").fetchone()[0]

def verify_layer(db, expected):
    audit(db,"SELECT * FROM main.refs ORDER BY fid","SELECT body FROM main.payload WHERE hash=?1 UNION ALL SELECT body FROM base.payload WHERE hash=?1",expected)
    return expected["rows"]

def build(base, target, output):
    a,b=report(base),report(target)
    output.mkdir()
    results=[]
    for dataset in DATASETS:
        old=next(x for x in a["layers"] if x["dataset"]==dataset)
        new=next(x for x in b["layers"] if x["dataset"]==dataset)
        au,bu=checked(base,old),checked(target,new)
        p=output/(dataset+".sqlite")
        with p.open("xb"):
            pass
        with closing(sqlite3.connect(p.resolve().as_uri()+"?mode=rw",uri=True)) as db:
            db.execute("ATTACH DATABASE ? AS base",(au,))
            db.execute("ATTACH DATABASE ? AS target",(bu,))
            additions=create_layer(db,old,new)
        with closing(sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            db.execute("ATTACH DATABASE ? AS base",(au,))
            verify_layer(db,new)
        results.append({"dataset":dataset,"rows":new["rows"],"new_payloads":additions,"delta_bytes":p.stat().st_size,"delta_sha256":sha256_file(p),"base_sha256":old["sqlite_sha256"],"target_reference_sha256":new["restored_reference_sha256"]})
    r={"status":"complete","version":1,"base_observation":a["retrieved_at_utc"],"target_observation":b["retrieved_at_utc"],"layers":results}
    with (output/"report.pending").open("x",encoding="utf-8") as f:
        json.dump(r,f,indent=2)
    (output/"report.pending").rename(output/"report.json")
    return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","target","output"):
        p.add_argument("--"+name+"-dir",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(build(a.base_dir,a.target_dir,a.output_dir),indent=2))
