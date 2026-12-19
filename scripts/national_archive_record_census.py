"""Aggregate-only offline census of an already restored national state.

No file/network access or publication. Structural checks are not a topology,
CRS, identity stability, or source-date semantics attestation.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import date, datetime

from scripts.monitor_national import feature_id
from scripts.national_archive_record_normalizer import _oid, validate_restored_state

VERSION = "national-record-census-v1"
IDENTITIES = ("both_agree", "id_only", "objectid_only", "missing",
              "fallback_only", "invalid", "conflict", "producer_mismatch")
FORMATS = ("geojson_feature", "arcgis_candidate", "other")
GEOMETRIES = ("polygon_structural_ok", "multipolygon_structural_ok", "missing",
              "unsupported", "invalid_structure", "out_of_range")
DATES = ("missing", "null", "boolean", "integer", "number", "empty_string",
         "calendar_date", "offset_timestamp", "other_string", "other_type")
DATE_FIELDS = ("Avvdatum", "Inkomdatum")


def _counts(keys):
    return dict.fromkeys(keys, 0)


def _identity(feature, props):
    raw = [(label, value) for label, obj, key in
           (("id_only", feature, "id"), ("objectid_only", props, "OBJECTID"))
           if key in obj for value in (obj[key],)]
    if not raw:
        return ("fallback_only" if props.get("Beteckn") else "missing"), None
    try:
        ids = [_oid(value) for _, value in raw]
    except ValueError:
        return "invalid", None
    if len(set(ids)) != 1:
        return "conflict", None
    if feature_id(feature) != ids[0]:
        return "producer_mismatch", None
    return ("both_agree" if len(ids) == 2 else raw[0][0]), ids[0]


def _date_kind(props, key):
    if key not in props:
        return "missing"
    value = props[key]
    if value is None:
        return "null"
    if type(value) is bool:
        return "boolean"
    if type(value) is int:
        return "integer"
    if type(value) is float:
        return "number"
    if not isinstance(value, str):
        return "other_type"
    if not value:
        return "empty_string"
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            date.fromisoformat(value)
            return "calendar_date"
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value):
            datetime.fromisoformat(value.replace("Z", "+00:00"))
            return "offset_timestamp"
    except ValueError:
        pass
    return "other_string"


def _geometry(geometry, budget):
    if geometry is None:
        return "missing"
    if not isinstance(geometry, dict):
        return "invalid_structure"
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if kind not in ("Polygon", "MultiPolygon"):
        return "unsupported"
    if not isinstance(coordinates, list) or not coordinates:
        return "invalid_structure"
    polygons = [coordinates] if kind == "Polygon" else coordinates
    invalid = False
    out_of_range = False
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            invalid = True
            continue
        for ring in polygon:
            if not isinstance(ring, list):
                invalid = True
                continue
            budget[0] += len(ring)
            if budget[0] > budget[1]:
                raise ValueError("census_position_budget_exceeded")
            valid_positions = []
            for point in ring:
                if (not isinstance(point, list) or len(point) != 2
                        or any(type(v) not in (int, float) for v in point)):
                    invalid = True
                    continue
                x, y = point
                if not (-180 <= x <= 180 and -90 <= y <= 90):
                    out_of_range = True
                valid_positions.append((x, y))
            if (len(ring) < 4 or len(valid_positions) != len(ring)
                    or valid_positions[0] != valid_positions[-1]
                    or len(set(valid_positions)) < 3):
                invalid = True
    if invalid:
        return "invalid_structure"
    if out_of_range:
        return "out_of_range"
    return "polygon_structural_ok" if kind == "Polygon" else "multipolygon_structural_ok"


def _has_crs(obj):
    return isinstance(obj, dict) and any(k in obj for k in ("crs", "spatialReference"))


def census_restored_records(state, report, *, max_records, max_positions):
    """Return a complete aggregate observation or raise without partial counts.

    Limits bound record count and visited coordinate positions, not JSON decode,
    hash memory/bytes, total nesting, wall time or topology-engine resources.
    Input must already be decoded and supplied by a trusted offline caller.
    """
    if any(type(n) is not int or n <= 0 for n in (max_records, max_positions)):
        raise ValueError("invalid_census_budget")
    cuts = state.get("cutting_notifications") if isinstance(state, dict) else None
    features = cuts.get("features") if isinstance(cuts, dict) else None
    if isinstance(features, list) and len(features) > max_records:
        raise ValueError("census_record_budget_exceeded")
    features = validate_restored_state(state, report)
    identities, formats, geometries = map(_counts, (IDENTITIES, FORMATS, GEOMETRIES))
    dates = {key: _counts(DATES) for key in DATE_FIELDS}
    seen = Counter()
    budget = [0, max_positions]
    explicit_crs_records = 0
    malformed_properties = 0
    for item in features:
        feature = item if isinstance(item, dict) else {}
        props = feature.get("properties")
        if not isinstance(props, dict):
            malformed_properties += 1
            props = {}
        geometry = feature.get("geometry")
        if feature.get("type") == "Feature":
            formats["geojson_feature"] += 1
        elif "attributes" in feature or (isinstance(geometry, dict) and "rings" in geometry):
            formats["arcgis_candidate"] += 1
        else:
            formats["other"] += 1
        identity, identifier = _identity(feature, props)
        identities[identity] += 1
        if identifier is not None:
            seen[identifier] += 1
        geometries[_geometry(geometry, budget)] += 1
        if _has_crs(feature) or _has_crs(geometry):
            explicit_crs_records += 1
        for key in DATE_FIELDS:
            dates[key][_date_kind(props, key)] += 1
    return {
        "census_version": VERSION,
        "status": "complete",
        "source_snapshot_id": report["source_snapshot_id"],
        "source_captured_at_utc": report["source_captured_at_utc"],
        "state_sha256": report["canonical_sha256"],
        "record_count": len(features),
        "limits": {"max_records": max_records, "max_positions": max_positions},
        "visited_positions": budget[0],
        "identity": identities,
        "duplicate_id_groups": sum(n > 1 for n in seen.values()),
        "duplicate_extra_records": sum(n - 1 for n in seen.values()),
        "format": formats,
        "malformed_properties": malformed_properties,
        "geometry_structure": geometries,
        "crs": {"state_or_collection_declaration_present": _has_crs(state) or _has_crs(cuts),
                "records_with_declaration": explicit_crs_records,
                "axis_range_check": "longitude_latitude_assumption_only",
                "assessment": "not_assessed"},
        "topology": "not_assessed",
        "date_representations": dates,
        "date_semantics": "not_assessed",
        "cross_snapshot_identity": "not_assessed",
        "customer_visibility": "not_assessed",
        "rights_evidence_ref": None,
        "disposition": "hold",
    }
