"""PM-033 disposable SQLite restart rehearsal, synthetic packets only.

Caller owns three connections to two distinct existing temporary files.
No production DB, SDK, credentials, actual WORM or independent administration.
"""
import os

from national_partial_custody_fixture import (
    MAX_CAPTURES, MAX_PACKET_BYTES, baseline_pin, digest, verify_packet,
)
from national_partial_storage_fixture import (
    FixtureObjects, FixtureReader, FixtureAnchor, Receipt, Hold,
    checkpoint, audit as memory_audit, _key, _packet, _valid_receipt,
)


def _stage(name):
    """No-op; subprocess tests replace this with an abrupt process exit."""


def _path(conn):
    rows = conn.execute("PRAGMA database_list").fetchall()
    if len(rows) != 1 or rows[0][1] != "main" or not rows[0][2]:
        raise Hold("separate file-backed fixtures required")
    if (conn.execute("PRAGMA journal_mode").fetchone()[0] != "delete" or
            conn.execute("PRAGMA synchronous").fetchone()[0] < 2):
        raise Hold("fixture requires DELETE journal and FULL synchronous")
    return rows[0][2]


def _separation(writer, reader, anchor):
    if (len({id(writer), id(reader), id(anchor)}) != 3 or
            any(c.in_transaction for c in (writer, reader, anchor))):
        raise Hold("fixture owns distinct connection transactions")
    w, r, a = map(_path, (writer, reader, anchor))
    if not os.path.samefile(w, r) or os.path.samefile(w, a):
        raise Hold("wrong fixture file pairing")


def initialize(writer, reader, anchor, pin):
    """Explicit create-only fixture bootstrap; never auto-initialize on reopen."""
    _separation(writer, reader, anchor)
    head = checkpoint(pin, ())
    anchor.execute("BEGIN IMMEDIATE")
    try:
        writer.execute("BEGIN IMMEDIATE")
        try:
            if any(c.execute("SELECT name FROM sqlite_master LIMIT 1").fetchone()
                   for c in (writer, anchor)):
                raise Hold("fixture databases not empty")
            writer.execute("CREATE TABLE meta (pin TEXT NOT NULL)")
            writer.execute("INSERT INTO meta VALUES (?)", (pin,))
            writer.execute("""CREATE TABLE packets (
                ordinal INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL,
                version TEXT UNIQUE NOT NULL, size INTEGER NOT NULL,
                sha TEXT NOT NULL, raw BLOB NOT NULL)""")
            anchor.execute("CREATE TABLE meta (pin TEXT NOT NULL)")
            anchor.execute("INSERT INTO meta VALUES (?)", (pin,))
            anchor.execute("""CREATE TABLE receipts (
                ordinal INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL,
                version TEXT UNIQUE NOT NULL, size INTEGER NOT NULL,
                sha TEXT NOT NULL)""")
            writer.commit()
            anchor.commit()
        except BaseException:
            writer.rollback()
            raise
    except BaseException:
        anchor.rollback()
        raise
    return head


def _meta(conn, pin):
    if conn.execute("SELECT pin FROM meta LIMIT 2").fetchall() != [(pin,)]:
        raise Hold("fixture baseline pin mismatch")


def _entries(anchor, pin):
    _meta(anchor, pin)
    rows = anchor.execute("""SELECT ordinal,key,version,size,sha FROM receipts
                            ORDER BY ordinal LIMIT ?""", (MAX_CAPTURES+1,)).fetchall()
    if len(rows) > MAX_CAPTURES:
        raise Hold("anchor capacity exceeded")
    entries = []
    for i, row in enumerate(rows, 1):
        if row[0] != i:
            raise Hold("anchor ordinal gap")
        entry = Receipt(*row[1:])
        _valid_receipt(entry)
        entries.append(entry)
    return tuple(entries)


def _objects(reader, pin):
    """Independent SQLite read transaction; bounds before materializing bytes."""
    reader.execute("BEGIN")
    try:
        _meta(reader, pin)
        rows = reader.execute("""SELECT ordinal,key,version,size,sha,length(raw),typeof(raw)
                                  FROM packets ORDER BY ordinal LIMIT ?""",
                              (MAX_CAPTURES+1,)).fetchall()
        if len(rows) > MAX_CAPTURES:
            raise Hold("object capacity exceeded")
        store = FixtureObjects()
        for i, row in enumerate(rows, 1):
            ordinal, key, version, size, sha, n, kind = row
            receipt = Receipt(key, version, size, sha)
            _valid_receipt(receipt)
            if (ordinal != i or version != f"FXV{i:04d}" or n != size or
                    kind != "blob"):
                raise Hold("invalid object storage shape")
            raw = reader.execute("SELECT raw FROM packets WHERE ordinal=?", (i,)).fetchone()[0]
            store._objects[key] = (receipt, raw)
        store._serial = len(rows)
        reader.commit()
        return store
    except BaseException:
        reader.rollback()
        raise


def _snapshot(reader, anchor, pin, expected_head):
    entries = _entries(anchor, pin)
    if checkpoint(pin, entries) != expected_head:
        raise Hold("independently retained checkpoint mismatch")
    store = _objects(reader, pin)
    view = FixtureAnchor(pin)
    view._entries, view._head = entries, expected_head
    result = memory_audit(FixtureReader(store), view, pin=pin, expected_head=expected_head)
    return result, store


def audit(writer, reader, anchor, *, pin, expected_head):
    """Read-only committed view; orphan keys are not projected as observations."""
    _separation(writer, reader, anchor)
    anchor.execute("BEGIN")
    try:
        result, _ = _snapshot(reader, anchor, pin, expected_head)
        anchor.commit()
        return result
    except BaseException:
        anchor.rollback()
        raise


def inspect_orphan(writer, reader, anchor, *, pin, expected_head, expected_receipt):
    """Read-only explicit exact orphan examination, never adoption or cleanup."""
    _valid_receipt(expected_receipt)
    _separation(writer, reader, anchor)
    anchor.execute("BEGIN")
    try:
        result, store = _snapshot(reader, anchor, pin, expected_head)
        if expected_receipt.key not in result["quarantined_keys"]:
            raise Hold("not a quarantined key")
        _packet(FixtureReader(store), expected_receipt, pin)
        anchor.commit()
        return {"receipt": expected_receipt, "verified_fixture_bytes": True,
                "adopted": False, "deleted": False, "production_authority": False}
    except BaseException:
        anchor.rollback()
        raise


def append(writer, reader, anchor, *, pin, expected_head, raw, expected_packet_sha):
    """Serialize cooperating appends through the anchor transaction.

    Two commits are deliberately not atomic: crash between them leaves orphan.
    Lost anchor response needs an independently confirmed successor checkpoint.
    """
    packet = verify_packet(raw, expected_packet_sha)
    if baseline_pin(packet["decision"]["last_complete_baseline"]) != pin:
        raise Hold("packet baseline mismatch")
    key = _key(packet["run_id"])
    _separation(writer, reader, anchor)
    anchor.execute("BEGIN IMMEDIATE")
    try:
        prior, prior_store = _snapshot(reader, anchor, pin, expected_head)
        if prior["quarantined_keys"]:
            raise Hold("orphan quarantine; no automatic recovery")
        for entry in prior["entries"]:
            if entry.key == key:
                if entry.sha != expected_packet_sha or FixtureReader(prior_store).exact(entry) != raw:
                    raise Hold("conflicting replay")
                anchor.commit()
                return expected_head
        n = len(prior["entries"])
        if n >= MAX_CAPTURES:
            raise Hold("capacity; no eviction")
        if prior["packets"] and packet["decision"]["observed_at"] <= prior["packets"][-1]["decision"]["observed_at"]:
            raise Hold("nonmonotonic capture")
        receipt = Receipt(key, f"FXV{n+1:04d}", len(raw), digest(raw))
        _valid_receipt(receipt)
        writer.execute("BEGIN IMMEDIATE")
        try:
            _meta(writer, pin)
            writer.execute("INSERT INTO packets VALUES (?,?,?,?,?,?)",
                           (n+1, key, receipt.version, receipt.size, receipt.sha, raw))
            _stage("before_object_commit")
            writer.commit()
        except BaseException:
            writer.rollback()
            raise
        _stage("after_object_commit")
        store = _objects(reader, pin)
        copied = FixtureReader(store)
        if (_packet(copied, receipt, pin) != packet or copied.exact(receipt) != raw or
                set(copied.roster()) != {r.key for r in prior["entries"]} | {key}):
            raise Hold("independent readback mismatch")
        anchor.execute("INSERT INTO receipts VALUES (?,?,?,?,?)",
                       (n+1, key, receipt.version, receipt.size, receipt.sha))
        head = checkpoint(pin, prior["entries"]+(receipt,))
        result, _ = _snapshot(reader, anchor, pin, head)
        if result["quarantined_keys"]:
            raise Hold("unexpected orphan before anchor commit")
        _stage("before_anchor_commit")
        anchor.commit()
        _stage("after_anchor_commit")
        return head
    except BaseException:
        anchor.rollback()
        raise
