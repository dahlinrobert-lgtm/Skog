"""Offline-only prospective Sentinel control contract; never authorizes V1 replay."""
import math
import re
from datetime import datetime, timezone
from shapely.geometry import shape
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256

COLLECTION = "sentinel-2-l2a"

def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timezone required")
    return dt.astimezone(timezone.utc).isoformat()

def footprint(value):
    if not isinstance(value, dict) or set(value) != {"type", "coordinates"}:
        raise ValueError("invalid footprint structure")
    if value["type"] not in ("Polygon", "MultiPolygon"):
        raise ValueError("invalid footprint type")
    def check(node):
        if not isinstance(node, list) or not node:
            raise ValueError("invalid coordinates")
        if isinstance(node[0], list):
            for child in node:
                check(child)
        elif (len(node) != 2 or any(type(v) not in (int, float) or not math.isfinite(v) for v in node)
              or not -180 <= node[0] <= 180 or not -90 <= node[1] <= 90):
            raise ValueError("invalid WGS84 position")
    check(value["coordinates"])
    geom = shape(value)
    if geom.is_empty or not geom.is_valid or geom.area <= 0:
        raise ValueError("invalid footprint")
    return geom

def scene(item):
    if item.get("collection") != COLLECTION or not isinstance(item.get("id"), str) or not item["id"]:
        raise ValueError("invalid scene identity")
    geometry = item["geometry"]
    footprint(geometry)
    props = item["properties"]
    return {"item_id": item["id"], "collection": COLLECTION,
            "acquired_at": timestamp(props.get("datetime") or props["start_datetime"]),
            "geometry": geometry, "geometry_sha256": canonical_sha256(geometry)}

def inventory(pages):
    # Synthetic page sequences only: no network or pagination transport here.
    if not pages or len(pages) > 10:
        raise ValueError("invalid page count")
    result = {}
    for index, page in enumerate(pages):
        if page.get("type") != "FeatureCollection" or not isinstance(page.get("features"), list) or not isinstance(page.get("links"), list):
            raise ValueError("invalid page")
        if any(not isinstance(link, dict) for link in page["links"]):
            raise ValueError("invalid links")
        next_links = [link for link in page["links"] if link.get("rel") == "next"]
        if len(next_links) != int(index < len(pages)-1):
            raise ValueError("incomplete or ambiguous pagination")
        for item in page["features"]:
            row = scene(item)
            if row["item_id"] in result:
                raise ValueError("duplicate scene")
            result[row["item_id"]] = row
    if not result:
        raise ValueError("empty positive control")
    return result

def compare(get_pages, post_pages, known_id, known_acquired_at):
    left, right = inventory(get_pages), inventory(post_pages)
    if left.keys() != right.keys() or known_id not in left:
        raise ValueError("identity parity failed")
    if left[known_id]["acquired_at"] != timestamp(known_acquired_at):
        raise ValueError("known timestamp mismatch")
    rows = []
    for key in sorted(left):
        a, b = left[key], right[key]
        if a["acquired_at"] != b["acquired_at"] or not footprint(a["geometry"]).equals(footprint(b["geometry"])):
            raise ValueError("scene parity failed")
        rows.append({"get": a, "post": b, "digest_equal": a["geometry_sha256"] == b["geometry_sha256"]})
    return {"schema_version": 2, "status": "offline_contract_only",
            "historical_v1_status": "unresolved", "scenes": rows}
