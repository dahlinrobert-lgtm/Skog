"""Bounded, ephemeral group-1 dry-run for Lantmäteriet municipal packages.

Performs a fresh complete STAC inventory, downloads only the ten municipalities
listed in the versioned group manifest, validates ZIP/GeoPackage structure and
runs read-only geometry QA. All package bytes stay in a temporary directory.
No Azure, pointer, archive, database, or customer writes are performed.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

from scripts.audit_lantmateriet_fastighetsindelning_geometry import audit_archive
from scripts.lantmateriet_bounded_readonly_download import (
    SameOriginRedirectHandler,
    _download_one,
    build_download_plan,
)
from scripts.lantmateriet_confirmed_pilot_download import (
    ALLOWED_HOSTS,
    _build_asset_opener,
    _safe_geometry_summary,
    _safe_validation_summary,
)
from scripts.lantmateriet_stac_coverage_audit import load_expected_municipality_codes
from scripts.lantmateriet_stac_discovery import discover_collection_inventory
from scripts.lantmateriet_stac_item_inventory import (
    CATALOG_URL,
    COLLECTION_ID,
    COLLECTION_TITLE,
    make_requester,
)
from scripts.validate_lantmateriet_fastighetsindelning_gpkg import validate_archive

ROOT = Path(__file__).resolve().parents[1]
GROUP_MANIFEST = ROOT / "data/lantmateriet/lantmateriet_municipal_rotation_groups_v1.csv"
REFERENCE_PATH = ROOT / "data-platform/reference/municipality_codes_scb_2026.csv"
GROUP_NUMBER = 1
EXPECTED_GROUP_SIZE = 10
MAX_GROUP_PACKAGE_BYTES = 80 * 1024 * 1024
MAX_GROUP_TOTAL_BYTES = 192 * 1024 * 1024


def load_group_manifest(path: str | Path = GROUP_MANIFEST, group_number: int = GROUP_NUMBER) -> list[dict[str, Any]]:
    """Read and strictly validate one group from the committed rotation manifest."""
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    selected = [row for row in rows if row.get("group") == str(group_number)]
    if len(selected) != EXPECTED_GROUP_SIZE:
        raise ValueError(f"group {group_number} must contain exactly {EXPECTED_GROUP_SIZE} municipalities")
    entries: list[dict[str, Any]] = []
    for row in selected:
        code = row.get("municipality_code", "")
        if len(code) != 4 or not code.isdigit():
            raise ValueError("group manifest contains an invalid municipality code")
        if row.get("planned_calendar_day") != str(group_number):
            raise ValueError("group manifest calendar day does not match group number")
        try:
            size = int(row.get("zip_size_bytes", ""))
        except (TypeError, ValueError) as exc:
            raise ValueError("group manifest contains an invalid ZIP size") from exc
        if size <= 0:
            raise ValueError("group manifest ZIP sizes must be positive")
        entries.append({"municipality_code": code, "zip_size_bytes": size})
    codes = [entry["municipality_code"] for entry in entries]
    if len(set(codes)) != len(codes):
        raise ValueError("group manifest contains duplicate municipality codes")
    return entries


def load_group_codes(path: str | Path = GROUP_MANIFEST, group_number: int = GROUP_NUMBER) -> list[str]:
    return [entry["municipality_code"] for entry in load_group_manifest(path, group_number)]


def _safe_package_result(
    code: str,
    downloaded: dict[str, Any],
    validation: dict[str, Any],
    geometry: dict[str, Any],
) -> dict[str, Any]:
    return {
        "municipality_code": code,
        "downloaded_bytes": downloaded["bytes"],
        "sha256": downloaded["sha256"],
        "validation": _safe_validation_summary(validation),
        "geometry_qa": _safe_geometry_summary(geometry.get("geometry_qa", {})),
    }


def run_group1_dry_run(
    *,
    request_json: Callable[[str], dict[str, Any]] | None = None,
    asset_opener: Any | None = None,
    validator: Callable[[Path], dict[str, Any]] = validate_archive,
    geometry_auditor: Callable[[Path], dict[str, Any]] = audit_archive,
    manifest_path: str | Path = GROUP_MANIFEST,
    reference_path: str | Path = REFERENCE_PATH,
) -> dict[str, Any]:
    """Execute the approved bounded download/QA in ephemeral storage only."""
    group_entries = load_group_manifest(manifest_path, GROUP_NUMBER)
    codes = [entry["municipality_code"] for entry in group_entries]
    expected_codes = load_expected_municipality_codes(
        Path(reference_path).read_text(encoding="utf-8")
    )
    if any(code not in expected_codes for code in codes):
        raise ValueError("group manifest contains a municipality outside the SCB reference")
    if request_json is None:
        request_json = make_requester()

    inventory = discover_collection_inventory(
        catalog_url=CATALOG_URL,
        collection_title=COLLECTION_TITLE,
        collection_id=COLLECTION_ID,
        request_json=request_json,
    )
    plan = build_download_plan(
        inventory,
        expected_codes=expected_codes,
        selected_codes=codes,
        allowed_hosts=ALLOWED_HOSTS,
        max_package_bytes=MAX_GROUP_PACKAGE_BYTES,
        max_total_bytes=MAX_GROUP_TOTAL_BYTES,
    )
    if [item["municipality_code"] for item in plan] != sorted(codes):
        raise RuntimeError("fresh STAC plan did not contain exactly the group-1 municipalities")
    manifest_sizes = {entry["municipality_code"]: entry["zip_size_bytes"] for entry in group_entries}
    if any(item["expected_bytes"] != manifest_sizes[item["municipality_code"]] for item in plan):
        raise RuntimeError("fresh STAC ZIP sizes differ from the committed group manifest")

    opener = asset_opener if asset_opener is not None else _build_asset_opener()
    package_results = []
    with tempfile.TemporaryDirectory(prefix="skog-lm-group1-") as temp:
        destination = Path(temp)
        for entry in plan:
            code = entry["municipality_code"]
            downloaded = _download_one(
                entry,
                destination,
                opener=opener,
                max_package_bytes=MAX_GROUP_PACKAGE_BYTES,
            )
            validation = validator(downloaded["path"])
            if validation.get("status") != "complete":
                raise RuntimeError(f"GeoPackage validation incomplete for municipality {code}")
            geometry = geometry_auditor(downloaded["path"])
            geometry_summary = geometry.get("geometry_qa", {})
            if geometry_summary.get("status") != "complete":
                raise RuntimeError(f"Geometry QA incomplete for municipality {code}")
            package_results.append(
                _safe_package_result(code, downloaded, validation, geometry)
            )

    return {
        "status": "complete_read_only_ephemeral_validation",
        "group": GROUP_NUMBER,
        "municipality_count": len(package_results),
        "municipalities": sorted(codes),
        "planned_bytes": sum(item["expected_bytes"] for item in plan),
        "downloaded_bytes": sum(item["downloaded_bytes"] for item in package_results),
        "packages": package_results,
        "persistent_files": 0,
        "azure_writes": 0,
        "active_versions_changed": 0,
        "archive_modified": False,
        "customer_publication": False,
        "asset_urls_logged": 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-authorized-download",
        action="store_true",
        help="Explicitly authorize this one-time group-1 HTTPS GET and ephemeral QA",
    )
    args = parser.parse_args(argv)
    if not args.confirm_authorized_download:
        print(json.dumps({
            "status": "not_started",
            "reason": "explicit --confirm-authorized-download is required",
            "network_requests": 0,
            "asset_downloads": 0,
            "persistent_files": 0,
            "azure_writes": 0,
        }, ensure_ascii=False))
        return 0
    try:
        result = run_group1_dry_run()
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        # Exception text can contain signed URLs, local paths, or source details.
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "persistent_files": 0,
            "azure_writes": 0,
            "active_versions_changed": 0,
            "archive_modified": False,
            "customer_publication": False,
            "asset_urls_logged": 0,
        }, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
