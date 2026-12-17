"""Local byte identity check of the documented completed-harvest backup only.

No ZIP parsing, extraction, SQLite, geometry, source calls or writes.
The observed backup hash is not independent supplier authentication.
"""
from pathlib import Path
import json
import os
import sys

from scripts import topografi50_local_mark_inventory as custody

TARGET = "sksUtfordAvverk_gpkg.zip"
EXPECTED_BYTES = 2690834814
EXPECTED_SHA256 = "029c6facffae80e250b52ed7a1a8993da02668d28640c131d26184c7bb2af7f5"


def verify(path, *, confirmed=False):
    if confirmed is not True:
        raise custody.Error("confirmation_required")
    path = Path(path)
    if (not path.is_absolute() or ".." in path.parts or path.name != TARGET
            or path.drive.startswith("\\")
            or any(ord(char) < 32 or ord(char) == 127 for char in str(path))):
        raise custody.Error("local_path_denied")
    custody._fixed_windows_drive(path)
    info = custody._path_info(path)
    if info.st_size != EXPECTED_BYTES:
        raise custody.Error("local_size_mismatch")
    with open(path, "rb", opener=custody._open_readonly) as source:
        original = (custody._handle_identity(source) if os.name == "nt"
                    else custody._identity(info))
        if original[2] != EXPECTED_BYTES:
            raise custody.Error("local_size_mismatch")
        custody._check_stable(source, path, original)
        for phase in ("hash_first", "hash_second"):
            print(json.dumps({"status": "local_progress", "phase": phase}), flush=True)
            if custody._digest(source, EXPECTED_BYTES) != EXPECTED_SHA256:
                raise custody.Error("local_digest_mismatch")
            custody._check_stable(source, path, original)
    return {
        "status": "completed_backup_byte_identity_complete",
        "dataset": "completed_harvest_areas",
        "archive_bytes": EXPECTED_BYTES,
        "sha256": EXPECTED_SHA256,
        "two_local_hash_reads_equal": True,
        "observed_file_identity_stable": True,
        "windows_write_delete_sharing_denied": os.name == "nt",
        "original_file_preserved": True,
        "adversarial_immutability_verified": False,
        "supplier_checksum_verified": False,
        "supplier_delivery_identity_verified": False,
        "zip_parsed": False,
        "gpkg_contents_verified": False,
        "municipality_scope_verified": False,
        "actual_selection_verified": False,
        "actual_reference_verified": False,
        "model_evaluation_authorized": False,
        "network_requests": 0,
        "assets_requested": False,
        "azure_writes": 0,
        "customer_publication": False,
    }


def main():
    try:
        if len(sys.argv) != 3 or sys.argv[1] != "--confirm-local-completed-backup-identity":
            raise custody.Error("confirmation_required")
        report = verify(sys.argv[2], confirmed=True)
        print(json.dumps(report, sort_keys=True), flush=True)
        return 0
    except custody.Error as exc:
        print(json.dumps({"status": "blocked", "reason": str(exc)}, sort_keys=True), flush=True)
    except (Exception, KeyboardInterrupt):
        print('{"status":"blocked","reason":"local_read_failed"}', flush=True)
    return 2


if __name__ == "__main__":
    sys.exit(main())
