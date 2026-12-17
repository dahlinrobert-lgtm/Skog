"""Owner-local bounded class-pair census for the observed mark polygon table.

No geometry or object-identifying field selected. Counts are observation, not mapping.
"""
from __future__ import annotations

from collections import Counter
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

from scripts import topografi50_local_mark_schema as schema
from scripts import topografi50_local_mark_crc as crc
from scripts import topografi50_local_mark_inventory as local
from scripts import topografi50_national_mark_acquisition as mark

Error = local.Error
EXPECTED_MEMBER_SHA256 = "c77f358adbc0edea0b435023114c003f286cd1ffbfc94e7130c84f63189cbf23"
MAX_FEATURE_ROWS = 5_000_000
MAX_PAIRS = 256
MAX_SECONDS = 120
BATCH = 4096


def _class_counts(path, census):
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
    conn = sqlite3.connect(path.as_uri() + "?mode=ro&cache=private", uri=True, timeout=1)
    cur = None
    try:
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA query_only=ON")
        if (conn.execute("PRAGMA trusted_schema").fetchone() != (0,)
                or conn.execute("PRAGMA query_only").fetchone() != (1,)):
            raise Error("sqlite_readonly_policy_unavailable")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2 * 1024**2)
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
                    and b in ("objekttypnr", "objekttyp")):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        conn.set_progress_handler(progress, 1000)
        conn.set_authorizer(authorize)
        print('{"status":"local_progress","phase":"mark_class_pairs"}', flush=True)
        cur = conn.execute("SELECT objekttypnr,objekttyp FROM main.mark")
        pairs = Counter()
        total = 0
        while True:
            if time.monotonic() > deadline:
                raise Error("class_deadline_denied")
            batch = cur.fetchmany(BATCH)
            if not batch:
                break
            for number, label in batch:
                if number is not None:
                    schema._integer(number)
                if label is not None and (not isinstance(label, str) or len(label) > 255
                                          or any(ord(c) < 32 or ord(c) == 127 for c in label)):
                    raise Error("class_label_denied")
                total += 1
                if total > MAX_FEATURE_ROWS:
                    raise Error("class_row_budget_denied")
                key = (number, label)
                if key not in pairs and len(pairs) >= MAX_PAIRS:
                    raise Error("class_pair_budget_denied")
                pairs[key] += 1
        if not total:
            raise Error("mark_empty")
        rows = [{"objekttypnr": n, "objekttyp": label, "count": count}
                for (n, label), count in sorted(pairs.items(), key=lambda item: (
                    item[0][0] is not None, item[0][0] if item[0][0] is not None else 0,
                    item[0][1] is not None, item[0][1] or ""))]
        return {"class_table": "mark", "class_pairs": rows, "distinct_class_pairs": len(rows),
                "feature_rows_read": total, "null_code_rows": sum(c for (n, l), c in pairs.items() if n is None),
                "null_label_rows": sum(c for (n, l), c in pairs.items() if l is None),
                "geometry_values_read": False, "class_mapping_verified": False}
    finally:
        # Finalize the active statement before closing the connection, even
        # when a row/pair/deadline guard interrupts iteration on Windows.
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
                classes = _class_counts(out, census)
                local._check_stable(check, out, identity)
                if local._digest(check, copied) != expected:
                    raise Error("temporary_copy_hash_mismatch")
                local._check_stable(check, out, identity)
            if list(folder.iterdir()) != [out]:
                raise Error("temporary_sidecar_denied")
            local._check_stable(source, path, original)
        report.update(classes)
        report.update({"status": "local_norrbotten_mark_class_census_complete",
                       "archive_bytes": crc.EXPECTED_BYTES, "sha256": crc.EXPECTED_SHA256,
                       "member_bytes_read": copied, "member_crc32": format(checksum, "08x"),
                       "member_sha256": expected, "zip_crc_verified": True,
                       "temporary_extracted": True, "temporary_cleanup_complete": True,
                       "geopackage_contents_verified": False, "schema_census_verified": True, "class_census_verified": True,
                       "sqlite_integrity_check_performed": False, "class_values_read": True,
                       "geometry_verified": False, "county_scope_verified": False,
                       "county_pilot_verified": False, "supplier_checksum_verified": False,
                       "supplier_delivery_identity_verified": False, "accepted_reference": False,
                       "network_requests": 0, "original_file_preserved": True,
                       "adversarial_immutability_verified": False})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-norrbotten-mark-class-census":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
    except Error as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc)}), flush=True)
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"local_class_census_failed"}', flush=True)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
