#!/usr/bin/env python3
"""Offline archive-file payload benchmark. Not a complete snapshot replay."""
import argparse
from collections import Counter
import copy
import gzip
import hashlib
import io
import json
from pathlib import Path
import re

MAX_RAW=64*1024*1024
MAX_BLOB=8*1024*1024
PLANNED="feature-delta-v1"
COMPLETED="completed-feature-delta-v1"
NAME=re.compile(r"(?:completed_)?\d{8}T\d{6}Z(?:\.json|\.geojson\.gz)")


def dump(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()


def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pairs(xs):
    d={}
    for k,v in xs:
        if k in d:
            raise ValueError("duplicate key")
        d[k]=v
    return d


def unpack(b):
    with gzip.GzipFile(fileobj=io.BytesIO(b)) as f:
        raw=f.read(MAX_RAW+1)
    if len(raw)>MAX_RAW:
        raise ValueError("expanded limit")
    return raw


def zip_bytes(b):
    return gzip.compress(b,mtime=0)


def get_file(root,item):
    name=Path(item["path"]).name
    if not NAME.fullmatch(name) or not item["path"]=="data/snapshots/"+name:
        raise ValueError("unexpected path")
    path=root/name
    if path.stat().st_size!=item["size"] or not 0<item["size"]<=MAX_BLOB:
        raise ValueError("size mismatch")
    b=path.read_bytes()
    if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=item["sha"]:
        raise ValueError("Git blob mismatch")
    raw=unpack(b) if name.endswith(".gz") else b
    return name,raw,len(b)


def source_scope(r,kind):
    if kind==PLANNED:
        a=r["area"]
        return digest({"url":r["cutting_notifications"]["url"],"area":{k:a[k] for k in ("latitude","longitude","radius_km")}})
    # Declared scope and stored query metadata; full request parameters are
    # not retained in query_scope and cannot be independently recomputed.
    if not isinstance(r.get("query_scope"),dict) or not re.fullmatch(r"[a-f0-9]{64}",r.get("query_scope_sha256","")):
        raise ValueError("missing completed scope")
    return digest([r["source"],r["query_scope_sha256"],r["query_scope"]])


def content_hash(row):
    # Existing completed_snapshot_store.feature_content_hash convention,
    # also used diagnostically for planned payloads, never as durable identity.
    x=dict(row)
    x.pop("id",None)
    x["properties"]={k:v for k,v in x["properties"].items() if k!="OBJECTID"}
    return digest(x)


def validate(r,kind):
    if r.get("snapshot_format")!=kind:
        raise ValueError("wrong format")
    if kind==PLANNED and r["cutting_notifications"]["status"]!="ok":
        raise ValueError("failed planned snapshot")
    d=r["feature_delta"]
    if not NAME.fullmatch(r.get("base_snapshot","")):
        raise ValueError("invalid base")
    sets=[]
    for k in ("added","updated","removed"):
        x=d[k]
        if not isinstance(x,list) or any(not isinstance(i,str) or not i for i in x) or len(set(x))!=len(x):
            raise ValueError("invalid ids")
        sets.append(set(x))
    a,u,z=sets
    if a&u or a&z or u&z:
        raise ValueError("overlapping operations")
    unchanged=d["geometry_unchanged"]
    if not isinstance(unchanged,list) or unchanged:
        raise ValueError("reference-only geometry outside selected profile")
    before,after=d["feature_count_before"],d["feature_count_after"]
    if type(before) is not int or type(after) is not int or min(before,after)<0 or before+len(a)-len(z)!=after:
        raise ValueError("count mismatch")
    header_count=r["cutting_notifications"]["count"] if kind==PLANNED else r["feature_count"]
    if type(header_count) is not int or header_count!=after:
        raise ValueError("header count mismatch")
    f=d["features"];h=d["feature_hashes"]
    if set(f)!=a|u or set(h)!=set(f):
        raise ValueError("payload set mismatch")
    for k,v in f.items():
        p=v["properties"]
        if str(v.get("id"))!=k or str(p.get("OBJECTID"))!=k or not isinstance(v.get("geometry"),dict):
            raise ValueError("invalid feature key or geometry")
        if h[k]["attributes_sha256"]!=digest(p) or h[k]["geometry_sha256"]!=digest(v["geometry"]):
            raise ValueError("declared hash mismatch")
    return f


def measure_group(entries,kind):
    pool={};frames=[];meta=[];previous=None;overlap=None
    baseline=0;gzip_baseline=0;geometry_occurrences=0;scopes=set();files=[]
    for name,raw,size in entries:
        r=json.loads(raw,object_pairs_hook=pairs)
        if dump(r)!=raw:
            raise ValueError("unsupported archive serialization")
        original=validate(r,kind);scopes.add(source_scope(r,kind))
        d=r["feature_delta"]
        # Compare only the two nonempty payload multisets, not whole states.
        if original:
            c=Counter(content_hash(v) for v in original.values())
            g=Counter(sha(dump(v["geometry"])) for v in original.values())
            if previous is not None:
                overlap={"previous_payloads":sum(previous[0].values()),"current_payloads":len(original),
                         "content_multiset_overlap":sum((previous[0]&c).values()),
                         "geometry_multiset_overlap":sum((previous[1]&g).values())}
            previous=c,g
        for row in original.values():
            geometry=row["geometry"];key=sha(dump(geometry))
            geometry_occurrences+=1
            if key in pool and dump(pool[key])!=dump(geometry):
                raise ValueError("geometry hash collision")
            pool[key]=geometry
            row["geometry"]=key
        frame=zip_bytes(dump(r));frames.append(frame)
        baseline+=size;gzip_baseline+=len(zip_bytes(raw))
        meta.append({"path":name,"expanded_sha":sha(raw),"frame_sha":sha(frame)})
        files.append({"path":name,"before":d["feature_count_before"],"after":d["feature_count_after"],
                      "added":len(d["added"]),"updated":len(d["updated"]),"removed":len(d["removed"])})
    if len(scopes)!=1:
        raise ValueError("scope mismatch")
    pool_blob=zip_bytes(dump(pool))
    manifest=zip_bytes(dump({"profile":kind,"entries":meta,"pool_sha":sha(pool_blob)}))
    m=json.loads(unpack(manifest),object_pairs_hook=pairs)
    if sha(pool_blob)!=m["pool_sha"]:
        raise ValueError("pool digest")
    read_pool=json.loads(unpack(pool_blob),object_pairs_hook=pairs)
    for i,frame in enumerate(frames):
        if sha(frame)!=m["entries"][i]["frame_sha"]:
            raise ValueError("frame digest")
        r=json.loads(unpack(frame),object_pairs_hook=pairs)
        for row in r["feature_delta"]["features"].values():
            key=row["geometry"];geo=read_pool[key]
            if sha(dump(geo))!=key:
                raise ValueError("geometry digest")
            row["geometry"]=geo
        restored=dump(r)
        if restored!=entries[i][1] or sha(restored)!=m["entries"][i]["expanded_sha"]:
            raise ValueError("archive file reconstruction mismatch")
    return {"files":files,"source_archive_bytes":baseline,"gzip_same_expanded_bytes":gzip_baseline,
            "frame_bytes":sum(map(len,frames)),"geometry_pool_bytes":len(pool_blob),
            "manifest_bytes":len(manifest),"pooled_bytes":sum(map(len,frames))+len(pool_blob)+len(manifest),
            "exact_expanded_archive_files":len(frames),"geometry_occurrences":geometry_occurrences,
            "unique_geometries":len(pool),"payload_overlap":overlap,
            "full_snapshot_reconstruction_verified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path);p.add_argument("manifest",type=Path)
    a=p.parse_args()
    manifest=json.loads(a.manifest.read_text())
    groups={PLANNED:[],COMPLETED:[]}
    for item in manifest:
        name,raw,size=get_file(a.directory,item)
        groups[COMPLETED if name.endswith(".gz") else PLANNED].append((name,raw,size))
    print(json.dumps({k:measure_group(sorted(v),k) for k,v in groups.items()},indent=2))


if __name__=="__main__":
    main()
