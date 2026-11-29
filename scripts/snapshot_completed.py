#!/usr/bin/env python3
"""Daily snapshot of Skogsstyrelsen completed-harvest polygons for Gräsmyr."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

try:
    from scripts.completed_snapshot_store import read_completed_archives, write_completed_archive
except ModuleNotFoundError:  # Direct execution as `python scripts/snapshot_completed.py`.
    from completed_snapshot_store import read_completed_archives, write_completed_archive

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config/area.json").read_text(encoding="utf-8"))
DATA = ROOT / "data"
SNAPSHOTS = DATA / "snapshots"
DATA.mkdir(exist_ok=True)
SNAPSHOTS.mkdir(exist_ok=True)

LAT = CONFIG["latitude"]
LON = CONFIG["longitude"]
RADIUS_M = int(float(CONFIG["radius_km"]) * 1000)
URL = "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaUtfordavverkning/MapServer/1/query"
FIELDS = "OBJECTID,Lannr,Lan,Kommunnr,Kommun,Arendear,Beteckn,Avverktyp,Skogstyp,AnmaldHa,SkogsodlHa,Natforha,Avvdatum,KallaDatum,KallaAreal,Forebild,Efterbild,Arealha"


def canonical_hash(value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def fetch():
    params = {
        "where": "1=1",
        "geometry": json.dumps({"x": LON, "y": LAT, "spatialReference": {"wkid": 4326}}),
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "distance": str(RADIUS_M),
        "units": "esriSRUnit_Meter",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": FIELDS,
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
        "resultRecordCount": "2000",
    }
    response = requests.get(URL, params=params, timeout=90, headers={"User-Agent": "Skog-Grasmyr-monitor/0.4"})
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        raise RuntimeError(data["error"].get("message", "Skogsstyrelsen REST error"))
    if not isinstance(data.get("features"), list):
        raise RuntimeError("The completed-harvest service returned no valid GeoJSON feature list")
    if data.get("exceededTransferLimit"):
        raise RuntimeError("The completed-harvest query exceeded the service transfer limit; refusing to save an incomplete snapshot")
    return data, response.url


def scope_metadata():
    """Stable fingerprint for the exact completed-layer query scope."""
    return {
        "query_scope_sha256": canonical_hash({
            "source": URL,
            "geometry": {"x": LON, "y": LAT, "spatialReference": {"wkid": 4326}},
            "geometryType": "esriGeometryPoint",
            "inSR": "4326",
            "distance": str(RADIUS_M),
            "units": "esriSRUnit_Meter",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": FIELDS,
            "returnGeometry": "true",
            "outSR": "4326",
        }),
        "query_scope": {
            "latitude": LAT,
            "longitude": LON,
            "radius_m": RADIUS_M,
            "geometry_type": "esriGeometryPoint",
            "spatial_reference": 4326,
        },
    }


def main():
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    data, request_url = fetch()
    features = data["features"]
    compact = {}
    for feature in features:
        props = feature.get("properties") or {}
        key = str(feature.get("id") or props.get("OBJECTID") or "")
        if not key:
            continue
        compact[key] = {
            "properties": props,
            "geometry_sha256": canonical_hash(feature.get("geometry")),
        }

    current_path = DATA / "completed_latest.json"
    current_scope = scope_metadata()
    old_data = None
    if current_path.exists():
        try:
            old_data = json.loads(current_path.read_text(encoding="utf-8"))
            if not isinstance(old_data, dict):
                raise ValueError("previous latest snapshot is not a JSON object")
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            raise RuntimeError(
                "Previous completed-harvest latest snapshot is unreadable; refusing to publish or infer a new baseline."
            ) from exc

    old_scope = (old_data or {}).get("query_scope_sha256")
    same_scope = bool(old_data and old_scope and old_scope == current_scope["query_scope_sha256"])
    comparable = same_scope and isinstance(old_data.get("features_by_id"), dict)
    if old_data and old_scope and old_scope != current_scope["query_scope_sha256"]:
        scope_transition = "changed"
    elif old_data and not old_scope:
        scope_transition = "unknown"
    else:
        scope_transition = "initial" if not old_data else "same"

    old = old_data.get("features_by_id", {}) if comparable else {}
    old_ids, current_ids = set(old), set(compact)
    is_baseline = old_data is None or not comparable
    result = {
        "checked_at": now.isoformat().replace("+00:00", "Z"),
        "source": URL,
        "request_url": request_url,
        "area": {"latitude": LAT, "longitude": LON, "radius_m": RADIUS_M},
        **current_scope,
        "count": len(features),
        "baseline": is_baseline,
        "comparison_status": "comparable" if comparable else (
            "scope_changed" if scope_transition == "changed" else (
                "scope_unknown" if scope_transition == "unknown" else "baseline"
            )
        ),
        "new_ids": sorted(current_ids - old_ids) if comparable else [],
        "missing_ids": sorted(old_ids - current_ids) if comparable else [],
        "changed_geometry_ids": sorted(
            key for key in current_ids & old_ids
            if compact[key]["geometry_sha256"] != old[key].get("geometry_sha256")
        ) if comparable else [],
        "features_by_id": compact,
        "note": "Current public-layer snapshot. Comparisons are emitted only when consecutive successful snapshots have the same query-scope fingerprint. Missing IDs mean absent from this query, not proof of deletion or felling; service coverage, filtering and source revisions may also explain changes."
    }
    current_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    # Chain only from a previous successful archive with the same query scope.
    previous_archives = read_completed_archives(SNAPSHOTS)
    previous_filename = previous_archives[-1][0] if previous_archives else None
    previous_collection = previous_archives[-1][1] if previous_archives else None
    if previous_collection and previous_collection.get("query_scope_sha256") != current_scope["query_scope_sha256"]:
        previous_filename = None
        previous_collection = None
    archive_result = write_completed_archive({
        "type": "FeatureCollection",
        "name": "Skogsstyrelsen Utförda avverkningar",
        "checked_at": result["checked_at"],
        "source": URL,
        **scope_metadata(),
        "features": features,
    }, SNAPSHOTS, previous_collection=previous_collection, previous_filename=previous_filename)
    print(json.dumps({
        "checked_at": result["checked_at"],
        "count": len(features),
        "baseline": is_baseline,
        "new_ids": len(result["new_ids"]),
        "missing_ids": len(result["missing_ids"]),
        "changed_geometry_ids": len(result["changed_geometry_ids"]),
        "archive": str((SNAPSHOTS / archive_result["filename"]).relative_to(ROOT)),
        "archive_format": archive_result["format"],
        "archive_bytes": archive_result["archive_bytes"],
        "full_compressed_bytes": archive_result["full_compressed_bytes"],
        "estimated_savings_pct": archive_result["estimated_savings_pct"],
        "added_features": archive_result["added"],
        "updated_features": archive_result["updated"],
        "removed_features": archive_result["removed"],
        "geometry_omitted_for_attribute_updates": archive_result["geometry_omitted"],
        "comparison_status": result["comparison_status"],
        "scope_transition": scope_transition,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
