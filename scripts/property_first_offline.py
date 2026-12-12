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
    return analyze_property_layers(reference, selected, layers)


def analyze_property_layers(reference, selected, layers):
    """Shared layer analysis for already validated synthetic property areas."""
    result = {"status": "blocked", "customer_publication": False, "layers": {}}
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


def search_property_surroundings(connection, designation, parcels, layers, *,
                                 package_code, archive_sha256, parcel_scope_complete,
                                 crs, distance_m, include_point_contact=False,
                                 include_nearby=False):
    """Compose the existing resolver, neighbor classification and layer analysis."""
    blocked = {"status": "blocked", "customer_publication": False}
    if type(include_point_contact) is not bool or type(include_nearby) is not bool:
        return {**blocked, "reason": "invalid_selection"}
    if crs != "EPSG:3006":
        return {**blocked, "reason": "unsupported_crs"}
    if parcel_scope_complete is not True:
        return {**blocked, "reason": "incomplete_scope"}
    if any(p.get("source", {}).get("package_municipality_code") != package_code
           or p.get("source", {}).get("archive_sha256") != archive_sha256
           for p in parcels):
        return {**blocked, "reason": "package_provenance_mismatch"}
    own = search_property(connection, designation, parcels, layers,
                          package_code=package_code, archive_sha256=archive_sha256,
                          parcel_scope_complete=parcel_scope_complete)
    if own["status"] == "blocked":
        return {**blocked, "reason": own["reason"]}
    neighbors = find_property_neighbors(own["reference"], parcels,
                                        scope_complete=parcel_scope_complete,
                                        crs=crs, distance_m=distance_m)
    if neighbors["status"] != "complete":
        return neighbors
    relations = {"shared_boundary"}
    if include_point_contact:
        relations.add("point_contact")
    if include_nearby:
        relations.add("nearby")
    results = [{"relation": "selected_property", **own}]
    review = []
    for hit in neighbors["hits"]:
        if hit["relation"] == "overlap_review":
            review.append(hit)
        elif hit["relation"] in relations:
            selected = [p for p in parcels
                        if p["registerenhetsreferens"] == hit["reference"]]
            analysis = analyze_property_layers(hit["reference"], selected, layers)
            results.append({**hit, **analysis})
    return {"status": "complete" if not review and all(
                r["status"] == "complete" for r in results) else "partial",
            "customer_publication": False, "reference": own["reference"],
            "selection": {"distance_m": distance_m,
                          "include_point_contact": include_point_contact,
                          "include_nearby": include_nearby},
            "properties": results, "review": review}


def selection_v1(mode, buffer_m=0):
    """Serializable selection parameters shared by search and future watches."""
    if mode not in ("property", "adjacent", "buffer"):
        raise ValueError("invalid mode")
    if type(buffer_m) is not int:
        raise ValueError("buffer must be integer metres")
    if mode == "buffer":
        if not 1 <= buffer_m <= 500:
            raise ValueError("buffer outside 1–500 metres")
    elif buffer_m != 0:
        raise ValueError("buffer only valid in buffer mode")
    return {"version": 1, "mode": mode, "buffer_m": buffer_m}


def search_selection_v1(connection, designation, parcels, layers, *,
                        package_code, archive_sha256, parcel_scope_complete,
                        crs, selection):
    """Offline selection proof; buffer measures area in derived search geometry."""
    blocked = {"status": "blocked", "customer_publication": False}
    try:
        if selection != selection_v1(selection["mode"], selection["buffer_m"]):
            raise ValueError("invalid selection")
        if type(selection["version"]) is not int:
            raise ValueError("invalid version")
    except (ValueError, KeyError, TypeError):
        return {**blocked, "reason": "invalid_selection"}
    if crs != "EPSG:3006":
        return {**blocked, "reason": "unsupported_crs"}
    args = dict(package_code=package_code, archive_sha256=archive_sha256,
                parcel_scope_complete=parcel_scope_complete)
    if selection["mode"] == "adjacent":
        result = search_property_surroundings(
            connection, designation, parcels, layers, crs=crs, distance_m=0, **args)
    else:
        result = search_property(connection, designation, parcels, layers, **args)
        if selection["mode"] == "buffer" and result["status"] != "blocked":
            reference = result["reference"]
            try:
                derived = [
                    {**p, "geometry": p["geometry"].buffer(selection["buffer_m"])}
                    for p in parcels if p["registerenhetsreferens"] == reference
                ]
                if any(not p["geometry"].is_valid or p["geometry"].is_empty
                       for p in derived):
                    return {**blocked, "reason": "invalid_buffer_geometry"}
                result = analyze_property_layers(reference, derived, layers)
            except GEOSException:
                return {**blocked, "reason": "geometry_operation_failed"}
            result["area_basis"] = "property_plus_buffer"
    return {**result, "selection": dict(selection)}
