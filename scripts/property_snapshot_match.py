"""Synthetic byte-to-matcher adapter. Not a resolver, coverage or release authority."""
import json
import math
import re

from scripts.property_snapshot_handoff import (
    FixtureInput, MAX_FIXTURE_BYTES, verify_fixture_handoff,
)

MAX_RECORDS = 64
MAX_POSITIONS = 4096


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError("nonfinite JSON")


def _identifier(value):
    return type(value) is str and re.fullmatch(r"fixture-[a-z0-9-]{1,48}", value)


def _geometry(value):
    if (type(value) is not dict or set(value) != {"type", "coordinates"}
            or value["type"] != "Polygon" or type(value["coordinates"]) is not list
            or not 1 <= len(value["coordinates"]) <= 16):
        raise ValueError("unsupported geometry")
    count = 0
    for ring in value["coordinates"]:
        if type(ring) is not list or not 4 <= len(ring) <= 256:
            raise ValueError("invalid ring")
        for point in ring:
            if (type(point) is not list or len(point) != 2 or any(
                    type(v) not in (int, float) or not -10_000_000 <= v <= 10_000_000
                    or not math.isfinite(v) for v in point)):
                raise ValueError("invalid position")
        if ring[0] != ring[-1] or len({tuple(p) for p in ring[:-1]}) < 3:
            raise ValueError("invalid closure")
        count += len(ring)
    return count


def _decode(item, zone):
    """Called only after the handoff verifies this captured immutable byte input."""
    if type(item) is not FixtureInput or type(item.payload) is not bytes:
        raise ValueError("invalid fixture")
    if not 0 < len(item.payload) <= MAX_FIXTURE_BYTES:
        raise ValueError("invalid bound")
    doc = json.loads(item.payload.decode("utf-8"), object_pairs_hook=_unique_pairs,
                     parse_constant=_reject_constant)
    pin = item.pin
    if (type(doc) is not dict or set(doc) != {
            "schema", "source", "scope", "generation", "revision", "crs", "records"}
            or type(doc["schema"]) is not int or doc["schema"] != 1
            or doc["source"] != pin.source or doc["scope"] != pin.scope
            or doc["generation"] != pin.generation or doc["revision"] != pin.revision
            or doc["crs"] != "EPSG:3006" or type(doc["records"]) is not list
            or len(doc["records"]) > MAX_RECORDS):
        raise ValueError("invalid envelope")
    records = doc["records"]
    property_slot = pin.source == "property"
    keys = {"id", "geometry", "reference"} if property_slot else {"id", "geometry"}
    seen = set()
    positions = 0
    for record in records:
        if (type(record) is not dict or set(record) != keys
                or not _identifier(record["id"]) or record["id"] in seen
                or (property_slot and not _identifier(record["reference"]))):
            raise ValueError("invalid record")
        seen.add(record["id"])
        positions += _geometry(record["geometry"])
        if positions > MAX_POSITIONS:
            raise ValueError("too many positions")
    if property_slot and (not records or (zone == "own" and
            len({r["reference"] for r in records}) != 1)):
        raise ValueError("invalid property scope")
    return records


def _match(parcels, events, pin):
    # Existing dependency and matcher; imports remain lazy for stdlib verification.
    from shapely.geometry import shape
    from scripts.match_forest_events_to_cadastral_areas import match_event_features

    mapped = []
    for index, row in enumerate(parcels, 1):
        geometry = shape(row["geometry"])
        if geometry.is_empty or not geometry.is_valid or geometry.area <= 0:
            raise ValueError("invalid parcel topology")
        mapped.append({"geometry": geometry, "registerenhetsreferens": row["reference"],
                       "objektidentitet": row["id"], "objekttyp": "fastighetsområde",
                       "source": {"package_municipality_code": "0000",
                                  "archive_sha256": pin.sha256.upper(),
                                  "layer": "registerenhetsomradesyta", "fid": index}})
    features = [{"type": "Feature", "id": row["id"], "properties": {},
                 "geometry": row["geometry"]} for row in events]
    report = match_event_features(features, mapped, event_crs="EPSG:3006",
                                  min_intersection_area_m2=0)
    # No identifiers, geometry, rights or absence claims in the returned evidence.
    return {"event_count": report["event_count"],
            "parcel_feature_count": report["parcel_feature_count"],
            "status_counts": dict(report["status_counts"])}


def match_fixture_handoff(*, generation, own_scope, adjacent_scope, earliest, latest,
                          expected, observed):
    """Verify captured slots, decode those same bytes, then run only fixture matching.

    Scope labels remain externally supplied; no geographic neighbor membership or
    coverage is established. Empty fixture event sets are not absence evidence.
    """
    base = {"synthetic_only": True, "decision": "HOLD", "customer_publication": False,
            "live_authorized": False, "absence_verified": False}
    if type(expected) is not dict or type(observed) is not dict:
        return {**base, "status": "blocked", "zones": {}}
    expected, observed = expected.copy(), observed.copy()
    gate = verify_fixture_handoff(generation=generation, own_scope=own_scope,
                                 adjacent_scope=adjacent_scope, earliest=earliest,
                                 latest=latest, expected=expected, observed=observed)
    if gate["status"] == "blocked":
        return {**base, "status": "blocked", "reason": gate["reason"], "zones": {}}
    decoded = {}
    for zone, state in gate["zones"].items():
        if state["status"] == "not_requested":
            continue
        for source in ("property", "planned", "completed"):
            if source == "property":
                verified = state["property_input_status"] == "verified_fixture_bytes"
            else:
                verified = state["layers"][source]["eligible_for_fixture_matching"]
            if verified:
                try:
                    decoded[zone, source] = _decode(observed[zone, source], zone)
                except (ValueError, TypeError, RecursionError, OverflowError):
                    pass
    # Reject duplicate property identities across supplied scopes, but do not
    # infer neighbor membership from IDs or from scope labels.
    own = decoded.get(("own", "property"))
    adjacent = decoded.get(("adjacent", "property"))
    if own and adjacent and (set(r["reference"] for r in own) & set(r["reference"] for r in adjacent)
                            or set(r["id"] for r in own) & set(r["id"] for r in adjacent)):
        del decoded["adjacent", "property"]
    zones = {}
    for zone, state in gate["zones"].items():
        if state["status"] == "not_requested":
            zones[zone] = {"status": "not_requested", "layers": {}}
            continue
        layers = {}
        for source, layer in state["layers"].items():
            out = {"status": "unknown", "presence": "unknown",
                   "input_status": layer["input_status"]}
            if layer["eligible_for_fixture_matching"]:
                if (zone, "property") not in decoded or (zone, source) not in decoded:
                    out["reason"] = "invalid_fixture_payload_or_scope"
                else:
                    try:
                        summary = _match(decoded[zone, "property"], decoded[zone, source],
                                         expected[zone, "property"])
                    except Exception:
                        # Includes missing dependency, invalid topology or GEOS
                        # errors. No partial matcher output or exception details.
                        out["reason"] = "fixture_match_failed"
                    else:
                        out.update(status="fixture_matched", evidence=summary)
            else:
                out["reason"] = "handoff_not_eligible"
            layers[source] = out
        zones[zone] = {"status": ("fixture_matched" if all(
            item["status"] == "fixture_matched" for item in layers.values()) else "unknown"),
            "layers": layers, "ongoing_harvest": "unknown"}
    complete = all(z["status"] in ("fixture_matched", "not_requested") for z in zones.values())
    return {**base, "status": "fixture_matched" if complete else "partial", "zones": zones}
