"""Pinned Norrbotten class mapping and bounded geometry-prefix census only.

No complete WKB decode, geometry repair, union, area or geographic acceptance.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import sys
import tempfile
import time
import zipfile
import zlib

from scripts import topografi50_local_mark_schema as schema
from scripts import topografi50_local_mark_crc as crc
from scripts import topografi50_local_mark_inventory as local
from scripts import topografi50_national_mark_acquisition as mark

Error = local.Error
EXPECTED_MEMBER_SHA256 = "c77f358adbc0edea0b435023114c003f286cd1ffbfc94e7130c84f63189cbf23"
# Exact Topografi 50 code/name pairs from the provider's Mark code list, plus
# owner-reported counts. Glacier remains separate from open surface water.
CLASSES = {
    2631: ("Hav", "sea", 218),
    2632: ("Sjö", "lake", 96433),
    2633: ("Vattendragsyta", "river", 5940),
    2634: ("Anlagt vatten", "artificial_water", 42),
    2635: ("Glaciär", "glacier", 318),
    2636: ("Sluten bebyggelse", "land", 8),
    2637: ("Hög bebyggelse", "land", 114),
    2638: ("Låg bebyggelse", "land", 567),
    2639: ("Industri- och handelsbebyggelse", "land", 227),
    2640: ("Öppen mark", "land", 233076),
    2642: ("Åker", "land", 10611),
    2643: ("Fruktodling", "land", 30),
    2644: ("Kalfjäll", "land", 6742),
    2645: ("Barr- och blandskog", "land", 47928),
    2646: ("Lövskog", "land", 666),
    2647: ("Fjällbjörkskog", "land", 15956),
    2648: ("Ej karterat område", "mapped_unknown", 73),
}
MAX_BLOB = 64 * 1024**2
PREFIX_BYTES = 49
BATCH = 4096
MAX_SECONDS = 240


def _classify(code, name):
    item = CLASSES.get(code) if type(code) is int else None
    if item is None or type(name) is not str or name != item[0]:
        raise Error("unreviewed_class")
    return item[1]


def _prefix(kind, size, data):
    if kind != "blob" or type(size) is not int or type(data) is not bytes:
        return "missing_or_nonblob", None
    if size > MAX_BLOB:
        raise Error("geometry_blob_budget_denied")
    if size < 17 or len(data) != min(size, PREFIX_BYTES):
        return "short_prefix", None
    if data[:3] != b"GP\x00":
        return "gpkg_magic_or_version", None
    flags = data[3]
    indicator = (flags >> 1) & 7
    if flags & 0xE0 or indicator not in (0, 1):
        return "unsupported_header_flags", None
    if flags & 0x10:
        return "empty_flag", None
    endian = "<" if flags & 1 else ">"
    if struct.unpack_from(endian + "i", data, 4)[0] != 3006:
        return "header_srs_mismatch", None
    offset = 8
    if indicator == 1:
        if len(data) < 49:
            return "short_prefix", None
        bounds = struct.unpack_from(endian + "dddd", data, 8)
        if not all(math.isfinite(x) for x in bounds) or bounds[0] > bounds[1] or bounds[2] > bounds[3]:
            return "invalid_envelope", None
        offset += 32
    if len(data) < offset + 9 or data[offset] not in (0, 1):
        return "wkb_prefix_invalid", None
    wkb_endian = "<" if data[offset] == 1 else ">"
    root, parts = struct.unpack_from(wkb_endian + "II", data, offset + 1)
    if root != 6:
        return "root_not_2d_multipolygon", None
    if not parts or parts > (size - offset - 9) // 9:
        return "root_part_count_invalid", None
    return None, "xy" if indicator == 1 else "absent"


def _header_counts(path, census):
    tables = [f for f in census["feature_tables"] if f["table"] == "mark"]
    if len(tables) != 1:
        raise Error("mark_schema_pin_mismatch")
    table = tables[0]
    fields = {f["name"]: f for f in table["columns"]}
    if (table["geometry_type"] != "MULTIPOLYGON" or table["geometry_column"] != "geom"
            or table["srs"] != {"srs_id": 3006, "organization": "EPSG", "organization_coordsys_id": 3006}
            or table["z"] != 0 or table["m"] != 0
            or fields.get("objekttypnr") != {"name": "objekttypnr", "declared_type": "MEDIUMINT", "primary_key": 0, "hidden": 0}
            or fields.get("objekttyp") != {"name": "objekttyp", "declared_type": "TEXT(255)", "primary_key": 0, "hidden": 0}):
        raise Error("mark_schema_pin_mismatch")
    expected = {code: item[2] for code, item in CLASSES.items()}
    row_limit = sum(expected.values())
    counts, categories, issues, envelopes = Counter(), Counter(), Counter(), Counter()
    total = max_blob = 0
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&cache=private", uri=True, timeout=1)
    cur = None
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        if (conn.execute("PRAGMA trusted_schema").fetchone() != (0,)
                or conn.execute("PRAGMA query_only").fetchone() != (1,)):
            raise Error("sqlite_readonly_policy_unavailable")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_BLOB + 1024**2)
        conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 8192)
        conn.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        deadline = time.monotonic() + MAX_SECONDS
        calls = 0

        def progress():
            nonlocal calls
            calls += 1
            return int(calls > 50000 or time.monotonic() > deadline)

        def authorize(action, a, b, database, trigger):
            if trigger is not None:
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if (action == sqlite3.SQLITE_READ and database == "main" and a == "mark"
                    and b in ("objekttypnr", "objekttyp", "geom")):
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and b in ("typeof", "length", "substr"):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_progress_handler(progress, 1000)
        conn.set_authorizer(authorize)
        print('{"status":"local_progress","phase":"mark_geometry_prefixes"}', flush=True)
        cur = conn.execute("SELECT objekttypnr,objekttyp,typeof(geom),length(geom),"
                           "CASE WHEN typeof(geom)='blob' THEN substr(geom,1,49) ELSE NULL END FROM main.mark")
        while True:
            if time.monotonic() > deadline:
                raise Error("header_deadline_denied")
            batch = cur.fetchmany(BATCH)
            if not batch:
                break
            for code, name, kind, size, prefix in batch:
                category = _classify(code, name)
                total += 1
                counts[code] += 1
                categories[category] += 1
                if total > row_limit or counts[code] > expected[code]:
                    raise Error("observed_class_count_mismatch")
                issue, envelope = _prefix(kind, size, prefix)
                if type(size) is int and kind == "blob":
                    max_blob = max(max_blob, size)
                if issue:
                    issues[issue] += 1
                else:
                    envelopes[envelope] += 1
        if dict(counts) != expected or total != row_limit:
            raise Error("observed_class_count_mismatch")
        return {"class_table": "mark", "feature_rows_read": total,
                "class_category_counts": dict(sorted(categories.items())),
                "water_object_count": sum(categories[k] for k in ("sea", "lake", "river", "artificial_water")),
                "geometry_header_issue_counts": dict(sorted(issues.items())),
                "geometry_header_issue_rows": sum(issues.values()),
                "geometry_header_verified": not issues,
                "geometry_envelope_header_counts": dict(sorted(envelopes.items())),
                "max_observed_geometry_blob_bytes": max_blob,
                "geometry_values_read": "prefix_only", "full_wkb_decoded": False,
                "area_calculated": False}
    finally:
        try:
            if cur is not None:
                cur.close()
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
    if shutil.disk_usage(path.parent).free < crc.EXPECTED_EXPANDED + schema.RESERVE:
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
                if (member.file_size != crc.EXPECTED_EXPANDED or member.CRC != schema.EXPECTED_CRC32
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
                    if payload.read(1) or checksum != schema.EXPECTED_CRC32:
                        raise Error("member_crc_or_size_mismatch")
            local._check_stable(source, path, original)
            if local._digest(source, crc.EXPECTED_BYTES) != crc.EXPECTED_SHA256:
                raise Error("candidate_hash_mismatch")
            local._check_stable(source, path, original)
            if list(folder.iterdir()) != [out]:
                raise Error("temporary_sidecar_denied")
            expected = digest.hexdigest()
            if expected != EXPECTED_MEMBER_SHA256:
                raise Error("member_sha256_pin_mismatch")
            with open(out, "rb", opener=local._open_readonly) as check:
                identity = local._handle_identity(check)
                if identity[2] != copied or local._digest(check, copied) != expected:
                    raise Error("temporary_copy_hash_mismatch")
                local._check_stable(check, out, identity)
                check.seek(0)
                print('{"status":"local_progress","phase":"readonly_metadata_schema"}', flush=True)
                census = schema._schema(out, check.read(100))
                classes = _header_counts(out, census)
                local._check_stable(check, out, identity)
                if local._digest(check, copied) != expected:
                    raise Error("temporary_copy_hash_mismatch")
                local._check_stable(check, out, identity)
            if list(folder.iterdir()) != [out]:
                raise Error("temporary_sidecar_denied")
            local._check_stable(source, path, original)
        report.update(classes)
        report.update({"status": ("local_norrbotten_mark_header_census_complete" if classes["geometry_header_verified"] else "local_norrbotten_mark_header_anomalies"),
                       "archive_bytes": crc.EXPECTED_BYTES, "sha256": crc.EXPECTED_SHA256,
                       "member_bytes_read": copied, "member_crc32": format(checksum, "08x"),
                       "member_sha256": expected, "zip_crc_verified": True,
                       "temporary_extracted": True, "temporary_cleanup_complete": True,
                       "geopackage_contents_verified": False, "schema_census_verified": True, "class_census_verified": True, "class_mapping_verified": True,
                       "sqlite_integrity_check_performed": False, "class_values_read": True,
                       "geometry_verified": False, "county_scope_verified": False,
                       "county_pilot_verified": False, "supplier_checksum_verified": False,
                       "supplier_delivery_identity_verified": False, "accepted_reference": False,
                       "network_requests": 0, "original_file_preserved": True,
                       "adversarial_immutability_verified": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-norrbotten-mark-header-census":
            raise Error("confirmation_required")
        result = review(sys.argv[2], confirmed=True)
        print(json.dumps(result, sort_keys=True), flush=True)
        if not result["geometry_header_verified"]:
            return 2
    except Error as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc)}), flush=True)
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"local_header_census_failed"}', flush=True)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
