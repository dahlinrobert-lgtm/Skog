"""Disposable PM-033 synthetic positive-observation custody rehearsal.

Caller owns an isolated SQLite connection; this module never opens a database,
accesses provider data, updates a complete archive, or grants authority.
"""
import hashlib
import json
import re
import sqlite3

from national_partial_observation_fixture import SCOPE, rehearse

MAX_CAPTURES = 32
MAX_PACKET_BYTES = 65536
RIGHTS = "FIXTURE-INTERNAL-REVIEW-ONLY"
PRODUCT = "FX-NATIONAL-PLANNED"
LAYER = "FX-LAYER-0"
VALUES = ("fixture-a", "fixture-b", "fixture-c")
PARTIAL_STATUSES = ("partial", "inventory_unverified", "inventory_changed")


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def baseline_pin(baseline):
    return digest(canonical(baseline))


def _sha(value):
    if type(value) is not str or re.fullmatch(r"[a-f0-9]{64}", value) is None:
        raise ValueError("invalid digest")
    return value


def genesis(pin):
    return digest(canonical({"fixture": "partial-custody-v1", "baseline_sha256": _sha(pin)}))


def _link(previous, packet_sha, ordinal):
    return digest(canonical({"previous": previous, "packet_sha256": packet_sha,
                              "ordinal": ordinal}))


def make_packet(*, run_id, rights, product, layer, decision_inputs, records):
    if type(run_id) is not str or re.fullmatch(r"FXRUN[0-9]{4}", run_id) is None:
        raise ValueError("invalid synthetic run ID")
    if (rights, product, layer) != (RIGHTS, PRODUCT, LAYER):
        raise ValueError("fixture provenance mismatch")
    if type(decision_inputs) is not dict or set(decision_inputs) != {
        "scope", "observed_at", "initial_ids", "observed_ids", "integrity_verified",
        "final_status", "final_ids", "baseline"
    }:
        raise ValueError("invalid decision input shape")
    decision = rehearse(**decision_inputs)
    if decision["status"] not in PARTIAL_STATUSES or not decision["positive_fixture_ids"]:
        raise ValueError("not a positive partial observation")
    if type(records) is not list or len(records) > 1000:
        raise ValueError("invalid records")
    rows = []
    for record in records:
        if type(record) is not dict or set(record) != {"id", "value"}:
            raise ValueError("invalid record shape")
        if type(record["id"]) is not str or type(record["value"]) is not str or record["value"] not in VALUES:
            raise ValueError("non-fixture content")
        # Content hash binds exact synthetic row bytes; not an authentication proof.
        rows.append({"content": record.copy(), "sha256": digest(canonical(record))})
    rows.sort(key=lambda row: row["content"]["id"])
    if [row["content"]["id"] for row in rows] != decision["positive_fixture_ids"]:
        raise ValueError("record roster mismatch")
    # Normalize order-insensitive inputs using the prior classifier's validation.
    inputs = dict(decision_inputs)
    for field in ("initial_ids", "observed_ids", "final_ids"):
        if inputs[field] is not None:
            inputs[field] = sorted(inputs[field])
    inputs["baseline"] = decision["last_complete_baseline"]
    packet = {
        "schema": "partial-custody-fixture-v1", "run_id": run_id,
        "rights": rights, "product": product, "layer": layer,
        "decision_inputs": inputs, "decision": decision, "records": rows,
    }
    raw = canonical(packet)
    if len(raw) > MAX_PACKET_BYTES:
        raise ValueError("packet too large")
    return raw


def verify_packet(raw, expected_sha):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_PACKET_BYTES:
        raise ValueError("invalid packet bytes")
    if digest(raw) != _sha(expected_sha):
        raise ValueError("packet digest mismatch")
    try:
        packet = json.loads(raw)
        if type(packet) is not dict or set(packet) != {
            "schema", "run_id", "rights", "product", "layer",
            "decision_inputs", "decision", "records"
        }:
            raise ValueError("unknown packet fields")
        records = [row["content"] for row in packet["records"]]
        rebuilt = make_packet(run_id=packet["run_id"], rights=packet["rights"],
                              product=packet["product"], layer=packet["layer"],
                              decision_inputs=packet["decision_inputs"], records=records)
    except (TypeError, KeyError, UnicodeError, RecursionError, AttributeError) as exc:
        raise ValueError("invalid packet") from exc
    if rebuilt != raw:
        raise ValueError("noncanonical or altered packet")
    return packet


def initialize(conn, pin):
    """Create-only fixture in caller-owned empty database; no implicit commit."""
    _sha(pin)
    if conn.in_transaction:
        raise ValueError("fixture must own its transaction")
    conn.execute("BEGIN IMMEDIATE")
    try:
        if conn.execute("SELECT name FROM sqlite_master LIMIT 1").fetchone():
            raise ValueError("database not empty")
        conn.execute("CREATE TABLE fixture_meta (pin TEXT NOT NULL)")
        conn.execute("INSERT INTO fixture_meta VALUES (?)", (pin,))
        conn.execute("""CREATE TABLE fixture_captures (
            ordinal INTEGER PRIMARY KEY, run_id TEXT NOT NULL UNIQUE,
            packet_sha TEXT NOT NULL, packet BLOB NOT NULL)""")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return genesis(pin)


def _verify(conn, pin, expected_head):
    _sha(expected_head)
    if conn.execute("SELECT pin FROM fixture_meta LIMIT 2").fetchall() != [(pin,)]:
        raise ValueError("baseline pin mismatch")
    # Check count/size via bounded query before materializing payload bytes.
    shape = conn.execute("""SELECT ordinal, run_id, packet_sha, length(packet)
                             FROM fixture_captures ORDER BY ordinal LIMIT ?""",
                         (MAX_CAPTURES + 1,)).fetchall()
    if len(shape) > MAX_CAPTURES:
        raise ValueError("fixture capacity exceeded")
    head = genesis(pin)
    packets = []
    previous_time = None
    seen = set()
    for ordinal, (stored_ord, run_id, packet_sha, size) in enumerate(shape, 1):
        if stored_ord != ordinal or type(size) is not int or not 0 < size <= MAX_PACKET_BYTES:
            raise ValueError("invalid stored packet shape")
        row = conn.execute("SELECT packet FROM fixture_captures WHERE ordinal = ?",
                           (ordinal,)).fetchone()
        packet = verify_packet(row[0], packet_sha)
        observed_at = packet["decision"]["observed_at"]
        if (packet["run_id"] != run_id or run_id in seen or
                baseline_pin(packet["decision"]["last_complete_baseline"]) != pin or
                (previous_time is not None and observed_at <= previous_time)):
            raise ValueError("capture lineage mismatch")
        seen.add(run_id)
        previous_time = observed_at
        head = _link(head, packet_sha, ordinal)
        packets.append((packet_sha, packet))
    if head != expected_head:
        raise ValueError("checkpoint mismatch")
    return packets


def append(conn, *, pin, expected_head, raw, expected_packet_sha):
    """Atomic append with external synthetic checkpoint; exact replay idempotent."""
    packet = verify_packet(raw, expected_packet_sha)
    if baseline_pin(packet["decision"]["last_complete_baseline"]) != pin:
        raise ValueError("packet baseline mismatch")
    if conn.in_transaction:
        raise ValueError("fixture must own its transaction")
    conn.execute("BEGIN IMMEDIATE")
    try:
        packets = _verify(conn, pin, expected_head)
        for previous_sha, previous in packets:
            if previous["run_id"] == packet["run_id"]:
                if previous_sha != expected_packet_sha:
                    raise ValueError("conflicting replay")
                conn.commit()
                return expected_head
        if len(packets) >= MAX_CAPTURES:
            raise ValueError("fixture capacity reached; no eviction")
        if packets and packet["decision"]["observed_at"] <= packets[-1][1]["decision"]["observed_at"]:
            raise ValueError("nonmonotonic capture")
        ordinal = len(packets) + 1
        conn.execute("INSERT INTO fixture_captures VALUES (?,?,?,?)",
                     (ordinal, packet["run_id"], expected_packet_sha, raw))
        new_head = _link(expected_head, expected_packet_sha, ordinal)
        _verify(conn, pin, new_head)
        conn.commit()
        return new_head
    except Exception:
        conn.rollback()
        raise


def read(conn, *, pin, expected_head):
    """Revalidate all packets in one consistent transaction, return fixture only."""
    if conn.in_transaction:
        raise ValueError("fixture must own its transaction")
    conn.execute("BEGIN")
    try:
        packets = _verify(conn, pin, expected_head)
        result = {
            "baseline_sha256": pin,
            "head": expected_head,
            "captures": [packet for _, packet in packets],
            "baseline_replaced": False,
            "customer_publication_allowed": False,
            "alerts_allowed": False,
            "production_authority": False,
        }
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
