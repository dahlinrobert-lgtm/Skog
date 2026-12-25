"""Offline local receipt journal, not a production or authenticated ledger.

An independently retained tail anchor is required for every operation.
Prepare intent before any external write; finalize only with independently
authenticated pins and successful local archive receipt validation.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3

from .samrad_archive_custody import identity, valid_path
from .samrad_archive_receipt import (
    PINS, RECEIPT_FIELDS, SOURCE, canonical, decode, digest, qualify_receipt,
    require, sha, utc,
)

MAX_EVENTS = 8192
MAX_EVENT = 1024 * 1024


def genesis(seed, scope_hash):
    return sha(canonical({"schema": 1, "seed": identity(seed), "scope_hash": digest(scope_hash)}))


@contextmanager
def connection(path):
    # Existing file only. Missing ledger must not silently bootstrap.
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=rw", uri=True, timeout=1)
    try:
        db.execute("PRAGMA synchronous=FULL")
        require(db.execute("PRAGMA journal_mode").fetchone()[0] == "delete", "unexpected journal mode")
        yield db
    finally:
        db.close()


def initialize(path, seed, scope_hash):
    """Explicit local bootstrap only. Never replaces an existing path."""
    root = genesis(seed, scope_hash)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    with connection(path) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE metadata (seed TEXT NOT NULL, scope TEXT NOT NULL, root TEXT NOT NULL)")
            db.execute("INSERT INTO metadata VALUES (?,?,?)", (seed, scope_hash, root))
            db.execute("CREATE TABLE events (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL,"
                       " payload BLOB NOT NULL, prev TEXT NOT NULL, digest TEXT NOT NULL UNIQUE)")
    return root


def event_digest(seq, kind, payload, previous):
    return sha(canonical({"seq": seq, "kind": kind, "payload_sha256": sha(payload), "prev": previous}))


def validate_intent(pins, state, seed, scope):
    require(isinstance(pins, dict) and set(pins) == PINS, "invalid intent fields")
    for key in ("seed", "parent", "commit", "readback_head", "source_commit"):
        identity(pins[key])
    for key in ("scope_hash", "manifest_sha256", "snapshot_sha256"):
        digest(pins[key])
    path = valid_path(pins["path"])
    checked = utc(pins["checked_at"])
    require(path.endswith(checked.strftime("samrad_%Y%m%dT%H%M%SZ.json.gz")), "intent timestamp mismatch")
    require(pins["seed"] == seed and pins["scope_hash"] == scope
            and pins["parent"] == state["head"] and pins["commit"] != pins["parent"]
            and pins["readback_head"] == pins["commit"], "intent scope or head mismatch")
    previous = state["receipt"]
    require(pins["previous_receipt_sha256"] == (sha(previous) if previous else None),
            "intent receipt anchor mismatch")
    if previous:
        old = decode(previous)
        require(utc(old["checked_at"]) < checked and old["path"] < path, "intent replay or out of order")


def validate_completion(payload, pending):
    require(isinstance(payload, bytes) and len(payload) <= MAX_EVENT, "invalid receipt bytes")
    value = decode(payload)
    require(canonical(value) == payload and set(value) == RECEIPT_FIELDS
            and all(value[k] == pending[k] for k in PINS)
            and value["schema_version"] == 1 and value["status"] == "qualified_offline_only"
            and value["source_id"] == SOURCE and value["source_total_reconciled"] is False
            and type(value["bytes"]) is int and value["bytes"] > 0, "receipt does not bind intent")
    identity(value["blob"])


def replay(db, seed, scope, expected_tail):
    """Bounded full local replay; independently retained anchor detects rollback."""
    root = genesis(seed, scope)
    require(db.execute("SELECT seed,scope,root FROM metadata LIMIT 2").fetchall() == [(seed, scope, root)],
            "ledger metadata mismatch")
    digest(expected_tail)
    count, largest = db.execute("SELECT count(*),coalesce(max(length(payload)),0) FROM events").fetchone()
    require(count <= MAX_EVENTS and largest <= MAX_EVENT, "ledger replay bound")
    state = {"tail": root, "head": seed, "receipt": None, "pending": None, "seq": 0}
    for seq, kind, payload, prev, tag in db.execute("SELECT seq,kind,payload,prev,digest FROM events ORDER BY seq"):
        require(seq == state["seq"] + 1 and prev == state["tail"]
                and isinstance(payload, bytes) and tag == event_digest(seq, kind, payload, prev),
                "ledger chain mismatch")
        if kind == "intent":
            require(state["pending"] is None, "unresolved prior intent")
            value = decode(payload)
            require(canonical(value) == payload, "noncanonical intent")
            validate_intent(value, state, seed, scope)
            state["pending"] = value
        elif kind == "receipt":
            require(state["pending"] is not None, "receipt without intent")
            validate_completion(payload, state["pending"])
            state["head"] = state["pending"]["commit"]
            state["receipt"] = payload
            state["pending"] = None
        else:
            raise ValueError("unexpected ledger event")
        state["seq"], state["tail"] = seq, tag
    require(state["tail"] == expected_tail, "external anchor mismatch")
    return state


def append(db, state, kind, payload):
    require(state["seq"] < MAX_EVENTS and len(payload) <= MAX_EVENT, "ledger append bound")
    seq = state["seq"] + 1
    tag = event_digest(seq, kind, payload, state["tail"])
    db.execute("INSERT INTO events VALUES (?,?,?,?,?)", (seq, kind, payload, state["tail"], tag))
    return tag


def stage_intent(path, seed, scope, expected_tail, pins):
    """Atomically persist one pending intent; returns anchor for independent retention."""
    with connection(path) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            state = replay(db, seed, scope, expected_tail)
            require(state["pending"] is None, "unresolved prior intent")
            validate_intent(pins, state, seed, scope)
            return append(db, state, "intent", canonical(pins))


def finish(path, seed, scope, expected_tail, pins, source_repo, reader_repo):
    """No receipt write without successful qualified independent-reader replay."""
    with connection(path) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            state = replay(db, seed, scope, expected_tail)
            require(state["pending"] is not None and pins == state["pending"], "pending intent mismatch")
            receipt = qualify_receipt(source_repo, reader_repo, pins, state["receipt"])
            validate_completion(receipt, state["pending"])
            tag = append(db, state, "receipt", receipt)
            return {"tail": tag, "receipt": receipt, "status": "local_receipt_recorded_only"}


def recovery_status(path, seed, scope, expected_tail, observed_head):
    """Read-only classification; observed head must be independently authenticated."""
    identity(observed_head)
    with connection(path) as db:
        db.execute("BEGIN")
        state = replay(db, seed, scope, expected_tail)
        pending = state["pending"]
        if pending is None:
            status = "settled_local_only" if observed_head == state["head"] else "hold_head_diverged"
        elif observed_head == state["head"]:
            status = "pending_not_published_hold"
        elif observed_head == pending["commit"]:
            status = "pending_readback_required_hold"
        else:
            status = "hold_head_diverged"
        return {"status": status, "tail": state["tail"], "head": state["head"],
                "pending_commit": pending["commit"] if pending else None,
                "publication_authorized": False}
