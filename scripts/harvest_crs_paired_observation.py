"""Synthetic-only paired observation metadata binder; never source attestation."""
import hashlib
import json
from datetime import datetime, timezone
from scripts.harvest_crs_response_evidence import require, unique, reject_constant
from scripts.harvest_crs_polygon_holes import compare_polygon_holes

MAX_GAP_SECONDS = 120
FORMATS = ("json", "geojson")

def observed_time(value):
    require(type(value) is str and value.endswith("Z"))
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid UTC observation time") from exc
    require(dt.tzinfo is not None and dt.utcoffset().total_seconds() == 0
            and dt.isoformat(timespec="seconds").replace("+00:00", "Z") == value)
    return dt

def request_digest(source, layer, object_ids, fmt):
    require(type(source) is str and source and len(source) <= 512 and source.startswith("https://")
            and not any(x in source for x in ("?", "#", "@")))
    require(type(layer) is str and layer and len(layer) <= 128 and "/" not in layer)
    require(type(object_ids) is list and object_ids
            and all(type(i) is int and i > 0 for i in object_ids)
            and len(set(object_ids)) == len(object_ids))
    require(fmt in FORMATS)
    request = {"source_endpoint": source, "layer": layer, "object_ids": sorted(object_ids),
               "format": fmt, "requested_crs": 4326}
    return hashlib.sha256(json.dumps(request, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def validate_observation(obs, fmt, response_bytes, expected_ids):
    require(type(obs) is dict and set(obs) == {"source_endpoint","layer","object_ids",
            "requested_format","requested_crs","observed_utc","request_sha256","response_sha256",
            "response_complete"})
    require(obs["requested_format"] == fmt and type(obs["requested_crs"]) is int
            and obs["requested_crs"] == 4326 and obs["response_complete"] is True)
    require(type(obs["response_sha256"]) is str and
            obs["response_sha256"] == hashlib.sha256(response_bytes).hexdigest())
    expected_request = request_digest(obs["source_endpoint"],obs["layer"],obs["object_ids"],fmt)
    require(type(obs["request_sha256"]) is str and obs["request_sha256"] == expected_request)
    require(obs["object_ids"] == expected_ids)
    return observed_time(obs["observed_utc"])

def bind_paired_observation(esri_bytes,geojson_bytes,expected_ids,esri_observation,geojson_observation):
    a = validate_observation(esri_observation,"json",esri_bytes,expected_ids)
    b = validate_observation(geojson_observation,"geojson",geojson_bytes,expected_ids)
    require(esri_observation["source_endpoint"] == geojson_observation["source_endpoint"]
            and esri_observation["layer"] == geojson_observation["layer"])
    require(abs((a-b).total_seconds()) <= MAX_GAP_SECONDS)
    parity = compare_polygon_holes(esri_bytes,geojson_bytes,expected_ids)
    require(parity["esri_response_sha256"] == esri_observation["response_sha256"]
            and parity["geojson_response_sha256"] == geojson_observation["response_sha256"])
    return {"schema_version": 1, "comparison": parity["comparison"],
            "feature_count": parity["feature_count"], "id_set_sha256": parity["id_set_sha256"],
            "esri_request_sha256": esri_observation["request_sha256"],
            "geojson_request_sha256": geojson_observation["request_sha256"],
            "esri_response_sha256": parity["esri_response_sha256"],
            "geojson_response_sha256": parity["geojson_response_sha256"],
            "observation_gap_seconds": abs(int((a-b).total_seconds())),
            "metadata_bound": True, "metadata_authenticated": False,
            "source_attested": False, "historical_crs_verified": False, "serving_approved": False}
