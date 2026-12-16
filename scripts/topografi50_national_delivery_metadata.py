"""Read-only inventory of the observed national Topografi 50 uttag.json shape.

No supplier access, download or order; not a county-delivery schema.
Raw order identifiers and coordinates are never returned or logged.
"""
from __future__ import annotations

import json
import math

MAX_METADATA_BYTES = 64 * 1024
MAX_OBJECT_COUNT = 2**63 - 1
NATIONAL_TABLES = {
    "mark_sverige.zip": {"mark", "markkantlinje", "sankmark", "markframkomlighet"},
    "naturvard_sverige.zip": {"skyddadnatur", "naturvardspunkt", "naturvardslinje", "restriktionsomrade"},
    "kommunikation_sverige.zip": {"vaglinje", "vagpunkt", "farjeled", "ovrig_vag", "transportled_fjall", "ledintressepunkt_fjall", "ralstrafik", "ralstrafikstation"},
    "text_sverige.zip": {"textpunkt", "textlinje"},
    "ledningar_sverige.zip": {"ledningslinje", "transformatoromrade", "transformatoromradespunkt"},
    "anlaggningsomrade_sverige.zip": {"anlaggningsomrade", "anlaggningsomradespunkt", "flygplatsomrade", "flygplatspunkt", "start_landningsbana"},
    "hojd_sverige.zip": {"hojdlinje", "hojdpunkt", "hojdkurvstext"},
    "kulturhistorisklamning_sverige.zip": {"kultur_lamning_linje", "kultur_lamning_punkt"},
    "militartomrade_sverige.zip": {"militart_omrade"},
    "administrativindelning_sverige.zip": {"administrativ_grans", "riksrose"},
    "norrapolcirkeln_sverige.zip": {"polcirkeln"},
    "byggnadsverk_sverige.zip": {"byggnad", "byggnadsanlaggningslinje", "byggnadsanlaggningspunkt", "byggnadspunkt"},
    "hydrografi_sverige.zip": {"hydroanlaggningslinje", "hydroanlaggningspunkt", "hydrografiskt_intressant_plats", "hydrolinje", "hydropunkt"},
}
CRS = {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::3006"}}


class MetadataError(ValueError):
    """Fixed diagnostic only."""


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise MetadataError("metadata_invalid")
        result[key] = value
    return result


def _constant(_):
    raise MetadataError("metadata_invalid")


def _keys(value, keys):
    return type(value) is dict and set(value) == keys


def _rectangle(geometry):
    # Structural check only: no coordinate-order interpretation, reprojection
    # or assertion that a rectangle is an administrative/land boundary.
    if not _keys(geometry, {"type", "coordinates"}) or geometry["type"] != "Polygon":
        raise MetadataError("delivery_rectangle_invalid")
    rings = geometry["coordinates"]
    if type(rings) is not list or len(rings) != 1:
        raise MetadataError("delivery_rectangle_invalid")
    ring = rings[0]
    if type(ring) is not list or len(ring) != 5:
        raise MetadataError("delivery_rectangle_invalid")
    for point in ring:
        if type(point) is not list or len(point) != 2 or any(
            type(n) not in (int, float) or abs(n) > 10**9 or not math.isfinite(n)
            for n in point
        ):
            raise MetadataError("delivery_rectangle_invalid")
    points = tuple(tuple(p) for p in ring)
    if points[0] != points[-1] or len(set(points[:-1])) != 4:
        raise MetadataError("delivery_rectangle_invalid")
    if len({p[0] for p in points}) != 2 or len({p[1] for p in points}) != 2:
        raise MetadataError("delivery_rectangle_invalid")
    if any((a[0] == b[0]) == (a[1] == b[1]) for a, b in zip(points, points[1:])):
        raise MetadataError("delivery_rectangle_invalid")
    return points


def inspect_national_metadata(raw: bytes):
    """Inventory national metadata privately; no archive contents verified."""
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_METADATA_BYTES:
        raise MetadataError("metadata_size")
    try:
        root = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                          parse_constant=_constant)
    except (ValueError, RecursionError, UnicodeError):
        raise MetadataError("metadata_invalid") from None
    if not _keys(root, {"type", "features", "crs"}) or root["type"] != "FeatureCollection":
        raise MetadataError("metadata_schema")
    if root["crs"] != CRS:
        raise MetadataError("metadata_crs")
    features = root["features"]
    if type(features) is not list or len(features) != len(NATIONAL_TABLES):
        raise MetadataError("national_inventory_mismatch")
    order, rectangle = None, None
    seen = set()
    mark = None
    tables = 0
    for f in features:
        if not _keys(f, {"type", "properties", "geometry"}) or f["type"] != "Feature":
            raise MetadataError("metadata_schema")
        p = f["properties"]
        if not _keys(p, {"orderidentitet", "filnamn", "statistik"}):
            raise MetadataError("metadata_schema")
        identifier = p["orderidentitet"]
        if type(identifier) is not str or not identifier.strip() or len(identifier) > 256:
            raise MetadataError("order_identity_mismatch")
        if order is not None and order != identifier:
            raise MetadataError("order_identity_mismatch")
        order = identifier
        name = p["filnamn"]
        if type(name) is not str or name not in NATIONAL_TABLES or name in seen:
            raise MetadataError("national_inventory_mismatch")
        seen.add(name)
        points = _rectangle(f["geometry"])
        if rectangle is not None and points != rectangle:
            raise MetadataError("delivery_rectangle_mismatch")
        rectangle = points
        stats = p["statistik"]
        expected = NATIONAL_TABLES[name]
        if type(stats) is not list or len(stats) != len(expected):
            raise MetadataError("table_inventory_mismatch")
        counts = {}
        for stat in stats:
            if not _keys(stat, {"tabellnamn", "antalObjekt"}):
                raise MetadataError("table_inventory_mismatch")
            table, count = stat["tabellnamn"], stat["antalObjekt"]
            if type(table) is not str or table not in expected or table in counts:
                raise MetadataError("table_inventory_mismatch")
            if type(count) is not int or not 0 <= count <= MAX_OBJECT_COUNT:
                raise MetadataError("table_count_invalid")
            counts[table] = count
        tables += len(counts)
        if name == "mark_sverige.zip":
            mark = counts
    if seen != set(NATIONAL_TABLES) or mark is None:
        raise MetadataError("national_inventory_mismatch")
    return {
        "status": "national_metadata_inventory_complete",
        "scope": "national_filenames",
        "declared_epsg": 3006,
        "archive_count": len(seen),
        "table_count": tables,
        "one_order_identifier": True,
        "identical_delivery_rectangles": True,
        "mark_table_counts_declared": dict(sorted(mark.items())),
        "mark_total_objects_declared": sum(mark.values()),
        "county_pilot_verified": False,
        "archive_bytes_verified": False,
        "archive_contents_verified": False,
        "coordinate_order_verified": False,
        "land_boundary_verified": False,
        "download_authorized": False,
        "customer_publication": False,
    }
