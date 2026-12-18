"""Offline-only two-root laser metadata contract; deliberately no transport."""
from dataclasses import dataclass
import json
import math
import sys

MAX_BYTES = 262_144
MAX_LAYERS = 128
MAX_DEPTH = 24
MAX_NODES = 16_384

@dataclass(frozen=True)
class Request:
    service: str
    url: str
    method: str = "GET"
    max_bytes: int = MAX_BYTES
    deadline_seconds: int = 15
    redirects: int = 0

# Technical specification 2026-05-13 p. 2 (UTF-8 percent-encoded path).
# Scan root uses the existing repository's previously used geodpags host;
# the specification's p. 2 variant geodapgs is unresolved, never a fallback.
PLAN = (
    Request("tree_height", "https://geodata.skogsstyrelsen.se/arcgis/rest/services/"
            "Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json"),
    Request("scan_date", "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
            "Geodataportal/GeodataportalVisaSkogligaGrunddataMetadata/MapServer?f=json"),
)

@dataclass(frozen=True)
class Fixture:
    request: Request
    status: int
    content_type: str
    content_encoding: str
    body: bytes

class Blocked(ValueError):
    pass

def _fail(reason):
    raise Blocked(reason)

def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _fail("duplicate_json_key")
        result[key] = value
    return result

def _number(value):
    return type(value) in (int, float) and abs(value) <= 1e12 and math.isfinite(value)

def _shape(value):
    pending = [(value, 0)]
    count = 0
    while pending:
        item, depth = pending.pop()
        count += 1
        if depth > MAX_DEPTH or count > MAX_NODES:
            _fail("json_structure_budget")
        if type(item) is dict:
            pending.extend((v, depth + 1) for v in item.values())
        elif type(item) is list:
            pending.extend((v, depth + 1) for v in item)
        elif type(item) is float and not math.isfinite(item):
            _fail("invalid_number")

def _parse(fixture, expected):
    if type(fixture) is not Fixture or type(fixture.request) is not Request:
        _fail("fixture_type")
    if fixture.request != expected or any(
        type(getattr(fixture.request, field)) is not type(getattr(expected, field))
        for field in expected.__dataclass_fields__
    ):
        _fail("request_outside_plan")
    if type(fixture.status) is not int or fixture.status != 200:
        _fail("http_status")
    if type(fixture.content_type) is not str or fixture.content_type.lower() not in (
        "application/json", "application/json; charset=utf-8",
    ):
        _fail("content_type")
    if type(fixture.content_encoding) is not str or fixture.content_encoding.lower() not in ("", "identity"):
        _fail("content_encoding")
    if type(fixture.body) is not bytes or not 0 < len(fixture.body) <= expected.max_bytes:
        _fail("body_budget")
    try:
        payload = json.loads(fixture.body.decode("utf-8"), object_pairs_hook=_unique,
                             parse_constant=lambda _: _fail("invalid_number"))
    except Blocked:
        raise
    except (ValueError, RecursionError):
        _fail("invalid_json")
    _shape(payload)
    if type(payload) is not dict:
        _fail("root_object_required")
    if "error" in payload:
        _fail("arcgis_error")
    if any(key in payload for key in ("features", "objectIds", "results", "catalogItems",
                                      "imageData", "href", "pixelData", "samples", "exceededTransferLimit")):
        _fail("unexpected_data_payload")
    if not _number(payload.get("currentVersion")) or payload["currentVersion"] <= 0:
        _fail("service_version_missing")
    if expected.service == "tree_height":
        if "layers" in payload:
            _fail("unexpected_service_shape")
        if (type(payload.get("bandCount")) is not int or not 1 <= payload["bandCount"] <= 64
                or type(payload.get("pixelType")) is not str
                or payload["pixelType"] not in ("S16", "U8", "S8", "U16", "S32", "U32", "F32", "F64", "U1", "U2", "U4")
                or not all(_number(payload.get(k)) and payload[k] > 0 for k in ("pixelSizeX", "pixelSizeY"))):
            _fail("image_schema")
        return {"service": expected.service, "status": "schema_observed",
                "band_count": payload["bandCount"], "signed_16_bit": payload["pixelType"] == "S16",
                "one_unit_pixel_size": payload["pixelSizeX"] == payload["pixelSizeY"] == 1}
    if "bandCount" in payload:
        _fail("unexpected_service_shape")
    layers = payload.get("layers")
    if type(layers) is not list or not 1 <= len(layers) <= MAX_LAYERS:
        _fail("map_schema")
    ids = set()
    for layer in layers:
        if (type(layer) is not dict or type(layer.get("id")) is not int
                or not 0 <= layer["id"] <= 2**31 - 1 or layer["id"] in ids
                or type(layer.get("name")) is not str or not 0 < len(layer["name"]) <= 512):
            _fail("map_layer_schema")
        ids.add(layer["id"])
    return {"service": expected.service, "status": "schema_observed",
            "layer_count": len(layers), "layer_zero_present": 0 in ids}

def _report(status, reason, results, examined):
    return {"status": status, "reason": reason, "synthetic_fixtures_examined": examined,
            "network_requests": 0, "live_execution_authorized": False,
            "actual_historical_coverage_verified": False, "actual_reference_verified": False,
            "model_evaluation_authorized": False, "services": results}

def review_synthetic(fixtures):
    """Fixed-order, exactly two in-memory fixtures; no file/URL input or callback."""
    if type(fixtures) is not tuple or len(fixtures) != len(PLAN):
        return _report("blocked", "exact_two_fixtures_required", [], 0)
    results = []
    for i, (fixture, expected) in enumerate(zip(fixtures, PLAN), 1):
        try:
            results.append(_parse(fixture, expected))
        except Blocked as exc:
            return _report("blocked", str(exc), results, i)
    return _report("synthetic_service_schema_complete", None, results, len(PLAN))

def main():
    # No flag, including a supposed approval flag, can enable networking here.
    print(json.dumps(_report("blocked", "live_transport_not_implemented", [], 0), sort_keys=True))
    return 2

if __name__ == "__main__":
    sys.exit(main())
