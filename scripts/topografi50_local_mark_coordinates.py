"""Pinned Norrbotten full 2D WKB structural and coordinate census; no topology or area."""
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

from scripts import topografi50_local_mark_headers as headers

Error = local.Error
EXPECTED_MEMBER_SHA256 = "c77f358adbc0edea0b435023114c003f286cd1ffbfc94e7130c84f63189cbf23"
CLASSES = headers.CLASSES
MAX_BLOB = 354370
MAX_SECONDS = 1200


def _decode(data):
    """Strict 2D MultiPolygon WKB structure; no GEOS or topology claims."""
    if type(data) is not bytes:
        return "missing_or_nonblob", 0, 0
    if len(data) > MAX_BLOB:
        raise Error("geometry_blob_budget_denied")
    issue, envelope = headers._prefix("blob", len(data), data[:49])
    if issue:
        return issue, 0, 0
    if envelope != "xy":
        return "observed_envelope_mismatch", 0, 0
    endian = "<" if data[3] & 1 else ">"
    expected = struct.unpack_from(endian + "dddd", data, 8)
    pos = 40
    xmin = ymin = math.inf
    xmax = ymax = -math.inf
    points = rings = 0

    def read(fmt, order):
        nonlocal pos
        size = struct.calcsize(order + fmt)
        if pos + size > len(data):
            raise ValueError("truncated_wkb")
        out = struct.unpack_from(order + fmt, data, pos)
        pos += size
        return out

    def geometry_type(want):
        bo, = read("B", "<")
        if bo not in (0, 1):
            raise ValueError("invalid_wkb_byte_order")
        order = "<" if bo else ">"
        kind, = read("I", order)
        if kind != want:
            raise ValueError("unexpected_nested_type")
        return order

    try:
        order = geometry_type(6)
        parts, = read("I", order)
        if not parts or parts > (len(data) - pos) // 77:
            raise ValueError("polygon_count_invalid")
        for _ in range(parts):
            order = geometry_type(3)
            count, = read("I", order)
            if not count or count > (len(data) - pos) // 68:
                raise ValueError("ring_count_invalid")
            for _ in range(count):
                n, = read("I", order)
                if n < 4 or n > (len(data) - pos) // 16:
                    raise ValueError("ring_point_count_invalid")
                first = last = None
                end = pos + n * 16
                for x, y in struct.iter_unpack(order + "dd", memoryview(data)[pos:end]):
                    if not math.isfinite(x) or not math.isfinite(y):
                        raise ValueError("nonfinite_coordinate")
                    if first is None:
                        first = (x, y)
                    last = (x, y)
                    xmin, xmax = min(xmin, x), max(xmax, x)
                    ymin, ymax = min(ymin, y), max(ymax, y)
                if first != last:
                    raise ValueError("ring_not_closed")
                pos = end
                points += n
                rings += 1
        if pos != len(data):
            raise ValueError("trailing_wkb_bytes")
        if (xmin, xmax, ymin, ymax) != expected:
            raise ValueError("envelope_coordinate_mismatch")
    except ValueError as exc:
        return str(exc), 0, 0
    return None, points, rings


def _coordinate_counts(path, census):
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
    counts, categories, issues = Counter(), Counter(), Counter()
    issue_categories = Counter()
    points = rings = 0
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
            if action == sqlite3.SQLITE_FUNCTION and b in ("typeof", "length"):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_progress_handler(progress, 1000)
        conn.set_authorizer(authorize)
        print('{"status":"local_progress","phase":"mark_full_wkb"}', flush=True)
        cur = conn.execute("SELECT objekttypnr,objekttyp,typeof(geom),length(geom),"
                           "geom FROM main.mark")
        while True:
            if time.monotonic() > deadline:
                raise Error("coordinate_deadline_denied")
            batch = cur.fetchmany(8)
            if not batch:
                break
            for code, name, kind, size, data in batch:
                category = headers._classify(code, name)
                total += 1
                if total % 25000 == 0:
                    print(json.dumps({"status": "local_progress", "phase": "mark_full_wkb", "rows_read": total}), flush=True)
                counts[code] += 1
                categories[category] += 1
                if total > row_limit or counts[code] > expected[code]:
                    raise Error("observed_class_count_mismatch")
                if kind == 'blob' and (type(size) is not int or size != len(data)):
                    raise Error('geometry_size_mismatch')
                issue, n_points, n_rings = _decode(data)
                if type(size) is int and kind == "blob":
                    max_blob = max(max_blob, size)
                if issue:
                    issues[issue] += 1
                    issue_categories[category] += 1
                else:
                    points += n_points
                    rings += n_rings
        if time.monotonic() > deadline:
            raise Error("coordinate_deadline_denied")
        if dict(counts) != expected or total != row_limit or max_blob != MAX_BLOB:
            raise Error("observed_class_count_mismatch")
        return {"class_table": "mark", "feature_rows_read": total,
                "class_category_counts": dict(sorted(categories.items())),
                "water_object_count": sum(categories[k] for k in ("sea", "lake", "river", "artificial_water")),
                "geometry_structure_issue_counts": dict(sorted(issues.items())),
                "geometry_structure_issue_rows": sum(issues.values()),
                "geometry_structure_verified": not issues,
                "geometry_issue_category_counts": dict(sorted(issue_categories.items())),
                "coordinate_pairs_in_clean_rows": points,
                "rings_in_clean_rows": rings,
                "max_observed_geometry_blob_bytes": max_blob,
                "geometry_values_read": "full_wkb", "full_wkb_decoded": not issues,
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
                classes = _coordinate_counts(out, census)
                local._check_stable(check, out, identity)
                if local._digest(check, copied) != expected:
                    raise Error("temporary_copy_hash_mismatch")
                local._check_stable(check, out, identity)
            if list(folder.iterdir()) != [out]:
                raise Error("temporary_sidecar_denied")
            local._check_stable(source, path, original)
        report.update(classes)
        report.update({"status": ("local_norrbotten_mark_coordinate_census_complete" if classes["geometry_structure_verified"] else "local_norrbotten_mark_coordinate_anomalies"),
                       "archive_bytes": crc.EXPECTED_BYTES, "sha256": crc.EXPECTED_SHA256,
                       "member_bytes_read": copied, "member_crc32": format(checksum, "08x"),
                       "member_sha256": expected, "zip_crc_verified": True,
                       "temporary_extracted": True, "temporary_cleanup_complete": True,
                       "geopackage_contents_verified": False, "schema_census_verified": True, "class_census_verified": True, "class_mapping_verified": True,
                       "sqlite_integrity_check_performed": False, "class_values_read": True,
                       "geometry_verified": False, "topology_verified": False, "county_scope_verified": False,
                       "county_pilot_verified": False, "supplier_checksum_verified": False,
                       "supplier_delivery_identity_verified": False, "accepted_reference": False,
                       "network_requests": 0, "original_file_preserved": True,
                       "adversarial_immutability_verified": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-norrbotten-mark-coordinate-census":
            raise Error("confirmation_required")
        result = review(sys.argv[2], confirmed=True)
        print(json.dumps(result, sort_keys=True), flush=True)
        if not result["geometry_structure_verified"]:
            return 2
    except Error as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc)}), flush=True)
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"local_coordinate_census_failed"}', flush=True)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

