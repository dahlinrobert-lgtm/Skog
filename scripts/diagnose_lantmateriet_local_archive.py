"""Local, read-only diagnostics for an existing Lantmäteriet municipal ZIP.

Runs the repository schema validator and production archive/GeoPackage reader
against a caller-supplied local file. No HTTP, matching, persistent writes,
Azure operations or publication are performed. Temporary extraction is handled
by the existing reader and cleaned up before exit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from scripts.match_forest_events_to_cadastral_areas import (
    ParcelArchiveReadError,
    ParcelReadError,
    read_parcels_from_archive,
)
from scripts.validate_lantmateriet_fastighetsindelning_gpkg import validate_archive


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest().upper()


def summarize_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    object_types = Counter(str(r.get("objekttyp") or "<null>") for r in records)
    exclusions = Counter(str(r.get("exclusion_class") or "eligible") for r in records)
    geometries = [r["geometry"] for r in records]
    return {
        "feature_count": len(records),
        "geometry_types": dict(sorted(Counter(g.geom_type for g in geometries).items())),
        "empty_geometry_count": sum(g.is_empty for g in geometries),
        "invalid_geometry_count": sum(not g.is_valid for g in geometries),
        "object_type_counts": dict(sorted(object_types.items())),
        "semantic_class_counts": dict(sorted(exclusions.items())),
        "outrett_feature_count": sum(bool(r.get("is_outrett")) for r in records),
        "features_with_register_reference": sum(
            bool(r.get("registerenhetsreferens")) for r in records
        ),
    }


def run_diagnostic(archive_path: Path, municipality_code: str) -> dict[str, Any]:
    if not archive_path.is_file():
        raise FileNotFoundError("archive file does not exist")
    if len(municipality_code) != 4 or not municipality_code.isdigit():
        raise ValueError("municipality code must contain exactly four digits")

    original_size = archive_path.stat().st_size
    original_sha256 = sha256_file(archive_path)
    validation: dict[str, Any] | None = None
    records: list[dict[str, Any]] | None = None
    failure: dict[str, str] | None = None

    try:
        # Explicit complete schema/ZIP/SQLite validation.
        validation = validate_archive(archive_path)
    except Exception as exc:
        failure = {"phase": "schema_validation", "error_type": type(exc).__name__}

    if failure is None:
        # Invoke the exact production reader. It validates again internally
        # before ZIP extraction and GeoPackage decoding.
        try:
            records = read_parcels_from_archive(
                archive_path,
                package_code=municipality_code,
            )
        except (ParcelArchiveReadError, ParcelReadError) as exc:
            failure = {"phase": exc.stage, "error_type": exc.error_type}
        except Exception as exc:
            failure = {"phase": "production_archive_reader", "error_type": type(exc).__name__}

    final_size = archive_path.stat().st_size
    final_sha256 = sha256_file(archive_path)
    unchanged = final_size == original_size and final_sha256 == original_sha256

    if not unchanged:
        failure = {"phase": "source_integrity_check", "error_type": "ArchiveChanged"}

    if failure is not None:
        return {
            "status": "failed",
            **failure,
            "archive": {
                "size_bytes_before": original_size,
                "sha256_before": original_sha256,
                "size_bytes_after": final_size,
                "sha256_after": final_sha256,
                "unchanged_after_run": unchanged,
            },
            "validation_status": (validation or {}).get("status"),
            "network_requests": 0,
            "azure_writes": 0,
            "persistent_outputs": 0,
            "customer_publication": False,
            "spatial_matching_performed": False,
        }

    assert validation is not None and records is not None
    return {
        "status": "complete",
        "archive": {
            "size_bytes": original_size,
            "sha256": original_sha256,
            "unchanged_after_run": True,
        },
        "schema_validation": {
            "status": validation.get("status"),
            "schema_version": validation.get("schema_version"),
            "layer_count": validation.get("layer_count"),
            "total_layer_rows": validation.get("total_layer_rows"),
            "sqlite_integrity": validation.get("sqlite_integrity"),
            "outrett_relation": validation.get("outrett_relation"),
        },
        "production_reader": summarize_records(records),
        "execution_boundary": {
            "network_requests": 0,
            "azure_writes": 0,
            "persistent_outputs": 0,
            "customer_publication": False,
            "event_baseline_read": False,
            "spatial_matching_performed": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Path to the existing local ZIP file")
    parser.add_argument(
        "--municipality-code",
        required=True,
        help="Four-digit municipality code already verified for this local package",
    )
    args = parser.parse_args()
    try:
        report = run_diagnostic(args.archive, args.municipality_code)
    except Exception as exc:
        report = {
            "status": "failed",
            "phase": "archive_setup",
            "error_type": type(exc).__name__,
            "network_requests": 0,
            "azure_writes": 0,
            "persistent_outputs": 0,
            "customer_publication": False,
        }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("status") == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
