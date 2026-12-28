"""D2.2f.1: synthetic scoped freshness and derived-map receipt boundary.
No real geometry, case join, provider method, storage, UI, or release.
"""
from dataclasses import dataclass

from scripts import diary_freshness_rehearsal as f
from scripts import diary_incremental_cursor_rehearsal as d

MAX_SCOPES = 8
MAX_EVENTS = 96
MAX_BYTES = 16 * 1024 * 1024
GEO_MAX_AGE = 3  # invented fixture hours, not a real geography SLA
RECENT = "RECENT_SCOPE_ONLY"


@dataclass(frozen=True)
class Stream:
    scope_sha256: str
    events: tuple[f.Attempt | f.Marker, ...]


@dataclass(frozen=True)
class ScopeStatus:
    scope_sha256: str
    county: str
    query: str
    mode: str
    status: str
    projection: f.Projection | None


@dataclass(frozen=True)
class MapPacket:
    raw: bytes
    pin: str
    geography_raw: bytes
    geography_pin: str


@dataclass(frozen=True)
class MapStatus:
    status: str
    reasons: tuple[str, ...] = ()
    built_tick: int | None = None
    geography_tick: int | None = None
    geography_age_ticks: int | None = None
    declared_bindings: int = 0
    verified_bindings: int = 0
    receipt_sha256: str | None = None
    geography_receipt_sha256: str | None = None


@dataclass(frozen=True)
class Summary:
    roster_sha256: str
    evidence_sha256: str
    as_of_tick: int
    coverage: str
    scopes: tuple[ScopeStatus, ...]
    planned_count: int
    recent_count: int
    missing_count: int
    derived_map: MapStatus
    acquisition_allowed: bool = False
    notification_allowed: bool = False
    deletion_allowed: bool = False
    customer_release_allowed: bool = False


def pinned(raw, pin, schema, fields):
    d.require(type(raw) is bytes and 0 < len(raw) <= d.MAX_RAW
              and d.token(pin, d.HEX) and d.sha(raw) == pin, "document pin or bound")
    value = d.parse(raw)
    d.require(type(value) is dict and set(value) == set(fields) | {"schema"}
              and value["schema"] == schema, "document schema")
    return value


def scope_pin(scope):
    d.require(d.scope_valid(scope), "scope")
    return d.sha(d.raw(scope))


def binding(scope_id, projection):
    """Fixture-side exact source lineage at build time, not a case/geometry link."""
    d.require(type(projection) is f.Projection and projection.scope_sha256 == scope_id
              and projection.last_complete_receipt is not None, "binding source")
    return {"scope": scope_id, "stream": projection.stream_sha256,
            "receipt": projection.last_complete_receipt,
            "observed_tick": projection.last_complete_tick,
            "history": projection.case_history_sha256}


def evaluate(roster_raw, roster_pin, evidence_raw, evidence_pin, streams, as_of, map_packet=None):
    """Use an independently pinned expected roster, not the set of arrivals.

    Missing manifest entry is invalid; explicit null means unavailable stream.
    Empty pinned stream means no baseline, not a verified zero observation.
    """
    d.require(f.tick_valid(as_of), "as-of")
    roster = pinned(roster_raw, roster_pin, "synthetic-roster-v1", ("scopes",))
    scopes = roster["scopes"]
    d.require(type(scopes) is list and 1 <= len(scopes) <= MAX_SCOPES, "roster bound")
    ids = tuple(scope_pin(s) for s in scopes)
    d.require(ids == tuple(sorted(set(ids))), "duplicate or unordered roster")
    evidence = pinned(evidence_raw, evidence_pin, "synthetic-evidence-v1",
                      ("roster", "streams"))
    entries = evidence["streams"]
    d.require(evidence["roster"] == roster_pin and type(entries) is list
              and len(entries) == len(ids), "evidence roster")
    pins_by_scope = {}
    for key, entry in zip(ids, entries):
        d.require(type(entry) is dict and set(entry) == {"scope", "pins"}
                  and entry["scope"] == key, "evidence membership/order")
        pins = entry["pins"]
        d.require(pins is None or (type(pins) is list and len(pins) <= f.MAX_EVENTS
                                  and all(d.token(p, d.HEX) for p in pins)), "evidence pins")
        pins_by_scope[key] = None if pins is None else tuple(pins)

    available = tuple(key for key in ids if pins_by_scope[key] is not None)
    d.require(type(streams) is tuple and len(streams) == len(available), "stream membership")
    event_count = byte_count = 0
    events_by_scope = {}
    for key, stream in zip(available, streams):
        d.require(type(stream) is Stream and stream.scope_sha256 == key
                  and type(stream.events) is tuple
                  and len(stream.events) == len(pins_by_scope[key]), "stream shape/order")
        event_count += len(stream.events)
        d.require(event_count <= MAX_EVENTS, "aggregate event bound")
        byte_count += sum(f.envelope_size(e) for e in stream.events)
        d.require(byte_count <= MAX_BYTES, "aggregate byte bound")
        events_by_scope[key] = stream.events

    status = []
    projections = {}
    for key, scope in zip(ids, scopes):
        if key in events_by_scope:
            projection = f.evaluate(scope, events_by_scope[key], pins_by_scope[key], as_of)
            projections[key] = projection
            label = projection.status
        else:
            projection, label = None, "MISSING_SCOPE"
        status.append(ScopeStatus(key, scope["county"], scope["query"], scope["mode"],
                                  label, projection))
    recent = sum(s.status == RECENT for s in status)
    coverage = ("ALL_PLANNED_RECENT_ONLY" if recent == len(ids) else
                "MIXED_COVERAGE" if recent else "NO_RECENT_SCOPE")
    map_status = _evaluate_map(map_packet, roster_pin, dict(zip(ids, scopes)),
                              events_by_scope, pins_by_scope, projections, as_of)
    return Summary(roster_pin, evidence_pin, as_of, coverage, tuple(status), len(ids),
                   recent, len(ids) - len(available), map_status)


def _evaluate_map(packet, roster_pin, scopes, events, pins, current, as_of):
    if packet is None:
        return MapStatus("NOT_PROVIDED")
    d.require(type(packet) is MapPacket, "map packet")
    geo = pinned(packet.geography_raw, packet.geography_pin, "synthetic-geography-v1",
                 ("source", "observed_tick", "payload_sha256"))
    d.require(geo["source"] == "synthetic-geography" and f.tick_valid(geo["observed_tick"])
              and d.token(geo["payload_sha256"], d.HEX), "geography receipt")
    body = pinned(packet.raw, packet.pin, "synthetic-map-v1",
                  ("roster", "built_tick", "geography", "bindings"))
    built, observed = body["built_tick"], geo["observed_tick"]
    d.require(body["roster"] == roster_pin and body["geography"] == packet.geography_pin
              and f.tick_valid(built) and observed <= built <= as_of, "map identity/time")
    bindings = body["bindings"]
    d.require(type(bindings) is list and 1 <= len(bindings) <= len(scopes), "binding bound")
    seen, verified, reasons = [], 0, set()
    for item in bindings:
        d.require(type(item) is dict and set(item) == {"scope", "stream", "receipt",
                  "observed_tick", "history"} and d.token(item["scope"], d.HEX)
                  and all(d.token(item[k], d.HEX) for k in ("stream", "receipt", "history"))
                  and f.tick_valid(item["observed_tick"]), "binding shape")
        key = item["scope"]
        d.require(key in scopes and (not seen or key > seen[-1])
                  and item["observed_tick"] <= built, "binding scope/order/time")
        seen.append(key)
        if key not in current:
            reasons.add("SOURCE_STREAM_UNAVAILABLE")
            continue
        n = sum(e.tick <= built for e in events[key])
        at_build = f.evaluate(scopes[key], events[key][:n], pins[key][:n], built)
        d.require(at_build.last_complete_receipt is not None
                  and binding(key, at_build) == item, "map source lineage")
        verified += 1
        if at_build.status != RECENT:
            reasons.add("DIARY_NOT_RECENT_AT_BUILD")
        if current[key].status != RECENT:
            reasons.add("DIARY_NOT_RECENT_NOW")
        if (current[key].last_complete_receipt != at_build.last_complete_receipt
                or current[key].case_history_sha256 != at_build.case_history_sha256):
            reasons.add("DIARY_SNAPSHOT_CHANGED")
    if len(seen) != len(scopes):
        reasons.add("PARTIAL_MAP_ROSTER")
    if built - observed > GEO_MAX_AGE:
        reasons.add("GEOGRAPHY_OLD_AT_BUILD")
    if as_of - observed > GEO_MAX_AGE:
        reasons.add("GEOGRAPHY_OLD_NOW")
    # No geometry payload bytes or actual geography-scope/case compatibility
    # were verified; even exact synthetic lineage never grants release.
    return MapStatus("QUARANTINE" if reasons else "SYNTHETIC_BOUND_ONLY",
                     tuple(sorted(reasons)), built, observed, as_of - observed,
                     len(seen), verified, packet.pin, packet.geography_pin)
