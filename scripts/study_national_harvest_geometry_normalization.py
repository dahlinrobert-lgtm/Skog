#!/usr/bin/env python3
"""Read-only in-memory make_valid study; never writes normalized source geometries."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import time
from pathlib import Path
from typing import Any

import shapely
from shapely import make_valid
from shapely.geometry import box, shape
from shapely.strtree import STRtree

EXPECTED_RECORDS = 133809
EXPECTED_CANONICAL_SHA256 = "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325"
EXPECTED_INVALID = 8


def canonical_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def component_counts(geom) -> tuple[int, int]:
    if geom.geom_type == "Polygon":
        return 1, 0
    if geom.geom_type == "MultiPolygon":
        return len(geom.geoms), 0
    polygon_count = 0
    non_polygon_count = 0
    for part in getattr(geom, "geoms", ()):
        if part.geom_type == "Polygon":
            polygon_count += 1
        elif part.geom_type == "MultiPolygon":
            polygon_count += len(part.geoms)
        else:
            non_polygon_count += 1
    return polygon_count, non_polygon_count


def synthetic_queries(bounds):
    minx, miny, maxx, maxy = bounds
    width, height = maxx - minx, maxy - miny
    queries = []
    for scale, fraction in (("small", .01), ("medium", .05), ("large", .20)):
        half_w, half_h = max(width * fraction / 2, 1e-9), max(height * fraction / 2, 1e-9)
        for position, fx, fy in (("southwest", .2, .2), ("centre", .5, .5), ("northeast", .8, .8)):
            cx, cy = minx + width * fx, miny + height * fy
            queries.append((f"{scale}_{position}", box(cx-half_w, cy-half_h, cx+half_w, cy+half_h)))
    return queries


def study(export_path: str | Path, *, expected_records: int = EXPECTED_RECORDS,
          expected_hash: str = EXPECTED_CANONICAL_SHA256,
          expected_invalid: int = EXPECTED_INVALID) -> dict[str, Any]:
    source = Path(export_path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    digest = canonical_hash(payload)
    if expected_hash and digest != expected_hash:
        raise ValueError("canonical SHA-256 mismatch; refusing normalization study")
    features = (payload.get("cutting_notifications") or {}).get("features")
    if not isinstance(features, list) or len(features) != expected_records:
        raise ValueError("feature count/type mismatch; refusing normalization study")

    originals, normalized = [], []
    original_types, normalized_types, reason_counts = collections.Counter(), collections.Counter(), collections.Counter()
    type_changes = component_changes = non_polygonal_outputs = invalid_count = 0
    raw_exceptions = raw_disagreements = raw_comparisons = 0
    bounds = []

    for feature in features:
        raw = feature.get("geometry")
        if not isinstance(raw, dict):
            raise ValueError("missing/malformed geometry; refusing normalization study")
        original = shape(raw)
        if original.is_empty:
            raise ValueError("empty geometry; refusing normalization study")
        originals.append(original)
        original_types[original.geom_type] += 1
        bounds.append(original.bounds)
        if original.is_valid:
            repaired = original
        else:
            invalid_count += 1
            reason_counts[shapely.is_valid_reason(original).split("[", 1)[0].strip()] += 1
            repaired = make_valid(original)
        if repaired.is_empty or not repaired.is_valid:
            raise ValueError("temporary normalized geometry is empty/invalid; fail closed")
        normalized.append(repaired)
        normalized_types[repaired.geom_type] += 1
        type_changes += repaired.geom_type != original.geom_type
        old_poly, old_nonpoly = component_counts(original)
        new_poly, new_nonpoly = component_counts(repaired)
        component_changes += (old_poly != new_poly or old_nonpoly != new_nonpoly)
        non_polygonal_outputs += bool(new_nonpoly)

    if invalid_count != expected_invalid:
        raise ValueError(f"invalid geometry count changed: expected {expected_invalid}, got {invalid_count}")
    overall_bounds = (min(b[0] for b in bounds), min(b[1] for b in bounds),
                      max(b[2] for b in bounds), max(b[3] for b in bounds))
    queries = synthetic_queries(overall_bounds)

    # Raw predicates on invalid geometries are reported only as diagnostics,
    # never as a correctness oracle.
    for original, repaired in zip(originals, normalized):
        if original.is_valid:
            continue
        for _, query in queries:
            try:
                raw_match = bool(original.intersects(query))
            except Exception:
                raw_exceptions += 1
                continue
            raw_comparisons += 1
            raw_disagreements += raw_match != bool(repaired.intersects(query))

    # Full scan on temporary normalized geometries is the oracle for STRtree.
    started = time.perf_counter()
    tree = STRtree(normalized)
    build_ms = round((time.perf_counter() - started) * 1000, 3)
    all_match = True
    rows = []
    for label, query in queries:
        baseline = {i for i, geom in enumerate(normalized) if geom.intersects(query)}
        started = time.perf_counter()
        candidates = tree.query(query)
        indexed = {int(i) for i in candidates if normalized[int(i)].intersects(query)}
        query_ms = round((time.perf_counter() - started) * 1000, 3)
        exact = indexed == baseline
        all_match = all_match and exact
        rows.append({"query_class": label, "full_scan_match_count": len(baseline),
                     "strtree_candidate_count": len(candidates), "strtree_match_count": len(indexed),
                     "matches_normalized_full_scan": exact, "strtree_query_ms": query_ms})

    return {
        "report_format": "skogskoll-national-harvest-geometry-normalization-study/v1",
        "status": "study_complete",
        "read_only": True,
        "source_snapshot_id": "20261202T180727Z",
        "record_count": len(features),
        "source_canonical_sha256": digest,
        "shapely_version": shapely.__version__,
        "normalization": {
            "method": "shapely.make_valid",
            "applied_in_memory_only": True,
            "source_geometries_modified": False,
            "invalid_geometry_count": invalid_count,
            "invalid_reason_counts": dict(sorted(reason_counts.items())),
            "original_geometry_type_counts": dict(sorted(original_types.items())),
            "normalized_geometry_type_counts": dict(sorted(normalized_types.items())),
            "geometry_type_changed_count": type_changes,
            "polygon_or_nonpolygon_component_count_changed": component_changes,
            "normalized_outputs_with_nonpolygonal_components": non_polygonal_outputs,
        },
        "raw_vs_normalized_predicate_diagnostic": {
            "synthetic_query_count": len(queries),
            "evaluable_comparisons": raw_comparisons,
            "raw_predicate_exception_count": raw_exceptions,
            "match_disagreement_count": raw_disagreements,
            "is_correctness_oracle": False,
        },
        "normalized_strtree_vs_full_scan": {
            "index_build_ms": build_ms,
            "all_queries_match": all_match,
            "queries": rows,
        },
        "crs_and_metric_units_verified": False,
        "production_benchmark_unblocked": False,
        "source_archive_modified": False,
        "source_features_modified": False,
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
    report = study(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"],
                      "invalid_geometry_count": report["normalization"]["invalid_geometry_count"],
                      "source_features_modified": False, "production_benchmark_unblocked": False,
                      "raw_source_ids_in_report": False, "raw_geometries_in_report": False}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
