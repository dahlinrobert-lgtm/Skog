"""Offline, aggregate-only Rike GeoPackage GEOS topology audit.

This examines the pinned administrative delivery without repairing geometry,
selecting a terrestrial boundary, exposing coordinates or modifying source data.
"""
from __future__ import annotations

import math
import sqlite3
from pathlib import Path

from shapely import from_wkb
from shapely.errors import GEOSException

from scripts.lantmateriet_rike_geometry_census import (
    ENVELOPE_BYTES, MAX_BLOB_BYTES, _header_status, _identifier,
)

REVIEWED_COUNTS = {"kommun": 290, "lan": 21, "rike": 1}
MAX_FEATURES = 1000


def _geometry_from_gpkg(blob: object) -> object:
    if _header_status(blob, srs_id=3006, expected_type="MULTIPOLYGON") != "header_ok":
        raise ValueError("Invalid GeoPackage header")
    # Header was checked before this function. Do not retain or print source WKB.
    envelope = (blob[3] >> 1) & 7
    offset = 8 + ENVELOPE_BYTES[envelope]
    return from_wkb(blob[offset:])


def audit_topology(path: str | Path, *, expected_counts: dict | None = None) -> dict:
    """Bounded, read-only GEOS checks; return aggregate figures only.

    The default counts pin observed current-version census #5. Any changed
    delivery is review-required; even a complete result is NOT a land mask.
    """
    expected = REVIEWED_COUNTS if expected_counts is None else expected_counts
    if not isinstance(expected, dict) or set(expected) != set(REVIEWED_COUNTS):
        raise ValueError("Unreviewed expected layer set")
    if any(type(n) is not int or n < 0 for n in expected.values()):
        raise ValueError("Invalid expected feature counts")
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError("GeoPackage must be a regular file")
    result = []
    total = 0
    with sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        declarations = db.execute(
            "SELECT table_name,column_name,geometry_type_name,srs_id "
            "FROM gpkg_geometry_columns ORDER BY table_name"
        ).fetchall()
        if len(declarations) != 3 or {r[0] for r in declarations} != set(REVIEWED_COUNTS):
            raise ValueError("Unreviewed GeoPackage layers")
        for table, column, kind, srs in declarations:
            if kind != "MULTIPOLYGON" or type(srs) is not int or srs != 3006:
                raise ValueError("Unreviewed geometry declaration")
            table_sql, column_sql = _identifier(table), _identifier(column)
            n = db.execute(f"SELECT COUNT(*) FROM {table_sql}").fetchone()[0]
            if type(n) is not int or n < 0 or n > MAX_FEATURES - total:
                raise ValueError("Feature limit exceeded")
            total += n
            categories = {
                "valid": 0, "invalid_header": 0, "invalid_wkb": 0,
                "unexpected_type": 0, "empty": 0, "has_z": 0,
                "invalid_topology": 0, "nonfinite_or_zero_area": 0,
            }
            area_m2 = 0.0
            components = 0
            holes = 0
            cursor = db.execute(f"SELECT {column_sql} FROM {table_sql}")
            for (blob,) in cursor:
                status = "valid"
                if not isinstance(blob, bytes) or len(blob) > MAX_BLOB_BYTES:
                    status = "invalid_header"
                else:
                    try:
                        geom = _geometry_from_gpkg(blob)
                    except ValueError:
                        status = "invalid_header"
                    except (GEOSException, TypeError):
                        status = "invalid_wkb"
                if status == "valid":
                    try:
                        if geom.geom_type != "MultiPolygon":
                            status = "unexpected_type"
                        elif geom.is_empty:
                            status = "empty"
                        elif geom.has_z:
                            status = "has_z"
                        elif not geom.is_valid:
                            status = "invalid_topology"
                        elif not math.isfinite(geom.area) or geom.area <= 0:
                            status = "nonfinite_or_zero_area"
                        else:
                            area_m2 += geom.area
                            components += len(geom.geoms)
                            holes += sum(len(poly.interiors) for poly in geom.geoms)
                    except (GEOSException, ValueError, OverflowError):
                        status = "invalid_topology"
                categories[status] += 1
            if sum(categories.values()) != n or not math.isfinite(area_m2):
                raise ValueError("Topology census mismatch")
            result.append({
                "table_name": table,
                "feature_count": n,
                "matches_reviewed_count": n == expected[table],
                **categories,
                "valid_area_km2": round(area_m2 / 1_000_000, 3),
                "valid_polygon_components": components,
                "valid_interior_rings": holes,
            })
    anomalies = sum(r[k] for r in result for k in (
        "invalid_header", "invalid_wkb", "unexpected_type", "empty",
        "has_z", "invalid_topology", "nonfinite_or_zero_area"
    ))
    counts_match = all(r["matches_reviewed_count"] for r in result)
    return {
        "status": "complete_topology_qa" if anomalies == 0 and counts_match else "requires_review",
        "layers": result,
        "total_features": total,
        "topology_anomaly_count": anomalies,
        "reviewed_feature_counts_match": counts_match,
        "geos_validity_checked": True,
        "cross_layer_coverage_checked": False,
        "administrative_semantics_verified": False,
        "land_boundary_verified": False,
        "source_authenticity_verified": False,
        "coordinates_or_feature_ids_exposed": False,
        "geometry_repaired": False,
        "azure_writes": 0,
        "customer_publication": False,
    }
