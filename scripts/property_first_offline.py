"""Offline property-first integration proof; not a customer API."""
import math
from collections import defaultdict

from shapely.ops import unary_union
from shapely.errors import GEOSException

from scripts.resolve_lantmateriet_property import resolve_connection
from scripts.match_forest_events_to_cadastral_areas import (
    match_event_features, semantic_exclusion, TARGET_LAYER,
)


def search_property(connection, designation, parcels, layers, *,
                    package_code, archive_sha256, parcel_scope_complete):
    """Use one explicitly complete synthetic package; never publish results."""
    result = {"status": "blocked", "customer_publication": False, "layers": {}}
    if parcel_scope_complete is not True:
        return {**result, "reason": "incomplete_parcel_scope"}
    resolved = resolve_connection(connection, designation, package_code, archive_sha256)
    if resolved["status"] != "resolved":
        return {**result, "reason": resolved["status"]}
    candidate = resolved["candidates"][0]
    reference = candidate["registerenhetsreferens"]
    expected = [r["source"] for r in candidate["representations"]
                if r["source"]["layer"] == TARGET_LAYER]
    selected = [p for p in parcels if p.get("registerenhetsreferens") == reference]
    def key(source):
        return tuple(source[k] for k in ("package_municipality_code", "archive_sha256", "layer", "fid"))
    expected_keys = [key(s) for s in expected]
    actual_keys = [key(p["source"]) for p in selected]
    if (not expected_keys or len(set(expected_keys)) != len(expected_keys)
            or sorted(expected_keys) != sorted(actual_keys)):
        return {**result, "reason": "area_provenance_mismatch"}
    if any(semantic_exclusion(p) or p.get("exclusion_class") for p in selected):
        return {**result, "reason": "special_area_requires_review"}
    if any(p.get("geometry") is None or p["geometry"].is_empty
           or p["geometry"].geom_type != "Polygon" or not p["geometry"].is_valid
           or p["geometry"].area <= 0 for p in selected):
        return {**result, "reason": "invalid_parcel_geometry"}
    if set(layers) != {"planned", "completed"}:
        return {**result, "reason": "missing_layer"}
    result["reference"] = reference
    result["area_feature_count"] = len(selected)
    for name, layer in sorted(layers.items()):
        if layer.get("status") != "complete":
            result["layers"][name] = {"status": "incomplete"}
            continue
        if layer.get("customer_visibility") != "approved" or not layer.get("rights_evidence_ref"):
            result["layers"][name] = {"status": "rights_blocked"}
            continue
        if layer.get("crs") != "EPSG:3006":
            result["layers"][name] = {"status": "unsupported_crs"}
            continue
        events = layer["events"]
        ids = [e.get("id") for e in events]
        if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
            result["layers"][name] = {"status": "invalid_event_identity"}
            continue
        try:
            report = match_event_features(events, selected, event_crs="EPSG:3006",
                                          min_intersection_area_m2=0)
        except (ValueError, TypeError, KeyError, GEOSException):
            result["layers"][name] = {"status": "invalid_event_geometry"}
            continue
        hits = []
        for row in report["results"]:
            if row["status"] == "matched":
                area = row["area_distribution"]["property_shares"][0]["unique_intersection_area_m2"]
                hits.append({"event_id": row["event_id"], "relation": "positive_area",
                             "area_m2": area, "area_ha": area / 10000,
                             "area_below_reporting_precision": area == 0})
            elif row["status"] == "boundary_touch_only":
                hits.append({"event_id": row["event_id"], "relation": "boundary_touch",
                             "area_m2": 0, "area_ha": 0})
        result["layers"][name] = {"status": "complete", "hits": hits}
    result["status"] = ("complete" if all(l["status"] == "complete"
                        for l in result["layers"].values()) else "partial")
    return result


def find_property_neighbors(reference, parcels, *, scope_complete, crs, distance_m):
    """Synthetic complete-scope proof, not legal boundary determination."""
    blocked = {"status": "blocked", "customer_publication": False}
    if scope_complete is not True:
        return {**blocked, "reason": "incomplete_scope"}
    if crs != "EPSG:3006":
        return {**blocked, "reason": "unsupported_crs"}
    if (isinstance(distance_m, bool) or not isinstance(distance_m, (int, float))
            or not math.isfinite(distance_m) or distance_m < 0):
        return {**blocked, "reason": "invalid_distance"}
    groups = defaultdict(list)
    seen = set()
    for p in parcels:
        if semantic_exclusion(p) or p.get("exclusion_class"):
            return {**blocked, "reason": "special_area_requires_review"}
        g = p.get("geometry")
        if (g is None or g.is_empty or g.geom_type != "Polygon"
                or not g.is_valid or g.area <= 0):
            return {**blocked, "reason": "invalid_parcel_geometry"}
        try:
            source = p["source"]
            key = tuple(source[k] for k in ("package_municipality_code",
                                           "archive_sha256", "layer", "fid"))
        except KeyError:
            return {**blocked, "reason": "missing_provenance"}
        if key in seen or source["layer"] != TARGET_LAYER:
            return {**blocked, "reason": "invalid_provenance"}
        seen.add(key)
        groups[p["registerenhetsreferens"]].append(g)
    if reference not in groups:
        return {**blocked, "reason": "reference_not_found"}
    try:
        target = unary_union(groups[reference])
        hits = []
        for ref, geometries in sorted(groups.items()):
            if ref == reference:
                continue
            other = unary_union(geometries)
            distance = target.distance(other)
            if distance > distance_m:
                continue
            shared = target.boundary.intersection(other.boundary).length
            overlap = target.intersection(other).area
            relation = ("overlap_review" if overlap > 0 else
                        "shared_boundary" if shared > 0 else
                        "point_contact" if target.touches(other) else "nearby")
            hits.append({"reference": ref, "relation": relation,
                         "distance_m": distance, "shared_boundary_m": shared,
                         "overlap_m2": overlap})
    except GEOSException:
        return {**blocked, "reason": "geometry_operation_failed"}
    return {"status": "complete", "customer_publication": False,
            "reference": reference, "distance_m": distance_m, "hits": hits}
