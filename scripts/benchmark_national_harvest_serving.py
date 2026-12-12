#!/usr/bin/env python3
"""Read-only census and spatial-index benchmark for the national harvest snapshot.

Only aggregate metrics are written to the report. Feature attributes and geometries
are never copied to the report or printed.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import statistics
import time
from pathlib import Path
from typing import Any

from shapely.geometry import box, shape
from shapely.strtree import STRtree


EXPECTED_RECORDS = 133809
EXPECTED_CANONICAL_SHA256 = "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325"
COUNTY_KEYS = ("Lannr", "Lan", "Län", "county_code", "county_name")


def _value_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _cells_for_bounds(bounds: tuple[float, float, float, float], size: int):
    minx, miny, maxx, maxy = bounds
    x0, x1 = math.floor(minx / size), math.floor(maxx / size)
    y0, y1 = math.floor(miny / size), math.floor(maxy / size)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            yield (x, y)


def build_grid(geometries, cell_size: int, max_cells_per_feature: int = 5000):
    cells: dict[tuple[int, int], list[int]] = collections.defaultdict(list)
    global_ids: list[int] = []
    reference_count = 0
    for index, geom in enumerate(geometries):
        cell_count = 0
        for cell in _cells_for_bounds(geom.bounds, cell_size):
            cell_count += 1
            if cell_count > max_cells_per_feature:
                global_ids.append(index)
                break
            cells[cell].append(index)
        else:
            reference_count += cell_count
    reference_count += sum(len(v) for v in cells.values())
    return cells, global_ids, reference_count


def query_grid(query_geom, cells, global_ids, cell_size: int):
    candidates = set(global_ids)
    for cell in _cells_for_bounds(query_geom.bounds, cell_size):
        candidates.update(cells.get(cell, ()))
    return sorted(candidates)


def _timed(callable_, repeats: int = 3):
    samples = []
    result = None
    for _ in range(repeats):
        start = time.perf_counter()
        result = callable_()
        samples.append((time.perf_counter() - start) * 1000)
    return result, {
        "p50_ms": round(statistics.median(samples), 3),
        "p95_ms": round(sorted(samples)[min(len(samples) - 1, math.ceil(len(samples) * 0.95) - 1)], 3),
        "repeats": repeats,
    }


def _make_queries(bounds):
    minx, miny, maxx, maxy = bounds
    width, height = maxx - minx, maxy - miny
    queries = []
    for label, fraction in (("small", 0.01), ("medium", 0.05), ("large", 0.20)):
        half_w = max(width * fraction / 2, 1)
        half_h = max(height * fraction / 2, 1)
        for position, fx, fy in (("southwest", 0.2, 0.2), ("centre", 0.5, 0.5), ("northeast", 0.8, 0.8)):
            cx, cy = minx + width * fx, miny + height * fy
            queries.append((f"{label}_{position}", box(cx - half_w, cy - half_h, cx + half_w, cy + half_h)))
    return queries


def census_and_benchmark(export_path: str | Path, *, expected_records: int = EXPECTED_RECORDS,
                         expected_hash: str = EXPECTED_CANONICAL_SHA256,
                         verified_metric_crs: str | None = None) -> dict[str, Any]:
    source = Path(export_path)
    payload = json.loads(source.read_text(encoding="utf-8"))
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    actual_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if expected_hash and actual_hash != expected_hash:
        raise ValueError("restored export canonical SHA-256 does not match expected source snapshot")
    cuts = payload.get("cutting_notifications") or {}
    features = cuts.get("features")
    if not isinstance(features, list):
        raise ValueError("restored export has no cutting_notifications.features array")
    if len(features) != expected_records:
        raise ValueError(f"record count mismatch: expected {expected_records}, got {len(features)}")

    key_types: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    geometry_types = collections.Counter()
    missing_geometry = empty_geometry = invalid_geometry = 0
    geometries = []
    feature_ids = []
    duplicate_id_count = 0
    missing_source_id_count = 0
    malformed_geometry_count = 0
    seen_ids = set()
    county_key_counts = collections.Counter()
    all_bounds = []
    for feature in features:
        props = feature.get("properties") or {}
        for key, value in props.items():
            key_types[str(key)][_value_type(value)] += 1
        for key in COUNTY_KEYS:
            if key in props and props[key] not in (None, ""):
                county_key_counts[key] += 1
        raw_id = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
        if raw_id in (None, ""):
            missing_source_id_count += 1
            feature_ids.append(f"__missing_{len(feature_ids)}")
        else:
            feature_id = str(raw_id)
            if feature_id in seen_ids:
                duplicate_id_count += 1
            seen_ids.add(feature_id)
            feature_ids.append(feature_id)
        raw_geom = feature.get("geometry")
        if not raw_geom:
            missing_geometry += 1
            continue
        try:
            geom = shape(raw_geom)
        except Exception:
            malformed_geometry_count += 1
            continue
        geometry_types[geom.geom_type] += 1
        if geom.is_empty:
            empty_geometry += 1
            continue
        if not geom.is_valid:
            invalid_geometry += 1
        geometries.append((len(feature_ids) - 1, geom))
        all_bounds.append(geom.bounds)

    # Report the full schema census even if geometries prevent a safe spatial benchmark.
    schema = {
        "property_keys": {
            key: {"types": dict(sorted(counter.items())), "value_count": sum(counter.values()),
                  "null_count": counter.get("null", 0)}
            for key, counter in sorted(key_types.items())
        },
        "geometry_types": dict(sorted(geometry_types.items())),
        "geometry_count": sum(geometry_types.values()),
        "missing_geometry_count": missing_geometry,
        "malformed_geometry_count": malformed_geometry_count,
        "empty_geometry_count": empty_geometry,
        "invalid_geometry_count": invalid_geometry,
        "unique_source_id_count": len(seen_ids),
        "missing_source_id_count": missing_source_id_count,
        "duplicate_source_id_count": duplicate_id_count,
        "county_field_non_null_counts": dict(sorted(county_key_counts.items())),
        "coordinate_bounds": {
            "min_x": min((b[0] for b in all_bounds), default=None),
            "min_y": min((b[1] for b in all_bounds), default=None),
            "max_x": max((b[2] for b in all_bounds), default=None),
            "max_y": max((b[3] for b in all_bounds), default=None),
        },
    }
    report: dict[str, Any] = {
        "report_format": "skogskoll-harvest-serving-benchmark/v1",
        "status": "census_complete_benchmark_blocked",
        "read_only": True,
        "source_export": source.name,
        "record_count": len(features),
        "schema_census": schema,
        "benchmark": {"status": "not_run", "reason": "geometry preconditions not yet evaluated"},
        "partitioning_decision": "not_selected",
        "county_partitioning": {
            "status": "not_benchmarked",
            "reason": "county boundary polygons are not part of this source archive; field counts alone cannot safely select query partitions"
        },
        "raw_feature_values_in_report": False,
        "raw_geometries_in_report": False,
    }
    if missing_geometry or malformed_geometry_count or empty_geometry or invalid_geometry or duplicate_id_count or missing_source_id_count:
        report["benchmark"]["reason"] = "missing/malformed/empty/invalid geometry or missing/duplicate source IDs require review; no index comparison was run"
        return report
    if len(geometries) != len(features) or not all_bounds:
        report["benchmark"]["reason"] = "not all source records have one usable geometry"
        return report

    # A caller declaration is only supported for synthetic fixtures for now.
    # The frozen national export has no verified metric representation.
    if expected_hash or verified_metric_crs != "EPSG:3006":
        report["benchmark"]["reason"] = "verified metric CRS representation required; raw export cannot be benchmarked"
        return report

    geometries.sort(key=lambda pair: pair[0])
    source_indices = [pair[0] for pair in geometries]
    shapes = [pair[1] for pair in geometries]
    overall_bounds = (
        min(b[0] for b in all_bounds), min(b[1] for b in all_bounds),
        max(b[2] for b in all_bounds), max(b[3] for b in all_bounds),
    )
    queries = _make_queries(overall_bounds)

    # Full scan is the correctness oracle.
    query_results = {}
    full_scan_timings = {}
    for label, query_geom in queries:
        matches, timing = _timed(
            lambda q=query_geom: [source_indices[i] for i, geom in enumerate(shapes) if geom.intersects(q)]
        )
        query_results[label] = set(matches)
        full_scan_timings[label] = timing

    start = time.perf_counter()
    tree = STRtree(shapes)
    strtree_build_ms = (time.perf_counter() - start) * 1000
    strtree_rows = []
    strtree_correct = True
    for label, query_geom in queries:
        candidate_indexes = tree.query(query_geom)
        def run_strtree(q=query_geom):
            indexes = tree.query(q)
            return {source_indices[int(i)] for i in indexes if shapes[int(i)].intersects(q)}
        matches, timing = _timed(run_strtree)
        baseline = query_results[label]
        strtree_correct = strtree_correct and matches == baseline
        strtree_rows.append({
            "query": label, "candidate_count": len(candidate_indexes),
            "matches": len(matches), "timing": timing,
            "matches_full_scan": matches == baseline,
        })

    grid_rows = []
    grid_correct = True
    for cell_size in (10000, 25000, 50000):
        start = time.perf_counter()
        cells, global_ids, reference_count = build_grid(shapes, cell_size)
        build_ms = (time.perf_counter() - start) * 1000
        query_rows = []
        for label, query_geom in queries:
            candidate_indexes = query_grid(query_geom, cells, global_ids, cell_size)
            def run_grid(q=query_geom):
                indexes = query_grid(q, cells, global_ids, cell_size)
                return {source_indices[i] for i in indexes if shapes[i].intersects(q)}
            matches, timing = _timed(run_grid)
            baseline = query_results[label]
            correct = matches == baseline
            grid_correct = grid_correct and correct
            query_rows.append({
                "query": label, "candidate_count": len(candidate_indexes),
                "matches": len(matches), "timing": timing,
                "matches_full_scan": correct,
            })
        grid_rows.append({
            "cell_size_m": cell_size,
            "index_build_ms": round(build_ms, 3),
            "cell_count": len(cells),
            "feature_cell_references": reference_count,
            "global_fallback_feature_count": len(global_ids),
            "queries": query_rows,
        })

    report["status"] = "benchmark_complete"
    report["benchmark"] = {
        "crs_assumption": "EPSG:3006 (explicit synthetic fixture declaration only)",
        "query_count": len(queries),
        "query_sizes": ["small", "medium", "large"],
        "repeats_per_query": 3,
        "full_scan": full_scan_timings,
        "strtree": {
            "index_build_ms": round(strtree_build_ms, 3),
            "all_queries_match_full_scan": strtree_correct,
            "queries": strtree_rows,
        },
        "grid": {
            "all_queries_match_full_scan": grid_correct,
            "candidates": grid_rows,
        },
        "all_candidates_exactly_match_full_scan": strtree_correct and grid_correct,
    }
    if not (strtree_correct and grid_correct):
        report["status"] = "benchmark_failed_correctness"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = census_and_benchmark(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "record_count": report["record_count"],
        "geometry_count": report["schema_census"]["geometry_count"],
        "invalid_geometry_count": report["schema_census"]["invalid_geometry_count"],
        "benchmark_status": report["benchmark"]["status"],
        "report_path": str(args.output),
        "raw_feature_values_in_report": False,
        "raw_geometries_in_report": False,
    }, ensure_ascii=False))
    return 0 if report["status"] in ("benchmark_complete", "census_complete_benchmark_blocked") else 2


if __name__ == "__main__":
    raise SystemExit(main())
