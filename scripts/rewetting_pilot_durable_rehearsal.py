"""Two-file synthetic journal/checkpoint rehearsal. Never an authority.

The separate local checkpoint models independent custody but is not protected
from a caller who can replace both files. No real approval, trusted time,
network, publisher or execution path. A mismatch is a hold, not a recovery
algorithm. No automatic creation, repair or retry during reservation.
"""
from __future__ import annotations

from contextlib import closing
import os
from pathlib import Path
import sqlite3

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_clock_rehearsal as clock
from scripts import rewetting_pilot_plan_only as base

MAX_ROWS = 128  # bounded fixture, not a production capacity decision
JOURNAL_SQL = """CREATE TABLE rehearsal_journal(
    seq INTEGER PRIMARY KEY,
    request_sha256 TEXT UNIQUE NOT NULL,
    plan_sha256 TEXT UNIQUE NOT NULL,
    run_id TEXT UNIQUE NOT NULL,
    nonce TEXT UNIQUE NOT NULL,
    sample_sha256 TEXT NOT NULL
)"""
CHECKPOINT_SQL = """CREATE TABLE rehearsal_checkpoint(
    id INTEGER PRIMARY KEY CHECK(id=1),
    generation INTEGER NOT NULL,
    journal_sha256 TEXT NOT NULL
)"""


def _require(condition, code):
    approval.require(condition, code)


def _paths(journal, checkpoint):
    journal, checkpoint = Path(journal).absolute(), Path(checkpoint).absolute()
    for path in (journal, checkpoint):
        _require(path.resolve() == path and path.parent.is_dir(), "invalid_fixture_path")
    _require(journal != checkpoint, "shared_fixture_path")
    if journal.exists() and checkpoint.exists():
        _require(not os.path.samefile(journal, checkpoint), "shared_fixture_file")
    return journal, checkpoint


def _connect(path):
    _require(path.is_file() and not path.is_symlink(), "missing_fixture_database")
    db = sqlite3.connect(path.as_uri()+"?mode=rw", uri=True, timeout=5,
                         isolation_level=None)
    try:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA trusted_schema=OFF")
        _require(db.execute("PRAGMA journal_mode").fetchone()[0] == "delete",
                 "unexpected_fixture_journal_mode")
        return db
    except BaseException:
        db.close()
        raise


def _digest(rows):
    return base.sha256(base.canonical_json([list(row) for row in rows]))


def _schema(db, name, sql):
    rows = db.execute("SELECT type,name,sql FROM sqlite_master "
                      "WHERE name NOT LIKE 'sqlite_autoindex_%' ORDER BY name").fetchall()
    _require(rows == [("table", name, sql)], "unexpected_fixture_schema")


def _state(journal, checkpoint):
    _schema(journal, "rehearsal_journal", JOURNAL_SQL)
    _schema(checkpoint, "rehearsal_checkpoint", CHECKPOINT_SQL)
    rows = journal.execute("SELECT seq,request_sha256,plan_sha256,run_id,nonce,sample_sha256 "
                           "FROM rehearsal_journal ORDER BY seq LIMIT ?", (MAX_ROWS+1,)).fetchall()
    _require(len(rows) <= MAX_ROWS, "fixture_capacity_exceeded")
    for pos, row in enumerate(rows, 1):
        _require(type(row[0]) is int and row[0] == pos and
                 all(approval._hex(row[i],64) for i in (1,2,5)) and
                 approval._hex(row[4],32) and type(row[3]) is str and
                 row[3].isascii() and row[3].isdecimal() and
                 0<len(row[3])<=20 and row[3][0]!="0", "invalid_fixture_row")
    head = (len(rows), _digest(rows))
    pins = checkpoint.execute("SELECT id,generation,journal_sha256 "
                              "FROM rehearsal_checkpoint LIMIT 2").fetchall()
    _require(pins == [(1,*head)], "checkpoint_mismatch_hold")
    return rows, head


def initialize_fixture(journal, checkpoint):
    """Explicit fresh synthetic setup ONLY, never called during reserve."""
    journal, checkpoint = _paths(journal, checkpoint)
    _require(not journal.exists() and not checkpoint.exists(), "fixture_already_exists")
    # Exclusive filesystem create; a failed setup leaves files for inspection.
    for path, sql in ((journal,JOURNAL_SQL), (checkpoint,CHECKPOINT_SQL)):
        with path.open("xb"):
            pass
        with closing(_connect(path)) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(sql)
            if path == checkpoint:
                db.execute("INSERT INTO rehearsal_checkpoint VALUES (1,0,?)", (_digest([]),))
            db.execute("COMMIT")


def _fault(phase):
    """Private test seam for injected failure/process exit, not an external input."""


def _observe(journal_path, checkpoint_path):
    with closing(_connect(journal_path)) as journal, closing(_connect(checkpoint_path)) as checkpoint:
        journal.execute("BEGIN IMMEDIATE")
        checkpoint.execute("BEGIN IMMEDIATE")
        _, head = _state(journal, checkpoint)
        return head  # closing ends read-only transactions; no modification


def reserve_fixture(journal_path, checkpoint_path, raw, expected_sha256,
                    plan_raw, plan_expected, census_raw, census_expected, *,
                    decision, activation, window, samples):
    """Rehearse durable local consumption only; compare both domains on restart.

    The synthetic clock checks are hypothetical phase samples, not observations
    of this transaction. Both locks are acquired journal then checkpoint.
    Journal commits first, then checkpoint. Any intermediate crash leaves a
    mismatch and later calls hold; no distributed atomicity is claimed.
    """
    timing = clock.rehearse(raw, expected_sha256, plan_raw, plan_expected,
                            census_raw, census_expected, decision=decision,
                            activation=activation, window=window, samples=samples)
    try:
        journal_path, checkpoint_path = _paths(journal_path, checkpoint_path)
        with closing(_connect(journal_path)) as journal, closing(_connect(checkpoint_path)) as checkpoint:
            journal.execute("BEGIN IMMEDIATE")
            checkpoint.execute("BEGIN IMMEDIATE")
            rows, head = _state(journal, checkpoint)
            _require(len(rows)<MAX_ROWS, "fixture_capacity_exceeded")
            row = (head[0]+1, expected_sha256, plan_expected.plan_sha256,
                   activation.run_id, activation.nonce, timing["sample_sha256"])
            journal.execute("INSERT INTO rehearsal_journal VALUES (?,?,?,?,?,?)", row)
            new_head=(row[0],_digest(rows+[row]))
            _fault("before_journal_commit")
            journal.execute("COMMIT")
            _fault("after_journal_commit")
            result=checkpoint.execute("UPDATE rehearsal_checkpoint SET generation=?, journal_sha256=? "
                                      "WHERE id=1 AND generation=? AND journal_sha256=?",
                                      (*new_head,*head))
            _require(result.rowcount==1, "checkpoint_cas_failed")
            _fault("before_checkpoint_commit")
            checkpoint.execute("COMMIT")
            _fault("after_checkpoint_commit")
        # A concurrent legitimate advanced head can conservatively deny this
        # receipt. Consumption is never retried or undone in that case.
        _require(_observe(journal_path,checkpoint_path)==new_head, "readback_head_changed")
    except (sqlite3.Error, OSError, RuntimeError, approval.ProposalRejected):
        raise approval.ProposalRejected("durable_fixture_hold_or_rejected") from None
    return {
        "schema":"rewetting-durable-reservation-rehearsal-v1",
        "status":"synthetic_consumption_only",
        "generation":new_head[0],
        "journal_sha256":new_head[1],
        "request_sha256":expected_sha256,
        "activation_run_id":activation.run_id,
        "independent_checkpoint_custody_verified":False,
        "authoritative_ledger_verified":False,
        "trusted_clock_verified":False,
        "trusted_owner_approval_verified":False,
        "source_contact_authorized":False,
        "execution_allowed":False,
        "live_enabled":False,
        "publication_allowed":False,
    }
