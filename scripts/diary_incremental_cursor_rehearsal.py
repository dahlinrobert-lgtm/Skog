"""D2.2b: disposable, synthetic-only scoped cursor/receipt transaction.
No provider, production data, real times, collector or release integration.
"""
from contextlib import closing
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3

from scripts.nature_snapshot_continuity_rehearsal import Intent, new_ledger
from scripts.nature_snapshot_coverage_rehearsal import (
    DIARY, Plan, Unit, Page, assess, plan_bytes,
)
from scripts.nature_snapshot_admission_rehearsal import _pack, _unpack

NAME = "synthetic-diary-incremental.sqlite3"
APP_ID = 0x534B4F4A
MAX_RUNS = 32
MAX_ROWS = 128
MAX_PAGES = 16
MAX_RAW = 65536
MAX_RECEIPT = 2 * 1024 * 1024
MAX_JOURNAL = 16 * 1024 * 1024
MAX_DB = 32 * 1024 * 1024
OVERLAP = 2  # invented integer ticks, not a recommended real overlap
TOKEN = re.compile(r"synthetic-[a-z0-9]{1,16}")
CASE = re.compile(r"synthetic-c[a-z0-9]{1,12}")
HEX = re.compile(r"[0-9a-f]{64}")
PLAN_FIELDS = {"scope", "run", "observed", "seq", "revision", "kind", "clock",
               "lower", "upper", "snapshot", "slots"}
PAGE_FIELDS = {"plan", "snapshot", "index", "ok", "terminal", "rows"}


class Hold(ValueError):
    """Invalid or inconsistent fixture; no state mutation."""


def raw(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def parse(b, limit=MAX_RAW):
    require(type(b) is bytes and 0 < len(b) <= limit, "byte bound")
    try:
        # Exact canonical comparison rejects duplicate keys, alternate encoding,
        # whitespace and noncanonical numeric forms, rather than normalizing them.
        d = json.loads(b)
        require(raw(d) == b, "noncanonical bytes")
        return d
    except (ValueError, TypeError, RecursionError, OverflowError) as e:
        raise Hold("invalid canonical JSON") from e


def number(x, low=0, high=10000):
    return type(x) is int and low <= x <= high


def token(x, pattern=TOKEN):
    return type(x) is str and pattern.fullmatch(x) is not None


def scope_valid(s):
    return (type(s) is dict and set(s) == {"source", "county", "query", "mode", "contract"}
            and s["source"] == DIARY and token(s["county"]) and token(s["query"])
            and s["mode"] in ("registration", "modified") and s["contract"] == "synthetic-v1")


def row_key(r):
    require(type(r) is dict and set(r) == {"case", "version", "registration", "modified", "value"}
            and token(r["case"], CASE) and number(r["version"], 1, 999)
            and number(r["registration"]) and number(r["modified"])
            and token(r["value"]), "row shape")
    # Injective for the constrained case/version token (case has no '-').
    return r["case"] + "-v" + str(r["version"])


def axis_key(r, mode):
    return (r[mode], r["case"], r["version"])


def compact_row(r):
    # B3's bounded token vocabulary cannot encode entire rows. Exact original
    # bytes and full SHA-256 are checked against the outer manifest separately.
    return {"id": row_key(r), "value": "synthetic-" + sha(raw(r))[:40]}


def initial(scope):
    return {"scope": scope, "seq": 0, "revision": 0, "registration_cursor": None,
            "modification_cursor": None, "reconciled_fence": None,
            "versions": {}, "latest": {}, "candidates": [],
            "coverage_claim": "synthetic_window_only", "release": False}


def plan_check(p, state):
    require(type(p) is dict and set(p) == PLAN_FIELDS and scope_valid(p["scope"])
            and p["scope"] == state["scope"] and token(p["run"]) and token(p["snapshot"])
            and number(p["seq"], 0, MAX_RUNS) and number(p["revision"], 0, MAX_RUNS)
            and p["seq"] == state["seq"] and p["revision"] == state["revision"],
            "scope or stale revision")
    require(type(p["observed"]) is str and
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", p["observed"]),
            "observed time")
    try:
        datetime.strptime(p["observed"], "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as e:
        raise Hold("observed calendar") from e
    mode = p["scope"]["mode"]
    require(p["clock"] == "synthetic-integer-tick-v1", "unknown clock/precision")
    require(number(p["lower"]) and number(p["upper"], 1) and p["lower"] < p["upper"],
            "invalid half-open fence")
    cursor = state["registration_cursor" if mode == "registration" else "modification_cursor"]
    kind = p["kind"]
    if cursor is None:
        require(kind == "baseline" and p["lower"] == 0, "baseline required")
    elif kind == "window":
        require(p["lower"] == max(0, cursor - OVERLAP) and p["upper"] > cursor,
                "gap, overlap or nonadvancing window")
    elif kind == "reconcile":
        require(p["lower"] == 0 and p["upper"] == cursor, "independent reconcile fence")
    else:
        raise Hold("unexpected baseline or kind")
    slots = p["slots"]
    require(type(slots) is list and 1 <= len(slots) <= MAX_PAGES
            and all(type(s) is list for s in slots), "slot shape")
    pins = [h for slot in slots for h in slot]
    require(len(pins) <= MAX_ROWS and (all(slots) or slots == [[]])
            and all(token(h, HEX) for h in pins) and len(set(pins)) == len(pins),
            "slot count or pins")


def evidence(state, ledger, plan_raw, pin, page_raws):
    require(type(plan_raw) is bytes and 0 < len(plan_raw) <= MAX_RAW
            and token(pin, HEX) and sha(plan_raw) == pin, "outer plan pin")
    p = parse(plan_raw)
    plan_check(p, state)
    require(type(page_raws) is tuple and len(page_raws) <= MAX_PAGES, "page limit")
    slots = p["slots"]
    mode = p["scope"]["mode"]
    actual = {}
    received = {}
    for body in page_raws:
        page = parse(body)
        require(type(page) is dict and set(page) == PAGE_FIELDS and page["plan"] == pin
                and page["snapshot"] == p["snapshot"] and number(page["index"], 1, len(slots))
                and type(page["ok"]) is bool and type(page["terminal"]) is bool
                and type(page["rows"]) is list and len(page["rows"]) <= MAX_ROWS,
                "page identity or snapshot")
        index = page["index"]
        require(index not in received, "duplicate page")
        rows = page["rows"]
        if page["ok"]:
            # The fixture producer pins exact ordered row hashes BEFORE admission.
            # Same counts with substituted rows cannot pass this assertion.
            require(page["terminal"] == (index == len(slots))
                    and [sha(raw(r)) for r in rows] == slots[index - 1],
                    "ordered page manifest mismatch")
            for r in rows:
                key = row_key(r)
                require(key not in actual and p["lower"] <= r[mode] < p["upper"],
                        "duplicate version or outside fence")
                require(key not in state["versions"] or state["versions"][key] == r,
                        "conflicting immutable version")
                actual[key] = r
        else:
            require(not rows and not page["terminal"], "failed page claims results")
        received[index] = page
    ordered = [axis_key(r, mode) for i in sorted(received)
               for r in received[i]["rows"]]
    require(ordered == sorted(ordered) and len(ordered) == len(set(ordered)), "unstable order")
    total = sum(map(len, slots))
    complete = len(received) == len(slots) and all(x["ok"] for x in received.values())
    plan = Plan(DIARY, p["run"], p["observed"], p["revision"],
                (p["scope"]["county"],), (p["scope"]["query"],),
                (Unit(p["scope"]["county"], p["scope"]["query"], len(slots), total),), total)
    bpin = sha(plan_bytes(plan))
    obs = raw({"schema": 1, "source": DIARY, "run_id": p["run"],
               "observed_at": p["observed"], "complete": complete,
               "expected_count": total, "records": [compact_row(actual[k]) for k in sorted(actual)]})
    intent = Intent(DIARY, p["run"], p["observed"], sha(obs), p["revision"])
    pages = []
    for i, page in sorted(received.items()):
        blob = raw({"schema": 1, "source": DIARY, "run_id": p["run"],
                    "observed_at": p["observed"], "plan_sha256": bpin,
                    "observation_sha256": intent.sha256, "county": p["scope"]["county"],
                    "query": p["scope"]["query"], "page": i, "pages": len(slots),
                    "total": total, "request_ok": page["ok"], "terminal": page["terminal"],
                    "records": [compact_row(r) for r in page["rows"]]})
        pages.append(Page(sha(blob), blob))
    args = (intent, obs, plan, bpin, tuple(pages))
    result = assess(ledger, *args)
    require(result.code in ("COMPLETE_SYNTHETIC", "QUARANTINE_COVERAGE", "QUARANTINE_COUNTS"),
            "B3 rejected evidence")
    require(complete == (result.code == "COMPLETE_SYNTHETIC"), "coverage disagreement")
    packed = _pack(*args)
    require(_pack(*_unpack(packed)) == packed, "B4 codec mismatch")
    # B ledger tracks observation of version IDs, NOT business-case transitions.
    # Business projection below derives candidates only for a newer observed version.
    new = json.loads(raw(state))
    new["seq"] += 1
    if complete:
        require(result.decision.code in ("BASELINE", "OBSERVED"), "B3 disposition")
        new["revision"] += 1
        new["versions"].update(actual)
        for r in sorted(actual.values(), key=lambda r: (r["case"], r["version"])):
            case = r["case"]
            old = new["latest"].get(case)
            if old is None or r["version"] > old["version"]:
                new["latest"][case] = r
        if p["kind"] != "baseline":
            for case, r in sorted(new["latest"].items()):
                old = state["latest"].get(case)
                if old != r:
                    new["candidates"].append({"run": p["run"], "case": case,
                                              "before": None if old is None else old["version"],
                                              "after": r["version"], "notification": False})
        if p["kind"] == "reconcile":
            new["reconciled_fence"] = p["upper"]
        else:
            field = "registration_cursor" if mode == "registration" else "modification_cursor"
            new[field] = p["upper"]
        ledger = result.decision.ledger
        code = p["kind"].upper()
    else:
        code = result.code
    body = raw({"plan": plan_raw.hex(), "pin": pin,
                # Arrival ordering is not semantic; exact bytes for each page are.
                "pages": [b.hex() for b in sorted(page_raws)], "b4": packed.hex()})
    require(len(body) <= MAX_RECEIPT, "receipt limit")
    return code, new, ledger, body


def connect(path):
    path = Path(path)
    require(path.is_absolute() and path.name == NAME and not path.is_symlink()
            and not path.parent.is_symlink() and path.is_file()
            and path.stat().st_size <= MAX_DB, "fixture path")
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, isolation_level=None, timeout=5)
    try:
        require(db.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
                and db.execute("PRAGMA application_id").fetchone()[0] == APP_ID
                and db.execute("PRAGMA user_version").fetchone()[0] == 1, "fixture format")
        db.execute("PRAGMA synchronous=FULL")
        return db
    except BaseException:
        db.close()
        raise


def create(directory, scope):
    directory = Path(directory)
    require(directory.is_absolute() and directory.is_dir() and not directory.is_symlink()
            and scope_valid(scope), "trusted fixture directory/scope")
    path = directory / NAME
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")
        db.executescript(f"""
        PRAGMA application_id={APP_ID};
        PRAGMA user_version=1;
        BEGIN IMMEDIATE;
        CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1), scope BLOB NOT NULL,
            seq INTEGER NOT NULL, revision INTEGER NOT NULL, projection BLOB NOT NULL);
        CREATE TABLE receipts (seq INTEGER PRIMARY KEY, run TEXT UNIQUE NOT NULL,
            stamp TEXT NOT NULL, code TEXT NOT NULL, pin TEXT NOT NULL, body BLOB NOT NULL);
        """)
        db.execute("INSERT INTO meta VALUES (1, ?, 0, 0, ?)", (raw(scope), raw(initial(scope))))
        db.commit()
    return path


def audit(db, expected_prefix=None):
    meta = db.execute("SELECT scope,seq,revision,projection FROM meta WHERE id=1").fetchone()
    require(meta is not None, "missing meta")
    scope = parse(meta[0])
    require(scope_valid(scope), "scope")
    state, ledger = initial(scope), new_ledger(DIARY)
    counts = db.execute("SELECT count(*),coalesce(sum(length(body)),0),"
                        "coalesce(max(length(body)),0) FROM receipts").fetchone()
    require(counts[0] <= MAX_RUNS and counts[1] <= MAX_JOURNAL and counts[2] <= MAX_RECEIPT,
            "journal bounds")
    pins, seen, last = [], {}, ""
    for seq, run, stamp, code, pin, body in db.execute(
            "SELECT seq,run,stamp,code,pin,body FROM receipts ORDER BY seq"):
        require(seq == state["seq"] + 1 and stamp > last and run not in seen
                and sha(body) == pin, "journal identity")
        r = parse(body, MAX_RECEIPT)
        require(type(r) is dict and set(r) == {"plan", "pin", "pages", "b4"}, "receipt shape")
        plan_raw = bytes.fromhex(r["plan"])
        page_raws = tuple(bytes.fromhex(x) for x in r["pages"])
        p = parse(plan_raw)
        require(p["run"] == run and p["observed"] == stamp, "receipt run")
        decision, state, ledger, rebuilt = evidence(state, ledger, plan_raw, r["pin"], page_raws)
        require(decision == code and rebuilt == body, "receipt replay mismatch")
        pins.append(pin)
        seen[run] = (plan_raw, r["pin"], tuple(sorted(page_raws)))
        last = stamp
    require(meta[1] == state["seq"] and meta[2] == state["revision"] and meta[3] == raw(state),
            "divergent materialization")
    if expected_prefix is not None:
        require(tuple(pins) == tuple(expected_prefix), "independent journal prefix mismatch")
    return state, ledger, seen, last, tuple(pins)


def check(path, expected_prefix=None):
    with closing(connect(path)) as db:
        db.execute("BEGIN")
        state, _, _, _, pins = audit(db, expected_prefix)
        db.commit()
        return state, pins


def append(path, plan_raw, pin, page_raws, hook=lambda _: None, expected_prefix=None):
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            state, ledger, seen, last, pins = audit(db, expected_prefix)
            p = parse(plan_raw)
            require(type(p) is dict and set(p) == PLAN_FIELDS and token(p["run"]), "plan")
            require(type(page_raws) is tuple and len(page_raws) <= MAX_PAGES
                    and all(type(b) is bytes and 0 < len(b) <= MAX_RAW for b in page_raws), "pages")
            if p["run"] in seen:
                require(seen[p["run"]] == (plan_raw, pin, tuple(sorted(page_raws))), "run conflict")
                db.commit()
                return "REPLAY", None
            require(type(p["observed"]) is str and p["observed"] > last, "late observation")
            require(state["seq"] < MAX_RUNS, "run capacity")
            code, new, _, body = evidence(state, ledger, plan_raw, pin, page_raws)
            require(db.execute("SELECT coalesce(sum(length(body)),0) FROM receipts").fetchone()[0]
                    + len(body) <= MAX_JOURNAL, "journal capacity")
            receipt_pin = sha(body)
            db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?)",
                       (new["seq"], p["run"], p["observed"], code, receipt_pin, body))
            hook("after_receipt")
            n = db.execute("UPDATE meta SET seq=?,revision=?,projection=? "
                           "WHERE id=1 AND seq=? AND revision=?",
                           (new["seq"], new["revision"], raw(new), state["seq"], state["revision"])).rowcount
            require(n == 1, "CAS failed")
            hook("before_commit")
            db.commit()
            hook("after_commit")
            return code, receipt_pin
        except BaseException:
            if db.in_transaction:
                db.rollback()
            raise
