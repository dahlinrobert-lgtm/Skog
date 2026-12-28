"""One-target local SQLite metadata rehearsal, never production authority.

Private disposable fixture directory assumed; caller retains independent
expected Fence. No raw bytes, file restoration or external publication.
"""
from dataclasses import asdict
import json
from pathlib import Path
import sqlite3

from scripts import shared_privacy_lifecycle_rehearsal as lifecycle

p01 = lifecycle.p01
SCHEMA = "privacy-synthetic-head-v1"


class Hold(ValueError):
    """No mutation or admission allowed."""


def _confirm(confirm):
    if confirm is not True:
        raise Hold("synthetic confirmation required")


def _encode(policy, inherited, state, as_of):
    try:
        lifecycle._current(policy, inherited, state, state, as_of)
    except p01._Reject as err:
        raise Hold(str(err)) from err
    return json.dumps(asdict(state), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _connect(path):
    if type(path) is not type(Path()):
        raise Hold("fixture Path required")
    conn = sqlite3.connect(path.absolute().as_uri() + "?mode=rw", uri=True,
                           timeout=2, isolation_level=None)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA synchronous=FULL")
        if (conn.execute("PRAGMA journal_mode").fetchone()[0] != "delete"
                or conn.execute("PRAGMA synchronous").fetchone()[0] != 2):
            raise Hold("fixture journal mode")
        return conn
    except BaseException:
        conn.close()
        raise


def _commit(conn):
    # Private fault-test seam: no runtime hooks or external publication.
    conn.commit()


def initialize(path, policy, inherited, initial, as_of, *, confirm_synthetic):
    _confirm(confirm_synthetic)
    encoded = _encode(policy, inherited, initial, as_of)
    if initial.generation != 1 or initial.status != "active":
        raise Hold("fixture genesis required")
    if type(path) is not type(Path()):
        raise Hold("fixture Path required")
    with path.open("xb"):
        pass
    conn = _connect(path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE head (id INTEGER PRIMARY KEY CHECK(id=1), "
                     "schema_id TEXT NOT NULL, state BLOB NOT NULL)")
        conn.execute("CREATE TABLE markers (lane TEXT PRIMARY KEY, generation INTEGER NOT NULL, "
                     "digest TEXT NOT NULL)")
        conn.execute("INSERT INTO head VALUES (1, ?, ?)", (SCHEMA, encoded))
        _commit(conn)
    finally:
        conn.close()


def _load(conn, expected, encoded):
    # Never promote observed DB bytes to trusted expected head. Bounds before
    # comparing bytes and before reading marker digests.
    rows = conn.execute("SELECT id, schema_id, length(state) FROM head LIMIT 2").fetchall()
    if rows != [(1, SCHEMA, len(encoded))]:
        raise Hold("head mismatch")
    if conn.execute("SELECT state FROM head WHERE id=1").fetchone() != (encoded,):
        raise Hold("head mismatch")
    sizes = conn.execute("SELECT length(lane), length(digest) FROM markers LIMIT 7").fetchall()
    if len(sizes) > len(lifecycle.LANES) or any(
            type(n) is not int or not 1 <= n <= 10 or d != 64 for n, d in sizes):
        raise Hold("marker bounds")
    markers = conn.execute("SELECT lane, generation, digest FROM markers ORDER BY lane LIMIT 7").fetchall()
    current = dict(expected.lane_digests)
    if len({lane for lane, _, _ in markers}) != len(markers) or any(
            type(lane) is not str or lane not in current or type(gen) is not int
            or gen != expected.generation or digest != current[lane]
            for lane, gen, digest in markers):
        raise Hold("marker mismatch")
    return markers


def _transaction(path, policy, inherited, expected, as_of, confirmed, operation):
    _confirm(confirmed)
    encoded = _encode(policy, inherited, expected, as_of)
    conn = _connect(path)
    try:
        # All cooperating writers/admissions use this reservation and check
        # inside it. Failed writes/commits must not be retried automatically.
        conn.execute("BEGIN IMMEDIATE")
        markers = _load(conn, expected, encoded)
        result = operation(conn, encoded, markers)
        _commit(conn)
        return result
    finally:
        conn.close()


def advance(path, policy, inherited, expected, expected_action, candidate, as_of,
            *, confirm_synthetic):
    def operation(conn, encoded, markers):
        outcome = lifecycle.propose(policy, inherited, expected, expected,
                                    expected_action, candidate, as_of)
        if outcome.state is None:
            raise Hold(outcome.gate.reason)
        updated = _encode(policy, inherited, outcome.state, as_of)
        changed = conn.execute("UPDATE head SET state=? WHERE id=1 AND schema_id=? AND state=?",
                               (updated, SCHEMA, encoded))
        if changed.rowcount != 1:
            raise Hold("compare and swap failed")
        # Markers are invented admissions, not data. Clear ALL in same txn.
        conn.execute("DELETE FROM markers")
        return outcome
    return _transaction(path, policy, inherited, expected, as_of, confirm_synthetic, operation)


def admit(path, policy, inherited, expected, candidate, as_of, *, confirm_synthetic):
    """Commit a current synthetic marker only, never restore/publish bytes."""
    def operation(conn, encoded, markers):
        outcome = lifecycle.check_copy(policy, inherited, expected, expected, candidate, as_of)
        if not outcome.fixture_copy_consistent:
            raise Hold(outcome.gate.reason)
        row = (candidate.lane, candidate.generation, candidate.digest)
        if row not in markers:
            conn.execute("INSERT INTO markers VALUES (?, ?, ?)", row)
        return outcome
    return _transaction(path, policy, inherited, expected, as_of, confirm_synthetic, operation)


def admitted_lanes(path, policy, inherited, expected, as_of, *, confirm_synthetic):
    """Revalidate current marker metadata on every read; expiry is not erasure."""
    def operation(conn, encoded, markers):
        return tuple(lane for lane, gen, digest in markers
                     if lifecycle.check_copy(policy, inherited, expected, expected,
                         lifecycle.Copy(expected.target, gen, lane, digest),
                         as_of).fixture_copy_consistent)
    return _transaction(path, policy, inherited, expected, as_of, confirm_synthetic, operation)
