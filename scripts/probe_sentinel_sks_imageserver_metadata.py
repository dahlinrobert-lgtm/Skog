#!/usr/bin/env python3
"""Read-only metadata probe for Skogsstyrelsen Satellitdata 2.0 ImageServer.

This probe reads service metadata, raster-function metadata and a bounded
catalog sample/count. It never calls exportImage or downloads raster pixels.\n\nThe catalog request is limited to one metadata page (10 rows maximum).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

SERVICE = (
    "https://geodata.skogsstyrelsen.se/arcgis/rest/services/"
    "Publikt/Satellitdata_2_0/ImageServer"
)
TIMEOUT = (15, 45)
MAX_ITEM_METADATA_BYTES = 2 * 1024 * 1024
MAX_CATALOG_ITEMS_FOR_METADATA = 50
SAFE_SOURCE_FIELDS = {
    "mosaic_index", "acquisitiondate", "acquisition_date", "imagedate",
    "image_date", "mission", "sensor", "satellite", "instrument",
    "productid", "product_id", "sceneid", "scene_id", "granuleid",
    "granule_id", "tileid", "tile_id", "cloudcover", "cloud_cover",
    "date", "datetime", "starttime", "endtime", "sensingtime",
    "sensing_time", "platform", "spacecraft", "instrumentname",
}
USER_AGENT = "Skog-Sentinel-ImageServer-Metadata-Probe/1.0"

SERVICE_FIELDS = (
    "name", "description", "serviceDescription", "serviceDataType",
    "serviceSourceType", "pixelType", "bandCount", "spatialReference",
    "extent", "pixelSizeX", "pixelSizeY", "minPixelSize", "maxPixelSize",
    "capabilities", "maxRecordCount", "maxImageWidth", "maxImageHeight",
    "maxDownloadImageCount", "maxDownloadSizeLimit", "allowRasterFunction",
    "allowAnalysis", "allowExporting", "hasHistograms", "hasColormap",
    "hasRasterAttributeTable", "hasMultidimensions", "defaultMosaicMethod",
    "allowedMosaicMethods", "maxMosaicImageCount", "fields", "error",
)
FUNCTION_FIELDS = ("name", "description", "help", "arguments")


def _pick(source: dict[str, Any], allowed: tuple[str, ...]) -> dict[str, Any]:
    return {key: source[key] for key in allowed if key in source}


def _request_json(
    session: requests.Session, endpoint: str, params: dict[str, Any]
) -> dict[str, Any]:
    try:
        response = session.get(endpoint, params=params, timeout=TIMEOUT)
    except requests.RequestException as exc:
        return {
            "status": "request_error",
            "error_type": type(exc).__name__,
        }

    result: dict[str, Any] = {
        "http_status": response.status_code,
        "content_type": response.headers.get("content-type", "").split(";")[0],
    }
    try:
        payload = response.json()
    except ValueError:
        result["status"] = "non_json_response"
        return result

    if not isinstance(payload, dict):
        result["status"] = "unexpected_json_shape"
        return result

    if "error" in payload:
        error = payload["error"]
        if isinstance(error, dict):
            result["error"] = _pick(error, ("code", "message", "details"))
        else:
            result["error"] = str(error)[:300]
        result["status"] = "service_error"
        return result

    result["status"] = "ok" if response.ok else "http_error"
    result["payload"] = payload
    return result



def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1]


def extract_source_information(xml_bytes: bytes) -> dict[str, Any]:
    """Extract only allowlisted source metadata; never publish file paths or URLs."""
    digest = hashlib.sha256(xml_bytes).hexdigest()
    if len(xml_bytes) > MAX_ITEM_METADATA_BYTES:
        return {
            "status": "metadata_too_large",
            "metadata_bytes": len(xml_bytes),
            "metadata_sha256": digest,
        }
    if re.search(br"<!DOCTYPE|<!ENTITY", xml_bytes, flags=re.IGNORECASE):
        return {
            "status": "unsafe_xml_declaration",
            "metadata_bytes": len(xml_bytes),
            "metadata_sha256": digest,
        }
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return {
            "status": "invalid_xml",
            "metadata_bytes": len(xml_bytes),
            "metadata_sha256": digest,
        }

    nodes = []
    for element in root.iter():
        if _local_name(element.tag).lower() != "source_information":
            continue
        attributes = {}
        attribute_names = []
        for key, value in element.attrib.items():
            name = _local_name(key)
            attribute_names.append(name)
            if name.lower() in SAFE_SOURCE_FIELDS:
                attributes[name] = value[:300]
        child_values = {}
        for child in list(element):
            name = _local_name(child.tag)
            value = (child.text or "").strip()
            if value and name.lower() in SAFE_SOURCE_FIELDS:
                child_values[name] = value[:300]
        nodes.append({
            "attribute_names": sorted(attribute_names),
            "safe_attributes": attributes,
            "safe_child_values": child_values,
        })

    return {
        "status": "ok",
        "metadata_bytes": len(xml_bytes),
        "metadata_sha256": digest,
        "xml_root": _local_name(root.tag),
        "source_information_count": len(nodes),
        "source_information": nodes,
    }


def _request_raster_metadata(
    session: requests.Session, raster_id: int
) -> dict[str, Any]:
    endpoint = f"{SERVICE}/{raster_id}/info/metadata"
    try:
        response = session.get(endpoint, timeout=TIMEOUT)
    except requests.RequestException as exc:
        return {
            "object_id": raster_id,
            "status": "request_error",
            "error_type": type(exc).__name__,
        }

    result: dict[str, Any] = {
        "object_id": raster_id,
        "http_status": response.status_code,
        "content_type": response.headers.get("content-type", "").split(";")[0],
    }
    if not response.ok:
        result["status"] = "http_error"
        return result
    result.update(extract_source_information(response.content))
    return result


def collect_report(session: requests.Session) -> dict[str, Any]:
    username = os.environ.get("SKOGSSTYRELSEN_GEODATA_USERNAME", "")
    password = os.environ.get("SKOGSSTYRELSEN_GEODATA_PASSWORD", "")
    credentials_present = bool(username and password)
    if credentials_present:
        session.auth = (username, password)

    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "service": SERVICE,
        "purpose": "Read-only service/function/full catalog metadata; no raster pixels requested",
        "authentication_method": "HTTP Basic authentication" if credentials_present else "anonymous",
        "credentials_present": credentials_present,
        "raster_export_performed": False,
        "checks": {},
    }

    root = _request_json(session, SERVICE, {"f": "json"})
    if root.get("status") == "ok":
        payload = root.pop("payload")
        root["metadata"] = _pick(payload, SERVICE_FIELDS)
    report["checks"]["service_metadata"] = root

    functions = _request_json(
        session, f"{SERVICE}/rasterFunctionInfos", {"f": "json"}
    )
    if functions.get("status") == "ok":
        payload = functions.pop("payload")
        items = payload.get("rasterFunctionInfos", [])
        functions["functions"] = [
            _pick(item, FUNCTION_FIELDS)
            for item in items
            if isinstance(item, dict)
        ] if isinstance(items, list) else []
        if "error" in payload:
            functions["service_error"] = payload["error"]
    report["checks"]["raster_function_infos"] = functions

    count = _request_json(
        session,
        f"{SERVICE}/query",
        {"where": "1=1", "returnCountOnly": "true", "f": "json"},
    )
    if count.get("status") == "ok":
        payload = count.pop("payload")
        count["count"] = payload.get("count")
        if "fields" in payload:
            count["fields"] = payload["fields"]
    report["checks"]["catalog_count"] = count

    inventory = _request_json(
        session,
        f"{SERVICE}/query",
        {
            "where": "1=1",
            "outFields": "*",
            "returnGeometry": "false",
            "orderByFields": "OBJECTID",
            "resultRecordCount": 50,
            "f": "json",
        },
    )
    if inventory.get("status") == "ok":
        payload = inventory.pop("payload")
        inventory["fields"] = payload.get("fields", [])
        features = payload.get("features", [])
        inventory["features"] = [
            {"attributes": feature.get("attributes", {})}
            for feature in features
            if isinstance(feature, dict)
        ] if isinstance(features, list) else []
        inventory["feature_count"] = len(inventory["features"])
        inventory["exceeded_transfer_limit"] = payload.get("exceededTransferLimit", False)
        expected_count = report["checks"]["catalog_count"].get("count")
        inventory["matches_catalog_count"] = (
            expected_count == inventory["feature_count"]
            and not inventory["exceeded_transfer_limit"]
        )
    report["checks"]["catalog_inventory"] = inventory

    # XML metadata only; no raster pixels or rendered images are requested.
    features = inventory.get("features", [])
    object_ids = []
    for feature in features:
        attributes = feature.get("attributes", {}) if isinstance(feature, dict) else {}
        object_id = attributes.get("OBJECTID")
        if isinstance(object_id, int) and object_id not in object_ids:
            object_ids.append(object_id)
    object_ids = object_ids[:MAX_CATALOG_ITEMS_FOR_METADATA]
    item_metadata = [
        _request_raster_metadata(session, object_id)
        for object_id in object_ids
    ]
    report["checks"]["raster_catalog_item_metadata"] = {
        "requested_count": len(object_ids),
        "max_items": MAX_CATALOG_ITEMS_FOR_METADATA,
        "metadata_only": True,
        "items": item_metadata,
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    report = collect_report(session)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
