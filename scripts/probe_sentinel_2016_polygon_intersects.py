#!/usr/bin/env python3
"""Read-only STAC search for the 2016 legacy Sentinel reference by source polygon."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date, datetime, time, timedelta, timezone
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
SOURCE_OBJECT_ID = 2624694
REFERENCE_ID = "S2AT33VWKL1C160721102059MS"
SENSING_DATE = "2016-07-21"
COLLECTIONS = ("sentinel-2-l1c", "sentinel-2-l2a")
LIMIT = 100
TIMEOUT = (15, 60)
USER_AGENT = "Skog-Sentinel-2016-Polygon-Intersects-Probe/1.0"
AREA_TRANSFORMER = Transformer.from_crs("EPSG:4326", "EPSG:6933", always_xy=True)


def canonical_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def request_source_polygon(session: requests.Session) -> dict[str, Any]:
    response = session.get(
        SOURCE_QUERY,
        params={
            "objectIds": str(SOURCE_OBJECT_ID),
            "outFields": "OBJECTID,Forebild,Avvdatum,Arealha",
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
    features = payload.get("features") if isinstance(payload, dict) else None
    if payload.get("error") or not isinstance(features, list) or len(features) != 1:
        raise RuntimeError("Expected exactly one source feature")
    feature = features[0]
    props = feature.get("properties") or {}
    if int(props.get("OBJECTID", feature.get("id", -1))) != SOURCE_OBJECT_ID:
        raise RuntimeError("Unexpected source OBJECTID")
    if props.get("Forebild") != REFERENCE_ID:
        raise RuntimeError("Source legacy reference differs from expected raw value")
    geometry_json = feature.get("geometry")
    if not isinstance(geometry_json, dict):
        raise RuntimeError("Source polygon geometry missing")
    geometry = shape(geometry_json)
    if geometry.is_empty or geometry.geom_type not in {"Polygon", "MultiPolygon"}:
        raise RuntimeError("Source geometry is empty or not polygonal")
    if not geometry.is_valid:
        raise RuntimeError("Source geometry invalid; no repair is permitted")
    return {
        "feature": feature,
        "geometry": geometry,
        "record": {
            "objectid": SOURCE_OBJECT_ID,
            "legacy_reference_raw": props.get("Forebild"),
            "reported_area_ha": props.get("Arealha"),
            "reported_event_date": props.get("Avvdatum"),
            "geometry": geometry_json,
            "geometry_sha256": canonical_sha256(geometry_json),
            "geometry_type": geometry.geom_type,
            "bbox": list(geometry.bounds),
            "area_m2": float(transform_geometry(AREA_TRANSFORMER.transform, geometry).area),
        },
    }


def query_body(collection: str, geometry: dict[str, Any]) -> dict[str, Any]:
    start = datetime.combine(date.fromisoformat(SENSING_DATE), time.min, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    return {
        "collections": [collection],
        "datetime": f"{start.isoformat().replace('+00:00', 'Z')}/{end.isoformat().replace('+00:00', 'Z')}",
        "intersects": geometry,
        "limit": LIMIT,
        "fields": {"exclude": ["assets"]},
    }


def safe_item(item: dict[str, Any], source_geometry: Any) -> dict[str, Any]:
    geometry_json = item.get("geometry")
    if not isinstance(geometry_json, dict):
        raise RuntimeError("STAC candidate has no geometry")
    geometry = shape(geometry_json)
    if geometry.is_empty or geometry.geom_type not in {"Polygon", "MultiPolygon"}:
        raise RuntimeError("STAC candidate geometry is empty or not polygonal")
    if not geometry.is_valid:
        return {
            "item_id": item.get("id"),
            "collection": item.get("collection"),
            "geometry_valid": False,
            "intersection_area_m2": None,
            "polygon_coverage_by_scene": None,
            "geometry": geometry_json,
        }
    projected_scene = transform_geometry(AREA_TRANSFORMER.transform, geometry)
    projected_source = transform_geometry(AREA_TRANSFORMER.transform, source_geometry)
    intersection = projected_scene.intersection(projected_source)
    source_area = projected_source.area
    props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
    return {
        "item_id": item.get("id"),
        "collection": item.get("collection"),
        "datetime": props.get("datetime") or props.get("start_datetime"),
        "platform": props.get("platform"),
        "grid_code": props.get("grid:code"),
        "legacy_mgrs_tile": props.get("s2:mgrs_tile"),
        "product_type": props.get("product:type"),
        "processing_version": props.get("processing:version"),
        "geometry": geometry_json,
        "bbox": item.get("bbox"),
        "geometry_sha256": canonical_sha256(geometry_json),
        "geometry_valid": True,
        "intersection_area_m2": float(intersection.area),
        "polygon_coverage_by_scene": float(intersection.area / source_area) if source_area else None,
        "intersects_source_polygon": bool(intersection.area > 0),
    }


def _search_collection(session: requests.Session, collection: str, geometry_json: dict[str, Any],
                       source_geometry: Any) -> dict[str, Any]:
    try:
        response = session.post(
            STAC_SEARCH,
            json=query_body(collection, geometry_json),
            timeout=TIMEOUT,
            allow_redirects=False,
        )
        if response.is_redirect:
            return {"status": "redirect_rejected", "http_status": response.status_code, "candidates": []}
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("features"), list):
            return {"status": "unexpected_response_shape", "candidates": []}
        features = payload["features"]
        candidates = [safe_item(item, source_geometry) for item in features if isinstance(item, dict)]
        return {
            "status": "complete" if len(features) < LIMIT else "possibly_truncated",
            "http_status": response.status_code,
            "candidate_count": len(candidates),
            "possibly_truncated": len(features) >= LIMIT,
            "candidates": candidates,
        }
    except requests.RequestException as exc:
        return {
            "status": "request_error",
            "http_status": getattr(getattr(exc, "response", None), "status_code", None),
            "error_type": type(exc).__name__,
            "candidates": [],
        }
    except ValueError:
        return {"status": "non_json_response", "candidates": []}


def collect_report(session: requests.Session) -> dict[str, Any]:
    source = request_source_polygon(session)
    geometry_json = source["record"]["geometry"]
    results = {
        collection: _search_collection(session, collection, geometry_json, source["geometry"])
        for collection in COLLECTIONS
    }
    complete = all(value["status"] == "complete" for value in results.values())
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "complete" if complete else "partial",
        "purpose": "Find Sentinel-2 STAC items acquired on 2016-07-21 whose footprints intersect the original source polygon, without using the legacy MGRS substring as a filter.",
        "source": source["record"],
        "search_date_utc": SENSING_DATE,
        "collections_queried": list(COLLECTIONS),
        "limit_per_collection": LIMIT,
        "collection_results": results,
        "safety": {
            "source_feature_queries": 1,
            "stac_item_search_requests": len(COLLECTIONS),
            "asset_links_followed": 0,
            "asset_get_requests": 0,
            "quicklook_requests": 0,
            "raster_requests": 0,
            "azure_writes": 0,
            "redirects_followed": 0,
            "persistent_source_writes": 0,
        },
        "interpretation": (
            "A spatially intersecting item is a candidate only. It does not prove that the legacy "
            "Forebild string identifies that item or that the item was used in the source analysis. "
            "No reference status is upgraded automatically."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/geo+json, application/json"})
    report = collect_report(session)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "source_objectid": SOURCE_OBJECT_ID,
        "candidate_counts": {key: value.get("candidate_count", 0) for key, value in report["collection_results"].items()},
        "safety": report["safety"],
    }, ensure_ascii=False))
    return 0 if report["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
