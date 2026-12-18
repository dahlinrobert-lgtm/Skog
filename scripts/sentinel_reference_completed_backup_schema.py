"""Private, bounded schema-only review of the exact completed backup.
No feature rows, geometry decoding, source calls, or persistent payload output.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile
import zlib

from scripts import sentinel_reference_completed_backup_identity as pin
from scripts import topografi50_local_mark_inventory as local
from scripts import topografi50_national_mark_acquisition as mark
from scripts import topografi50_local_mark_schema as schema

Error = local.Error
MAX_EXPANDED = 8 * 1024**3
RESERVE = 2 * 1024**3
TABLE = "UtfordAvverkningYta"


def _scope(report):
    features = report["feature_tables"]
    if len(features) != 1 or features[0]["table"] != TABLE:
        raise Error("completed_layer_scope_denied")
    feature = features[0]
    if (feature["srs"] != {"srs_id": 3006, "organization": "EPSG",
                           "organization_coordsys_id": 3006}
            or feature["geometry_type"] not in ("POLYGON", "MULTIPOLYGON")):
        raise Error("completed_layer_geometry_metadata_denied")
    columns = {f["name"]: f for f in feature["columns"]}
    if any(n not in columns or columns[n]["hidden"] != 0
           for n in ("Kommunnr", "Avvdatum")):
        raise Error("completed_pilot_columns_denied")


def _copy(archive, member, out):
    copied = checksum = 0
    digest = hashlib.sha256()
    next_progress = 512 * 1024**2
    with archive.open(member, "r") as payload, out.open("xb") as target:
        while copied < member.file_size:
            block = payload.read(min(mark.CHUNK, member.file_size - copied))
            if not block or target.write(block) != len(block):
                raise Error("member_copy_failed")
            copied += len(block)
            checksum = zlib.crc32(block, checksum)
            digest.update(block)
            if copied >= next_progress:
                print(json.dumps({"status": "local_progress", "phase": "member_copy",
                                  "member_bytes_read": copied}), flush=True)
                next_progress += 512 * 1024**2
        if payload.read(1) or checksum != member.CRC:
            raise Error("member_size_or_crc_mismatch")
    return copied, checksum, digest.hexdigest()


def _review(path, *, confirmed=False, inspect=None):
    if confirmed is not True:
        raise Error("confirmation_required")
    path = Path(path)
    if (not path.is_absolute() or ".." in path.parts or path.name != pin.TARGET
            or path.drive.startswith("\\")
            or any(ord(c) < 32 or ord(c) == 127 for c in str(path))):
        raise Error("local_path_denied")
    local._fixed_windows_drive(path)
    info = local._path_info(path)
    if info.st_size != pin.EXPECTED_BYTES:
        raise Error("local_size_mismatch")
    with open(path, "rb", opener=local._open_readonly) as source:
        original = local._handle_identity(source) if os.name == "nt" else local._identity(info)
        local._check_stable(source, path, original)
        print('{"status":"local_progress","phase":"pinned_hash_first"}', flush=True)
        if original[2] != pin.EXPECTED_BYTES or local._digest(source, pin.EXPECTED_BYTES) != pin.EXPECTED_SHA256:
            raise Error("candidate_hash_mismatch")
        local._check_stable(source, path, original)
        inventory = mark._zip_inventory_stream(source, pin.EXPECTED_BYTES)
        if (inventory["gpkg_filename_candidates"] != 1
                or inventory["declared_uncompressed_bytes"] > MAX_EXPANDED):
            raise Error("completed_zip_expansion_or_scope_denied")
        with zipfile.ZipFile(source, "r") as archive:
            members = [m for m in archive.infolist()
                       if not m.is_dir() and m.filename.lower().endswith(".gpkg")]
            if len(members) != 1 or not 100 <= members[0].file_size <= MAX_EXPANDED:
                raise Error("completed_member_scope_denied")
            member = members[0]
            if shutil.disk_usage(path.parent).free < member.file_size + RESERVE:
                raise Error("local_disk_budget_denied")
            with tempfile.TemporaryDirectory(prefix="completed-schema-", dir=path.parent) as temp:
                folder = Path(temp)
                out = folder / "candidate.gpkg"
                copied, checksum, expected = _copy(archive, member, out)
                local._check_stable(source, path, original)
                if local._digest(source, pin.EXPECTED_BYTES) != pin.EXPECTED_SHA256:
                    raise Error("candidate_hash_mismatch")
                local._check_stable(source, path, original)
                if list(folder.iterdir()) != [out]:
                    raise Error("temporary_sidecar_denied")
                with open(out, "rb", opener=local._open_readonly) as check:
                    identity = local._handle_identity(check)
                    if identity[2] != copied or local._digest(check, copied) != expected:
                        raise Error("temporary_copy_hash_mismatch")
                    local._check_stable(check, out, identity)
                    check.seek(0)
                    print('{"status":"local_progress","phase":"readonly_metadata_schema"}', flush=True)
                    census = schema._schema(out, check.read(100))
                    _scope(census)
                    if inspect is not None:
                        census.update(inspect(out, census, copied, checksum, expected))
                    local._check_stable(check, out, identity)
                    if local._digest(check, copied) != expected:
                        raise Error("temporary_copy_hash_mismatch")
                    local._check_stable(check, out, identity)
                if list(folder.iterdir()) != [out]:
                    raise Error("temporary_sidecar_denied")
                local._check_stable(source, path, original)
        return {**inventory, **census, "status": "completed_backup_schema_census_complete",
                "archive_bytes": pin.EXPECTED_BYTES, "sha256": pin.EXPECTED_SHA256,
                "member_bytes_read": copied, "member_crc32": format(checksum, "08x"),
                "member_sha256": expected, "gpkg_member_crc_verified": True,
                "schema_census_verified": True, "temporary_cleanup_complete": True,
                "disk_reserve_bytes": RESERVE, "original_file_preserved": True,
                "observed_file_identity_stable": True, "two_local_hash_reads_equal": True,
                "windows_write_delete_sharing_denied": os.name == "nt",
                "sqlite_integrity_check_performed": False, "geopackage_contents_verified": False,
                "supplier_checksum_verified": False, "adversarial_immutability_verified": False,
                "municipality_scope_verified": False, "date_values_read": False,
                "actual_selection_verified": False, "actual_reference_verified": False,
                "model_evaluation_authorized": False, "network_requests": 0,
                "assets_requested": False, "azure_writes": 0, "customer_publication": False}


def review(path, *, confirmed=False):
    return _review(path, confirmed=confirmed)


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-schema":
            raise Error("confirmation_required")
        print(json.dumps(review(sys.argv[2], confirmed=True), sort_keys=True), flush=True)
        return 0
    except Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_schema_review_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())
