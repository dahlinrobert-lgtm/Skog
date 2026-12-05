"""Read-only JSON batch interface for resolving multiple cadastral designations.

This is a CLI/module prototype, not an HTTP server or customer-facing API.
It delegates all package verification and source resolution to the existing
manifest-verified resolver. Each request is independent; failures remain visible.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import zipfile
from pathlib import Path
from typing import Any

from scripts.resolve_lantmateriet_property import (
    InvalidSelectionError, PackageIntegrityError, PackageUnavailableError,
    ResolverConfigurationError, _validate_designation, resolve_batch,
)

SUCCESS_STATUSES = {"resolved", "selected", "ambiguous", "not_found", "missing_reference"}


def resolve_properties(payload: dict[str, Any], manifest_path: str | Path,
                       archives_dir: str | Path) -> dict[str, Any]:
    """Resolve each request independently while preserving row-level failures."""
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    package_codes = payload.get("municipality_codes")
    requests = payload.get("requests")
    if (not isinstance(package_codes, list) or not package_codes
            or any(not isinstance(code, str) or not code for code in package_codes)
            or len(package_codes) != len(set(package_codes))):
        raise ValueError("municipality_codes must be a non-empty list of unique package-code strings")
    if not isinstance(requests, list) or not requests:
        raise ValueError("requests must be a non-empty list")

    rows = []
    for index, request in enumerate(requests):
        request_id = str(request.get("id", index + 1)) if isinstance(request, dict) else str(index + 1)
        if not isinstance(request, dict):
            rows.append({"id": request_id, "status": "invalid_input",
                         "error": "request must be a JSON object"})
            continue
        try:
            designation = _validate_designation(request.get("designation", {}))
            selected_reference = request.get("selected_reference")
            if selected_reference is not None and (
                    not isinstance(selected_reference, str) or not selected_reference):
                raise ValueError("selected_reference must be a non-empty string when supplied")
        except (TypeError, ValueError) as exc:
            rows.append({"id": request_id, "status": "invalid_input", "error": str(exc)})
            continue

        try:
            result = resolve_batch(
                manifest_path, archives_dir, package_codes, designation,
                selected_reference=selected_reference,
            )
            rows.append({"id": request_id, **result})
        except InvalidSelectionError as exc:
            rows.append({"id": request_id, "status": "invalid_input", "error": str(exc)})
        except PackageUnavailableError as exc:
            rows.append({"id": request_id, "status": "package_unavailable", "error": str(exc)})
        except PackageIntegrityError as exc:
            rows.append({"id": request_id, "status": "package_invalid", "error": str(exc)})
        except (zipfile.BadZipFile, sqlite3.DatabaseError) as exc:
            rows.append({"id": request_id, "status": "package_invalid", "error": str(exc)})
        except FileNotFoundError as exc:
            # Backward-compatible classification for an unavailable archive raised
            # by an older resolver implementation.
            rows.append({"id": request_id, "status": "package_unavailable", "error": str(exc)})
        except ResolverConfigurationError as exc:
            rows.append({"id": request_id, "status": "failed", "error": str(exc)})
        except Exception as exc:  # Unknown errors must never masquerade as package corruption.
            rows.append({"id": request_id, "status": "failed", "error": f"{type(exc).__name__}: {exc}"})

    successes = sum(row["status"] in SUCCESS_STATUSES for row in rows)
    failures = len(rows) - successes
    if failures == 0:
        batch_status = "complete"
    elif successes:
        batch_status = "partial"
    else:
        batch_status = "failed"
    return {
        "status": batch_status,
        "resolver_type": "multi_property_manifest_verified_read_only",
        "read_only": True,
        "geometry_read": False,
        "source_data_modified": False,
        "features_merged_or_deduplicated": False,
        "municipality_codes_scanned": package_codes,
        "request_count": len(rows),
        "successful_request_count": successes,
        "failed_request_count": failures,
        "results": rows,
        "interpretation": [
            "Each request is evaluated independently; a failed row is never represented as not_found.",
            "Every request uses the complete explicitly supplied package scope; package verification is delegated to the existing resolver.",
            "All source representations and package/archive/layer/FID provenance are retained without merging or deduplication.",
            "A complete batch means every row was processed, not that every designation was found.",
            "This prototype is not an HTTP service, official designation parser, customer feature or legal boundary determination.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="JSON file with municipality_codes and requests")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--archives-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        report = resolve_properties(payload, args.manifest, args.archives_dir)
    except Exception as exc:
        print(json.dumps({"status": "failed", "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 2
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "request_count": report["request_count"],
        "successful_request_count": report["successful_request_count"],
        "failed_request_count": report["failed_request_count"],
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
