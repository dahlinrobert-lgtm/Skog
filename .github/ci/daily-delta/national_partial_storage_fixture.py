"""PM-033 provider-neutral, in-memory partial packet commit rehearsal only.

No SDK, real storage, credentials, I/O, source collector or production authority.
The separately modeled roles are not real security or independent durability.
"""
from dataclasses import dataclass, asdict
import re

from national_partial_custody_fixture import (
    MAX_CAPTURES, MAX_PACKET_BYTES, baseline_pin, canonical, digest,
    verify_packet,
)

PREFIX = "fixture-partial/v1/"


class Hold(ValueError):
    """Stop: no retry, overwrite, cleanup or baseline replacement."""


@dataclass(frozen=True)
class Receipt:
    key: str
    version: str
    size: int
    sha: str


def _key(run):
    if type(run) is not str or re.fullmatch(r"FXRUN[0-9]{4}", run) is None:
        raise Hold("invalid fixture run")
    return PREFIX + run + ".json"


def _valid_receipt(receipt):
    if (type(receipt) is not Receipt or type(receipt.key) is not str or
            re.fullmatch(r"fixture-partial/v1/FXRUN[0-9]{4}\.json", receipt.key) is None or
            type(receipt.version) is not str or
            re.fullmatch(r"FXV[0-9]{4}", receipt.version) is None or
            type(receipt.size) is not int or not 0 < receipt.size <= MAX_PACKET_BYTES or
            type(receipt.sha) is not str or re.fullmatch(r"[a-f0-9]{64}", receipt.sha) is None):
        raise Hold("invalid version receipt")


def checkpoint(pin, entries):
    if type(pin) is not str or re.fullmatch(r"[a-f0-9]{64}", pin) is None:
        raise Hold("invalid baseline pin")
    if type(entries) is not tuple or len(entries) > MAX_CAPTURES:
        raise Hold("invalid checkpoint shape")
    for entry in entries:
        _valid_receipt(entry)
    return digest(canonical({"domain": "fixture-partial-head-v1", "baseline": pin,
                             "entries": [asdict(entry) for entry in entries]}))


class FixtureObjects:
    """Shared fake bytes; writer and reader expose distinct capability surfaces."""
    def __init__(self):
        self._objects = {}
        self._serial = 0


class FixtureWriter:
    def __init__(self, objects):
        self._objects = objects
        self.calls = 0

    def create(self, key, raw):
        self.calls += 1
        if key in self._objects._objects:
            raise Hold("conditional create conflict; no overwrite")
        if len(self._objects._objects) >= MAX_CAPTURES:
            raise Hold("fixture capacity")
        self._objects._serial += 1
        receipt = Receipt(key, f"FXV{self._objects._serial:04d}", len(raw), digest(raw))
        _valid_receipt(receipt)
        self._objects._objects[key] = (receipt, raw)
        return receipt


class FixtureReader:
    def __init__(self, objects):
        self._objects = objects

    def roster(self):
        if len(self._objects._objects) > MAX_CAPTURES:
            raise Hold("oversize roster")
        return tuple(sorted(self._objects._objects))

    def exact(self, receipt):
        _valid_receipt(receipt)
        row = self._objects._objects.get(receipt.key)
        if row is None or row[0] != receipt:
            raise Hold("exact version unavailable")
        return row[1]


class FixtureAnchor:
    """Separate modeled head capability; no packet mutation methods."""
    def __init__(self, pin):
        self._pin = pin
        self._entries = ()
        self._head = checkpoint(pin, ())
        self.calls = 0

    def snapshot(self):
        return self._pin, self._entries, self._head

    def cas_append(self, expected, entry):
        self.calls += 1
        if self._head != expected or checkpoint(self._pin, self._entries) != expected:
            raise Hold("stale anchor")
        if entry.key in {r.key for r in self._entries}:
            raise Hold("duplicate anchor key")
        entries = self._entries + (entry,)
        head = checkpoint(self._pin, entries)
        self._entries, self._head = entries, head
        return head


def _packet(reader, receipt, pin):
    raw = reader.exact(receipt)
    if type(raw) is not bytes or len(raw) != receipt.size:
        raise Hold("readback byte-count mismatch")
    packet = verify_packet(raw, receipt.sha)
    if _key(packet["run_id"]) != receipt.key:
        raise Hold("run key mismatch")
    if baseline_pin(packet["decision"]["last_complete_baseline"]) != pin:
        raise Hold("baseline mismatch")
    return packet


def audit(reader, anchor, *, pin, expected_head):
    """Revalidate committed lineage; report orphan keys without adopting them."""
    if type(reader) is not FixtureReader or type(anchor) is not FixtureAnchor:
        raise Hold("only synthetic capability surfaces allowed")
    stored_pin, entries, head = anchor.snapshot()
    if stored_pin != pin or head != expected_head or checkpoint(pin, entries) != head:
        raise Hold("independent checkpoint mismatch")
    keys, versions, packets = set(), set(), []
    previous_time = None
    for entry in entries:
        packet = _packet(reader, entry, pin)
        observed = packet["decision"]["observed_at"]
        if (entry.key in keys or entry.version in versions or
                (previous_time is not None and observed <= previous_time)):
            raise Hold("invalid committed lineage")
        keys.add(entry.key)
        versions.add(entry.version)
        previous_time = observed
        packets.append(packet)
    roster = reader.roster()
    if (type(roster) is not tuple or len(roster) > MAX_CAPTURES or
            any(type(key) is not str or
                re.fullmatch(r"fixture-partial/v1/FXRUN[0-9]{4}\.json", key) is None
                for key in roster) or len(set(roster)) != len(roster) or
            not keys.issubset(roster) or anchor.snapshot() != (stored_pin, entries, head)):
        raise Hold("roster or checkpoint changed")
    return {"head": head, "entries": entries, "packets": packets,
            "quarantined_keys": tuple(sorted(set(roster) - keys)),
            "baseline_replaced": False, "production_authority": False,
            "customer_publication_allowed": False, "alerts_allowed": False}


def append(writer, reader, anchor, *, pin, expected_head, raw, expected_packet_sha):
    """One create, independent exact readback, one CAS; never auto-adopt or retry."""
    if type(writer) is not FixtureWriter:
        raise Hold("only synthetic writer allowed")
    packet = verify_packet(raw, expected_packet_sha)
    if baseline_pin(packet["decision"]["last_complete_baseline"]) != pin:
        raise Hold("packet baseline mismatch")
    key = _key(packet["run_id"])
    prior = audit(reader, anchor, pin=pin, expected_head=expected_head)
    if prior["quarantined_keys"]:
        raise Hold("orphan quarantine; explicit reconciliation required")
    for entry in prior["entries"]:
        if entry.key == key:
            if entry.sha != expected_packet_sha or reader.exact(entry) != raw:
                raise Hold("conflicting replay")
            return expected_head
    if len(prior["entries"]) >= MAX_CAPTURES:
        raise Hold("fixture capacity")
    if prior["packets"] and packet["decision"]["observed_at"] <= prior["packets"][-1]["decision"]["observed_at"]:
        raise Hold("nonmonotonic capture")
    # Any unknown outcome escapes; there is no retry or deletion.
    receipt = writer.create(key, raw)
    _valid_receipt(receipt)
    if (receipt.key != key or receipt.sha != expected_packet_sha or receipt.size != len(raw) or
            _packet(reader, receipt, pin) != packet or reader.exact(receipt) != raw or
            receipt.version in {r.version for r in prior["entries"]}):
        raise Hold("receipt/readback mismatch")
    if set(reader.roster()) != {r.key for r in prior["entries"]} | {key}:
        raise Hold("unexpected roster after create")
    new_head = anchor.cas_append(expected_head, receipt)
    if new_head != checkpoint(pin, prior["entries"] + (receipt,)):
        raise Hold("unexpected checkpoint receipt")
    final = audit(reader, anchor, pin=pin, expected_head=new_head)
    if final["quarantined_keys"]:
        raise Hold("orphan after commit; reconcile")
    return new_head
