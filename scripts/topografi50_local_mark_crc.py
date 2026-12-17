"""Bounded owner-local CRC gate for the observed Norrbotten mark candidate.

Only the observed archive identity is admitted; no extraction, SQLite access,
network access or source writes. A successful CRC is not source authenticity.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import zipfile
import zlib

from scripts import topografi50_local_mark_inventory as local
from scripts import topografi50_national_mark_acquisition as mark

Error = local.Error
EXPECTED_BYTES = 496204873
EXPECTED_EXPANDED = 1105272832
EXPECTED_SHA256 = "9d7a6000151b5e8b6455b43bd3f272a66d3b84b3a64cc68965db4aae14194b83"


def review(path, *, confirmed=False):
    if confirmed is not True:
        raise Error("confirmation_required")
    path = Path(path)
    if (not path.is_absolute() or ".." in path.parts or path.name != local.COUNTY_TARGET
            or path.drive.startswith("\\")
            or any(ord(char) < 32 or ord(char) == 127 for char in str(path))):
        raise Error("local_path_denied")
    local._fixed_windows_drive(path)
    info = local._path_info(path)
    if info.st_size != EXPECTED_BYTES:
        raise Error("local_size_mismatch")
    with open(path, "rb", opener=local._open_readonly) as source:
        original = local._handle_identity(source) if os.name == "nt" else local._identity(info)
        if original[2] != EXPECTED_BYTES:
            raise Error("local_size_mismatch")
        local._check_stable(source, path, original)
        print('{"status":"local_progress","phase":"pinned_hash_first"}', flush=True)
        if local._digest(source, EXPECTED_BYTES) != EXPECTED_SHA256:
            raise Error("candidate_hash_mismatch")
        local._check_stable(source, path, original)
        report = mark._zip_inventory_stream(source, EXPECTED_BYTES)
        if (report["zip_central_members"] != 1 or report["zip_file_members"] != 1
                or report["gpkg_filename_candidates"] != 1
                or report["declared_uncompressed_bytes"] != EXPECTED_EXPANDED):
            raise Error("candidate_central_inventory_mismatch")
        print('{"status":"local_progress","phase":"bounded_member_crc"}', flush=True)
        source.seek(0)
        with zipfile.ZipFile(source, "r") as archive:
            members = archive.infolist()
            if len(members) != 1:
                raise Error("candidate_central_inventory_mismatch")
            member = members[0]
            if (member.is_dir() or not member.filename.lower().endswith(".gpkg")
                    or member.file_size != EXPECTED_EXPANDED):
                raise Error("candidate_central_inventory_mismatch")
            count = crc = 0
            next_progress = 256 * 1024**2
            with archive.open(member, "r") as payload:
                while count < EXPECTED_EXPANDED:
                    block = payload.read(min(mark.CHUNK, EXPECTED_EXPANDED - count))
                    if not block:
                        raise Error("member_size_mismatch")
                    count += len(block)
                    crc = zlib.crc32(block, crc)
                    if count >= next_progress:
                        print(json.dumps({"status": "local_progress", "phase": "bounded_member_crc",
                                          "member_bytes_read": count}), flush=True)
                        next_progress += 256 * 1024**2
                if payload.read(1):
                    raise Error("member_size_mismatch")
            if count != EXPECTED_EXPANDED or crc != member.CRC:
                raise Error("member_crc_mismatch")
        local._check_stable(source, path, original)
        print('{"status":"local_progress","phase":"pinned_hash_second"}', flush=True)
        if local._digest(source, EXPECTED_BYTES) != EXPECTED_SHA256:
            raise Error("candidate_hash_mismatch")
        local._check_stable(source, path, original)
        report.update({"status": "local_norrbotten_mark_candidate_crc_complete",
                       "archive_bytes": EXPECTED_BYTES, "sha256": EXPECTED_SHA256,
                       "two_local_hash_reads_equal": True, "observed_file_identity_stable": True,
                       "windows_write_delete_sharing_denied": os.name == "nt",
                       "zip_crc_verified": True, "member_bytes_read": count,
                       "member_crc32": format(crc, "08x"),
                       "county_code_candidate": "25", "county_scope_verified": False,
                       "county_pilot_verified": False, "supplier_checksum_verified": False,
                       "supplier_delivery_identity_verified": False, "accepted_reference": False,
                       "adversarial_immutability_verified": False, "extracted": False,
                       "original_file_preserved": True, "network_requests": 0})
    return report


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-norrbotten-mark-crc":
            raise Error("confirmation_required")
        report = review(sys.argv[2], confirmed=True)
        print(json.dumps(report, sort_keys=True), flush=True)
    except Error as exc:
        print(json.dumps({"status": "failed_closed", "reason": str(exc)}), flush=True)
        return 2
    except zipfile.BadZipFile:
        print('{"status":"failed_closed","reason":"zip_member_read_or_crc_failed"}', flush=True)
        return 2
    except (Exception, KeyboardInterrupt):
        print('{"status":"failed_closed","reason":"local_crc_review_failed"}', flush=True)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
