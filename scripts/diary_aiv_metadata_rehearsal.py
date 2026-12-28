"""Inert G2a.1a metadata-only request/response contract; no HTTP client or I/O.

The historical URL is a policy literal, never contacted by this module.
Exchange and timing inputs are invented observations, not transport attestation.
"""
from dataclasses import dataclass
import hashlib
import json
import math
import re


BASE = ("https://ext-geodata-acc.lansstyrelsen.se/arcgis/rest/services/"
        "atgarderivatten/lst_aiv_read/MapServer")
PER_RESPONSE = 256 * 1024
TOTAL_BYTES = 1024 * 1024
TOTAL_MS = 60_000
MAX_CHUNKS = 4096
MAX_FIELDS = 256
LAYER_EXPECTED = (
    (0, "Punkt", "esriGeometryPoint"),
    (1, "Linje", "esriGeometryPolyline"),
    (2, "Polygon", "esriGeometryPolygon"),
)
FIELD_TYPES = frozenset({
    "esriFieldTypeOID", "esriFieldTypeInteger", "esriFieldTypeSmallInteger",
    "esriFieldTypeString", "esriFieldTypeGUID", "esriFieldTypeGlobalID",
    "esriFieldTypeDate", "esriFieldTypeDouble", "esriFieldTypeSingle",
    "esriFieldTypeGeometry",
})


@dataclass(frozen=True)
class Request:
    method: str
    url: str
    headers: tuple


PLAN = tuple(Request("GET", BASE + suffix + "?f=json",
                     (("Accept", "application/json"), ("Accept-Encoding", "identity")))
             for suffix in ("", "/0", "/1", "/2"))


@dataclass(frozen=True)
class Chunk:
    delay_ms: int
    data: bytes


@dataclass(frozen=True)
class Exchange:
    request: Request
    response_url: str
    status: int
    headers: tuple
    header_delay_ms: int
    chunks: tuple
    eof_delay_ms: int = 0
    eof: bool = True


@dataclass(frozen=True)
class MetadataReceipt:
    request_url: str
    size: int
    sha256: str
    scope: str
    schema: tuple


@dataclass(frozen=True)
class Result:
    decision: str
    reason: str
    attempts: int
    counted_body_bytes: int
    elapsed_ms: int
    receipts: tuple = ()
    live_acquisition_allowed: bool = False
    source_schema_verified: bool = False
    custody_verified: bool = False
    publication_allowed: bool = False


class Hold(ValueError):
    pass


def _need(condition, reason):
    if not condition:
        raise Hold(reason)


def _unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        _need(key not in out, "duplicate_json_key")
        out[key] = value
    return out


def _invalid_constant(_):
    raise Hold("nonfinite_json")


def _exact_keys(value, keys):
    _need(type(value) is dict and set(value) == set(keys), "schema_unknown_or_missing")


def _positive_int(value):
    return type(value) is int and 0 < value <= 1_000_000


def _crs(value):
    _exact_keys(value, ("wkid",))
    _need(type(value["wkid"]) is int and value["wkid"] == 3006, "crs")


def _layer_identity(value, expected):
    _need(type(value["id"]) is int and value["id"] == expected[0]
          and value["name"] == expected[1]
          and value["geometryType"] == expected[2], "layer_identity")


def _schema(raw, index):
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                           parse_constant=_invalid_constant)
    except Hold:
        raise
    except (UnicodeError, ValueError, RecursionError, OverflowError):
        raise Hold("invalid_json") from None
    if index == 0:
        _exact_keys(value, ("currentVersion", "spatialReference", "layers",
                            "maxRecordCount"))
        version = value["currentVersion"]
        _need(type(version) in (int, float) and math.isfinite(version)
              and 0 < version < 100, "version")
        _crs(value["spatialReference"])
        _need(_positive_int(value["maxRecordCount"]), "reported_count_limit")
        layers = value["layers"]
        _need(type(layers) is list and len(layers) == 3, "layer_set")
        for actual, expected in zip(layers, LAYER_EXPECTED):
            _exact_keys(actual, ("id", "name", "geometryType"))
            _layer_identity(actual, expected)
        return ("root", version, 3006, value["maxRecordCount"], LAYER_EXPECTED)
    _exact_keys(value, ("id", "name", "geometryType", "type", "spatialReference",
                        "fields", "objectIdField", "maxRecordCount", "hasAttachments"))
    expected = LAYER_EXPECTED[index - 1]
    _layer_identity(value, expected)
    _need(value["type"] == "Feature Layer", "layer_type")
    _crs(value["spatialReference"])
    _need(_positive_int(value["maxRecordCount"]), "reported_count_limit")
    _need(type(value["hasAttachments"]) is bool, "attachment_flag")
    fields = value["fields"]
    _need(type(fields) is list and 1 <= len(fields) <= MAX_FIELDS, "field_count")
    seen = set()
    normalized = []
    for field in fields:
        _exact_keys(field, ("name", "type"))
        name, kind = field["name"], field["type"]
        _need(type(name) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", name)
              and name.casefold() not in seen and type(kind) is str and kind in FIELD_TYPES,
              "field_identity_or_type")
        seen.add(name.casefold())
        normalized.append((name, kind))
    oid = value["objectIdField"]
    _need(type(oid) is str and normalized.count((oid, "esriFieldTypeOID")) == 1
          and sum(kind == "esriFieldTypeOID" for _, kind in normalized) == 1,
          "object_id_field")
    # OID is a reported schema label only, not a durable identity.
    return ("layer", *expected, 3006, value["maxRecordCount"],
            value["hasAttachments"], oid, tuple(normalized))


def _headers(values):
    _need(type(values) is tuple and len(values) <= 3, "response_headers")
    out = {}
    for pair in values:
        _need(type(pair) is tuple and len(pair) == 2, "response_headers")
        name, value = pair
        _need(type(name) is str and type(value) is str, "response_headers")
        name = name.lower()
        _need(name in ("content-type", "content-length", "content-encoding")
              and name not in out and len(value) <= 100, "response_headers")
        out[name] = value
    _need(out.get("content-type") in ("application/json", "application/json; charset=utf-8"),
          "media_type")
    _need(out.get("content-encoding", "identity") == "identity", "content_encoding")
    length = out.get("content-length")
    if length is not None:
        _need(re.fullmatch(r"0|[1-9][0-9]{0,8}", length) is not None,
              "content_length")
        length = int(length)
        _need(length <= PER_RESPONSE, "declared_body_cap")
    return length


def rehearse(exchanges):
    """Fixed four exchanges, no network dispatch, all-or-none receipt admission.

    Rejected exchanges never return partial receipts or raw bytes. The byte and
    time limits apply to these observations; no wall-clock/socket enforcement.
    """
    attempts = counted = elapsed = 0
    receipts = []

    def advance(delay):
        nonlocal elapsed
        _need(type(delay) is int and delay >= 0, "timing")
        elapsed += delay
        _need(elapsed <= TOTAL_MS, "deadline")

    try:
        _need(type(exchanges) is tuple and len(exchanges) == len(PLAN), "fixed_scope")
        for index, (exchange, request) in enumerate(zip(exchanges, PLAN)):
            _need(type(exchange) is Exchange and type(exchange.request) is Request
                  and exchange.request == request, "request_identity")
            _need(elapsed < TOTAL_MS, "deadline")
            attempts += 1
            advance(exchange.header_delay_ms)
            _need(type(exchange.response_url) is str and exchange.response_url == request.url,
                  "response_url")
            _need(type(exchange.status) is int and exchange.status == 200, "http_status")
            length = _headers(exchange.headers)
            _need(type(exchange.chunks) is tuple and len(exchange.chunks) <= MAX_CHUNKS,
                  "chunk_count")
            body = bytearray()
            for chunk in exchange.chunks:
                _need(type(chunk) is Chunk and type(chunk.data) is bytes, "chunk_type")
                advance(chunk.delay_ms)
                # Refuse before copying the chunk into our accumulator.
                counted += len(chunk.data)
                _need(len(body) + len(chunk.data) <= PER_RESPONSE
                      and counted <= TOTAL_BYTES, "observed_body_cap")
                body.extend(chunk.data)
            advance(exchange.eof_delay_ms)
            _need(exchange.eof is True, "incomplete_body")
            _need(length is None or length == len(body), "content_length_mismatch")
            raw = bytes(body)
            schema = _schema(raw, index)
            receipts.append(MetadataReceipt(request.url, len(raw),
                                            hashlib.sha256(raw).hexdigest(),
                                            ("root" if index == 0 else str(index - 1)),
                                            schema))
        return Result("SYNTHETIC_PASS", "four_fixture_metadata_receipts",
                      attempts, counted, elapsed, tuple(receipts))
    except Hold as exc:
        return Result("HOLD", str(exc), attempts, counted, elapsed)
    except (TypeError, ValueError, AttributeError, KeyError, OverflowError, RecursionError):
        return Result("HOLD", "malformed_fixture", attempts, counted, elapsed)
