"""Inert synthetic pre-match identity gate; no search, data loading or authority."""
from dataclasses import dataclass
import hashlib
import re

SOURCES = ("property", "planned", "completed")
ZONES = ("own", "adjacent")
MAX_FIXTURE_BYTES = 1024 * 1024


@dataclass(frozen=True)
class FixturePin:
    source: str
    scope: str
    generation: str
    revision: str
    observed_at: int
    complete: bool
    qa_passed: bool
    sha256: str


@dataclass(frozen=True)
class FixtureInput:
    pin: FixturePin
    payload: bytes


def _hex(value, size):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{%d}" % size, value) is not None


def _time(value):
    return type(value) is int and 0 <= value <= 2**63 - 1


def _pin_valid(pin, source, scope, generation):
    return (type(pin) is FixturePin and type(pin.source) is str
            and pin.source == source and type(pin.scope) is str and pin.scope == scope
            and _hex(pin.generation, 40) and pin.generation == generation
            and _hex(pin.revision, 40)
            and (source != "property" or pin.revision == generation)
            and _time(pin.observed_at) and type(pin.complete) is bool
            and type(pin.qa_passed) is bool and _hex(pin.sha256, 64))


def verify_fixture_handoff(*, generation, own_scope, adjacent_scope,
                           earliest, latest, expected, observed):
    """Compare exact bytes and metadata against independently supplied fixture pins.

    Keys are (zone, source); scope tokens represent externally defined geometry
    scopes, not proof of actual geographic coverage. Time bounds are external
    synthetic inputs, not a trusted clock. Never derive expected from observed.
    A verified slot is eligible for a later fixture matcher only. In particular,
    no evidence here establishes payload semantics, real rights or absence.
    """
    base = {"synthetic_only": True, "decision": "HOLD",
            "customer_publication": False, "live_authorized": False,
            "absence_verified": False, "matching_performed": False}
    blocked = {**base, "status": "blocked", "zones": {}}
    if (not _hex(generation, 40) or not _hex(own_scope, 64)
            or (adjacent_scope is not None and
                (not _hex(adjacent_scope, 64) or adjacent_scope == own_scope))
            or not _time(earliest) or not _time(latest) or earliest > latest
            or type(expected) is not dict or type(observed) is not dict):
        return {**blocked, "reason": "invalid_request"}
    scopes = {"own": own_scope}
    if adjacent_scope is not None:
        scopes["adjacent"] = adjacent_scope
    keys = {(zone, source) for zone in scopes for source in SOURCES}
    if set(expected) != keys or not set(observed) <= keys:
        return {**blocked, "reason": "missing_expected_or_foreign_slot"}
    if any(not _pin_valid(expected[zone, source], source, scopes[zone], generation)
           for zone, source in keys):
        return {**blocked, "reason": "invalid_expected_pin"}
    # A single requested generation and one snapshot revision per source.
    # Scoped payloads may differ, but may not silently mix observation epochs.
    if adjacent_scope is not None and any(
            (expected["own", source].revision, expected["own", source].observed_at)
            != (expected["adjacent", source].revision, expected["adjacent", source].observed_at)
            for source in SOURCES):
        return {**blocked, "reason": "mixed_snapshot_epoch"}

    def assess(zone, source):
        pin = expected[zone, source]
        item = observed.get((zone, source))
        if item is None:
            return "missing"
        if (type(item) is not FixtureInput
                or not _pin_valid(item.pin, source, scopes[zone], generation)
                or item.pin != pin):
            return "pin_mismatch"
        if not earliest <= pin.observed_at <= latest:
            return "outside_window"
        if not pin.complete or not pin.qa_passed:
            return "incomplete_or_unreviewed"
        if (type(item.payload) is not bytes
                or not 0 < len(item.payload) <= MAX_FIXTURE_BYTES):
            return "invalid_payload"
        if hashlib.sha256(item.payload).hexdigest() != pin.sha256:
            return "payload_mismatch"
        return "verified_fixture_bytes"

    zones = {}
    for zone in ZONES:
        if zone not in scopes:
            zones[zone] = {"status": "not_requested", "layers": {}}
            continue
        property_status = assess(zone, "property")
        layers = {}
        for source in SOURCES[1:]:
            status = assess(zone, source)
            eligible = (property_status == status == "verified_fixture_bytes")
            layers[source] = {"input_status": status,
                              "eligible_for_fixture_matching": eligible,
                              "presence": "unknown"}
        zones[zone] = {"property_input_status": property_status, "layers": layers,
                       "status": ("verified_fixture_inputs" if all(
                           layer["eligible_for_fixture_matching"]
                           for layer in layers.values()) else "unknown"),
                       "ongoing_harvest": "unknown"}
    complete = all(zones[z]["status"] == "verified_fixture_inputs" for z in scopes)
    return {**base, "status": "verified_fixture_inputs" if complete else "partial",
            "zones": zones}
