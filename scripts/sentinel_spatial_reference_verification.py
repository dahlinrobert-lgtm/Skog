#!/usr/bin/env python3
"""Read-only spatial comparison of four source harvest polygons and five CDSE items."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform as transform_geometry

SOURCE_QUERY = (
    "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/"
    "GeodataportalVisaUtfordavverkning/MapServer/1/query"
)
STAC_SEARCH = "https://stac.dataspace.copernicus.eu/v1/search"
SOURCE_OBJECT_IDS = (2624694, 2702676, 3781831, 2839353)
STAC_COLLECTION = "sentinel-2-l1c"
STAC_ITEM_IDS = (
    "S2A_MSIL1C_20160721T102032_N0500_R065_T33VWK_20231027T011245",
    "S2B_MSIL1C_20170701T102029_N0500_R065_T34VDR_20230818T062059",
    "S2A_MSIL1C_20180624T103021_N0500_R108_T34VDR_20230721T092930",
    "S2B_MSIL1C_20190721T102029_N0500_R065_T34VDR_20230522T010551",
    "S2B_MSIL1C_20200625T101559_N0500_R065_T34VDR_20230507T030438",
)
AREA_TRANSFORMER = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True)
TIMEOUT = (15, 60)
USER_AGENT = "Skog-Sentinel-Spatial-Reference-Verification/1.0"


def canonical_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def request_source_polygons(session: requests.Session) -> dict[str, Any]:
    response = session.get(
        SOURCE_QUERY,
        params={
            "objectIds": ",".join(str(value) for value in SOURCE_OBJECT_IDS),
            "outFields": "OBJECTID,Forebild,Efterbild,Arealha,Avvdatum",
            "returnGeometry": "true",
            "outSR": "4326",
            "f": "geojson",
        },
        timeout=TIMEOUT,
        allow_redirects=False,
    )
    if response.is_redirect:
        raise RuntimeError("Source service redirect rejected")
    response.raise_for_status()
    payload = response.json()
    if payload.get("error") or not isinstance(payload.get("features"), list):
        raise RuntimeError("Unexpected source feature-service response")
    found: dict[int, dict[str, Any]] = {}
    for feature in payload["features"]:
        properties = feature.get("properties") or {}
        object_id = properties.get("OBJECTID", feature.get("id"))
        if object_id is None or int(object_id) in found:
            raise RuntimeError("Missing or duplicate source OBJECTID")
        found[int(object_id)] = feature
    if set(found) != set(SOURCE_OBJECT_IDS):
        raise RuntimeError(
            f"Source OBJECTID set mismatch: expected {sorted(SOURCE_OBJECT_IDS)}, "
            f"received {sorted(found)}"
        )
    return payload


def request_stac_items(session: requests.Session) -> dict[str, Any]:
    response = session.post(
        STAC_SEARCH,
        json={
            "collections": [STAC_COLLECTION],
            "ids": list(STAC_ITEM_IDS),
            "limit": len(STAC_ITEM_IDS),
            "fields": {"exclude": ["assets", "links"]},
        },
        timeout=TIMEOUT,
        allow_redirects=False,
    )
    if response.is_redirect:
        raise RuntimeError("CDSE STAC redirect rejected")
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("features"), list):
        raise RuntimeError("Unexpected CDSE STAC response")
    found: dict[str, dict[str, Any]] = {}
    for item in payload["features"]:
        item_id = item.get("id")
        if not item_id or item_id in found:
            raise RuntimeError("Missing or duplicate STAC Item ID")
        found[item_id] = item
    if set(found) != set(STAC_ITEM_IDS):
        raise RuntimeError(
            f"STAC Item ID set mismatch: expected {sorted(STAC_ITEM_IDS)}, "
            f"received {sorted(found)}"
        )
    return payload


def _geometry_record(geometry_json: dict[str, Any], label: str) -> tuple[dict[str, Any], Any]:
    if not isinstance(geometry_json, dict):
        raise RuntimeError(f"{label}: missing geometry")
    geometry = shape(geometry_json)
    if geometry.is_empty:
        raise RuntimeError(f"{label}: empty geometry")
    if geometry.geom_type not in {"Polygon", "MultiPolygon"}:
        raise RuntimeError(f"{label}: unsupported geometry type {geometry.geom_type}")
    projected = transform_geometry(AREA_TRANSFORMER.transform, geometry)
    record = {
        "geometry": geometry_json,
        "geometry_type": geometry.geom_type,
        "geometry_sha256": canonical_sha256(geometry_json),
        "bbox": list(geometry.bounds),
        "is_valid": bool(geometry.is_valid),
        "validity_reason": None if geometry.is_valid else "invalid_geometry",
        "area_m2": float(projected.area) if geometry.is_valid else None,
    }
    return record, projected


def build_report(source: dict[str, Any], stac: dict[str, Any]) -> dict[str, Any]:
    source_by_id = {
        int((feature.get("properties") or {}).get("OBJECTID", feature.get("id"))): feature
        for feature in source["features"]
    }
    stac_by_id = {item["id"]: item for item in stac["features"]}
    polygon_records: dict[str, dict[str, Any]] = {}
    polygon_geometries: dict[str, Any] = {}
    for object_id in SOURCE_OBJECT_IDS:
        feature = source_by_id[object_id]
        props = feature.get("properties") or {}
        record, projected = _geometry_record(feature.get("geometry"), f"OBJECTID {object_id}")
        polygon_records[str(object_id)] = {
            "objectid": object_id,
            "source_attributes": {
                "Forebild": props.get("Forebild"),
                "Efterbild": props.get("Efterbild"),
                "Arealha": props.get("Arealha"),
                "Avvdatum": props.get("Avvdatum"),
            },
            **record,
        }
        polygon_geometries[str(object_id)] = projected

    item_records: dict[str, dict[str, Any]] = {}
    item_geometries: dict[str, Any] = {}
    for item_id in STAC_ITEM_IDS:
        item = stac_by_id[item_id]
        props = item.get("properties") or {}
        record, projected = _geometry_record(item.get("geometry"), f"STAC item {item_id}")
        item_records[item_id] = {
            "item_id": item_id,
            "collection": item.get("collection"),
            "datetime": props.get("datetime"),
            "platform": props.get("platform"),
            "grid_code": props.get("grid:code"),
            "product_type": props.get("product:type"),
            "processing_version": props.get("processing:version"),
            **record,
        }
        item_geometries[item_id] = projected

    comparisons = []
    for object_id, polygon in polygon_geometries.items():
        polygon_record = polygon_records[object_id]
        for item_id, scene in item_geometries.items():
            scene_record = item_records[item_id]
            valid = polygon_record["is_valid"] and scene_record["is_valid"]
            intersection_area = float(polygon.intersection(scene).area) if valid else None
            union_area = float(polygon.union(scene).area) if valid else None
            polygon_area = polygon_record["area_m2"]
            scene_area = scene_record["area_m2"]
            comparisons.append({
                "objectid": int(object_id),
                "item_id": item_id,
                "intersection_area_m2": intersection_area,
                "polygon_coverage_by_scene": (
                    intersection_area / polygon_area if valid and polygon_area else None
                ),
                "scene_coverage_by_polygon": (
                    intersection_area / scene_area if valid and scene_area else None
                ),
                "iou": intersection_area / union_area if valid and union_area else None,
                "comparison_status": "computed" if valid else "invalid_input_geometry",
            })

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "complete",
        "source_endpoint": SOURCE_QUERY,
        "stac_endpoint": STAC_SEARCH,
        "source_objectids_requested": list(SOURCE_OBJECT_IDS),
        "source_objectids_returned": sorted(int(value) for value in polygon_records),
        "stac_collection": STAC_COLLECTION,
        "stac_item_ids_requested": list(STAC_ITEM_IDS),
        "stac_item_ids_returned": sorted(item_records),
        "area_crs": "EPSG:6933",
        "polygons": polygon_records,
        "stac_items": item_records,
        "comparisons": comparisons,
        "safety": {
            "source_feature_queries": 1,
            "stac_item_search_requests": 1,
            "asset_links_followed": 0,
            "asset_get_requests": 0,
            "quicklook_requests": 0,
            "raster_requests": 0,
            "azure_writes": 0,
            "redirects_followed": 0,
            "persistent_source_writes": 0,
        },
        "interpretation": (
            "Spatial overlap is descriptive evidence only. It does not establish "
            "that a legacy source identifier refers to a particular STAC Item, "
            "and it never changes a reference status to verified."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/geo+json, application/json",
    })
    source = request_source_polygons(session)
    stac = request_stac_items(session)
    report = build_report(source, stac)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "source_polygons": len(report["polygons"]),
        "stac_items": len(report["stac_items"]),
        "comparisons": len(report["comparisons"]),
        "safety": report["safety"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
