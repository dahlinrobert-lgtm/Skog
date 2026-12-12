#!/usr/bin/env python3
"""Read-only, aggregate-only diagnostics for invalid national harvest geometries.

The source export is never modified. The report deliberately excludes source IDs,
attributes, coordinate values, WKT/WKB and raw geometry objects.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import shapely
from shapely.geometry import shape

EXPECTED_RECORDS = 133809
EXPECTED_CANONICAL_SHA256 = "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325"
EXPECTED_INVALID_COUNT = 8


def _canonical_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _reason_category(reason: str) -> str:
    # Shapely validity reasons often append offending coordinates in square
    # brackets. Keep the stable text before that suffix only.
    category = reason.split("[", 1)[0].strip()
    category = re.sub(r"\s+", " ", category)
    return category or "unspecified_invalidity"


def _polygon_structure(geom) -> tuple[int, int, int]:
    polygons = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    interiors = sum(len(poly.interiors) for poly in polygons)
    exterior_points = sum(len(poly.exterior.coords) for poly in polygons)
    interior_points = sum(len(ring.coords) for poly in polygons for ring in poly.interiors)
    return len(polygons), interiors, exterior_points + interior_points


def diagnose(export_path: str | Path, *, expected_records: int = EXPECTED_RECORDS,
             expected_hash: str = EXPECTED_CANONICAL_SHA256,
             expected_invalid: int | None = EXPECTED_INVALID_COUNT) -> dict[str, Any]:
    source = Path(export_path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    digest = _canonical_hash(payload)
    if expected_hash and digest != expected_hash:
        raise ValueError("canonical SHA-256 mismatch; refusing geometry diagnostics")
    features = (payload.get("cutting_notifications") or {}).get("features")
    if not isinstance(features, list) or len(features) != expected_records:
        raise ValueError("feature count/type mismatch; refusing geometry diagnostics")

    invalid = []
    reason_counts: collections.Counter[str] = collections.Counter()
    type_counts: collections.Counter[str] = collections.Counter()
    for ordinal, feature in enumerate(features, start=1):
        raw_geometry = feature.get("geometry")
        if not isinstance(raw_geometry, dict):
            raise ValueError("missing or malformed geometry encountered; census precondition changed")
        geom = shape(raw_geometry)
        if geom.is_empty:
            raise ValueError("empty geometry encountered; census precondition changed")
        if geom.is_valid:
            continue
        reason = shapely.is_valid_reason(geom)
        category = _reason_category(reason)
        polygons, holes, coordinate_count = _polygon_structure(geom)
        row = {
            "feature_ordinal": ordinal,
            "geometry_type": geom.geom_type,
            "reason_category": category,
            "polygon_component_count": polygons,
            "interior_ring_count": holes,
            "coordinate_count": coordinate_count,
            "area_source_units_squared": round(float(geom.area), 6),
        }
        invalid.append(row)
        reason_counts[category] += 1
        type_counts[geom.geom_type] += 1

    if expected_invalid is not None and len(invalid) != expected_invalid:
        raise ValueError(
            f"invalid geometry count changed: expected {expected_invalid}, got {len(invalid)}"
        )

    return {
        "report_format": "skogskoll-national-harvest-geometry-diagnostics/v1",
        "status": "diagnostics_complete" if invalid else "no_invalid_geometries",
        "read_only": True,
        "source_snapshot_id": "20261202T180727Z",
        "record_count": len(features),
        "source_canonical_sha256": digest,
        "shapely_version": shapely.__version__,
        "invalid_geometry_count": len(invalid),
        "reason_category_counts": dict(sorted(reason_counts.items())),
        "invalid_geometry_type_counts": dict(sorted(type_counts.items())),
        "invalid_geometries": invalid,
        "source_archive_modified": False,
        "source_features_modified": False,
        "make_valid_applied": False,
        "raw_source_ids_in_report": False,
        "raw_attributes_in_report": False,
        "coordinate_values_in_report": False,
        "raw_geometries_in_report": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = diagnose(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "record_count": report["record_count"],
        "invalid_geometry_count": report["invalid_geometry_count"],
        "reason_category_counts": report["reason_category_counts"],
        "source_archive_modified": False,
        "raw_source_ids_in_report": False,
        "coordinate_values_in_report": False,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
