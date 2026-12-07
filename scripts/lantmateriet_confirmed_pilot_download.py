"""One-shot, explicitly confirmed Lantmäteriet pilot download for two municipalities.

The command performs a fresh authenticated STAC inventory, builds the bounded
plan in memory, downloads only municipalities 2580 and 2582 from the allowlisted
host, validates both ZIP/GeoPackage packages, and removes all downloaded bytes
when the process exits. It never writes artifacts, logs asset URLs, or writes
to Azure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError
from urllib.request import HTTPBasicAuthHandler, HTTPPasswordMgrWithDefaultRealm, build_opener

from scripts.audit_lantmateriet_fastighetsindelning_geometry import audit_archive
from scripts.lantmateriet_bounded_readonly_download import (
    DEFAULT_MAX_PACKAGE_BYTES,
    DEFAULT_MAX_TOTAL_BYTES,
    SameOriginRedirectHandler,
    _download_one,
    build_download_plan,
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

SELECTED_CODES = ["2580", "2582"]
ALLOWED_HOSTS = {"dl1.lantmateriet.se"}
REFERENCE_PATH = (
    Path(__file__).resolve().parents[1]
    / "data-platform/reference/municipality_codes_scb_2026.csv"
)


class PilotHTTPDiagnostic(RuntimeError):
    """HTTP failure carrying only explicitly safe diagnostic fields."""

    def __init__(self, *, phase: str, status: int, municipality_code: str | None = None):
        super().__init__("Lantmäteriet pilot HTTP request failed")
        self.phase = phase
        self.status = status
        self.municipality_code = municipality_code


def _build_asset_opener(*, username: str | None = None, password: str | None = None):
    """Build a Basic-auth opener scoped exclusively to the approved asset origin.

    Credentials are supplied only in response to a Basic challenge from the
    exact HTTPS asset host. The STAC requester remains separate, and redirects
    are restricted to the same origin by SameOriginRedirectHandler.
    """
    import os

    username = os.environ.get("LANTMATERIET_USERNAME", "") if username is None else username
    password = os.environ.get("LANTMATERIET_PASSWORD", "") if password is None else password
    if not username or not password:
        raise RuntimeError("required Lantmäteriet asset credentials are missing or empty")

    password_manager = HTTPPasswordMgrWithDefaultRealm()
    password_manager.add_password(
        None,
        "https://dl1.lantmateriet.se/",
        username,
        password,
    )
    return build_opener(
        SameOriginRedirectHandler(),
        HTTPBasicAuthHandler(password_manager),
    )


def _safe_validation_summary(value: dict[str, Any]) -> dict[str, Any]:
    """Keep useful QA counts while excluding local paths and arbitrary strings."""
    layers = value.get("layers")
    safe_layers = {}
    if isinstance(layers, dict):
        for name, layer in layers.items():
            if isinstance(name, str) and isinstance(layer, dict):
                safe_layers[name] = {
                    key: layer.get(key)
                    for key in ("data_type", "feature_count", "geometry_type", "srs_id")
                }
    relation = value.get("outrett_relation")
    safe_relation = {}
    if isinstance(relation, dict):
        safe_relation = {
            key: relation.get(key)
            for key in (
                "info_count",
                "linked_info_count",
                "orphan_info_count",
                "null_reference_polygon_count",
                "outrett_polygon_count",
                "unlinked_outrett_polygon_count",
            )
        }
    return {
        "status": value.get("status"),
        "sqlite_integrity": value.get("sqlite_integrity"),
        "schema_version": value.get("schema_version"),
        "layer_count": value.get("layer_count"),
        "total_layer_rows": value.get("total_layer_rows"),
        "layers": safe_layers,
        "outrett_relation": safe_relation,
        "geometry_validity_checked": value.get("geometry_validity_checked"),
        "import_performed": value.get("import_performed"),
        "publication_performed": value.get("publication_performed"),
    }



def _safe_geometry_summary(value: dict[str, Any]) -> dict[str, Any]:
    """Expose aggregate QA counts only; omit feature IDs and source identities."""
    layers = value.get("layers")
    safe_layers: dict[str, Any] = {}
    if isinstance(layers, dict):
        for name, layer in layers.items():
            if isinstance(name, str) and isinstance(layer, dict):
                safe_layers[name] = {
                    key: layer.get(key)
                    for key in (
                        "feature_count",
                        "invalid_geometry_count",
                        "geometry_type_mismatch_count",
                        "non_simple_line_count",
                    )
                }
    overlaps = value.get("polygon_overlaps")
    safe_overlaps: dict[str, Any] = {}
    if isinstance(overlaps, dict):
        for name, audit in overlaps.items():
            if isinstance(name, str) and isinstance(audit, dict):
                safe_overlaps[name] = {
                    key: audit.get(key)
                    for key in (
                        "candidate_pairs",
                        "positive_area_pairs",
                        "equal_geometry_pairs",
                        "by_semantic_group",
                        "area_threshold_m2",
                        "threshold_is_analysis_parameter_not_official_tolerance",
                    )
                }
    relation = value.get("outrett_semantic_relation")
    safe_relation = {}
    if isinstance(relation, dict):
        safe_relation = {
            key: relation.get(key)
            for key in (
                "row_count",
                "null_omradesreferens",
                "duplicate_omradesreferens",
                "orphan_omradesreferens",
                "duplicate_polygon_objektidentitet",
            )
        }
    return {
        "status": value.get("status"),
        "geometry_audit_read_only": value.get("geometry_audit_read_only"),
        "source_geometry_modified": value.get("source_geometry_modified"),
        "repair_union_simplification_or_deduplication_performed":
            value.get("repair_union_simplification_or_deduplication_performed"),
        "outrett_semantic_relation": safe_relation,
        "layers": safe_layers,
        "polygon_overlaps": safe_overlaps,
        "interpretation": value.get("interpretation"),
    }

def run_confirmed_pilot(
    *,
    request_json: Callable[[str], dict[str, Any]] | None = None,
    validator: Callable[[Path], dict[str, Any]] | None = None,
    asset_opener: Any | None = None,
    package_callback: Callable[[Path, str, str], None] | None = None,
) -> dict[str, Any]:
    if request_json is None:
        request_json = make_requester()
    if validator is None:
        validator = validate_archive

    try:
        inventory = discover_collection_inventory(
            catalog_url=CATALOG_URL,
            collection_title=COLLECTION_TITLE,
            collection_id=COLLECTION_ID,
            request_json=request_json,
        )
    except HTTPError as exc:
        # Never retain or serialize the exception: it may contain a private URL.
        raise PilotHTTPDiagnostic(phase="stac_inventory", status=exc.code) from None

    expected_codes = load_expected_municipality_codes(
        REFERENCE_PATH.read_text(encoding="utf-8")
    )
    plan = build_download_plan(
        inventory,
        expected_codes=expected_codes,
        selected_codes=SELECTED_CODES,
        allowed_hosts=ALLOWED_HOSTS,
        max_package_bytes=DEFAULT_MAX_PACKAGE_BYTES,
        max_total_bytes=DEFAULT_MAX_TOTAL_BYTES,
    )
    if [entry["municipality_code"] for entry in plan] != SELECTED_CODES:
        raise RuntimeError("fresh STAC plan did not contain exactly the two approved pilot municipalities")

    opener = asset_opener if asset_opener is not None else _build_asset_opener()
    with tempfile.TemporaryDirectory(prefix="skog-lm-pilot-") as temp:
        destination = Path(temp)
        summaries = []
        for entry in plan:
            code = entry["municipality_code"]
            try:
                downloaded = _download_one(
                    entry,
                    destination,
                    opener=opener,
                    max_package_bytes=DEFAULT_MAX_PACKAGE_BYTES,
                )
            except HTTPError as exc:
                raise PilotHTTPDiagnostic(
                    phase="asset_download",
                    status=exc.code,
                    municipality_code=code,
                ) from None
            try:
                validation_result = validator(downloaded["path"])
            except HTTPError as exc:
                raise PilotHTTPDiagnostic(
                    phase="geopackage_validation",
                    status=exc.code,
                    municipality_code=code,
                ) from None

            validation = _safe_validation_summary(validation_result)
            if validation["status"] != "complete":
                raise RuntimeError("GeoPackage validation did not complete")
            try:
                geometry_result = audit_archive(downloaded["path"])
            except Exception:
                # Do not serialize exception text: it may contain local paths or source data.
                raise RuntimeError("read-only geometry QA failed") from None
            geometry_qa = _safe_geometry_summary(geometry_result.get("geometry_qa", {}))
            if geometry_qa["status"] != "complete":
                raise RuntimeError("read-only geometry QA did not complete")
            if package_callback is not None:
                # The callback may inspect the validated package only while it is
                # inside this temporary directory; callers must not persist it.
                package_callback(downloaded["path"], code, downloaded["sha256"])
            summaries.append({
                "municipality_code": code,
                "item_id": entry["item_id"],
                "bytes": downloaded["bytes"],
                "sha256_local": downloaded["sha256"],
                "sha256_source_checksum_available": bool(entry["expected_sha256"]),
                "validation": validation,
                "geometry_qa": geometry_qa,
            })
    return {
        "status": "complete_read_only_ephemeral_validation",
        "municipalities": SELECTED_CODES,
        "packages": summaries,
        "persistent_files": 0,
        "azure_writes": 0,
        "active_versions_changed": 0,
        "asset_urls_logged": 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-authorized-download",
        action="store_true",
        help="Explicitly authorize this one-time GET of Luleå 2580 and Boden 2582",
    )
    args = parser.parse_args(argv)
    if not args.confirm_authorized_download:
        print(json.dumps({
            "status": "not_started",
            "reason": "explicit --confirm-authorized-download is required",
            "network_requests": 0,
            "asset_downloads": 0,
            "azure_writes": 0,
        }, ensure_ascii=False))
        return 0
    try:
        result = run_confirmed_pilot()
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except PilotHTTPDiagnostic as exc:
        diagnostic = {
            "status": "failed_closed",
            "error_type": "HTTPError",
            "phase": exc.phase,
            "http_status": exc.status,
            "asset_urls_logged": 0,
            "azure_writes": 0,
        }
        if exc.municipality_code is not None:
            diagnostic["municipality_code"] = exc.municipality_code
        print(json.dumps(diagnostic, ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as exc:
        # Deliberately omit exception text: it can contain signed URLs or request data.
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "asset_urls_logged": 0,
            "azure_writes": 0,
        }, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
