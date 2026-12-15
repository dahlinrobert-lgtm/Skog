"""Offline, aggregate-only GeoPackage geometry-header census.

This is NOT a geometric validity, administrative-boundary or land-area proof.
Read-only SQLite, no geometry coordinates or feature identifiers are exposed.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

MAX_ROWS = 250_000
MAX_BLOB_BYTES = 16 * 1024 * 1024
ENVELOPE_BYTES = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}
EXPECTED_TYPES = {"POLYGON": 3, "MULTIPOLYGON": 6}


def _identifier(name: str) -> str:
    if not isinstance(name, str) or not name or len(name) > 160 or any(ord(c) < 32 or ord(c) == 127 for c in name):
        raise ValueError("Invalid GeoPackage identifier")
    return '"' + name.replace('"', '""') + '"'


def _header_status(blob: object, *, srs_id: int, expected_type: str) -> str:
    if not isinstance(blob, bytes) or len(blob) > MAX_BLOB_BYTES or len(blob) < 13:
        return "invalid_binary"
    if blob[:2] != b"GP" or blob[2] != 0:
        return "invalid_binary"
    flags = blob[3]
    envelope = (flags >> 1) & 7
    if flags & 0xC0 or envelope not in ENVELOPE_BYTES:
        return "invalid_binary"
    offset = 8 + ENVELOPE_BYTES[envelope]
    if len(blob) < offset + 5:
        return "invalid_binary"
    order = "little" if flags & 1 else "big"
    embedded_srs = int.from_bytes(blob[4:8], order, signed=True)
    if embedded_srs != srs_id:
        return "srs_mismatch"
    wkb_order = blob[offset]
    if wkb_order not in (0, 1):
        return "invalid_binary"
    wkb_type = int.from_bytes(blob[offset + 1:offset + 5], "little" if wkb_order == 1 else "big")
    expected = EXPECTED_TYPES.get(expected_type.upper())
    if expected is None or wkb_type not in (expected, expected + 1000, expected + 2000, expected + 3000):
        return "type_mismatch"
    return "empty_flag" if flags & 0x10 else "header_ok"


def audit_headers(path: str | Path) -> dict:
    """Count all rows and inspect only GeoPackage framing, never WKB topology."""
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError("GeoPackage must be a regular file")
    output = []
    total = 0
    with sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        rows = db.execute(
            "SELECT table_name, column_name, geometry_type_name, srs_id "
            "FROM gpkg_geometry_columns ORDER BY table_name"
        ).fetchall()
        if len(rows) != 3 or {row[0] for row in rows} != {"kommun", "lan", "rike"}:
            raise ValueError("Unreviewed GeoPackage layer set")
        for table, column, kind, srs in rows:
            sql_table, sql_col = _identifier(table), _identifier(column)
            if kind.upper() != "MULTIPOLYGON" or type(srs) is not int or srs != 3006:
                raise ValueError("Unreviewed geometry type or CRS")
            n = db.execute(f"SELECT COUNT(*) FROM {sql_table}").fetchone()[0]
            if type(n) is not int or n < 0 or n > MAX_ROWS - total:
                raise ValueError("Layer row count exceeds review bound")
            total += n
            counts = {key: 0 for key in
                      ("header_ok", "empty_flag", "null_geometry", "invalid_binary",
                       "srs_mismatch", "type_mismatch")}
            cursor = db.execute(f"SELECT {sql_col} FROM {sql_table}")
            for (blob,) in cursor:
                outcome = "null_geometry" if blob is None else _header_status(
                    blob, srs_id=srs, expected_type=kind)
                counts[outcome] += 1
            if sum(counts.values()) != n:
                raise ValueError("Geometry row census mismatch")
            output.append({"table_name": table, "feature_count": n, **counts})
    anomalies = sum(r[k] for r in output for k in
                    ("null_geometry", "empty_flag", "invalid_binary", "srs_mismatch", "type_mismatch"))
    return {
        "status": "complete_header_census" if anomalies == 0 else "structural_anomalies",
        "layers": output, "total_features": total, "structural_anomaly_count": anomalies,
        "geometry_validity_checked": False,
        "administrative_level_verified": False,
        "land_boundary_verified": False,
        "source_authenticity_verified": False,
        "coordinates_or_feature_ids_exposed": False,
    }
