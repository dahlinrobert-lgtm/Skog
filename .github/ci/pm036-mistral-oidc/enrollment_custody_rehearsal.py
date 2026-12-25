"""Local synthetic-only SQLite attempt custody rehearsal.

Not a live enrollment adapter. A single fixture store is not a trusted ledger.
Only use an isolated disposable test directory; no credentials or provider I/O.
"""
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from enrollment_admission_rehearsal import PINS, FLAGS, rehearse

ATTEMPT = PINS["attempt_id"]
SCHEMA_VERSION = 1
# Exact fixture intent, including its artificial time window.
FIXTURE = dict(PINS, **dict.fromkeys(FLAGS, True),
               approval_start=1000, approval_end=1120,
               proof_start=1020, proof_end=1080)


@dataclass(frozen=True)
class Receipt:
    reason: str
    state: str
    synthetic_commit_observed: bool = False
    disposition: str = "HOLD"
    enrollment_allowed: bool = False
    token_request_allowed: bool = False
    api_allowed: bool = False
    spend_allowed: bool = False
    provider_verified: bool = False
    production_custody_verified: bool = False


def _open(path):
    # Existing-only: missing state is unknown, never silently reset.
    conn = sqlite3.connect(Path(path).absolute().as_uri() + "?mode=rw",
                           uri=True, timeout=2, isolation_level=None)
    try:
        # Fixed local SQLite rollback-journal rehearsal, no WAL or remote store.
        if conn.execute("PRAGMA journal_mode").fetchone() != ("delete",):
            raise sqlite3.DatabaseError("unexpected journal")
        conn.execute("PRAGMA synchronous=FULL")
        return conn
    except BaseException:
        conn.close()
        raise


def initialize(path):
    """Explicit one-time initialization of a new, disposable fixture."""
    conn = None
    try:
        # Exclusive create; even a partial initialization is not reset.
        with Path(path).open("xb"):
            pass
        conn = _open(path)
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("""CREATE TABLE custody (
            singleton INTEGER PRIMARY KEY CHECK(singleton=1),
            version INTEGER NOT NULL CHECK(version=1),
            attempt TEXT NOT NULL CHECK(attempt='mock-attempt-01'),
            state TEXT NOT NULL CHECK(state IN ('unused','spent'))
        )""")
        conn.execute("INSERT INTO custody VALUES (1, ?, ?, 'unused')",
                     (SCHEMA_VERSION, ATTEMPT))
        conn.commit()
        return Receipt("fixture_initialized", "unused")
    except (OSError, sqlite3.Error):
        return Receipt("custody_unknown", "unknown")
    finally:
        if conn is not None:
            conn.close()


def _state(conn):
    if conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
        raise sqlite3.DatabaseError("integrity check failed")
    rows = conn.execute("SELECT singleton, version, attempt, state FROM custody").fetchall()
    if len(rows) != 1 or rows[0][:3] != (1, SCHEMA_VERSION, ATTEMPT):
        raise sqlite3.DatabaseError("fixture identity mismatch")
    state = rows[0][3]
    if state not in ("unused", "spent"):
        raise sqlite3.DatabaseError("state mismatch")
    return state


def inspect(path):
    """A spent row proves neither delivery nor external completion."""
    conn = None
    try:
        conn = _open(path)
        conn.execute("BEGIN")
        state = _state(conn)
        return Receipt("spent_outcome_unknown" if state == "spent"
                       else "unused_fixture_observed", state)
    except (OSError, sqlite3.Error):
        return Receipt("custody_unknown", "unknown")
    finally:
        if conn is not None:
            conn.close()


def consume(path, packet, *, now, stop=False):
    """Atomically consume exactly the fixture attempt before any hypothetical handoff."""
    conn = None
    if stop is not False:
        return Receipt("stop", "unknown")
    # Validate via the preceding strict rehearsal before exact fixture equality.
    admission = rehearse(packet, now=now, custody="unused")
    if admission.reason != "synthetic_consumption_only" or packet != FIXTURE:
        return Receipt("fixture_rejected", "unknown")
    try:
        conn = _open(path)
        conn.execute("BEGIN IMMEDIATE")
        if _state(conn) != "unused":
            return Receipt("spent_outcome_unknown", "spent")
        cursor = conn.execute("""UPDATE custody SET state='spent'
            WHERE singleton=1 AND version=? AND attempt=? AND state='unused'""",
                              (SCHEMA_VERSION, ATTEMPT))
        if cursor.rowcount != 1:
            return Receipt("custody_unknown", "unknown")
        conn.commit()
        # This sanitized receipt attests only a locally observed SQLite commit.
        return Receipt("synthetic_commit_observed", "spent", True)
    except (OSError, sqlite3.Error):
        # A failed/ambiguous commit or lock is never an authorization to retry.
        return Receipt("custody_unknown", "unknown")
    finally:
        if conn is not None:
            conn.close()
