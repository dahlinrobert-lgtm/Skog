"""D1.4 disposable POSIX synthetic generation switch, not production storage.

Only trusted generated fixture directories; no provider, deletion, or migration.
"""
from contextlib import closing
import errno
import multiprocessing as mp
import os
from pathlib import Path
import re
import sqlite3
import time
import uuid

from scripts import diary_delta_capacity_rehearsal as c
from scripts import diary_delta_storage_rehearsal as d

DB = "synthetic-d14-catalog.sqlite3"
APP = 0x534B4434
MAX_GENERATIONS = 4
MAX_TOTAL = 96 * 1024 * 1024  # inventory admission bound, not filesystem quota
MEM = 512 * 1024 * 1024
FILE = 32 * 1024 * 1024
CPU = 8
WALL = 15
FAULTS = ("partial_build", "after_build", "after_sync", "after_update", "after_commit")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def generation_name(name):
    return name == "delta7" or bool(re.fullmatch(r"delta30-[0-9a-f]{32}", name))


def sync_dir(p):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def sync_file(p):
    with p.open("rb") as f:
        os.fsync(f.fileno())


def inventory(root):
    """Bound known generated paths; no traversal of unrelated or symlink paths."""
    require(root.is_dir() and not root.is_symlink(), "fixture root")
    total = 0
    candidates = 0
    for p in root.iterdir():
        require(not p.is_symlink(), "fixture symlink")
        if p.is_dir():
            require(p.name == "full" or generation_name(p.name), "fixture directory")
            candidates += p.name.startswith("delta30-")
            entries = list(p.iterdir())
            require(len(entries) <= 2 * c.MAX_ATTEMPTS + 1, "file count")
            for f in entries:
                require(f.is_file() and not f.is_symlink()
                        and re.fullmatch(r"(index\.json|(?:seg|cp)-[0-9]{2}\.gz)", f.name),
                        "fixture file")
                require(f.stat().st_size <= FILE, "file size")
                total += f.stat().st_size
        else:
            require(p.is_file() and p.name in ("external-anchor.json", DB, DB + "-journal"),
                    "fixture metadata")
            require(p.stat().st_size <= FILE, "metadata size")
            total += p.stat().st_size
    require(candidates <= MAX_GENERATIONS and total <= MAX_TOTAL, "inventory bound")
    return candidates, total


def sync_archive(path):
    for p in path.iterdir():
        sync_file(p)
    sync_dir(path)
    sync_dir(path.parent)


def audit(path, anchor):
    # All historical checkpoints + every original run + exact file inventory.
    result, _ = c.restore_state(path, anchor)
    c.storage(path, anchor)
    require(d.digest(result) == anchor["final"], "historical audit")
    return d.digest(c.archive_pins(path))


def connect(root):
    path = root / DB
    require(path.is_file() and not path.is_symlink(), "catalog path")
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, isolation_level=None,
                         timeout=2)
    try:
        db.execute("PRAGMA synchronous=EXTRA")
        require(db.execute("PRAGMA application_id").fetchone()[0] == APP
                and db.execute("PRAGMA journal_mode").fetchone()[0] == "delete",
                "catalog format")
        return db
    except BaseException:
        db.close()
        raise


def create_fixture(root, count=32, attempts=32, churn=40):
    """Fresh disposable fixture, external pin returned to caller, before compaction."""
    require(root.is_absolute() and root.is_dir() and not root.is_symlink()
            and not any(root.iterdir()), "fresh fixture directory")
    pin, _, _ = c.build_full(root / "full", root / "external-anchor.json",
                            count, attempts, churn)
    anchor = c.anchor_read(root / "external-anchor.json", pin)
    require(d.digest(c.oracle(c.runs_read(root / "full", anchor))) == anchor["final"],
            "independent original fold")
    c.build_delta(root / "delta7", root / "full", anchor, 7)
    manifest = audit(root / "delta7", anchor)
    full_manifest = audit(root / "full", anchor)
    sync_archive(root / "full")
    sync_archive(root / "delta7")
    sync_file(root / "external-anchor.json")
    sync_dir(root)
    with closing(sqlite3.connect(root / DB)) as db:
        db.executescript(f"""
            PRAGMA application_id={APP};
            PRAGMA journal_mode=DELETE;
            PRAGMA synchronous=EXTRA;
            CREATE TABLE generation(rev INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
                manifest TEXT NOT NULL, anchor TEXT NOT NULL);
            CREATE TABLE active(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                rev INTEGER NOT NULL);
            CREATE TABLE original(manifest TEXT NOT NULL);
        """)
        db.execute("INSERT INTO generation VALUES(0,?,?,?)", ("delta7", manifest, pin))
        db.execute("INSERT INTO active VALUES(1,0)")
        db.execute("INSERT INTO original VALUES(?)", (full_manifest,))
        db.commit()
    sync_file(root / DB)
    sync_dir(root)
    inventory(root)
    return pin


def catalog(db, pin):
    rows = db.execute("SELECT rev,name,manifest,anchor FROM generation ORDER BY rev").fetchall()
    active = db.execute("SELECT singleton,rev FROM active").fetchall()
    original = db.execute("SELECT manifest FROM original").fetchall()
    require(len(rows) in (1, 2) and len(original) == 1
            and active == [(1, len(rows)-1)] and rows[0][1] == "delta7",
            "catalog consistency")
    for i, (rev, name, manifest, apin) in enumerate(rows):
        require(rev == i and generation_name(name) and (i == 0 or name != "delta7")
                and apin == pin and re.fullmatch(r"[0-9a-f]{64}", manifest),
                "catalog row")
    require(bool(re.fullmatch(r"[0-9a-f]{64}", original[0][0])), "original pin")
    return rows, original[0][0]


def verify_catalog(root, db, pin, anchor):
    rows, original = catalog(db, pin)
    require(audit(root / "full", anchor) == original, "preserved full")
    for _, name, manifest, _ in rows:
        require(audit(root / name, anchor) == manifest, "preserved generation")
    return rows


def recover(root, pin):
    """Full audit, not checkpoint-only. Unreferenced candidates remain quarantined."""
    inventory(root)
    anchor = c.anchor_read(root / "external-anchor.json", pin)
    with closing(connect(root)) as db:
        db.execute("BEGIN")
        rows = verify_catalog(root, db, pin, anchor)
        db.execute("COMMIT")
    names = {r[1] for r in rows}
    return {"revision": rows[-1][0], "active": rows[-1][1],
            "projection": anchor["final"], "runs": len(anchor["runs"]),
            "quarantined_candidates": sorted(p.name for p in root.iterdir()
                if p.is_dir() and generation_name(p.name) and p.name not in names),
            "production_allowed": False, "deletion_allowed": False}


def crash(fault, stage):
    if fault == stage:
        os._exit(73)


def publish(root, pin, expected_revision=0, fault=None):
    """Only one 7→30 compaction; CAS under SQLite lock, no destructive recovery."""
    require(type(expected_revision) is int and expected_revision == 0
            and (fault is None or fault in FAULTS), "fixture intent")
    candidates, _ = inventory(root)
    anchor = c.anchor_read(root / "external-anchor.json", pin)
    with closing(connect(root)) as db:
        rows = verify_catalog(root, db, pin, anchor)
        if rows[-1][0] == 1:
            return "REPLAY"
        require(candidates < MAX_GENERATIONS, "candidate limit")
        before = rows
        name = "delta30-" + uuid.uuid4().hex
        target = root / name
        if fault == "partial_build":
            # Artificial interrupted segment, never an admitted archive.
            target.mkdir()
            c.write_new(target / "seg-00.gz", b"\x1f\x8b")
            crash(fault, "partial_build")
        c.build_delta(target, root / "delta7", anchor, 30)
        crash(fault, "after_build")
        manifest = audit(target, anchor)
        sync_archive(target)
        crash(fault, "after_sync")
        inventory(root)
        db.execute("BEGIN IMMEDIATE")
        current = verify_catalog(root, db, pin, anchor)
        if current != before:
            db.execute("ROLLBACK")
            return "STALE"
        require(audit(target, anchor) == manifest, "candidate changed")
        db.execute("INSERT INTO generation VALUES(1,?,?,?)", (name, manifest, pin))
        changed = db.execute("UPDATE active SET rev=1 WHERE singleton=1 AND rev=?",
                             (expected_revision,)).rowcount
        require(changed == 1, "CAS")
        crash(fault, "after_update")
        db.execute("COMMIT")
        crash(fault, "after_commit")
        return "PUBLISHED"


def limits(cpu=CPU, memory=MEM, file=FILE):
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
    resource.setrlimit(resource.RLIMIT_FSIZE, (file, file))
    return [(resource.getrlimit(x)) for x in
            (resource.RLIMIT_AS, resource.RLIMIT_CPU, resource.RLIMIT_FSIZE)]


def worker(conn, root, pin, fault, probe, operation):
    try:
        applied = limits(cpu=1 if probe == "cpu" else CPU,
                         file=1024 if probe == "file" else FILE)
        if probe == "memory":
            bytearray(MEM * 2)
        elif probe == "file":
            with (root / "limit-probe").open("xb", buffering=0) as f:
                f.write(b"x" * 2048)
                f.write(b"x")
        elif probe == "cpu":
            while True:
                pass
        elif probe == "wall":
            time.sleep(20)
        elif probe is not None:
            raise ValueError("unknown probe")
        else:
            result = (recover(root, pin) if operation == "recover"
                      else publish(root, pin, fault=fault))
            conn.send((result, applied))
            return
        conn.send(("PROBE_UNEXPECTED", applied))
    except MemoryError:
        conn.send(("MEMORY_LIMIT" if probe == "memory" else "HOLD", None))
    except OSError as exc:
        conn.send(("FILE_LIMIT" if probe == "file" and exc.errno == errno.EFBIG
                   else "HOLD", None))
    except (ValueError, sqlite3.Error):
        conn.send(("HOLD", None))
    finally:
        conn.close()


def supervised(root, pin, fault=None, probe=None, wall=WALL, operation="publish"):
    """One spawned process with hard OS per-process limits and parent deadline."""
    require(os.name == "posix" and 0 < wall <= WALL, "POSIX bounded rehearsal only")
    require(operation in ("publish", "recover") and
            (operation == "publish" or (fault is None and probe is None)), "operation")
    ctx = mp.get_context("spawn")
    receiving, sending = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=worker, args=(sending, root, pin, fault, probe, operation))
    proc.start()
    sending.close()
    try:
        proc.join(wall)
        if proc.is_alive():
            proc.kill()
            proc.join()
            return ("DEADLINE_HOLD", proc.exitcode, None)
        if receiving.poll():
            try:
                status, applied = receiving.recv()
                return (status, proc.exitcode, applied)
            except EOFError:
                pass
        return ("EXIT_HOLD", proc.exitcode, None)
    finally:
        receiving.close()
        proc.close()
