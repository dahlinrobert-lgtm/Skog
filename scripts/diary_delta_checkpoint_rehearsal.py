"""D1.2 disposable synthetic SQLite benchmark. No live or production route."""
import gzip
import hashlib
import json
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

from scripts import nature_snapshot_admission_rehearsal as b4
from scripts.nature_snapshot_continuity_rehearsal import Intent, new_ledger
from scripts.nature_snapshot_coverage_rehearsal import DIARY, Plan, Unit, Page, assess, plan_bytes

NAME = "synthetic-diary-d12.sqlite3"
APP = 0x534B4432
MAX_RUNS = 72
Q = ("synthetic-query-a", "synthetic-query-b")
C = ("synthetic-county-a", "synthetic-county-b")
QUARANTINE = ("QUARANTINE_COVERAGE", "QUARANTINE_COUNTS")


def raw(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def zip_bytes(data):
    return gzip.compress(data, compresslevel=6, mtime=0)


def fixture(n=68):
    if not 1 <= n <= MAX_RUNS:
        raise ValueError("fixture count")
    revision = 0
    for i in range(n):
        day = i + (i >= 8)
        stamp = (datetime(2026, 1, 1, tzinfo=timezone.utc) +
                 timedelta(days=day)).strftime("%Y-%m-%dT%H:%M:%SZ")
        run = f"synthetic-d12-{i:02d}"
        missing = i in (0, 9, 28, 55)
        members = {}
        for county in C:
            items = [{"id": f"synthetic-{county[-1]}-{k:02d}",
                      "value": f"synthetic-v-{(i // 5) if k == 0 else k}"}
                     for k in range(12) if not (k == 1 and i in (12, 13))]
            if i >= 20 and county == C[0]:
                items.append({"id": "synthetic-a-new", "value": "synthetic-new"})
            members[county, Q[0]] = items
            members[county, Q[1]] = items[::3]
        union = {r["id"]: r for rows in members.values() for r in rows}
        plan = Plan(DIARY, run, stamp, revision, C, Q,
                    tuple(Unit(c, q, 1, len(rows)) for (c, q), rows in members.items()),
                    len(union))
        pin = sha(plan_bytes(plan))
        obs = raw({"schema": 1, "source": DIARY, "run_id": run,
                   "observed_at": stamp, "complete": True,
                   "expected_count": len(union), "records": list(union.values())})
        intent = Intent(DIARY, run, stamp, sha(obs), revision)
        pages = []
        for (c, q), rows in members.items():
            # Missing/failed secondary search: primary search still returns the union.
            if missing and (c, q) == (C[1], Q[1]) and i in (0, 28):
                continue
            fail = missing and (c, q) == (C[1], Q[1])
            page = raw({"schema": 1, "source": DIARY, "run_id": run,
                        "observed_at": stamp, "plan_sha256": pin,
                        "observation_sha256": intent.sha256, "county": c, "query": q,
                        "page": 1, "pages": 1, "total": len(rows),
                        "request_ok": not fail, "terminal": not fail,
                        "records": [] if fail else rows})
            pages.append(Page(sha(page), page))
        yield intent, obs, plan, pin, tuple(pages)
        revision += not missing


def projection(ledger):
    return {"revision": ledger.revision, "baseline": ledger.baseline_exists,
            "state": dict(ledger.state),
            "transitions": [[t.run_id, t.observed_at, t.key, t.kind, t.before, t.after]
                            for t in ledger.transitions]}


def material(args, ledger, last_stamp):
    """Reuse exact B3 gate and B4 canonical evidence codec, not its 32-run DB."""
    intent, obs, plan, pin, pages = args
    if intent.expected_revision != ledger.revision or intent.observed_at <= last_stamp:
        raise ValueError("stale revision or timestamp")
    result = assess(ledger, *args)
    if result.code in QUARANTINE:
        disposition, after = result.code, ledger
    elif result.code == "COMPLETE_SYNTHETIC" and result.decision.code in ("BASELINE", "OBSERVED"):
        disposition, after = result.decision.code, result.decision.ledger
    else:
        raise ValueError("B3 rejected: " + result.code)
    evidence = b4._pack(*args)
    versions = {}

    def reference(row):
        content = raw([row["id"], row["value"]])
        pin = sha(content)
        versions[pin] = content
        return pin

    refs = [reference(r) for r in json.loads(obs)["records"]]
    groups = []
    for page in sorted(pages, key=lambda p: p.sha256):
        body = json.loads(page.raw)
        groups.append([page.sha256, body["county"], body["query"], body["page"],
                       [reference(r) for r in body["records"]]])
    membership = raw({"observation": refs, "pages": groups})
    return disposition, after, evidence, membership, versions


def connect(path):
    path = Path(path)
    if (not path.is_absolute() or path.name != NAME or path.is_symlink()
            or path.parent.is_symlink() or not path.is_file()
            or path.stat().st_size > 32 * 1024 * 1024):
        raise ValueError("disposable fixture path")
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, isolation_level=None)
    db.execute("PRAGMA synchronous=FULL")
    if (db.execute("PRAGMA application_id").fetchone()[0] != APP
            or db.execute("PRAGMA journal_mode").fetchone()[0] != "delete"):
        db.close()
        raise ValueError("fixture format")
    return db


def create(directory, interval):
    if interval not in (7, 30):
        raise ValueError("checkpoint interval")
    path = Path(directory) / NAME
    if not path.is_absolute() or path.parent.is_symlink():
        raise ValueError("fixture directory")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path)) as db:
        db.executescript(f"""
        PRAGMA application_id={APP};
        PRAGMA journal_mode=DELETE;
        CREATE TABLE config(interval INTEGER NOT NULL);
        CREATE TABLE receipt(seq INTEGER PRIMARY KEY, run TEXT UNIQUE NOT NULL,
            pin TEXT NOT NULL, disposition TEXT NOT NULL, evidence BLOB NOT NULL,
            membership BLOB NOT NULL);
        CREATE TABLE version(pin TEXT PRIMARY KEY, content BLOB NOT NULL);
        CREATE TABLE checkpoint(seq INTEGER PRIMARY KEY, pin TEXT NOT NULL, body BLOB NOT NULL);
        """)
        db.execute("INSERT INTO config VALUES (?)", (interval,))
        db.commit()
    return path


def audit(db, expected_pins=None):
    """Full B3 replay + exact evidence, version/membership/checkpoint consistency."""
    configs = db.execute("SELECT interval FROM config").fetchall()
    if configs not in ([(7,)], [(30,)]):
        raise ValueError("config")
    interval = configs[0][0]
    ledger, pins, runs, versions, checkpoints = new_ledger(DIARY), [], {}, {}, {}
    stamp = ""
    for seq, run, pin, claimed, evidence, membership in db.execute(
            "SELECT * FROM receipt ORDER BY seq"):
        if seq != len(pins) + 1 or seq > MAX_RUNS:
            raise ValueError("receipt sequence")
        original = gzip.decompress(evidence)
        args = b4._unpack(original)
        code, after, exact, refs, values = material(args, ledger, stamp)
        if (run != args[0].run_id or pin != sha(exact) or exact != original
                or claimed != code or gzip.decompress(membership) != refs):
            raise ValueError("receipt divergence")
        if run in runs:
            raise ValueError("duplicate run")
        pins.append(pin)
        runs[run] = original
        versions.update(values)
        stamp = args[0].observed_at
        if after.revision != ledger.revision and after.revision % interval == 0:
            body = raw(projection(after))
            checkpoints[seq] = (sha(body), body)
        ledger = after
    if expected_pins is not None and tuple(pins) != tuple(expected_pins):
        raise ValueError("independent receipt anchor mismatch")
    if dict(db.execute("SELECT pin,content FROM version")) != versions:
        raise ValueError("version divergence")
    actual = {seq: (pin, gzip.decompress(body)) for seq, pin, body in
              db.execute("SELECT * FROM checkpoint")}
    if actual != checkpoints:
        raise ValueError("checkpoint divergence")
    return ledger, pins, runs, stamp, interval


def append(path, args, hook=lambda _: None, expected_prefix=None):
    """Atomic synthetic append; no replacement or pruning."""
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        ledger, pins, runs, stamp, interval = audit(db, expected_prefix)
        intent = args[0]
        if intent.run_id in runs:
            if b4._pack(*args) != runs[intent.run_id]:
                raise ValueError("run conflict")
            db.rollback()
            return "REPLAY", 0
        if len(pins) == MAX_RUNS:
            raise ValueError("capacity")
        code, after, evidence, membership, versions = material(args, ledger, stamp)
        seq = len(pins) + 1
        e, m = zip_bytes(evidence), zip_bytes(membership)
        db.execute("INSERT INTO receipt VALUES (?,?,?,?,?,?)",
                   (seq, intent.run_id, sha(evidence), code, e, m))
        inserted = len(e) + len(m)
        hook("after_receipt")
        for pin, value in versions.items():
            prior = db.execute("SELECT content FROM version WHERE pin=?", (pin,)).fetchone()
            if prior is None:
                db.execute("INSERT INTO version VALUES (?,?)", (pin, value))
                inserted += len(value)
            elif prior[0] != value:
                raise ValueError("version collision")
        hook("after_versions")
        if after.revision != ledger.revision and after.revision % interval == 0:
            body = raw(projection(after))
            compressed = zip_bytes(body)
            db.execute("INSERT INTO checkpoint VALUES (?,?,?)", (seq, sha(body), compressed))
            inserted += len(compressed)
        hook("before_commit")
        db.commit()
        hook("after_commit")
        return code, inserted


def replay_projection(db, checkpoint=False):
    """Benchmark projection only, after full audit in same read transaction."""
    p = projection(new_ledger(DIARY))
    seq = 0
    if checkpoint:
        row = db.execute("SELECT seq,body FROM checkpoint ORDER BY seq DESC LIMIT 1").fetchone()
        if row:
            seq, blob = row
            p = json.loads(gzip.decompress(blob))
    versions = dict(db.execute("SELECT pin,content FROM version"))
    for _, run, code, evidence, membership in db.execute(
            "SELECT seq,run,disposition,evidence,membership FROM receipt WHERE seq>? ORDER BY seq",
            (seq,)):
        if code in QUARANTINE:
            continue
        refs = json.loads(gzip.decompress(membership))["observation"]
        stamp = b4._unpack(gzip.decompress(evidence))[0].observed_at
        values = dict(json.loads(versions[ref]) for ref in refs)
        if p["baseline"]:
            for key, value in sorted(values.items()):
                before = p["state"].get(key)
                if before != value:
                    p["transitions"].append([run, stamp, key,
                                             "added" if before is None else "updated",
                                             before, value])
        p["state"].update(values)
        p["baseline"] = True
        p["revision"] += 1
    return p


def check(path, pins):
    with closing(connect(path)) as db:
        db.execute("BEGIN")
        ledger, _, _, _, _ = audit(db, pins)
        expected = projection(ledger)
        for use in (False, True):
            if replay_projection(db, use) != expected:
                raise ValueError("projection divergence")
        return expected


def benchmark():
    args_list = list(fixture())
    pins = [sha(b4._pack(*a)) for a in args_list]
    results = []
    for interval in (7, 30):
        with tempfile.TemporaryDirectory() as tmp:
            path = create(Path(tmp), interval)
            writes, peak, started = 0, 0, time.perf_counter()
            def hook(phase):
                nonlocal peak
                journal = Path(str(path) + "-journal")
                if phase == "before_commit" and journal.exists():
                    peak = max(peak, journal.stat().st_size)
            for i, args in enumerate(args_list):
                _, size = append(path, args, hook, pins[:i])
                writes += size
            append_seconds = time.perf_counter() - started
            with closing(connect(path)) as db:
                db.execute("BEGIN")
                start = time.perf_counter()
                ledger, _, _, _, _ = audit(db, pins)
                audit_ms = (time.perf_counter() - start) * 1000
                expected = projection(ledger)
                timings = []
                for use in (False, True):
                    samples = []
                    for _ in range(5):
                        start = time.perf_counter()
                        actual = replay_projection(db, use)
                        samples.append((time.perf_counter() - start) * 1000)
                        if actual != expected:
                            raise ValueError("projection parity")
                    timings.append(round(median(samples), 3))
                checkpoint_count, tail = db.execute(
                    "SELECT count(*), ?-coalesce(max(seq),0) FROM checkpoint",
                    (len(pins),)).fetchone()
                # Equivalent length-framed streams, whole gzip vs each frame gzip.
                frames = []
                for evidence, membership in db.execute(
                        "SELECT evidence,membership FROM receipt ORDER BY seq"):
                    for blob in (evidence, membership):
                        data = gzip.decompress(blob)
                        frames.append(len(data).to_bytes(4, "big") + data)
                combined = b"".join(frames)
                whole = zip_bytes(combined)
                segmented = [zip_bytes(frame) for frame in frames]
                if (gzip.decompress(whole) != combined
                        or b"".join(map(gzip.decompress, segmented)) != combined):
                    raise ValueError("compression parity")
                results.append({"interval": interval, "attempts": len(pins),
                                "admitted": ledger.revision, "quarantined": len(pins)-ledger.revision,
                                "cases": len(ledger.state), "transitions": len(ledger.transitions),
                                "checkpoints": checkpoint_count, "tail_attempts": tail,
                                "db_bytes": path.stat().st_size, "inserted_blob_bytes": writes,
                                "peak_observed_journal_bytes": peak,
                                "framed_raw_bytes": len(combined),
                                "whole_gzip_bytes": len(whole),
                                "segment_gzip_bytes": sum(map(len, segmented)),
                                "append_seconds": round(append_seconds, 3),
                                "full_audit_ms": round(audit_ms, 3),
                                "full_projection_ms": timings[0],
                                "checkpoint_projection_ms": timings[1],
                                "projection_sha256": sha(raw(expected))})
    return results


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2, sort_keys=True))
