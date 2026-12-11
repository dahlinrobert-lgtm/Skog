#!/usr/bin/env python3
"""Bounded metadata-only CDSE STAC geographic control and geometry-size series."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests
from pyproj import Transformer
from shapely import set_precision, transform as shapely_transform
from shapely.geometry import mapping, shape

from scripts.probe_cdse_stac_search import API_BASE, _json_or_none, _request
from scripts.probe_sentinel_item_search_retries import build_target_queries
from scripts.probe_sentinel_item_search_transport import build_get_params
from scripts.probe_sentinel_transport_contract import (
    COLLECTION, _PacedSession, _catalogue_preflight, _response_summary,
    transport_error_summary,
)

SIMPLIFY_TOLERANCES_M = (100.0, 500.0, 2000.0)
CALIBRATION_TOLERANCES_M = (0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 25.0, 50.0)
PRECISION_GRID_SIZES_M = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0)
POSITIVE_CONTROL_LIMIT = 50
TO_METRES = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True).transform
TO_WGS84 = Transformer.from_crs("EPSG:6933", "EPSG:4326", always_xy=True).transform
REQUEST_BUDGET = 15


def _utc_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _time_interval(value: str) -> str:
    moment = _utc_datetime(value)
    start = (moment - timedelta(seconds=1)).isoformat(timespec="microseconds").replace("+00:00", "Z")
    end = (moment + timedelta(seconds=1)).isoformat(timespec="microseconds").replace("+00:00", "Z")
    return f"{start}/{end}"


def _coordinate_count(geometry: dict[str, Any]) -> int:
    def count(value: Any) -> int:
        if isinstance(value, (list, tuple)):
            if len(value) >= 2 and all(isinstance(part, (int, float)) for part in value[:2]):
                return 1
            return sum(count(part) for part in value)
        return 0
    return count(geometry.get("coordinates")) if isinstance(geometry, dict) else 0


def _simplified_geometry(geometry: dict[str, Any], tolerance_m: float) -> dict[str, Any]:
    original = shape(geometry)
    if original.is_empty or not original.is_valid or original.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("event geometry is empty, invalid or not polygonal")
    projected = shapely_transform(original, TO_METRES, interleaved=False)
    simplified = projected.simplify(tolerance_m, preserve_topology=True)
    if simplified.is_empty or not simplified.is_valid or simplified.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("simplification did not produce a valid polygon")
    result = shapely_transform(simplified, TO_WGS84, interleaved=False)
    if result.is_empty or not result.is_valid:
        raise ValueError("transformed simplified geometry is invalid")
    return mapping(result)


def _area_preservation(original_geometry: dict[str, Any], candidate_geometry: dict[str, Any]) -> dict[str, float]:
    """Return projected area and shape-change metrics without persisting coordinates."""
    original = shapely_transform(shape(original_geometry), TO_METRES, interleaved=False)
    candidate = shapely_transform(shape(candidate_geometry), TO_METRES, interleaved=False)
    original_area = float(original.area)
    candidate_area = float(candidate.area)
    if original_area <= 0 or candidate_area <= 0:
        raise ValueError("geometry area must be positive")
    symmetric_difference_area = float(original.symmetric_difference(candidate).area)
    return {
        "original_area_m2": round(original_area, 3),
        "candidate_area_m2": round(candidate_area, 3),
        "area_ratio": round(candidate_area / original_area, 8),
        "area_change_percent": round((candidate_area - original_area) / original_area * 100.0, 6),
        "symmetric_difference_percent": round(symmetric_difference_area / original_area * 100.0, 6),
    }


def _get_params(query: dict[str, Any]) -> dict[str, str]:
    if isinstance(query.get("intersects"), dict):
        params = build_get_params(query)
    else:
        collections = query.get("collections")
        if not isinstance(collections, list) or not collections:
            raise ValueError("query must contain collections")
        params = {"collections": ",".join(str(value) for value in collections)}
        if query.get("datetime") is not None:
            params["datetime"] = str(query["datetime"])
        if query.get("limit") is not None:
            params["limit"] = str(query["limit"])
        fields = query.get("fields") if isinstance(query.get("fields"), dict) else {}
        excluded = fields.get("exclude", [])
        if excluded:
            params["fields"] = ",".join(f"-{value}" for value in excluded)
    ids = query.get("ids")
    if isinstance(ids, list) and ids:
        if any(not isinstance(value, str) or not value for value in ids):
            raise ValueError("ids must contain non-empty strings")
        params["ids"] = ",".join(ids)
    return params


def _request_profile(method: str, url: str, query: dict[str, Any]) -> dict[str, Any]:
    headers = {"Accept": "application/geo+json, application/json",
               "User-Agent": "Skog-Sentinel-Geographic-Size-Series/1.0"}
    if method == "GET":
        prepared = requests.Request("GET", url, params=_get_params(query), headers=headers).prepare()
    else:
        headers["Content-Type"] = "application/json"
        prepared = requests.Request("POST", url, json=query, headers=headers).prepare()
    body = prepared.body or b""
    body_bytes = len(body if isinstance(body, bytes) else str(body).encode("utf-8"))
    return {
        "encoded_url_bytes": len(prepared.url.encode("utf-8")),
        "json_body_bytes": body_bytes,
        "query_parameter_names": sorted(_get_params(query)) if method == "GET" else [],
        "geometry_coordinate_count": _coordinate_count(query.get("intersects")),
    }


def _feature_result(response, expected_item_id: str | None = None,
                    expected_geometry: dict[str, Any] | None = None,
                    expected_datetime: str | None = None) -> dict[str, Any]:
    summary = _response_summary(response)
    parsed = _json_or_none(response) if response.status_code == 200 and not response.is_redirect else None
    features = parsed.get("features") if isinstance(parsed, dict) and parsed.get("type") == "FeatureCollection" else None
    if isinstance(features, list):
        summary["feature_count"] = len(features)
        if expected_item_id is not None:
            matches = [feature for feature in features
                       if isinstance(feature, dict) and feature.get("id") == expected_item_id]
            summary["expected_item_returned"] = bool(matches)
            if expected_geometry is not None and expected_datetime is not None:
                summary["result_set_truncated"] = bool(summary.get("has_next_link"))
                if matches:
                    feature = matches[0]
                    properties = feature.get("properties") if isinstance(feature.get("properties"), dict) else {}
                    actual_datetime = properties.get("datetime")
                    actual_geometry = feature.get("geometry")
                    try:
                        summary["expected_item_datetime_matches"] = (
                            isinstance(actual_datetime, str)
                            and _utc_datetime(actual_datetime) == _utc_datetime(expected_datetime)
                        )
                    except (TypeError, ValueError):
                        summary["expected_item_datetime_matches"] = False
                    try:
                        summary["expected_item_geometry_matches"] = (
                            isinstance(actual_geometry, dict)
                            and shape(actual_geometry).equals(shape(expected_geometry))
                        )
                    except (TypeError, ValueError):
                        summary["expected_item_geometry_matches"] = False
                    summary["positive_control_status"] = (
                        "matched" if summary["expected_item_datetime_matches"]
                        and summary["expected_item_geometry_matches"]
                        else "item_returned_metadata_mismatch"
                    )
                elif summary.get("has_next_link"):
                    summary["positive_control_status"] = "inconclusive_truncated"
                else:
                    summary["positive_control_status"] = "not_found_complete"
    elif expected_item_id is not None:
        summary["expected_item_returned"] = False
        if expected_geometry is not None and expected_datetime is not None:
            summary["result_set_truncated"] = False
            summary["positive_control_status"] = "inconclusive_non_feature_collection"
    return summary


def _lookup_known_item(session, url: str, item_id: str):
    query = {"collections": [COLLECTION], "ids": [item_id], "limit": 1}
    profile = _request_profile("GET", url, query)
    try:
        response = _request(session, "GET", url, params=_get_params(query))
    except requests.RequestException as exc:
        return {"stage": "known_item_id_lookup", "method": "GET", "outcome": "transport_error",
                "transport_error": transport_error_summary(exc), "request_shape": profile}, None
    row = {"stage": "known_item_id_lookup", "method": "GET", "request_shape": profile,
           **_feature_result(response, item_id)}
    parsed = _json_or_none(response) if response.status_code == 200 and not response.is_redirect else None
    features = parsed.get("features") if isinstance(parsed, dict) else None
    match = next((feature for feature in features if isinstance(feature, dict) and feature.get("id") == item_id), None) if isinstance(features, list) else None
    if match is None:
        return row, None
    geometry = match.get("geometry")
    properties = match.get("properties") if isinstance(match.get("properties"), dict) else {}
    acquired_at = properties.get("datetime")
    if not isinstance(geometry, dict) or not isinstance(acquired_at, str):
        row["expected_item_geometry_available"] = False
        return row, None
    try:
        geom = shape(geometry)
        if geom.is_empty or not geom.is_valid or geom.geom_type not in {"Polygon", "MultiPolygon"}:
            raise ValueError("invalid known-item footprint")
        _utc_datetime(acquired_at)
    except (TypeError, ValueError):
        row["expected_item_geometry_available"] = False
        return row, None
    row["expected_item_geometry_available"] = True
    return row, {
        "geometry": geometry,
        "acquired_at": acquired_at,
        "geometry_type": geom.geom_type,
        "geometry_coordinate_count": _coordinate_count(geometry),
    }


def _probe(session, method: str, url: str, query: dict[str, Any], stage: str,
           expected_item_id: str | None = None,
           expected_item_geometry: dict[str, Any] | None = None,
           expected_item_datetime: str | None = None) -> dict[str, Any]:
    profile = _request_profile(method, url, query)
    try:
        if method == "GET":
            response = _request(session, "GET", url, params=_get_params(query))
        else:
            response = _request(session, "POST", url, body=query)
    except requests.RequestException as exc:
        return {"stage": stage, "method": method, "outcome": "transport_error",
                "transport_error": transport_error_summary(exc), "request_shape": profile,
                "feature_count": None,
                **({"expected_item_returned": False} if expected_item_id is not None else {}),
                **({"positive_control_status": "request_error", "result_set_truncated": False}
                   if expected_item_geometry is not None and expected_item_datetime is not None else {})}
    return {"stage": stage, "method": method, "request_shape": profile,
            **_feature_result(response, expected_item_id, expected_item_geometry, expected_item_datetime)}


def _comparison(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_method = {row["method"]: row for row in rows}
    get, post = by_method.get("GET", {}), by_method.get("POST", {})
    get_count, post_count = get.get("feature_count"), post.get("feature_count")
    return {
        "same_query_semantics": True,
        "get_outcome": get.get("outcome"),
        "post_outcome": post.get("outcome"),
        "get_feature_count": get_count,
        "post_feature_count": post_count,
        "feature_count_equal": get_count == post_count if get_count is not None and post_count is not None else None,
        "get_expected_item_returned": get.get("expected_item_returned"),
        "post_expected_item_returned": post.get("expected_item_returned"),
        "get_expected_item_datetime_matches": get.get("expected_item_datetime_matches"),
        "post_expected_item_datetime_matches": post.get("expected_item_datetime_matches"),
        "get_expected_item_geometry_matches": get.get("expected_item_geometry_matches"),
        "post_expected_item_geometry_matches": post.get("expected_item_geometry_matches"),
        "get_positive_control_status": get.get("positive_control_status"),
        "post_positive_control_status": post.get("positive_control_status"),
        "get_has_next_link": get.get("has_next_link"),
        "post_has_next_link": post.get("has_next_link"),
        "response_sha256_equal": get.get("body_sha256") == post.get("body_sha256")
        if get.get("body_sha256") and post.get("body_sha256") else None,
    }


def _precision_reduced_geometry(geometry: dict[str, Any], grid_size_m: float) -> dict[str, Any]:
    """Snap projected coordinates to a metric precision grid, retaining valid topology."""
    original = shape(geometry)
    if original.is_empty or not original.is_valid or original.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("event geometry is empty, invalid or not polygonal")
    projected = shapely_transform(original, TO_METRES, interleaved=False)
    reduced = set_precision(projected, grid_size_m, mode="valid_output")
    if reduced.is_empty or not reduced.is_valid or reduced.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("precision reduction did not produce a valid polygon")
    result = shapely_transform(reduced, TO_WGS84, interleaved=False)
    if result.is_empty or not result.is_valid:
        raise ValueError("transformed precision-reduced geometry is invalid")
    return mapping(result)


def _precision_grid_calibration(geometry: dict[str, Any]) -> list[dict[str, Any]]:
    """Measure metric precision-grid candidates locally; never send them to STAC."""
    rows = []
    for grid_size in PRECISION_GRID_SIZES_M:
        try:
            candidate = _precision_reduced_geometry(geometry, grid_size)
            rows.append({
                "grid_size_m": grid_size,
                "valid_polygon": True,
                "geometry_coordinate_count": _coordinate_count(candidate),
                "area_preservation": _area_preservation(geometry, candidate),
            })
        except (TypeError, ValueError):
            rows.append({"grid_size_m": grid_size, "valid_polygon": False})
    return rows


def _simplification_calibration(geometry: dict[str, Any]) -> list[dict[str, Any]]:
    """Measure fine-tolerance candidates locally; never send them to STAC."""
    rows = []
    for tolerance in CALIBRATION_TOLERANCES_M:
        try:
            candidate = _simplified_geometry(geometry, tolerance)
            rows.append({
                "tolerance_m": tolerance,
                "valid_polygon": True,
                "geometry_coordinate_count": _coordinate_count(candidate),
                "area_preservation": _area_preservation(geometry, candidate),
            })
        except (TypeError, ValueError):
            rows.append({"tolerance_m": tolerance, "valid_polygon": False})
    return rows


def _safety(request_count: int = 0) -> dict[str, Any]:
    return {
        "metadata_only": True, "item_search_requests_max": REQUEST_BUDGET,
        "item_search_requests_attempted": request_count,
        "asset_requests": 0, "raster_downloads": 0, "quicklook_requests": 0,
        "pagination_requests": 0, "redirects_followed": 0,
        "request_bodies_persisted": False, "response_bodies_persisted": False,
        "item_ids_persisted": False, "event_geometries_persisted": False,
        "asset_links_persisted": False, "archive_modified": False,
        "azure_writes": 0, "customer_publication": False,
    }


def run_size_series(scene_index_path: Path, target_query: dict[str, Any], session=None,
                    *, api_base: str = API_BASE, pace: bool = True) -> dict[str, Any]:
    if not isinstance(target_query, dict) or not isinstance(target_query.get("intersects"), dict):
        raise ValueError("target query must contain an intersects geometry")
    if target_query.get("collections") != [COLLECTION] or not isinstance(target_query.get("datetime"), str):
        raise ValueError("target query must use Sentinel-2 L2A collection and datetime")
    target = dict(target_query)
    target["limit"] = 1
    target.setdefault("fields", {"exclude": ["assets", "links"]})
    original_geom = shape(target["intersects"])
    if original_geom.is_empty or not original_geom.is_valid or original_geom.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("target event geometry is empty, invalid or not polygonal")

    index = json.loads(scene_index_path.read_text(encoding="utf-8"))
    item_id = next((key for key, meta in index.items()
                    if isinstance(key, str) and key and isinstance(meta, dict)
                    and meta.get("collection") == COLLECTION and isinstance(meta.get("acquired_at"), str)), None)
    if not item_id:
        raise RuntimeError("no known Sentinel-2 L2A item in scene index")

    client = session or requests.Session()
    if pace:
        client = _PacedSession(client)
    catalogue = _catalogue_preflight(client, api_base.rstrip("/"))
    links = catalogue.pop("_search_links")
    catalogue.pop("_landing", None)
    catalogue.pop("_landing_url", None)
    endpoints = {method: next((row["_url"] for row in links if row["method"] == method), None)
                 for method in ("GET", "POST")}
    if not endpoints["GET"]:
        raise RuntimeError("catalogue does not advertise GET Search required for known-item lookup")

    lookup, known = _lookup_known_item(client, endpoints["GET"], item_id)
    if known is None:
        return {"schema_version": 1, "status": "positive_reference_unavailable",
                "catalogue": catalogue, "diagnostics": [lookup], "size_series": [],
                "safety": _safety(1)}

    positive_query = {
        "collections": [COLLECTION],
        "datetime": _time_interval(known["acquired_at"]),
        "intersects": known["geometry"],
        "limit": POSITIVE_CONTROL_LIMIT,
        "fields": {"exclude": ["assets", "links"]},
    }
    diagnostics = [lookup]
    positive_rows = []
    for method in ("GET", "POST"):
        url = endpoints[method]
        if not url:
            positive_rows.append({"stage": "known_item_footprint_geographic_positive_control", "method": method,
                                  "outcome": "not_advertised", "feature_count": None,
                                  "expected_item_returned": False,
                                  "positive_control_status": "not_advertised",
                                  "has_next_link": False})
        else:
            positive_rows.append(_probe(
                client, method, url, positive_query,
                "known_item_footprint_geographic_positive_control", item_id,
                known["geometry"], known["acquired_at"],
            ))
    diagnostics.extend(positive_rows)

    variants = [("original", None, target["intersects"])]
    for tolerance in SIMPLIFY_TOLERANCES_M:
        variants.append((f"simplified_{int(tolerance)}m", tolerance,
                         _simplified_geometry(target["intersects"], tolerance)))
    # These two candidates had the best local area/shape preservation in PR #1261.
    # They are sent only as bounded metadata-only STAC intersects probes; neither
    # method is promoted to production by this diagnostic.
    variants.append(("simplified_2m", 2.0, _simplified_geometry(target["intersects"], 2.0)))
    variants.append(("precision_grid_1m", None, _precision_reduced_geometry(target["intersects"], 1.0)))

    size_series = []
    for label, tolerance, geometry in variants:
        query = {**target, "intersects": geometry, "limit": 1}
        rows = []
        for method in ("GET", "POST"):
            url = endpoints[method]
            if not url:
                rows.append({"stage": label, "method": method, "outcome": "not_advertised",
                             "feature_count": None})
            else:
                rows.append(_probe(client, method, url, query, label))
        diagnostics.extend(rows)
        size_series.append({
            "variant": label,
            "simplification_tolerance_m": tolerance,
            "precision_grid_size_m": 1.0 if label == "precision_grid_1m" else None,
            "geometry_method": ("original" if label == "original" else
                                "precision_grid" if label.startswith("precision_grid_") else
                                "douglas_peucker"),
            "geometry_coordinate_count": _coordinate_count(geometry),
            "area_preservation": _area_preservation(target["intersects"], geometry),
            "comparison": _comparison(rows),
        })

    attempted = sum(1 for row in diagnostics if row.get("outcome") != "not_advertised")
    if attempted > REQUEST_BUDGET:
        raise RuntimeError("Item Search request budget exceeded")
    return {
        "schema_version": 2,
        "status": "complete",
        "catalogue": catalogue,
        "positive_reference": {
            "collection": COLLECTION, "acquired_at": known["acquired_at"],
            "geometry_type": known["geometry_type"],
            "geometry_coordinate_count": known["geometry_coordinate_count"],
            "known_item_id_lookup_confirmed": True,
        },
        "positive_control_comparison": _comparison(positive_rows),
        "simplification_calibration": _simplification_calibration(target["intersects"]),
        "precision_grid_calibration": _precision_grid_calibration(target["intersects"]),
        "size_series": size_series,
        "diagnostics": diagnostics,
        "interpretation_note": "complete means all bounded attempts were recorded, not that every STAC query succeeded",
        "safety": _safety(attempted),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--scene-index", type=Path, default=Path("data/scene_index.json"))
    parser.add_argument("--sample-index", type=int, default=6)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        queries = build_target_queries(args.data_dir, (args.sample_index,))
        report = run_size_series(args.scene_index, queries[0])
        code = 0 if report["status"] == "complete" else 2
    except Exception as exc:
        report = {"schema_version": 1, "status": "failed_closed",
                  "error_type": type(exc).__name__, "diagnostics": [],
                  "size_series": [], "safety": _safety()}
        code = 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"],
                      "diagnostic_count": len(report.get("diagnostics", [])),
                      "safety": report["safety"]}, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
