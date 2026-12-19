"""Offline-only, aggregate topology candidate for trusted restored national data.

No repair, projection, file/network operations or publication. A positive planar
GEOS result is conditional on independently reviewed CRS/axis provenance, not a
geodetic, cross-feature, source-authenticity or customer-rights attestation.
"""
from __future__ import annotations

import math
import re

from scripts.monitor_national import canonical_hash
from scripts.national_archive_record_census import _geometry, _has_crs
from scripts.national_archive_record_normalizer import validate_restored_state

VERSION = "national-planar-topology-v1"
SHAPELY_VERSION = "2.2.0"  # existing requirements-lantmateriet-qa.txt pin
BUCKETS = ("valid_planar", "invalid_planar", "not_assessed_format",
           "not_assessed_crs_declaration", "not_assessed_structure",
           "not_assessed_extent")
PIN_FIELDS = {"source_snapshot_id", "source_captured_at_utc", "state_sha256",
              "record_count", "producer_revision", "evidence_sha256",
              "coordinate_reference", "axis_order", "encoding", "query_out_sr"}


def _validate_crs_pin(pin, report):
    # A trusted caller supplies independently reviewed evidence; the SHA binds
    # the caller's claim, not its authenticity or correct real coordinates.
    if (not isinstance(pin, dict) or set(pin) != PIN_FIELDS
            or any(pin[k] != report[r] for k, r in (
                ("source_snapshot_id", "source_snapshot_id"),
                ("source_captured_at_utc", "source_captured_at_utc"),
                ("state_sha256", "canonical_sha256"),
                ("record_count", "record_count")))
            or type(pin["record_count"]) is not int
            or pin["coordinate_reference"] != "OGC:CRS84"
            or pin["axis_order"] != "longitude_latitude"
            or pin["encoding"] != "geojson"
            or type(pin["query_out_sr"]) is not int or pin["query_out_sr"] != 4326
            or not isinstance(pin["producer_revision"], str)
            or not re.fullmatch(r"[0-9a-f]{40}", pin["producer_revision"])
            or not isinstance(pin["evidence_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", pin["evidence_sha256"])):
        raise ValueError("topology_crs_provenance_invalid")


def _load_engine():
    try:
        import shapely
        from shapely.geometry import shape
    except ImportError:
        raise ValueError("topology_engine_unavailable") from None
    if shapely.__version__ != SHAPELY_VERSION:
        raise ValueError("topology_engine_version_mismatch")
    geos = shapely.geos_version_string
    if not isinstance(geos, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", geos):
        raise ValueError("topology_engine_version_unknown")

    def valid(geometry):
        try:
            polygon = shape(geometry)
            return (polygon.geom_type == geometry["type"] and not polygon.is_empty
                    and bool(shapely.is_valid(polygon))
                    and math.isfinite(polygon.area) and polygon.area > 0)
        except Exception:
            # GEOS exception messages can contain coordinates. Do not expose.
            raise ValueError("topology_engine_failed") from None

    return valid, {"shapely_version": SHAPELY_VERSION, "geos_version": geos}


def _extent_supported(geometry):
    # Only called after strict 2D structure/range check. Avoid ambiguous
    # antimeridian/polar geometry; no unwrap, densification or reprojection.
    polygons = ([geometry["coordinates"]] if geometry["type"] == "Polygon"
                else geometry["coordinates"])
    xmin, xmax = 180, -180
    for polygon in polygons:
        for ring in polygon:
            for x, y in ring:
                if abs(y) == 90:
                    return False
                xmin, xmax = min(xmin, x), max(xmax, x)
    return xmax - xmin < 180


def assess_restored_topology(state, report, crs_pin, *, max_records, max_positions):
    """Complete aggregate observation or raise; no partial report on failure.

    Position/record budgets are not input bytes, RSS, recursion, GEOS runtime or
    wall-clock bounds. Caller must already have a trusted decoded state.
    """
    if any(type(n) is not int or n <= 0 for n in (max_records, max_positions)):
        raise ValueError("invalid_topology_budget")
    cuts = state.get("cutting_notifications") if isinstance(state, dict) else None
    candidate = cuts.get("features") if isinstance(cuts, dict) else None
    if isinstance(candidate, list) and len(candidate) > max_records:
        raise ValueError("topology_record_budget_exceeded")
    features = validate_restored_state(state, report)
    _validate_crs_pin(crs_pin, report)
    if _has_crs(state) or _has_crs(cuts):
        # Do not silently override an explicit legacy/alternate CRS member.
        raise ValueError("topology_collection_crs_declaration_unsupported")
    valid_geometry, engine = _load_engine()
    counts = dict.fromkeys(BUCKETS, 0)
    budget = [0, max_positions]
    for feature in features:
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            counts["not_assessed_format"] += 1
            continue
        geometry = feature.get("geometry")
        if _has_crs(feature) or _has_crs(geometry):
            counts["not_assessed_crs_declaration"] += 1
            continue
        structure = _geometry(geometry, budget)
        if structure not in ("polygon_structural_ok", "multipolygon_structural_ok"):
            counts["not_assessed_structure"] += 1
            continue
        if not _extent_supported(geometry):
            counts["not_assessed_extent"] += 1
            continue
        # The private adapter returns a strict bool. Unexpected result/error
        # invalidates the entire observation rather than silently counting zero.
        valid = valid_geometry(geometry)
        if type(valid) is not bool:
            raise ValueError("topology_engine_invalid_result")
        counts["valid_planar" if valid else "invalid_planar"] += 1
    return {
        "topology_version": VERSION,
        "status": "complete",
        "source_snapshot_id": report["source_snapshot_id"],
        "source_captured_at_utc": report["source_captured_at_utc"],
        "state_sha256": report["canonical_sha256"],
        "record_count": len(features),
        "crs_pin_sha256": canonical_hash(crs_pin),
        "crs_assessment": "conditional_on_trusted_provenance",
        "engine": engine,
        "limits": {"max_records": max_records, "max_positions": max_positions},
        "visited_positions": budget[0],
        "topology": counts,
        "topology_assessment": ("all_records_valid_planar_conditional"
                                if counts["valid_planar"] == len(features)
                                else "invalid_or_not_assessed_records"),
        "geodetic_topology": "not_assessed",
        "cross_feature_overlap": "not_assessed",
        "actual_axis_order": "not_assessed",
        "customer_visibility": "not_assessed",
        "rights_evidence_ref": None,
        "disposition": "hold",
    }
