#!/usr/bin/env python3
"""Disposable SQLite benchmark for indexed Samråd history; no publication."""
from __future__ import annotations

import argparse
import copy
from datetime import datetime, timedelta, timezone
import gzip
import io
import json
from pathlib import Path
import random
import sqlite3
import statistics
import tempfile
import time

from samrad_delta_benchmark import (LAYERS, MAX_GZIP, MAX_RAW, dump, frame,
                                    geometry_encode, pack, read_entries, sha, split, unique_pairs)
from samrad_uuid_qualification import normalize_uuid, read_observation, digest

PERIOD = 15
MAX_OBSERVATIONS = 4096
MAX_INTERVALS_PER_OBJECT = MAX_OBSERVATIONS
SCHEMA = """
CREATE TABLE observation(
 seq INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE,
 stamp TEXT NOT NULL, day TEXT NOT NULL, scope TEXT NOT NULL,
 strict INTEGER NOT NULL CHECK(strict IN (0,1)),
 checkpoint INTEGER NOT NULL, frame BLOB NOT NULL,
 frame_sha TEXT NOT NULL, raw_sha TEXT NOT NULL,
 original_sha TEXT NOT NULL, original_bytes INTEGER NOT NULL
);
CREATE INDEX observation_day ON observation(day,stamp);
CREATE TABLE geometry(
 hash TEXT PRIMARY KEY, payload BLOB NOT NULL, payload_sha TEXT NOT NULL
) WITHOUT ROWID;
CREATE TABLE identity(
 id INTEGER PRIMARY KEY, scope TEXT NOT NULL, layer TEXT NOT NULL, uuid TEXT NOT NULL,
 UNIQUE(scope,layer,uuid)
);
CREATE TABLE interval(
 object_id INTEGER NOT NULL REFERENCES identity(id),
 first_seq INTEGER NOT NULL REFERENCES observation(seq),
 last_seq INTEGER NOT NULL REFERENCES observation(seq),
 strict INTEGER NOT NULL CHECK(strict IN (0,1)), semantic TEXT NOT NULL,
 PRIMARY KEY(object_id,first_seq), CHECK(first_seq<=last_seq)
) WITHOUT ROWID;
PRAGMA user_version=1;
"""


def fail(code):
    raise ValueError(code)


def checked_unpack(blob, expected):
    if not isinstance(blob, bytes) or len(blob) > MAX_GZIP or sha(blob) != expected:
        fail("compressed_digest_or_size")
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw = stream.read(MAX_RAW+1)
    if len(raw) > MAX_RAW:
        fail("expanded_limit")
    return json.loads(raw, object_pairs_hook=unique_pairs)


def utc_stamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def create_index(path, entries):
    """Exclusive new local DB only. Never opens an existing history for update."""
    if not 1 <= len(entries) <= MAX_OBSERVATIONS:
        fail("observation_limit")
    path = Path(path)
    with path.open("xb"):
        pass
    db = sqlite3.connect(path)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        db.executescript(SCHEMA)
        old, pool, known_oids, key_ids = {}, {}, {}, {}
        intervals = {}
        last_time, prior_scope, checkpoint_seq = None, None, None
        with db:
            for seq,(name,raw,original_size,original_sha) in enumerate(entries):
                moment,scope,strict,rows,oid_keys=read_observation(name,raw)
                if last_time is not None and moment<=last_time:
                    fail("non_monotonic_time")
                last_time=moment
                for k,v in oid_keys.items():
                    if k in known_oids and known_oids[k]!=v:
                        fail("historical_oid_reassignment")
                    known_oids[k]=v
                meta, state=split(raw)
                state, additions=geometry_encode(state,pool)
                for key,geometry in additions.items():
                    payload=pack(geometry)
                    db.execute("INSERT INTO geometry VALUES (?,?,?)",(key,payload,sha(payload)))
                checkpoint=seq%PERIOD==0 or scope!=prior_scope
                if checkpoint:
                    checkpoint_seq=seq
                blob=pack(frame(meta,state,old,checkpoint))
                db.execute("INSERT INTO observation VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                           (seq,name,utc_stamp(moment),moment.date().isoformat(),
                            scope,int(strict),checkpoint_seq,blob,sha(blob),sha(raw),
                            original_sha,original_size))
                # Intervals describe consecutive *observations*, not unobserved
                # calendar dates. Raw frame history retains technical ID edits.
                for key, value in rows.items():
                    if key not in key_ids:
                        key_ids[key]=db.execute("INSERT INTO identity(scope,layer,uuid) VALUES (?,?,?)",key).lastrowid
                    ident=key_ids[key]
                    semantic=digest(list(value[1:3]))
                    last=intervals.get(ident)
                    if last is not None and last[1]==seq-1 and last[2:]==(int(strict),semantic):
                        db.execute("UPDATE interval SET last_seq=? WHERE object_id=? AND first_seq=?",
                                   (seq,ident,last[0]))
                        intervals[ident]=(last[0],seq,int(strict),semantic)
                    else:
                        db.execute("INSERT INTO interval VALUES (?,?,?,?,?)",
                                   (ident,seq,seq,int(strict),semantic))
                        intervals[ident]=(seq,seq,int(strict),semantic)
                old,prior_scope=state,scope
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            fail("database_integrity")
    finally:
        db.close()


class Reader:
    def __init__(self,path):
        self.db=sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)
        if self.db.execute("PRAGMA user_version").fetchone()!=(1,):
            self.db.close()
            fail("schema_version")
        self.db.execute("PRAGMA query_only=ON")

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.db.close()

    def observations_on_day(self,day):
        # UTC, exact day only. No fallback to a previous date, no invented day.
        if datetime.strptime(day,"%Y-%m-%d").date().isoformat()!=day:
            fail("invalid_day")
        rows=self.db.execute("SELECT seq,stamp,strict FROM observation WHERE day=? ORDER BY stamp LIMIT ?",
                             (day,MAX_OBSERVATIONS+1)).fetchall()
        if len(rows)>MAX_OBSERVATIONS:
            fail("observation_limit")
        return rows

    def object_history(self,scope,layer,uid):
        if layer not in LAYERS:
            fail("invalid_layer")
        rows=self.db.execute(
            """SELECT i.first_seq,i.last_seq,i.strict,i.semantic
               FROM identity k JOIN interval i ON i.object_id=k.id
               WHERE k.scope=? AND k.layer=? AND k.uuid=?
               ORDER BY i.first_seq LIMIT ?""",
            (scope,layer,normalize_uuid(uid),MAX_INTERVALS_PER_OBJECT+1)).fetchall()
        if len(rows)>MAX_INTERVALS_PER_OBJECT:
            fail("interval_limit")
        return rows

    def snapshot(self,seq):
        target=self.db.execute(
            "SELECT checkpoint,scope,raw_sha,path,stamp,strict FROM observation WHERE seq=?",(seq,)).fetchone()
        if target is None:
            fail("unknown_observation")
        checkpoint,scope,raw_sha,path,stamp,strict=target
        if not 0<=checkpoint<=seq or seq-checkpoint>=PERIOD:
            fail("checkpoint_limit")
        frames=self.db.execute(
            "SELECT seq,checkpoint,scope,frame,frame_sha FROM observation WHERE seq BETWEEN ? AND ? ORDER BY seq",
            (checkpoint,seq)).fetchall()
        if len(frames)!=seq-checkpoint+1:
            fail("missing_frame")
        state={k:{} for k in LAYERS}
        meta=None
        for expected,(n,start,frame_scope,blob,checksum) in enumerate(frames,checkpoint):
            if n!=expected or start!=checkpoint or frame_scope!=scope:
                fail("frame_chain")
            f=checked_unpack(blob,checksum)
            if f["checkpoint"] is not (n==checkpoint) or f["meta"]["scope_hash"]!=scope:
                fail("frame_chain")
            for layer in LAYERS:
                for key in f["remove"][layer]:
                    del state[layer][key]
                state[layer].update(f["upsert"][layer])
                if layer in f["order"]:
                    order=f["order"][layer]
                    if len(order)!=len(state[layer]) or set(order)!=set(state[layer]):
                        fail("frame_order")
                    state[layer]={key:state[layer][key] for key in order}
            meta=f["meta"]
        pool={}
        for layer in LAYERS:
            rows=copy.deepcopy(list(state[layer].values()))
            for row in rows:
                key=row["geometry"]
                if key not in pool:
                    item=self.db.execute("SELECT payload,payload_sha FROM geometry WHERE hash=?",(key,)).fetchone()
                    if item is None:
                        fail("missing_geometry")
                    g=checked_unpack(*item)
                    if sha(dump(g))!=key:
                        fail("geometry_hash")
                    pool[key]=g
                row["geometry"]=pool[key]
            meta["layers"][layer]["features"]=rows
        raw=dump(meta)
        if len(raw)>MAX_RAW or sha(raw)!=raw_sha:
            fail("expanded_hash")
        # Check indexed metadata against reconstructed observation to avoid
        # mislabelling a snapshot. Scope/strict gate revalidated by caller.
        moment,rscope,rstrict,_,_=read_observation(path,raw)
        if utc_stamp(moment)!=stamp or rscope!=scope or int(rstrict)!=strict:
            fail("observation_metadata")
        return raw,{"frames":len(frames),"geometry_lookups":len(pool)}

    def compare(self,first,last):
        a,b=(self.snapshot(i)[0] for i in (first,last))
        def metadata(seq,raw):
            path=self.db.execute("SELECT path FROM observation WHERE seq=?",(seq,)).fetchone()[0]
            return read_observation(path,raw)
        t1,s1,strict1,x,_=metadata(first,a)
        t2,s2,strict2,y,_=metadata(last,b)
        if t1>=t2 or s1!=s2:
            fail("incomparable_observations")
        common=x.keys()&y.keys()
        return {"matched":len(common),"observed_only_first":len(x.keys()-y.keys()),
                "observed_only_last":len(y.keys()-x.keys()),
                "semantic_changed":sum(x[k][1:3]!=y[k][1:3] for k in common),
                "technical_only":sum(x[k][1:3]==y[k][1:3] and x[k][3]!=y[k][3] for k in common),
                "strict_endpoints":bool(strict1 and strict2),"publication_authorized":False}


def measure(path,entries,original_directory=None):
    started=time.perf_counter()
    create_index(path,entries)
    build_ms=round((time.perf_counter()-started)*1000,1)
    expected,days={},{}
    for seq,(name,raw,_,_) in enumerate(entries):
        moment,scope,strict,rows,_=read_observation(name,raw)
        days.setdefault(moment.date().isoformat(),[]).append(seq)
        for key,value in rows.items():
            expected.setdefault(key,{})[seq]=(int(strict),digest(list(value[1:3])))
    # Random-order exact restore, fresh read-only connection per target.
    # This is not a cold OS page-cache experiment.
    order=list(range(len(entries)))
    random.Random(20261225).shuffle(order)
    timings=[]; baseline_timings=[]; max_frames=max_geometries=0
    for i in order:
        started=time.perf_counter()
        with Reader(path) as reader:
            raw,stats=reader.snapshot(i)
        timings.append((time.perf_counter()-started)*1000)
        if raw!=entries[i][1]:
            fail("independent_raw_mismatch")
        max_frames=max(max_frames,stats["frames"])
        max_geometries=max(max_geometries,stats["geometry_lookups"])
        if original_directory is not None:
            started=time.perf_counter()
            with gzip.open(Path(original_directory)/entries[i][0],"rb") as stream:
                baseline=stream.read(MAX_RAW+1)
            baseline_timings.append((time.perf_counter()-started)*1000)
            if baseline!=raw:
                fail("baseline_raw_mismatch")
    day_times=[]; object_times=[]; gap_count=0
    with Reader(path) as reader:
        day=datetime.strptime(min(days),"%Y-%m-%d").date()
        end=datetime.strptime(max(days),"%Y-%m-%d").date()
        # Bounded benchmark of observed dates plus nearby gaps, not a calendar backfill.
        if (end-day).days>3660:
            fail("calendar_test_limit")
        while day<=end:
            key=day.isoformat()
            started=time.perf_counter()
            actual=reader.observations_on_day(key)
            day_times.append((time.perf_counter()-started)*1e6)
            if [r[0] for r in actual]!=days.get(key,[]):
                fail("day_index_mismatch")
            gap_count+=key not in days
            day+=timedelta(days=1)
        for (scope,layer,uid),seqs in expected.items():
            reconstructed={}
            started=time.perf_counter()
            history=reader.object_history(scope,layer,uid)
            object_times.append((time.perf_counter()-started)*1e6)
            for first,last,strict,semantic in history:
                for i in range(first,last+1):
                    if i in reconstructed:
                        fail("overlapping_interval")
                    reconstructed[i]=(strict,semantic)
            if reconstructed!=seqs:
                fail("object_index_mismatch")
        db=reader.db
        tables={name:db.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
                for name in ("observation","geometry","identity","interval")}
        pages=db.execute("PRAGMA page_count").fetchone()[0]
        page_size=db.execute("PRAGMA page_size").fetchone()[0]
        payloads={name:db.execute(f"SELECT coalesce(sum(length({col})),0) FROM {name}").fetchone()[0]
                  for name,col in (("observation","frame"),("geometry","payload"))}
        comparison=reader.compare(0,len(entries)-1) if len(entries)>1 else None
        day_plan=[r[3] for r in db.execute(
            "EXPLAIN QUERY PLAN SELECT seq,stamp,strict FROM observation WHERE day=? ORDER BY stamp LIMIT ?",
            ("2000-01-01",MAX_OBSERVATIONS+1))]
        object_plan=[r[3] for r in db.execute(
            """EXPLAIN QUERY PLAN SELECT i.first_seq,i.last_seq,i.strict,i.semantic
               FROM identity k JOIN interval i ON i.object_id=k.id
               WHERE k.scope=? AND k.layer=? AND k.uuid=? ORDER BY i.first_seq LIMIT ?""",
            ("", "areas", "00000000-0000-0000-0000-000000000001",MAX_INTERVALS_PER_OBJECT+1))]
    total=Path(path).stat().st_size
    if total!=pages*page_size:
        fail("file_size_mismatch")
    if any(Path(str(path)+suffix).exists() for suffix in ("-wal","-shm","-journal")):
        fail("unexpected_sidecar")
    return {"publication_authorized":False,"original_gzip_bytes":sum(x[2] for x in entries),
            "sqlite_bytes":total,"page_size":page_size,"pages":pages,
            "compressed_payload_bytes":sum(payloads.values()),
            "index_metadata_and_page_overhead_bytes":total-sum(payloads.values()),
            "rows_by_table":tables,"exact_random_restores":len(order),
            "utc_day_index_verified":len(days),"utc_missing_days_verified":gap_count,"object_histories_verified":len(expected),
            "verified_object_observations":sum(len(x) for x in expected.values()),
            "max_frames_per_read":max_frames,"max_geometry_lookups_per_read":max_geometries,
            "first_last_comparison":comparison,"day_query_plan":day_plan,"object_query_plan":object_plan,
            "build_ms":build_ms,"utc_day_lookup_us_p50":round(statistics.median(day_times),1),
            "object_history_lookup_us_p50":round(statistics.median(object_times),1) if object_times else None,
            "direct_gzip_read_ms_p50":round(statistics.median(baseline_timings),1) if baseline_timings else None,
            "random_read_ms_p50":round(statistics.median(timings),1),
            "random_read_ms_p95":round(sorted(timings)[max(0,(95*len(timings)+99)//100-1)],1)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("manifest",type=Path)
    args=parser.parse_args()
    entries=read_entries(args.directory,args.manifest)
    with tempfile.TemporaryDirectory(prefix="samrad-index-shadow-") as directory:
        print(json.dumps(measure(Path(directory)/"shadow.sqlite",entries,args.directory),indent=2))


if __name__=="__main__":
    main()
