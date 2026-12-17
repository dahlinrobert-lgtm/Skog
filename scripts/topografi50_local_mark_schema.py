"""Bounded temporary GeoPackage metadata census of the pinned county candidate."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import time
import zipfile
import zlib

from scripts import topografi50_local_mark_crc as crc
from scripts import topografi50_local_mark_inventory as local
from scripts import topografi50_national_mark_acquisition as mark

Error = local.Error
EXPECTED_CRC32 = 0x310b3284
RESERVE = 1024**3
MAX_ROWS = 128
MAX_COLUMNS = 1024
META = {"gpkg_contents", "gpkg_geometry_columns", "gpkg_spatial_ref_sys"}


def _text(value):
    if (not isinstance(value, str) or not 1 <= len(value) <= 128
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise Error("schema_text_denied")
    return value


def _integer(value):
    if type(value) is not int or not -(2**31) <= value < 2**31:
        raise Error("schema_integer_denied")
    return value


def _rows(conn, query, limit=MAX_ROWS):
    cur = conn.execute(query)
    values = cur.fetchmany(limit + 1)
    if len(values) > limit:
        raise Error("schema_row_budget_denied")
    return values


def _schema(path, header):
    if (len(header) != 100 or header[:16] != b"SQLite format 3\x00"
            or header[18:20] != b"\x01\x01" or header[68:72] != b"GPKG"):
        raise Error("sqlite_header_or_journal_mode_denied")
    version = int.from_bytes(header[60:64], "big")
    if not 10000 <= version <= 19999:
        raise Error("gpkg_version_denied")
    # Read-only normal locking (not immutable=1); no WAL or journal sidecars.
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&cache=private", uri=True, timeout=1)
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        if (conn.execute("PRAGMA trusted_schema").fetchone() != (0,)
                or conn.execute("PRAGMA query_only").fetchone() != (1,)):
            raise Error("sqlite_readonly_policy_unavailable")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2 * 1024**2)
        conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 8192)
        conn.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        deadline = time.monotonic() + 30
        calls = 0

        def progress():
            nonlocal calls
            calls += 1
            return int(calls > 5000 or time.monotonic() > deadline)

        conn.set_progress_handler(progress, 1000)
        ordinary = set()

        def authorize(action, a, b, database, trigger):
            if trigger is not None:
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and database == "main" and a in META:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_PRAGMA:
                if a == "table_list" and b is None:
                    return sqlite3.SQLITE_OK
                if a == "table_xinfo" and b in ordinary and database == "main":
                    return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_authorizer(authorize)
        # Rtree shadow tables, views and virtual tables are not feature tables.
        objects = _rows(conn, "PRAGMA main.table_list", 2048)
        ordinary.update(_text(row[1]) for row in objects
                        if row[0] == "main" and row[2] == "table")
        if not META <= ordinary:
            raise Error("gpkg_metadata_tables_denied")
        contents = _rows(conn, "SELECT table_name,data_type,srs_id FROM main.gpkg_contents")
        geometry = _rows(conn, "SELECT table_name,column_name,geometry_type_name,srs_id,z,m FROM main.gpkg_geometry_columns")
        systems = _rows(conn, "SELECT srs_id,organization,organization_coordsys_id FROM main.gpkg_spatial_ref_sys")
        srs = {}
        for sid, org, code in systems:
            sid = _integer(sid)
            if sid in srs:
                raise Error("duplicate_srs")
            srs[sid] = {"srs_id": sid, "organization": _text(org),
                        "organization_coordsys_id": _integer(code)}
        geom = {}
        for name, column, kind, sid, z, m in geometry:
            name = _text(name)
            if name in geom or z not in (0, 1, 2) or m not in (0, 1, 2):
                raise Error("geometry_metadata_denied")
            geom[name] = (_text(column), _text(kind), _integer(sid), z, m)
        seen = set()
        features = []
        total_columns = 0
        for name, kind, sid in contents:
            name, kind = _text(name), _text(kind)
            if name in seen:
                raise Error("duplicate_contents")
            seen.add(name)
            if kind != "features":
                continue
            if name not in ordinary or name not in geom:
                raise Error("feature_table_metadata_denied")
            column, gtype, gsrs, z, m = geom[name]
            if _integer(sid) != gsrs or gsrs not in srs:
                raise Error("feature_srs_mismatch")
            ident = '"' + name.replace('"', '""') + '"'
            rows = _rows(conn, "PRAGMA main.table_xinfo(" + ident + ")", MAX_ROWS)
            fields = []
            for field in rows:
                fname, ftype = _text(field[1]), field[2]
                if ftype != "":
                    _text(ftype)
                fields.append({"name": fname, "declared_type": ftype,
                               "primary_key": _integer(field[5]), "hidden": _integer(field[6])})
            total_columns += len(fields)
            if total_columns > MAX_COLUMNS or not any(f["name"] == column and f["hidden"] == 0 for f in fields):
                raise Error("feature_column_budget_or_geometry_denied")
            features.append({"table": name, "geometry_column": column, "geometry_type": gtype,
                             "srs": srs[gsrs], "z": z, "m": m, "columns": fields})
        if not features or set(geom) != {f["table"] for f in features}:
            raise Error("feature_metadata_census_incomplete")
        return {"gpkg_user_version": version, "sqlite_version": sqlite3.sqlite_version,
                "feature_tables": features, "feature_table_count": len(features),
                "other_contents_count": len(contents) - len(features),
                "feature_columns_total": total_columns, "feature_rows_read": 0}
    finally:
        conn.close()


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    path = Path(path)
    if (not path.is_absolute() or ".." in path.parts or path.name != local.COUNTY_TARGET
            or path.drive.startswith("\\")
            or any(ord(c) < 32 or ord(c) == 127 for c in str(path))):
        raise Error("local_path_denied")
    local._fixed_windows_drive(path)
    info = local._path_info(path)
    if info.st_size != crc.EXPECTED_BYTES:
        raise Error("local_size_mismatch")
    if shutil.disk_usage(path.parent).free < crc.EXPECTED_EXPANDED + RESERVE:
        raise Error("local_disk_budget_denied")
    with open(path, "rb", opener=local._open_readonly) as source:
        original = local._handle_identity(source) if os.name == "nt" else local._identity(info)
        local._check_stable(source, path, original)
        if original[2] != crc.EXPECTED_BYTES or local._digest(source, crc.EXPECTED_BYTES) != crc.EXPECTED_SHA256:
            raise Error("candidate_hash_mismatch")
        local._check_stable(source, path, original)
        report = mark._zip_inventory_stream(source, crc.EXPECTED_BYTES)
        if (report["zip_central_members"] != 1 or report["zip_file_members"] != 1
                or report["gpkg_filename_candidates"] != 1
                or report["declared_uncompressed_bytes"] != crc.EXPECTED_EXPANDED):
            raise Error("candidate_central_inventory_mismatch")
        print('{"status":"local_progress","phase":"bounded_private_member_copy"}', flush=True)
        with tempfile.TemporaryDirectory(prefix="topo50-schema-", dir=path.parent) as temp:
            folder = Path(temp)
            out = folder / "candidate.gpkg"
            copied = checksum = 0
            digest = hashlib.sha256()
            with zipfile.ZipFile(source, "r") as archive:
                members = archive.infolist()
                if len(members) != 1:
                    raise Error("candidate_central_inventory_mismatch")
                member = members[0]
                if (member.file_size != crc.EXPECTED_EXPANDED or member.CRC != EXPECTED_CRC32
                        or member.is_dir() or not member.filename.lower().endswith(".gpkg")):
                    raise Error("candidate_member_pin_mismatch")
                with archive.open(member, "r") as payload, out.open("xb") as target:
                    while copied < crc.EXPECTED_EXPANDED:
                        block = payload.read(min(mark.CHUNK, crc.EXPECTED_EXPANDED - copied))
                        if not block:
                            raise Error("member_size_mismatch")
                        if target.write(block) != len(block):
                            raise Error("member_copy_short_write")
                        copied += len(block)
                        checksum = zlib.crc32(block, checksum)
                        digest.update(block)
                    if payload.read(1) or checksum != EXPECTED_CRC32:
                        raise Error("member_crc_or_size_mismatch")
            local._check_stable(source, path, original)
            if local._digest(source, crc.EXPECTED_BYTES) != crc.EXPECTED_SHA256:
                raise Error("candidate_hash_mismatch")
            local._check_stable(source, path, original)
            if list(folder.iterdir()) != [out]:
                raise Error("temporary_sidecar_denied")
            expected = digest.hexdigest()
            with open(out, "rb", opener=local._open_readonly) as check:
                identity = local._handle_identity(check)
                if identity[2] != copied or local._digest(check, copied) != expected:
                    raise Error("temporary_copy_hash_mismatch")
                local._check_stable(check, out, identity)
                check.seek(0)
                print('{"status":"local_progress","phase":"readonly_metadata_schema"}', flush=True)
                census = _schema(out, check.read(100))
                local._check_stable(check, out, identity)
                if local._digest(check, copied) != expected:
                    raise Error("temporary_copy_hash_mismatch")
                local._check_stable(check, out, identity)
            if list(folder.iterdir()) != [out]:
                raise Error("temporary_sidecar_denied")
            local._check_stable(source, path, original)
        report.update(census)
        report.update({"status": "local_norrbotten_mark_schema_census_complete",
                       "archive_bytes": crc.EXPECTED_BYTES, "sha256": crc.EXPECTED_SHA256,
                       "member_bytes_read": copied, "member_crc32": format(checksum, "08x"),
                       "member_sha256": expected, "zip_crc_verified": True,
                       "temporary_extracted": True, "temporary_cleanup_complete": True,
                       "geopackage_contents_verified": False, "schema_census_verified": True,
                       "sqlite_integrity_check_performed": False, "class_values_read": False,
                       "geometry_verified": False, "county_scope_verified": False,
                       "county_pilot_verified": False, "supplier_checksum_verified": False,
                       "supplier_delivery_identity_verified": False, "accepted_reference": False,
                       "network_requests": 0, "original_file_preserved": True,
                       "adversarial_immutability_verified": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-norrbotten-mark-schema":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
    except Error as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc)}), flush=True)
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"local_schema_review_failed"}', flush=True)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
