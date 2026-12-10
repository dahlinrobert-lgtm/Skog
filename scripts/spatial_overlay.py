"""Layer-neutral, read-only polygon overlay for two geospatial feature collections.

The module preserves input geometries and feature identity. It reports pairwise
intersections and per-feature area shares; it does not allocate ownership,
normalize shares, repair geometry, or infer legal relationships.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

from pyproj import CRS, Transformer
from shapely.ops import transform
from shapely.strtree import STRtree

ANALYSIS_CRS = "EPSG:3006"

def _prepare_feature(feature: dict[str, Any], transformer: Transformer) -> tuple[Any, str | None]:
    geometry = feature.get("geometry")
    if geometry is None:
        return None, "empty_geometry"
    try:
        if geometry.is_empty:
            return None, "empty_geometry"
        if geometry.geom_type not in {"Polygon", "MultiPolygon"}:
            return None, "unsupported_geometry_type"
        if not geometry.is_valid:
            return None, "invalid_geometry"
        projected = transform(transformer.transform, geometry)
        if projected.is_empty:
            return None, "empty_geometry"
        if not projected.is_valid:
            return None, "invalid_after_projection"
        if projected.area <= 0:
            return None, "zero_area_geometry"
        return projected, None
    except Exception as exc:
        return None, "geometry_processing_error:" + type(exc).__name__

def overlay_polygon_layers(layer_1, layer_2, *, layer_1_crs, layer_2_crs, analysis_crs=ANALYSIS_CRS):
    """Overlay two polygon feature collections; each feature has id and Shapely geometry."""
    try:
        target_crs = CRS.from_user_input(analysis_crs)
        transformer_1 = Transformer.from_crs(CRS.from_user_input(layer_1_crs), target_crs, always_xy=True)
        transformer_2 = Transformer.from_crs(CRS.from_user_input(layer_2_crs), target_crs, always_xy=True)
    except Exception as exc:
        return {"status": "failed", "failure_class": "crs_error", "error_type": type(exc).__name__, "results_layer_2": []}

    prepared_1 = [_prepare_feature(item, transformer_1) for item in layer_1]
    prepared_2 = [_prepare_feature(item, transformer_2) for item in layer_2]
    geometries_1 = [geometry for geometry, error in prepared_1 if error is None]
    source_indices_1 = [i for i, (_, error) in enumerate(prepared_1) if error is None]
    tree = STRtree(geometries_1) if geometries_1 else None
    results_2 = []
    pair_count = 0

    for index_2, feature_2 in enumerate(layer_2):
        geometry_2, error_2 = prepared_2[index_2]
        if error_2:
            results_2.append({"feature_id": feature_2.get("id"), "status": "complicated_geometry", "problem_class": error_2, "matches": []})
            continue
        candidate_positions = tree.query(geometry_2, predicate="intersects").tolist() if tree is not None else []
        matches = []
        for position in candidate_positions:
            index_1 = source_indices_1[int(position)]
            feature_1 = layer_1[index_1]
            geometry_1 = prepared_1[index_1][0]
            try:
                area = float(geometry_1.intersection(geometry_2).area)
            except Exception as exc:
                matches.append({"layer_1_feature_id": feature_1.get("id"), "status": "complicated_geometry", "problem_class": "overlay_error:" + type(exc).__name__})
                continue
            if area <= 0:
                continue
            pair_count += 1
            matches.append({
                "layer_1_feature_id": feature_1.get("id"),
                "intersection_area_m2": round(area, 3),
                "layer_1_area_m2": round(float(geometry_1.area), 3),
                "layer_2_area_m2": round(float(geometry_2.area), 3),
                "share_of_layer_1_pct": round(area / geometry_1.area * 100, 3),
                "share_of_layer_2_pct": round(area / geometry_2.area * 100, 3),
                "status": "matched",
            })
        has_problem = any(item["status"] == "complicated_geometry" for item in matches)
        # Invalid/unreadable layer-1 features make absence or completeness uncertain.
        layer_1_incomplete = any(error is not None for _, error in prepared_1)
        results_2.append({
            "feature_id": feature_2.get("id"),
            "status": "complicated_geometry" if has_problem or layer_1_incomplete else "matched" if matches else "no_overlap",
            "problem_class": "layer_1_contains_unmatchable_features" if layer_1_incomplete else None,
            "matches": sorted(matches, key=lambda item: str(item.get("layer_1_feature_id", ""))),
        })

    problem_counts_1 = Counter(error for _, error in prepared_1 if error is not None)
    problem_counts_2 = Counter(error for _, error in prepared_2 if error is not None)
    has_overlay_problems = any(item.get("status") == "complicated_geometry" for result in results_2 for item in result.get("matches", []))
    has_source_problems = bool(problem_counts_1 or problem_counts_2 or has_overlay_problems)
    return {
        "status": "partial" if has_source_problems else "complete",
        "read_only": True, "source_geometry_modified": False,
        "automatic_repair_or_simplification": False, "analysis_crs": target_crs.to_string(),
        "layer_1_feature_count": len(layer_1), "layer_2_feature_count": len(layer_2),
        "layer_1_valid_polygon_count": len(geometries_1),
        "layer_2_valid_polygon_count": sum(error is None for _, error in prepared_2),
        "pairwise_intersection_count": pair_count,
        "layer_1_problem_counts": dict(sorted(problem_counts_1.items())),
        "layer_2_problem_counts": dict(sorted(problem_counts_2.items())),
        "results_layer_2": results_2,
        "limitations": [
            "Polygon-polygon only in this first generic implementation.",
            "Pairwise shares are not normalized and can sum above 100 percent when source features overlap.",
            "No-overlap is valid only for the supplied complete feature collections.",
            "Complicated geometry is not silently repaired; source features remain unchanged.",
            "A geometric intersection is not a legal ownership or responsibility determination.",
        ],
    }
