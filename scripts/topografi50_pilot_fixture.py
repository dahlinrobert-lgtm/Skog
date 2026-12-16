"""Synthetic-only Topografi 50 pilot contract and aggregate partition proof.

No supplier access, CLI, real-delivery schema assumption or production loader.
The tiny fixture format is deliberately NOT a claim about a real GeoPackage.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import sqlite3
import struct
import zipfile
from contextlib import closing

MAX_ARCHIVE_BYTES = 2 * 1024 * 1024
MAX_MEMBER_BYTES = 1024 * 1024
MAX_FEATURES = 128
MAX_GEOMETRY_BYTES = 64 * 1024
MEMBERS = {"synthetic_manifest.json", "synthetic_mark.gpkg"}
SCOPE = {
    "fixture_only": True, "product": "Topografi 50", "document_version": "2026.05",
    "county_code": "25", "crs": 3006, "license_declared": "CC0",
    "layer": "mark",
}
# Only exact, documented code/name pairs; no fallback to land. An unreviewed
# type is a stop, not the same thing as explicitly mapped unknown (2648).
CLASSES = {
    2631: ("Hav", "sea"),
    2632: ("Sjö", "lake"),
    2633: ("Vattendragsyta", "river"),
    2634: ("Anlagt vatten", "artificial_water"),
    2635: ("Glaciär", "glacier"),
    2636: ("Sluten bebyggelse", "land"),
    2637: ("Hög bebyggelse", "land"),
    2638: ("Låg bebyggelse", "land"),
    2639: ("Industri- och handelsbebyggelse", "land"),
    2640: ("Öppen mark", "land"),
    2642: ("Åker", "land"),
    2643: ("Fruktodling", "land"),
    2644: ("Kalfjäll", "land"),
    2645: ("Barr- och blandskog", "land"),
    2646: ("Lövskog", "land"),
    2647: ("Fjällbjörkskog", "land"),
    2648: ("Ej karterat område", "mapped_unknown"),
}
CATEGORIES = tuple(sorted({category for _, category in CLASSES.values()}))


class PilotError(ValueError):
    """Fixed diagnostic only; never includes source values or SQL errors."""


def classify(code, name):
    if type(code) is not int or type(name) is not str:
        raise PilotError("unreviewed_class")
    pair = CLASSES.get(code)
    if pair is None or pair[0] != name:
        raise PilotError("unreviewed_class")
    return pair[1]


def _strict_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise PilotError("manifest_invalid")
        result[key] = value
    return result


def _fixture_manifest(raw):
    try:
        value = json.loads(raw, object_pairs_hook=_strict_object)
    except (ValueError, UnicodeError, RecursionError):
        raise PilotError("manifest_invalid") from None
    if type(value) is not dict or set(value) != set(SCOPE):
        raise PilotError("manifest_invalid")
    if any(type(value[k]) is not type(v) or value[k] != v for k, v in SCOPE.items()):
        raise PilotError("manifest_invalid")


def _archive(data, expected_sha256):
    if type(data) is not bytes or not 0 < len(data) <= MAX_ARCHIVE_BYTES:
        raise PilotError("archive_size")
    if (type(expected_sha256) is not str
            or hashlib.sha256(data).hexdigest() != expected_sha256):
        raise PilotError("archive_digest")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            if len(members) != 2 or {entry.filename for entry in members} != MEMBERS:
                raise PilotError("archive_members")
            for entry in members:
                if (entry.is_dir() or entry.flag_bits & 1
                        or (entry.external_attr >> 16) & 0o170000 == 0o120000
                        or not 0 < entry.file_size <= MAX_MEMBER_BYTES
                        or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                    raise PilotError("archive_member_invalid")
            # Read bounded, exact fixture members (no filesystem extraction).
            contents = {entry.filename: archive.read(entry) for entry in members}
            if any(len(contents[entry.filename]) != entry.file_size for entry in members):
                raise PilotError("archive_member_invalid")
            if archive.testzip() is not None:
                raise PilotError("archive_crc")
    except PilotError:
        raise
    except (OSError, EOFError, ValueError, RuntimeError, NotImplementedError, zipfile.BadZipFile):
        raise PilotError("archive_invalid") from None
    _fixture_manifest(contents["synthetic_manifest.json"])
    return contents["synthetic_mark.gpkg"]


def _fixture_wkb(blob):
    # Synthetic fixtures use only little endian, no envelope, 2D standard
    # GeoPackage binary; do not extend to an actual source without review.
    if (type(blob) is not bytes or not 13 <= len(blob) <= MAX_GEOMETRY_BYTES
            or blob[:4] != b"GP\x00\x01" or struct.unpack("<i", blob[4:8])[0] != 3006
            or blob[8] != 1 or struct.unpack("<I", blob[9:13])[0] not in (3, 6)):
        raise PilotError("fixture_geometry_header")
    return blob[8:]


def _rows(sqlite_bytes):
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(sqlite_bytes)
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise PilotError("fixture_sqlite_integrity")
            if db.execute("PRAGMA application_id").fetchone() != (0x47504B47,):
                raise PilotError("fixture_schema")
            declarations = db.execute(
                "SELECT table_name,column_name,geometry_type_name,srs_id,z,m "
                "FROM gpkg_geometry_columns"
            ).fetchall()
            if declarations != [("mark", "geom", "GEOMETRY", 3006, 0, 0)]:
                raise PilotError("fixture_schema")
            # Only synthetic schema; exact columns and actual ordinary tables.
            for table, columns in (
                ("mark", {"objekttypnr", "objekttyp", "geom"}),
                ("gpkg_geometry_columns", {"table_name", "column_name",
                                          "geometry_type_name", "srs_id", "z", "m"}),
            ):
                kind = db.execute("SELECT type FROM sqlite_master WHERE name=?", (table,)).fetchall()
                if kind != [("table",)] or {
                    row[1] for row in db.execute(f"PRAGMA table_info({table})")
                } != columns:
                    raise PilotError("fixture_schema")
            count = db.execute("SELECT COUNT(*) FROM mark").fetchone()[0]
            if not 0 < count <= MAX_FEATURES:
                raise PilotError("fixture_feature_limit")
            out = [(classify(code, name), _fixture_wkb(blob)) for code, name, blob in
                   db.execute("SELECT objekttypnr,objekttyp,geom FROM mark")]
            if len(out) != count:
                raise PilotError("fixture_count")
            return out
    except PilotError:
        raise
    except (sqlite3.Error, SystemError, ValueError, OverflowError):
        raise PilotError("fixture_sqlite_invalid") from None


def inspect_fixture(data, expected_sha256):
    """Aggregate-only archive, class, header custody; no GEOS verdict."""
    rows = _rows(_archive(data, expected_sha256))
    return {
        "status": "synthetic_header_census_complete",
        "feature_count": len(rows),
        "class_counts": {cat: sum(row[0] == cat for row in rows) for cat in CATEGORIES},
        "geometry_validity_checked": False,
        "real_delivery_verified": False,
        "land_boundary_verified": False,
        "customer_publication": False,
    }


def audit_partition_fixture(data, expected_sha256, synthetic_reference_wkb):
    """Strict synthetic-only GEOS partition, no repairs or tolerance transfer.

    Positive overlap, uncategorized coverage or mapped unknown yield review.
    Outputs only aggregate areas, never a mask or source geometry. Reference
    boundary is a synthetic argument; there is no real-reference loader.
    """
    return _audit_fixture(data, expected_sha256, synthetic_reference_wkb)


def audit_footprint_fixture(data, expected_sha256, synthetic_reference_wkb,
                            synthetic_footprint_wkb):
    """Compare ONE synthetic footprint to both administrative and mark areas.

    No CRS inference, hypothesis selection, actual source loader or pixel QA.
    Outside the administrative reference is not classified as water.
    """
    if type(synthetic_footprint_wkb) is not bytes:
        raise PilotError("invalid_polygon")
    return _audit_fixture(data, expected_sha256, synthetic_reference_wkb,
                          synthetic_footprint_wkb)


def _audit_fixture(data, expected_sha256, synthetic_reference_wkb, footprint_wkb=None):
    from shapely import from_wkb, unary_union
    from shapely.errors import GEOSException

    def area(g):
        value = g.area
        if not math.isfinite(value) or value < 0:
            raise PilotError("overlay_area")
        return value

    def polygon(wkb):
        if type(wkb) is not bytes or not 5 <= len(wkb) <= MAX_GEOMETRY_BYTES:
            raise PilotError("invalid_polygon")
        g = from_wkb(wkb)
        if (g.geom_type not in ("Polygon", "MultiPolygon") or g.is_empty
                or g.has_z or g.has_m or not g.is_valid or area(g) <= 0):
            raise PilotError("invalid_polygon")
        return g

    rows = _rows(_archive(data, expected_sha256))
    try:
        reference = polygon(synthetic_reference_wkb)
        shapes = [(category, polygon(wkb)) for category, wkb in rows]
        clipped = [(category, geom.intersection(reference)) for category, geom in shapes]
        # Check actual pairwise positive area (including duplicates), not
        # cancellation of scalar union areas. Tiny synthetic workload only.
        if any(area(left.intersection(right)) > 0
               for i, (_, left) in enumerate(clipped) for _, right in clipped[i + 1:]):
            raise PilotError("positive_overlap")
        mapped = unary_union([geom for _, geom in clipped])
        uncovered = area(reference.difference(mapped))
        outside = area(unary_union([geom for _, geom in shapes]).difference(reference))
        areas = {cat: area(unary_union([g for kind, g in clipped if kind == cat]))
                 for cat in CATEGORIES}
        complete = uncovered == 0 and areas["mapped_unknown"] == 0
        if footprint_wkb is not None:
            footprint = polygon(footprint_wkb)
            inside = footprint.intersection(reference)
            footprint_area = area(footprint)
            outside_admin = area(footprint.difference(reference))
            footprint_classes = {
                cat: area(inside.intersection(unary_union(
                    [g for kind, g in clipped if kind == cat])))
                for cat in CATEGORIES
            }
            unknown = area(inside.difference(mapped))
            inside_area = area(inside)
            # Tiny synthetic exercise only: check both non-overlapping
            # partitions conserve area. Not a real-boundary acceptance limit.
            if (not math.isclose(math.fsum([inside_area, outside_admin]),
                                 footprint_area, rel_tol=1e-12, abs_tol=1e-8)
                    or not math.isclose(math.fsum([*footprint_classes.values(), unknown]),
                                        inside_area, rel_tol=1e-12, abs_tol=1e-8)):
                raise PilotError("footprint_partition_incomplete")
            return {
                "status": "synthetic_footprint_comparison_complete",
                "footprint_m2": footprint_area,
                "inside_administrative_m2": inside_area,
                "outside_administrative_m2": outside_admin,
                "classified_m2": footprint_classes,
                "uncovered_unknown_m2": unknown,
                "reference_partition_requires_review": not complete,
                "hypothesis_selected": False,
                "real_delivery_verified": False,
                "land_boundary_verified": False,
                "pixel_content_verified": False,
                "customer_publication": False,
            }
        return {
            "status": "synthetic_partition_complete" if complete else "requires_review",
            "classified_m2": areas,
            "reference_m2": area(reference),
            "uncovered_unknown_m2": uncovered,
            "outside_reference_m2": outside,
            "real_delivery_verified": False,
            "land_boundary_verified": False,
            "customer_publication": False,
        }
    except PilotError:
        raise
    except (GEOSException, ValueError, TypeError, OverflowError):
        raise PilotError("overlay_incomplete") from None
