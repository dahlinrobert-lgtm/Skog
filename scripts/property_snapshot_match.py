"""Synthetic byte-to-matcher adapter. Not a resolver, coverage or release authority."""
from dataclasses import dataclass, fields
import json
import math
import re

from scripts.property_snapshot_handoff import (
    FixtureInput, FixturePin, MAX_FIXTURE_BYTES, verify_fixture_handoff,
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


def _map_parcels(parcels, pin):
    # Existing dependency remains lazy for stdlib verification.
    from shapely.geometry import shape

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
    return mapped


def _match(parcels, events, pin):
    from scripts.match_forest_events_to_cadastral_areas import match_event_features

    mapped = _map_parcels(parcels, pin)
    features = [{"type": "Feature", "id": row["id"], "properties": {},
                 "geometry": row["geometry"]} for row in events]
    report = match_event_features(features, mapped, event_crs="EPSG:3006",
                                  min_intersection_area_m2=0)
    # No identifiers, geometry, rights or absence claims in the returned evidence.
    return {"event_count": report["event_count"],
            "parcel_feature_count": report["parcel_feature_count"],
            "status_counts": dict(report["status_counts"])}


def _capture_handoff(*, generation, own_scope, adjacent_scope, earliest, latest,
                     expected, observed):
    """Only decoded objects from the exact pins checked in this invocation."""
    if type(expected) is not dict or type(observed) is not dict:
        return {"status": "blocked", "reason": "invalid_request"}, {}, {}
    expected, observed = expected.copy(), observed.copy()
    gate = verify_fixture_handoff(generation=generation, own_scope=own_scope,
                                 adjacent_scope=adjacent_scope, earliest=earliest,
                                 latest=latest, expected=expected, observed=observed)
    if gate["status"] == "blocked":
        return gate, {}, expected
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
    return gate, decoded, expected


def match_fixture_handoff(*, generation, own_scope, adjacent_scope, earliest, latest,
                          expected, observed):
    """Verify captured slots and match caller-labeled synthetic scopes only."""
    base = {"synthetic_only": True, "decision": "HOLD", "customer_publication": False,
            "live_authorized": False, "absence_verified": False}
    gate, decoded, expected = _capture_handoff(
        generation=generation, own_scope=own_scope, adjacent_scope=adjacent_scope,
        earliest=earliest, latest=latest, expected=expected, observed=observed)
    if gate["status"] == "blocked":
        return {**base, "status": "blocked", "reason": gate["reason"], "zones": {}}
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


def _classify_neighbors(reference, own, adjacent, own_pin, adjacent_pin):
    """Reuse the existing property-neighbor classifier, not separate geometry logic."""
    from scripts.property_first_offline import find_property_neighbors

    parcels = _map_parcels(own, own_pin) + _map_parcels(adjacent, adjacent_pin)
    return find_property_neighbors(reference, parcels, scope_complete=True,
                                   crs="EPSG:3006", distance_m=0)


def match_neighbor_fixture_handoff(*, expected_reference, generation, own_scope,
                                   adjacent_scope, earliest, latest, expected, observed):
    """Match independently pinned synthetic property scope and shared-boundary neighbors.

    No designation resolver or authentication here: expected_reference is an
    independent synthetic selection pin. Neighbor membership is conditional on
    supplied geometries only; the true complete candidate universe is unknown.
    Point-only, distant and overlapping candidates are not selected. No caller
    geometry, match report or label substitutes for verified bytes.
    """
    base = {"synthetic_only": True, "decision": "HOLD", "customer_publication": False,
            "live_authorized": False, "absence_verified": False,
            "coverage_verified": False}
    gate, decoded, pins = _capture_handoff(
        generation=generation, own_scope=own_scope, adjacent_scope=adjacent_scope,
        earliest=earliest, latest=latest, expected=expected, observed=observed)
    if gate["status"] == "blocked":
        return {**base, "status": "blocked", "reason": gate["reason"], "zones": {}}
    own = decoded.get(("own", "property"))
    if not _identifier(expected_reference) or not own or any(
            row["reference"] != expected_reference for row in own):
        return {**base, "status": "blocked", "reason": "own_reference_unverified",
                "zones": {}}
    adjacent = decoded.get(("adjacent", "property"))
    selected = {"own": own}
    membership = {"status": "not_requested" if adjacent_scope is None else "unknown"}
    if adjacent_scope is not None and adjacent:
        try:
            result = _classify_neighbors(expected_reference, own, adjacent,
                                         pins["own", "property"], pins["adjacent", "property"])
            if result["status"] != "complete":
                raise ValueError("classification incomplete")
            references = {row["reference"] for row in adjacent}
            hits = {}
            for row in result["hits"]:
                ref, relation = row["reference"], row["relation"]
                if (ref not in references or ref in hits or relation not in
                        {"shared_boundary", "point_contact", "overlap_review", "nearby"}):
                    raise ValueError("invalid classification")
                hits[ref] = relation
            counts = {relation: sum(v == relation for v in hits.values()) for relation in
                      ("shared_boundary", "point_contact", "overlap_review", "nearby")}
            counts["outside"] = len(references) - len(hits)
            allowed = {ref for ref, r in hits.items() if r == "shared_boundary"}
            selected["adjacent"] = [row for row in adjacent if row["reference"] in allowed]
            membership = {"status": "review_required" if counts["overlap_review"] else
                          "fixture_membership_checked", "relation_counts": counts}
        except Exception:
            # No partial classification or private exception details.
            membership = {"status": "unknown", "reason": "fixture_classification_failed"}
    zones = {}
    for zone, state in gate["zones"].items():
        if state["status"] == "not_requested":
            zones[zone] = {"status": "not_requested", "layers": {}}
            continue
        layers = {}
        parcels = selected.get(zone)
        for source, layer in state["layers"].items():
            out = {"status": "unknown", "presence": "unknown",
                   "input_status": layer["input_status"]}
            if not layer["eligible_for_fixture_matching"] or (zone, source) not in decoded:
                out["reason"] = "fixture_input_unverified"
            elif not parcels:
                out["reason"] = "no_verified_selected_fixture_properties"
            else:
                try:
                    events = decoded[zone, source]
                    pin = pins[zone, "property"]
                    grouped = _match(parcels, events, pin)
                    # Preserve cross-reference review in group evidence. Also
                    # report per-property counts by deterministic synthetic ordinal.
                    refs = sorted({row["reference"] for row in parcels})
                    properties = [
                        {"fixture_ordinal": index,
                         "evidence": grouped if len(refs) == 1 else _match(
                             [row for row in parcels if row["reference"] == ref], events, pin)}
                        for index, ref in enumerate(refs, 1)
                    ]
                except Exception:
                    out["reason"] = "fixture_match_failed"
                else:
                    out.update(status="fixture_matched", evidence=grouped,
                               properties=properties)
            layers[source] = out
        zones[zone] = {"status": ("fixture_matched" if all(
            item["status"] == "fixture_matched" for item in layers.values()) else "unknown"),
            "layers": layers, "ongoing_harvest": "unknown"}
    complete = (membership["status"] in ("not_requested", "fixture_membership_checked")
                and all(z["status"] in ("fixture_matched", "not_requested") for z in zones.values()))
    return {**base, "status": "fixture_matched" if complete else "partial",
            "neighbor_membership": membership, "zones": zones}


@dataclass(frozen=True)
class FixtureInventory:
    """Independent synthetic inventory assertion tied to an exact expected slot."""
    pin: FixturePin
    record_ids: tuple
    complete: bool


def _inventory_matches(inventory, pin, records):
    return (type(inventory) is FixtureInventory and type(inventory.pin) is FixturePin
            and all(type(getattr(inventory.pin, f.name)) is type(getattr(pin, f.name))
                    for f in fields(FixturePin))
            and inventory.pin == pin and inventory.complete is True
            and type(inventory.record_ids) is tuple
            and len(inventory.record_ids) <= MAX_RECORDS
            and all(_identifier(i) for i in inventory.record_ids)
            and len(set(inventory.record_ids)) == len(inventory.record_ids)
            and set(inventory.record_ids) == {row["id"] for row in records})


def _policy_time(value):
    return type(value) is int and 0 <= value <= 2**63 - 1


def _fixture_counts(evidence, count):
    """Check all event outcomes reconcile before any fixture-only interpretation."""
    allowed = {"matched", "multiple_matches_review", "subthreshold_overlap_only",
               "boundary_touch_only", "unmatched"}
    if (type(evidence) is not dict or set(evidence) != {
            "event_count", "parcel_feature_count", "status_counts"}
            or type(evidence["event_count"]) is not int or evidence["event_count"] != count
            or type(evidence["parcel_feature_count"]) is not int
            or not 1 <= evidence["parcel_feature_count"] <= MAX_RECORDS
            or type(evidence["status_counts"]) is not dict):
        return None
    counts = evidence["status_counts"]
    if (not set(counts) <= allowed or any(type(n) is not int or n <= 0
            for n in counts.values()) or sum(counts.values()) != count):
        return None
    return counts


def _fixture_outcome(counts):
    if counts is None:
        return "unknown"
    if counts.get("multiple_matches_review") or counts.get("subthreshold_overlap_only"):
        return "review_required"
    if counts.get("matched"):
        return "fixture_positive_intersection"
    if counts.get("boundary_touch_only"):
        return "fixture_boundary_contact_only"
    return "no_intersection_in_complete_fixture_scope"


def match_covered_fixture_handoff(*, expected_reference, generation, own_scope,
                                  adjacent_scope, as_of, max_age_by_source,
                                  max_layer_skew, expected, observed, inventories):
    """Fixture-only completeness/freshness policy on the same captured bytes.

    Inventory assertions and time limits are independently supplied synthetic
    inputs, not authenticated production census, clock or coverage evidence.
    Planned/completed remain independent, even when time-compatible. Never infer
    actual harvest presence, absence, completion, deletion or ongoing work.
    """
    base = {"synthetic_only": True, "decision": "HOLD", "customer_publication": False,
            "live_authorized": False, "absence_verified": False,
            "coverage_verified": False}
    blocked = {**base, "status": "blocked", "zones": {}}
    if (not _policy_time(as_of) or not _policy_time(max_layer_skew)
            or type(max_age_by_source) is not dict
            or set(max_age_by_source) != {"property", "planned", "completed"}
            or not all(_policy_time(v) for v in max_age_by_source.values())
            or type(expected) is not dict or type(observed) is not dict
            or type(inventories) is not dict):
        return {**blocked, "reason": "invalid_fixture_policy"}
    expected, observed, inventories = expected.copy(), observed.copy(), inventories.copy()
    max_age_by_source = max_age_by_source.copy()
    gate, decoded, pins = _capture_handoff(
        generation=generation, own_scope=own_scope, adjacent_scope=adjacent_scope,
        earliest=0, latest=as_of, expected=expected, observed=observed)
    if gate["status"] == "blocked":
        return {**blocked, "reason": gate["reason"]}
    if not set(inventories) <= set(pins):
        return {**blocked, "reason": "foreign_inventory_slot"}

    readiness = {}
    ready = {}
    for zone, state in gate["zones"].items():
        if state["status"] == "not_requested":
            continue
        readiness[zone] = {}
        for source in ("property", "planned", "completed"):
            key = zone, source
            pin = pins[key]
            status = (state["property_input_status"] if source == "property"
                      else state["layers"][source]["input_status"])
            if status == "outside_window":
                status = "future_snapshot"
            if status == "verified_fixture_bytes":
                if as_of - pin.observed_at > max_age_by_source[source]:
                    status = "stale_snapshot"
                elif key not in decoded:
                    status = "invalid_fixture_payload_or_scope"
                elif key not in inventories:
                    status = "missing_inventory"
                elif not _inventory_matches(inventories[key], pin, decoded[key]):
                    status = "inventory_unverified"
                else:
                    status = "complete_fresh_fixture_slot"
                    ready[key] = observed[key]
            readiness[zone][source] = status

    # Drop every nonqualified slot; re-run existing byte gate and matcher, not
    # a caller-provided report or separately reconstructed geometry.
    result = match_neighbor_fixture_handoff(
        expected_reference=expected_reference, generation=generation, own_scope=own_scope,
        adjacent_scope=adjacent_scope, earliest=0, latest=as_of, expected=pins, observed=ready)
    if result["status"] == "blocked":
        return {**blocked, "reason": result["reason"], "slot_status": readiness}

    zones = result["zones"]
    partial = result["status"] != "fixture_matched"
    for zone, state in zones.items():
        if state["status"] == "not_requested":
            continue
        outcomes = {}
        for source, layer in state["layers"].items():
            layer["fixture_outcome"] = "unknown"
            if layer["status"] == "fixture_matched":
                count = len(decoded[zone, source])
                counts = _fixture_counts(layer["evidence"], count)
                outcome = _fixture_outcome(counts)
                if (zone == "adjacent" and result["neighbor_membership"]["status"]
                        != "fixture_membership_checked"):
                    outcome = "review_required"
                # Group ambiguity or unreconciled counts withhold per-property claims.
                for prop in layer["properties"]:
                    prop["fixture_outcome"] = (
                        outcome if outcome in ("unknown", "review_required") else
                        _fixture_outcome(_fixture_counts(prop["evidence"], count)))
                if any(p["fixture_outcome"] in ("unknown", "review_required")
                       for p in layer["properties"]):
                    if outcome != "unknown":
                        outcome = "review_required"
                    for prop in layer["properties"]:
                        prop["fixture_outcome"] = outcome
                layer["fixture_outcome"] = outcome
            outcomes[source] = layer["fixture_outcome"]
        if any(outcome in ("unknown", "review_required") for outcome in outcomes.values()):
            state["comparison_status"] = "unknown"
            partial = True
        elif abs(pins[zone, "planned"].observed_at - pins[zone, "completed"].observed_at) > max_layer_skew:
            state["comparison_status"] = "snapshot_time_skew"
            partial = True
        else:
            state["comparison_status"] = "fixture_time_window_compatible"
    return {**base, "status": "partial" if partial else "fixture_matched",
            "slot_status": readiness, "neighbor_membership": result["neighbor_membership"],
            "zones": zones}


@dataclass(frozen=True)
class FixtureGenerationBundle:
    """Synthetic captured inputs; not a storage manifest or activation receipt."""
    generation: str
    expected: dict
    observed: dict
    inventories: dict


def _capture_generation(bundle):
    if (type(bundle) is not FixtureGenerationBundle
            or any(type(v) is not dict for v in
                   (bundle.expected, bundle.observed, bundle.inventories))):
        return None
    return FixtureGenerationBundle(bundle.generation, bundle.expected.copy(),
                                   bundle.observed.copy(), bundle.inventories.copy())


def _same_property_pins(left, right):
    """Compare exact existing fixture property pins, with strict field types."""
    return (type(left) is tuple and type(right) is tuple
            and 1 <= len(left) == len(right) <= 2
            and all(type(a) is FixturePin and type(b) is FixturePin
                    and all(type(getattr(a, f.name)) is type(getattr(b, f.name))
                            for f in fields(FixturePin)) and a == b
                    for a, b in zip(left, right)))


def _property_pins(bundle, adjacent_scope):
    zones = ("own",) if adjacent_scope is None else ("own", "adjacent")
    return tuple(bundle.expected.get((zone, "property")) for zone in zones)


def _canonical_events(records):
    # Event IDs are unique from the existing decoder. Allow only row order
    # changes, not coordinate, geometry or other record value changes.
    return tuple(sorted(json.dumps(row, sort_keys=True, separators=(",", ":"),
                                   ensure_ascii=True, allow_nan=False)
                        for row in records))


def rehearse_fixture_generation_switch(*, predecessor, candidate, expected_active_pins,
                                        observed_before_pins, observed_after_pins,
                                        candidate_predecessor_pins, expected_reference,
                                        own_scope, adjacent_scope, as_of,
                                        max_age_by_source, max_layer_skew):
    """Model a two-generation read/qualify/switch without modifying any pointer.

    The caller provides all observations and pins independently; this is neither
    a coherent remote read nor CAS, replay protection, authenticated approval,
    retained-version proof or immutable journal. Same snapshots must be rebound
    to the new generation without changing event contents. No event diff,
    alerts, deletion, activation or production release is ever performed.
    """
    base = {"synthetic_only": True, "decision": "HOLD", "customer_publication": False,
            "live_authorized": False, "absence_verified": False, "coverage_verified": False,
            "activation_performed": False, "pointer_write_performed": False,
            "events_emitted": 0, "comparison_eligible": False,
            "fixture_switch_eligible": False, "modeled_selection": "unknown",
            "rebaseline_required": False, "predecessor_fixture_qualified": False}
    blocked = {**base, "status": "blocked"}
    old, new = _capture_generation(predecessor), _capture_generation(candidate)
    if old is None or type(max_age_by_source) is not dict:
        return {**blocked, "reason": "invalid_predecessor_bundle_or_policy"}
    max_age_by_source = max_age_by_source.copy()
    if not (_same_property_pins(expected_active_pins, _property_pins(old, adjacent_scope))
            and _same_property_pins(expected_active_pins, observed_before_pins)
            and _same_property_pins(expected_active_pins, observed_after_pins)):
        return {**blocked, "reason": "active_fixture_pin_mismatch_or_drift"}

    def assess(bundle):
        result = match_covered_fixture_handoff(
            expected_reference=expected_reference, generation=bundle.generation,
            own_scope=own_scope, adjacent_scope=adjacent_scope, as_of=as_of,
            max_age_by_source=max_age_by_source, max_layer_skew=max_layer_skew,
            expected=bundle.expected, observed=bundle.observed, inventories=bundle.inventories)
        if result["status"] != "fixture_matched":
            return None
        # Compare actual independently verified decoded event records, not
        # aggregate match counts or caller-provided outcome labels.
        gate, decoded, pins = _capture_handoff(
            generation=bundle.generation, own_scope=own_scope, adjacent_scope=adjacent_scope,
            earliest=0, latest=as_of, expected=bundle.expected, observed=bundle.observed)
        if gate["status"] != "verified_fixture_inputs" or set(decoded) != set(pins):
            return None
        return decoded, pins

    previous = assess(old)
    if previous is None:
        return {**blocked, "reason": "predecessor_fixture_unqualified"}
    preserved = {**base, "status": "candidate_withheld",
                 "modeled_selection": "predecessor", "predecessor_fixture_qualified": True}
    if new is None or new.generation == old.generation:
        return {**preserved, "reason": "invalid_or_reused_candidate_generation"}
    if not _same_property_pins(expected_active_pins, candidate_predecessor_pins):
        return {**preserved, "reason": "candidate_predecessor_mismatch"}

    target = assess(new)
    if target is None:
        return {**preserved, "reason": "candidate_fixture_unqualified"}
    old_decoded, old_pins = previous
    new_decoded, new_pins = target
    for key in old_pins:
        if key[1] == "property":
            continue
        a, b = old_pins[key], new_pins[key]
        if (a.revision != b.revision or a.observed_at != b.observed_at
                or _canonical_events(old_decoded[key]) != _canonical_events(new_decoded[key])):
            return {**preserved, "reason": "source_snapshot_changed_during_fixture_rotation"}
    # A new cadastral generation can change spatial matches without any new
    # forestry event. Rebaseline silently; never compare counts across it.
    return {**base, "status": "fixture_switch_eligible",
            "fixture_switch_eligible": True, "modeled_selection": "candidate",
            "predecessor_fixture_qualified": True, "rebaseline_required": True}


# Bounded offline checkpoint rehearsal; never a production archive or watch.
MAX_HISTORY_ENTRIES = 16
MAX_CHECKPOINT_BYTES = 65536


def _checkpoint_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _checkpoint_digest(raw):
    import hashlib
    return hashlib.sha256(raw).hexdigest()


def _checkpoint_slots(decoded, pins):
    from dataclasses import asdict
    return {f"{z}/{s}": {"pin": asdict(pins[z, s]),
                         "records": ({} if s == "property" else {
                             _checkpoint_digest(row["id"].encode("ascii")):
                             _checkpoint_digest(_checkpoint_bytes(row))
                             for row in decoded[z, s]})}
            for z, s in sorted(pins)}


def _checkpoint_hex(value, size):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{%d}" % size, value) is not None


def _valid_checkpoint_slots(slots, context):
    from scripts.property_snapshot_handoff import _pin_valid
    scopes = {"own": context["own_scope"]}
    if context["adjacent_scope"] is not None:
        scopes["adjacent"] = context["adjacent_scope"]
    if type(slots) is not dict or set(slots) != {
            f"{z}/{s}" for z in scopes for s in ("property", "planned", "completed")}:
        return False
    for key, slot in slots.items():
        z, s = key.split("/")
        if type(slot) is not dict or set(slot) != {"pin", "records"}:
            return False
        try:
            if type(slot["pin"]) is not dict:
                return False
            pin = FixturePin(**slot["pin"])
        except TypeError:
            return False
        if (not _pin_valid(pin, s, scopes[z], context["generation"])
                or not pin.complete or not pin.qa_passed):
            return False
        records = slot["records"]
        if (type(records) is not dict or len(records) > MAX_RECORDS
                or (s == "property" and records)
                or any(not _checkpoint_hex(k, 64) or not _checkpoint_hex(v, 64)
                       for k, v in records.items())):
            return False
    if "adjacent" in scopes:
        for s in ("property", "planned", "completed"):
            a, b = slots["own/"+s]["pin"], slots["adjacent/"+s]["pin"]
            if (a["revision"], a["observed_at"]) != (b["revision"], b["observed_at"]):
                return False
    return True


def _checkpoint_transition(previous, current, seen):
    """Same property bytes/pins only; source revisions cannot recur."""
    changed = False
    for key, slot in current.items():
        old = previous[key]
        if slot == old:
            continue
        if key.endswith("/property"):
            return "property_pin_changed_rebaseline_required"
        a, b = old["pin"], slot["pin"]
        if (b["observed_at"] <= a["observed_at"] or b["revision"] in seen[key]):
            return "source_revision_or_time_not_advanced"
        changed = True
    return "advanced" if changed else "unchanged"


def rehearse_fixture_snapshot_history(*, bundle, history, expected_head_sha256,
                                       expected_reference, own_scope, adjacent_scope,
                                       as_of, max_age_by_source, max_layer_skew):
    """Return one bounded canonical checkpoint proposal, never write history.

    Caller supplies immutable prior entries and an independently remembered
    synthetic head digest (None means explicit genesis). Full chain replay is
    required; correlated rollback of the history AND head remains undetectable.
    Same generation only. Counts are scoped source-record diagnostics, NOT
    matched-event transitions, deletions, presence, or alert eligibility.
    """
    base = {"synthetic_only": True, "decision": "HOLD", "live_authorized": False,
            "customer_publication": False, "absence_verified": False,
            "coverage_verified": False, "events_emitted": 0,
            "checkpoint": None, "checkpoint_sha256": None, "source_counts": {}}
    def blocked(reason):
        return {**base, "status": "blocked", "reason": reason}
    captured = _capture_generation(bundle)
    if (captured is None or type(history) is not tuple
            or len(history) > MAX_HISTORY_ENTRIES
            or (not history and expected_head_sha256 is not None)
            or (history and not _checkpoint_hex(expected_head_sha256, 64))):
        return blocked("invalid_history_input")
    # Use existing qualification on captured immutable payloads, then replay
    # actual verified records rather than trusting caller summary labels.
    qualified = match_covered_fixture_handoff(
        expected_reference=expected_reference, generation=captured.generation,
        own_scope=own_scope, adjacent_scope=adjacent_scope, as_of=as_of,
        max_age_by_source=max_age_by_source, max_layer_skew=max_layer_skew,
        expected=captured.expected, observed=captured.observed,
        inventories=captured.inventories)
    if qualified["status"] != "fixture_matched":
        return blocked("fixture_snapshot_unqualified")
    gate, decoded, pins = _capture_handoff(
        generation=captured.generation, own_scope=own_scope, adjacent_scope=adjacent_scope,
        earliest=0, latest=as_of, expected=captured.expected, observed=captured.observed)
    if gate["status"] != "verified_fixture_inputs" or set(decoded) != set(pins):
        return blocked("fixture_snapshot_unqualified")
    context = dict(generation=captured.generation, reference=expected_reference,
                   own_scope=own_scope, adjacent_scope=adjacent_scope)
    current = _checkpoint_slots(decoded, pins)
    seen = {key:set() for key in current}
    previous = None
    head = None
    for index, raw in enumerate(history):
        if type(raw) is not bytes or not 0 < len(raw) <= MAX_CHECKPOINT_BYTES:
            return blocked("invalid_history_entry")
        try:
            entry = json.loads(raw.decode("ascii"), object_pairs_hook=_unique_pairs,
                               parse_constant=_reject_constant)
            if (type(entry) is not dict or set(entry) != {
                    "schema", "sequence", "previous_sha256", "context", "slots"}
                    or type(entry["schema"]) is not int or entry["schema"] != 1
                    or type(entry["sequence"]) is not int or entry["sequence"] != index+1
                    or entry["previous_sha256"] != head
                    or entry["context"] != context or _checkpoint_bytes(entry) != raw
                    or not _valid_checkpoint_slots(entry["slots"], context)):
                return blocked("invalid_history_chain_or_context")
        except (ValueError, TypeError, RecursionError, OverflowError):
            return blocked("invalid_history_entry")
        slots = entry["slots"]
        if previous is not None and _checkpoint_transition(previous, slots, seen) != "advanced":
            return blocked("invalid_history_transition")
        for key, slot in slots.items():
            seen[key].add(slot["pin"]["revision"])
        previous, head = slots, _checkpoint_digest(raw)
    if head != expected_head_sha256:
        return blocked("history_head_mismatch")
    counts = {}
    if previous is not None:
        transition = _checkpoint_transition(previous, current, seen)
        if transition == "unchanged":
            return {**base, "status": "unchanged"}
        if transition != "advanced":
            return blocked(transition)
        for key, slot in current.items():
            if key.endswith("/property"):
                continue
            old, new = previous[key]["records"], slot["records"]
            counts[key] = {"added_source_records": len(set(new)-set(old)),
                           "changed_source_records": sum(old[k] != new[k] for k in old.keys() & new.keys()),
                           "missing_source_records": len(set(old)-set(new))}
    if len(history) >= MAX_HISTORY_ENTRIES:
        return blocked("history_capacity_reached")
    raw = _checkpoint_bytes(dict(schema=1, sequence=len(history)+1, previous_sha256=head,
                                 context=context, slots=current))
    if len(raw) > MAX_CHECKPOINT_BYTES:
        return blocked("checkpoint_capacity_reached")
    return {**base, "status": "silent_baseline" if previous is None else "fixture_refresh",
            "checkpoint": raw, "checkpoint_sha256": _checkpoint_digest(raw),
            "source_counts": counts}


def rehearse_fixture_history_rebaseline(*, predecessor, candidate, history,
                                         expected_head_sha256, expected_active_pins,
                                         observed_before_pins, observed_after_pins,
                                         candidate_predecessor_pins, expected_reference,
                                         own_scope, adjacent_scope, as_of,
                                         max_age_by_source, max_layer_skew):
    """Propose a silent, explicitly linked generation boundary; no writes.

    Existing history must replay to the exact qualified predecessor (not an
    uncommitted refresh). Reuses the existing rotation model and new genesis
    gate. The digest receipt binds bytes, not real approval or activation.
    """
    base = {"synthetic_only": True, "decision": "HOLD", "live_authorized": False,
            "customer_publication": False, "absence_verified": False,
            "coverage_verified": False, "events_emitted": 0,
            "comparison_eligible": False, "source_counts": {},
            "transition": None, "transition_sha256": None,
            "checkpoint": None, "checkpoint_sha256": None}
    def blocked(reason):
        return {**base, "status": "blocked", "reason": reason}
    old, new = _capture_generation(predecessor), _capture_generation(candidate)
    if (old is None or new is None or type(history) is not tuple or not history
            or not _checkpoint_hex(expected_head_sha256, 64)
            or type(max_age_by_source) is not dict):
        return blocked("missing_committed_predecessor_history")
    policy = dict(expected_reference=expected_reference, own_scope=own_scope,
                  adjacent_scope=adjacent_scope, as_of=as_of,
                  max_age_by_source=max_age_by_source.copy(), max_layer_skew=max_layer_skew)
    previous = rehearse_fixture_snapshot_history(
        bundle=old, history=history, expected_head_sha256=expected_head_sha256, **policy)
    if previous["status"] != "unchanged":
        return blocked("predecessor_history_not_exact")
    switch = rehearse_fixture_generation_switch(
        predecessor=old, candidate=new, expected_active_pins=expected_active_pins,
        observed_before_pins=observed_before_pins, observed_after_pins=observed_after_pins,
        candidate_predecessor_pins=candidate_predecessor_pins, **policy)
    if not switch["fixture_switch_eligible"] or not switch["rebaseline_required"]:
        return blocked("generation_switch_unqualified")
    genesis = rehearse_fixture_snapshot_history(
        bundle=new, history=(), expected_head_sha256=None, **policy)
    if genesis["status"] != "silent_baseline":
        return blocked("candidate_genesis_unqualified")
    transition = _checkpoint_bytes(dict(
        schema=1, kind="synthetic_generation_rebaseline", reference=expected_reference,
        own_scope=own_scope, adjacent_scope=adjacent_scope,
        predecessor_generation=old.generation, predecessor_head_sha256=expected_head_sha256,
        predecessor_entries=len(history), candidate_generation=new.generation,
        candidate_genesis_sha256=genesis["checkpoint_sha256"]))
    return {**base, "status": "silent_rebaseline_proposed",
            "transition": transition, "transition_sha256": _checkpoint_digest(transition),
            "checkpoint": genesis["checkpoint"], "checkpoint_sha256": genesis["checkpoint_sha256"]}


def verify_fixture_history_rebaseline(*, observed_transition, observed_checkpoint,
                                       expected_transition_sha256, **proposal_inputs):
    """Verify a locally observed pair against independently expected intent.

    Recompute the exact proposal, including prior-chain replay. Empty pair
    means not observed (HOLD), never permission to reset or retry. A partial,
    corrupt or wrong pair is unknown. A verified pair is not a storage
    transaction receipt, trusted current pointer, or durable retention proof.
    No baseline is installed and no checkpoint or event is emitted here.
    """
    base = {"synthetic_only": True, "decision": "HOLD", "live_authorized": False,
            "customer_publication": False, "absence_verified": False,
            "coverage_verified": False, "events_emitted": 0,
            "comparison_eligible": False, "source_counts": {},
            "checkpoint": None, "transition": None, "pair_verified": False}
    if not _checkpoint_hex(expected_transition_sha256, 64):
        return {**base, "status": "blocked", "reason": "missing_independent_transition_pin"}
    proposal = rehearse_fixture_history_rebaseline(**proposal_inputs)
    if (proposal["status"] != "silent_rebaseline_proposed"
            or proposal["transition_sha256"] != expected_transition_sha256):
        return {**base, "status": "blocked", "reason": "transition_intent_unqualified"}
    if observed_transition is None and observed_checkpoint is None:
        return {**base, "status": "pair_not_observed", "reason": "no_automatic_retry"}
    if (type(observed_transition) is not bytes or type(observed_checkpoint) is not bytes
            or observed_transition != proposal["transition"]
            or observed_checkpoint != proposal["checkpoint"]):
        return {**base, "status": "blocked", "reason": "transition_or_genesis_mismatch"}
    return {**base, "status": "fixture_rebaseline_pair_verified", "pair_verified": True,
            "verified_transition_sha256": expected_transition_sha256,
            "verified_checkpoint_sha256": proposal["checkpoint_sha256"]}
