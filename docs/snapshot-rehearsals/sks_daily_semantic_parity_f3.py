"""Strict, decoded synthetic row parity; not a provider-format parser or authority."""
from dataclasses import dataclass
import hashlib
import json

import sks_daily_route_policy_f1 as f1
from scripts.samrad_gpkg_local_inventory import normal_uuid

MAX_ROWS = 512
MAX_VERTICES = 256
FAMILIES = {"points": "Point", "lines": "LineString", "areas": "Polygon",
            "fixture_features": "Polygon"}


@dataclass(frozen=True)
class Delivery:
    route: str
    context: f1.Context
    expected_counts: tuple[int, ...]
    completeness_attested: bool
    rows: tuple[dict, ...]


@dataclass(frozen=True)
class Result:
    status: str
    reason: str
    counts: tuple[int, ...] = ()
    canonical_sha256: str | None = None
    production_authorized: bool = False
    snapshot_written: bool = False
    real_parity_proven: bool = False


class Hold(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Hold(reason)


def keys(value, expected):
    return type(value) is dict and set(value) == set(expected)


def xy(value):
    need(type(value) is list and len(value) == 2 and
         all(type(v) is int and abs(v) <= 10**8 for v in value), "geometry")
    return tuple(value)


def chain(value, min_vertices):
    need(type(value) is list and min_vertices <= len(value) <= MAX_VERTICES, "geometry")
    return tuple(xy(v) for v in value)


def geometry(g, family, route):
    # Explicit fixture mapping only; no reprojection, ring reversal,
    # tolerance, repair, geometry flattening, or native GPKG parsing.
    if route == "REST":
        need(type(g) is dict and keys(g.get("spatialReference"), ("wkid",))
             and type(g["spatialReference"]["wkid"]) is int
             and g["spatialReference"]["wkid"] == 3006, "crs")
        if family == "Point":
            need(keys(g, ("x","y","spatialReference")), "geometry")
            value = [g["x"], g["y"]]
        else:
            field = "paths" if family == "LineString" else "rings"
            need(keys(g, (field,"spatialReference")) and type(g[field]) is list
                 and len(g[field]) == 1, "geometry")
            value = g[field][0]
    else:
        need(type(g) is dict and type(g.get("crs")) is int and g["crs"] == 3006, "crs")
        need(keys(g, ("type","coordinates","crs")) and g["type"] == family, "geometry")
        value = g["coordinates"]
        if family == "Polygon":
            need(type(value) is list and len(value) == 1, "geometry")
            value = value[0]
    if family == "Point":
        return xy(value)
    result = chain(value, 2 if family == "LineString" else 4)
    if family == "Polygon":
        need(result[0] == result[-1] and len(set(result[:-1])) >= 3, "geometry")
    return result


def text_value(v):
    need(type(v) is str and 0 < len(v) <= 128 and
         not any(ord(c) < 32 or ord(c) == 127 for c in v), "attributes")
    return v


def row(record, route, context):
    need(type(record) is dict and type(record.get("layer")) is str
         and record["layer"] in context.layers and record["layer"] in FAMILIES, "layer")
    layer = record["layer"]
    if route == "REST":
        need(keys(record, ("layer","attributes","geometry")), "schema")
        a = record["attributes"]
        need(keys(a, ("StableId","OBJECTID","Case","Status","AreaM2")), "schema")
        stable, oid = a["StableId"], a["OBJECTID"]
        case, status, area = a["Case"], a["Status"], a["AreaM2"]
    else:
        need(keys(record, ("layer","stable_id","object_id","attrs","geometry")), "schema")
        a = record["attrs"]
        need(keys(a, ("case","status","area_m2")), "schema")
        stable, oid = record["stable_id"], record["object_id"]
        case, status, area = a["case"], a["status"], a["area_m2"]
    need(type(oid) is int and oid > 0, "identity")
    if context.product == "samrad":
        stable = normal_uuid(stable)
        need(stable is not None, "identity")
    else:
        # Invented stable ID fixture, not a claim about harvest provider IDs.
        need(f1.token(stable), "identity")
    need(area is None or (type(area) is int and 0 <= area <= 10**12), "attributes")
    return (layer, stable), ((text_value(case), text_value(status), area),
                             geometry(record["geometry"], FAMILIES[layer], route))


def index(delivery, context):
    need(type(delivery) is Delivery and type(delivery.route) is str and
         delivery.route in f1.ORDER and f1.context_ok(delivery.context)
         and delivery.context == context, "context")
    need(delivery.completeness_attested is True and type(delivery.expected_counts) is tuple
         and len(delivery.expected_counts) == len(context.layers)
         and all(type(v) is int and 0 <= v <= MAX_ROWS for v in delivery.expected_counts)
         and type(delivery.rows) is tuple and len(delivery.rows) <= MAX_ROWS
         and sum(delivery.expected_counts) == len(delivery.rows), "completeness")
    seen = {}
    counts = dict.fromkeys(context.layers, 0)
    for record in delivery.rows:
        key, value = row(record, delivery.route, context)
        need(key not in seen, "duplicate_identity")
        seen[key] = value
        counts[key[0]] += 1
    need(tuple(counts.values()) == delivery.expected_counts, "completeness")
    return seen


def compare(primary, reserve):
    try:
        need(type(primary) is Delivery and type(reserve) is Delivery
             and primary.route == "ZIP" and reserve.route in ("FILE","REST")
             and f1.context_ok(primary.context), "context")
        context = primary.context
        need(context.layers == (("points","lines","areas") if context.product == "samrad"
                                else ("fixture_features",)), "profile")
        a, b = index(primary, context), index(reserve, context)
        need(primary.expected_counts == reserve.expected_counts, "count_mismatch")
        need(a.keys() == b.keys(), "identity_mismatch")
        for key in a:
            need(a[key][0] == b[key][0], "attribute_mismatch")
            need(a[key][1] == b[key][1], "geometry_mismatch")
        # Digest binds the context/profile and sorted rows, not route-specific OIDs.
        envelope = [context.product, context.delivery_day, context.scope,
                    context.version, context.profile, context.layers,
                    primary.expected_counts, sorted(a.items())]
        digest = hashlib.sha256(json.dumps(envelope, ensure_ascii=True,
                         separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        return Result("PASS_SYNTHETIC_PARITY_ONLY", "exact_fixture_match",
                      primary.expected_counts, digest)
    except Hold as exc:
        return Result("HOLD", str(exc))
