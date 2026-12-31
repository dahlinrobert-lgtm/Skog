"""MRR-004b: strict, small synthetic ZIP/GeoPackage profile only.

Not a provider schema, a general ZIP/GPKG validator, or permission to read real data.
No path, network, extraction, external functions, or publication interface.
"""
import sqlite3
import struct
import zlib

from scripts import sgu_mineral_rights_package_contract as envelope

MAX_FIXTURE_BYTES = 4 * 1024 * 1024
MAX_FEATURES = 1000
MAX_PROGRESS_CALLBACKS = 1000  # approximate VM work, not a hard deadline
PROGRESS_INTERVAL = 1000
LAYERS = {
    "ut_metaller_industrimineral_ansokta": ("appl_date", "export_date"),
    "ut_metaller_industrimineral_beviljade": (
        "appl_date", "dec_date", "validfrom", "validto", "export_date"),
    "ut_metaller_industrimineral_forbud": ("validfrom", "validto", "export_date"),
    "ut_metaller_industrimineral_forfallna": ("validfrom", "validto", "export_date"),
}
# Exact synthetic schema, deliberately not inferred from the real package.
DDL = {
    "gpkg_spatial_ref_sys": (
        "CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT NOT NULL, "
        "srs_id INTEGER NOT NULL PRIMARY KEY, organization TEXT NOT NULL, "
        "organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT)"
    ),
    "gpkg_contents": (
        "CREATE TABLE gpkg_contents (table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, "
        "identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL, "
        "min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER, "
        "FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id))"
    ),
    "gpkg_geometry_columns": (
        "CREATE TABLE gpkg_geometry_columns (table_name TEXT NOT NULL UNIQUE, "
        "column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, "
        "z TINYINT NOT NULL, m TINYINT NOT NULL, PRIMARY KEY (table_name,column_name), "
        "FOREIGN KEY (table_name) REFERENCES gpkg_contents(table_name), "
        "FOREIGN KEY (srs_id) REFERENCES gpkg_spatial_ref_sys(srs_id))"
    ),
}
for _name, _dates in LAYERS.items():
    DDL[_name] = (
        f"CREATE TABLE {_name} (fid INTEGER PRIMARY KEY, permitid TEXT NOT NULL, "
        + ", ".join(f"{date} DATE" for date in _dates)
        + ", geom POLYGON NOT NULL)"
    )


class _Hold(ValueError):
    pass


def _check(condition, reason):
    if not condition:
        raise _Hold(reason)


def _receipt(result, reason, counts=None):
    return {"result": result, "reason": reason, "synthetic_counts": counts or {},
            "download_authorized": False, "source_activation": False,
            "publication_authorized": False, "baseline_authorized": False}


def _strict_zip(data):
    """Narrow non-ZIP64, descriptor/extra/comment-free contiguous layout."""
    _check(type(data) is bytes and 22 <= len(data) <= envelope.MAX_COMPRESSED,
           "zip_input_bound")
    eocd = struct.unpack_from("<4s4H2IH", data, len(data) - 22)
    sig, disk, cd_disk, count_disk, count, cd_size, cd_start, comment = eocd
    _check(sig == b"PK\x05\x06" and disk == cd_disk == comment == 0
           and count_disk == count and 0 < count <= envelope.MAX_MEMBERS
           and cd_start + cd_size == len(data) - 22, "zip_directory")
    central = cd_start
    local_next = 0
    total = 0
    gpkg = None
    for _ in range(count):
        _check(central + 46 <= len(data) - 22, "zip_directory")
        (sig, _made, needed, flags, method, clock, day, crc, packed, size,
         nlen, xlen, clen, disk, _internal, _external, offset) = struct.unpack_from(
            "<4s6H3I5H2I", data, central)
        _check(sig == b"PK\x01\x02" and xlen == clen == disk == 0
               and flags & ~0x0800 == 0 and needed <= 20 and method in (0, 8)
               and 0 < nlen <= 128 and central + 46 + nlen <= len(data) - 22,
               "zip_central_profile")
        name = data[central + 46:central + 46 + nlen]
        central += 46 + nlen
        total += size
        _check(0 < packed <= len(data) and 0 < size <= envelope.MAX_MEMBER
               and size <= envelope.MAX_RATIO * packed and total <= MAX_FIXTURE_BYTES,
               "zip_fixture_bound")
        _check(offset == local_next and offset + 30 + nlen + packed <= cd_start,
               "zip_topology")
        local = struct.unpack_from("<4s5H3I2H", data, offset)
        _check(local == (b"PK\x03\x04", needed, flags, method, clock, day,
                         crc, packed, size, nlen, 0)
               and data[offset + 30:offset + 30 + nlen] == name, "zip_local_mismatch")
        start = offset + 30 + nlen
        local_next = start + packed
        raw = data[start:local_next]
        if method == 0:
            body = raw
        else:
            dec = zlib.decompressobj(-15)
            body = dec.decompress(raw, size + 1)
            _check(dec.eof and not dec.unused_data and not dec.unconsumed_tail,
                   "zip_deflate_boundary")
        _check(len(body) == size and zlib.crc32(body) == crc, "zip_size_crc")
        if name == envelope.GPKG.encode("ascii"):
            _check(gpkg is None, "zip_duplicate_gpkg")
            gpkg = body
    _check(central == len(data) - 22 and local_next == cd_start, "zip_topology")
    # Retain earlier path/type/duplicate/extension and header rules unchanged.
    _check(envelope.rehearse_package(data)["result"] == "PASS", "zip_envelope")
    _check(gpkg is not None, "zip_missing_gpkg")
    return gpkg


def _authorize(action, a, b, database, trigger):
    if trigger is not None:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ:
        if a in LAYERS and database in (None, "main") and b == "":
            return sqlite3.SQLITE_OK
        if database == "main" and a in (
                "gpkg_spatial_ref_sys", "gpkg_contents", "gpkg_geometry_columns",
                "sqlite_master", "sqlite_schema"):
            return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and b == "count":
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_PRAGMA and (
            (a, b) in (("integrity_check", "1"), ("foreign_key_check", None))):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def _inspect_gpkg(data):
    _check(100 <= len(data) <= MAX_FIXTURE_BYTES and data[:16] == b"SQLite format 3\x00"
           and data[68:72] == b"GPKG" and data[60:64] == struct.pack(">I", 10300)
           and data[18:20] == b"\x01\x01", "gpkg_header")
    page_size = int.from_bytes(data[16:18], "big")
    page_size = 65536 if page_size == 1 else page_size
    _check(page_size in (512, 1024, 2048, 4096, 8192, 16384, 32768, 65536)
           and int.from_bytes(data[28:32], "big") * page_size == len(data),
           "gpkg_page_extent")
    conn = sqlite3.connect(":memory:")
    try:
        # Only the small generated fixture. No URI or filesystem database.
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.deserialize(data)
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        _check(conn.execute("PRAGMA query_only").fetchone() == (1,)
               and conn.execute("PRAGMA trusted_schema").fetchone() == (0,),
               "sqlite_readonly_profile")
        conn.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 4096)
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_FIXTURE_BYTES)

        calls = 0

        def progress():
            nonlocal calls
            calls += 1
            return int(calls > MAX_PROGRESS_CALLBACKS)

        conn.set_progress_handler(progress, PROGRESS_INTERVAL)
        conn.set_authorizer(_authorize)
        objects = conn.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema").fetchall()
        tables = {name: sql for kind, name, _, sql in objects if kind == "table"}
        _check(tables == DDL and all(
            kind == "table" or (kind == "index" and sql is None
            and table in ("gpkg_contents", "gpkg_geometry_columns")
            and name.startswith("sqlite_autoindex_")) for kind, name, table, sql in objects),
            "gpkg_fixture_schema")
        _check(conn.execute("PRAGMA integrity_check(1)").fetchall() == [("ok",)],
               "sqlite_integrity")
        _check(conn.execute("PRAGMA foreign_key_check").fetchone() is None,
               "gpkg_foreign_keys")
        srs = conn.execute(
            "SELECT srs_id,organization,organization_coordsys_id FROM gpkg_spatial_ref_sys"
        ).fetchall()
        _check(set(srs) == {(-1, "NONE", -1), (0, "NONE", 0), (4326, "EPSG", 4326),
                            (3006, "EPSG", 3006)} and len(srs) == 4, "gpkg_crs_metadata")
        contents = conn.execute(
            "SELECT table_name,data_type,srs_id FROM gpkg_contents").fetchall()
        _check(set(contents) == {(name, "features", 3006) for name in LAYERS}
               and len(contents) == len(LAYERS), "gpkg_layer_scope")
        geometry = conn.execute(
            "SELECT table_name,column_name,geometry_type_name,srs_id,z,m "
            "FROM gpkg_geometry_columns").fetchall()
        _check(set(geometry) == {(name, "geom", "POLYGON", 3006, 0, 0) for name in LAYERS}
               and len(geometry) == len(LAYERS), "gpkg_geometry_metadata")
        # No feature content or holder values are queried or returned.
        counts = {name: conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
                  for name in LAYERS}
        _check(sum(counts.values()) <= MAX_FEATURES, "gpkg_fixture_count_bound")
        return counts
    finally:
        conn.close()


def rehearse_gpkg_package(data):
    """Sanitized synthetic receipt; never accepts a snapshot or enables a GET."""
    try:
        return _receipt("PASS", "synthetic_gpkg_profile_only", _inspect_gpkg(_strict_zip(data)))
    except _Hold as exc:
        return _receipt("HOLD", str(exc))
    except (sqlite3.Error, AttributeError, ValueError, struct.error, zlib.error, OverflowError):
        return _receipt("HOLD", "invalid_fixture_or_runtime")
