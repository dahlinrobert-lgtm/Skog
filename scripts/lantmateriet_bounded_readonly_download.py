"""Bounded, ephemeral, read-only Lantmäteriet ZIP download and validation.

The default mode only creates a download plan. Network GETs require an explicit
authorization acknowledgement, exact HTTPS host allowlist, one to eleven explicit
municipality codes, and byte ceilings. Downloaded packages are validated in a
temporary directory and removed when the process exits. No remote or cloud write
is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from scripts.lantmateriet_stac_coverage_audit import audit_inventory_coverage
from scripts.validate_lantmateriet_fastighetsindelning_gpkg import validate_archive

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REFERENCE = ROOT / "data-platform/reference/municipality_codes_scb_2026.csv"
MAX_SELECTED_CODES = 11
DEFAULT_MAX_PACKAGE_BYTES = 64 * 1024 * 1024
DEFAULT_MAX_TOTAL_BYTES = 128 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024


def _host(url: str) -> tuple[str, str, int | None]:
    if not isinstance(url, str) or not url.strip():
        raise ValueError("asset href must be a non-empty URL string")
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError("asset href must be an absolute HTTPS URL")
    if parts.username is not None or parts.password is not None:
        raise ValueError("asset href must not contain embedded credentials")
    if parts.port not in (None, 443):
        raise ValueError("asset href must use the default HTTPS port")
    if parts.fragment:
        raise ValueError("asset href must not contain a URL fragment")
    return "https", parts.hostname.lower(), 443


class SameOriginRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from urllib.parse import urljoin

        resolved = urljoin(req.full_url, newurl)
        if _host(resolved) != _host(req.full_url):
            raise RuntimeError("refusing cross-origin asset redirect")
        return super().redirect_request(req, fp, code, msg, headers, resolved)


def _expected_sha256(checksum: Any) -> str | None:
    if checksum is None:
        return None
    if not isinstance(checksum, str):
        raise ValueError("STAC asset checksum must be a string")
    value = checksum.strip().lower()
    if re.fullmatch(r"[0-9a-f]{64}", value):
        return value
    if value.startswith("sha256:") and re.fullmatch(r"[0-9a-f]{64}", value[7:]):
        return value[7:]
    # Multihash: 0x12 (sha2-256), 0x20 (32-byte digest), then digest.
    if re.fullmatch(r"1220[0-9a-f]{64}", value):
        return value[4:]
    raise ValueError("unsupported STAC checksum encoding; refusing to ignore supplied checksum")


def build_download_plan(
    inventory: dict[str, Any],
    *,
    expected_codes: list[str],
    selected_codes: list[str],
    allowed_hosts: set[str],
    max_package_bytes: int = DEFAULT_MAX_PACKAGE_BYTES,
    max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
) -> list[dict[str, Any]]:
    if not isinstance(inventory, dict) or inventory.get("status") != "complete":
        raise ValueError("STAC inventory is not explicitly complete")
    items = inventory.get("items")
    if not isinstance(items, list) or inventory.get("item_count") != len(items):
        raise ValueError("STAC inventory item_count does not match its item list")
    coverage = audit_inventory_coverage(items, expected_codes)
    if not coverage["coverage_exact"]:
        raise ValueError("STAC inventory does not exactly cover the SCB municipality register")
    if not selected_codes or len(selected_codes) > MAX_SELECTED_CODES:
        raise ValueError(f"select between one and {MAX_SELECTED_CODES} municipality codes")
    if len(set(selected_codes)) != len(selected_codes):
        raise ValueError("selected municipality codes contain duplicates")
    if any(code not in expected_codes for code in selected_codes):
        raise ValueError("selected municipality code is not in the SCB reference")
    if type(max_package_bytes) is not int or max_package_bytes <= 0:
        raise ValueError("max_package_bytes must be a positive integer")
    if type(max_total_bytes) is not int or max_total_bytes <= 0:
        raise ValueError("max_total_bytes must be a positive integer")
    hosts = {value.lower().strip() for value in allowed_hosts if value.strip()}
    if not hosts:
        raise ValueError("an explicit asset-host allowlist is required")

    by_code: dict[str, dict[str, Any]] = {}
    for item in items:
        item_id = item.get("item_id")
        if not isinstance(item_id, str) or not re.fullmatch(r"[0-9]{4}", item_id):
            raise ValueError("STAC item IDs must be four-digit municipality codes")
        if item_id in by_code:
            raise ValueError(f"duplicate STAC item for municipality {item_id}")
        by_code[item_id] = item

    plan = []
    total = 0
    for code in sorted(selected_codes):
        item = by_code.get(code)
        if item is None:
            raise ValueError(f"STAC item missing for selected municipality {code}")
        assets = item.get("assets")
        if not isinstance(assets, list):
            raise ValueError(f"STAC assets invalid for municipality {code}")
        data_assets = [
            asset for asset in assets
            if isinstance(asset, dict)
            and asset.get("key") == "data"
            and isinstance(asset.get("roles"), list)
            and "data" in asset["roles"]
        ]
        if len(assets) != 1 or len(data_assets) != 1:
            raise ValueError(f"municipality {code} must have exactly one data asset and no other assets")
        asset = data_assets[0]
        if asset.get("type") != "application/zip":
            raise ValueError(f"municipality {code} data asset is not application/zip")
        size = asset.get("file_size")
        if type(size) is not int or size <= 0:
            raise ValueError(f"municipality {code} ZIP asset has no valid positive file:size")
        if size > max_package_bytes:
            raise ValueError(f"municipality {code} exceeds max_package_bytes")
        href = asset.get("href")
        scheme, hostname, _port = _host(href)
        if hostname not in hosts:
            raise ValueError(f"municipality {code} asset host is not allowlisted")
        checksum = _expected_sha256(asset.get("checksum"))
        total += size
        if total > max_total_bytes:
            raise ValueError("selected packages exceed max_total_bytes")
        plan.append({
            "municipality_code": code,
            "item_id": item["item_id"],
            "collection_id": item.get("collection_id"),
            "updated": item.get("updated"),
            "asset_key": "data",
            "asset_href": href,
            "asset_host": hostname,
            "expected_bytes": size,
            "expected_sha256": checksum,
        })
    return plan


def _download_one(
    entry: dict[str, Any],
    destination: Path,
    *,
    opener: Any,
    max_package_bytes: int,
) -> dict[str, Any]:
    href = entry["asset_href"]
    if _host(href)[1] != entry["asset_host"]:
        raise ValueError("asset host changed after plan creation")
    request = Request(
        href,
        headers={"Accept": "application/zip,application/octet-stream", "User-Agent": "Skogskoll-Lantmateriet-bounded-readonly/1.0"},
        method="GET",
    )
    digest = hashlib.sha256()
    actual_bytes = 0
    path = destination / f"{entry['municipality_code']}.zip"
    with opener.open(request, timeout=60) as response:
        if response.status != 200:
            raise RuntimeError(f"unexpected HTTP status {response.status}")
        content_length = response.headers.get("Content-Length")
        if content_length is not None:
            try:
                if int(content_length) != entry["expected_bytes"]:
                    raise RuntimeError("HTTP Content-Length differs from STAC file:size")
            except ValueError as exc:
                raise RuntimeError("invalid HTTP Content-Length") from exc
        with path.open("xb") as target:
            while True:
                chunk = response.read(CHUNK_BYTES)
                if not chunk:
                    break
                actual_bytes += len(chunk)
                if actual_bytes > max_package_bytes or actual_bytes > entry["expected_bytes"]:
                    raise RuntimeError("download exceeded declared or configured byte limit")
                digest.update(chunk)
                target.write(chunk)
    actual_sha = digest.hexdigest()
    if actual_bytes != entry["expected_bytes"]:
        raise RuntimeError("download byte count differs from STAC file:size")
    if entry["expected_sha256"] and actual_sha != entry["expected_sha256"]:
        raise RuntimeError("download SHA-256 differs from STAC checksum")
    return {"path": path, "bytes": actual_bytes, "sha256": actual_sha}


def execute_ephemeral_download_plan(
    plan: list[dict[str, Any]],
    *,
    destination: Path,
    max_package_bytes: int,
    opener: Any | None = None,
    validator: Callable[[Path], dict[str, Any]] = validate_archive,
) -> list[dict[str, Any]]:
    """Download, validate, and remove packages in a caller-owned temp directory."""
    if opener is None:
        opener = build_opener(SameOriginRedirectHandler())
    results = []
    for entry in plan:
        downloaded = _download_one(
            entry, destination, opener=opener, max_package_bytes=max_package_bytes
        )
        validation = validator(downloaded["path"])
        if validation.get("status") != "complete":
            raise RuntimeError(f"GeoPackage validator did not return complete for {entry['municipality_code']}")
        results.append({
            "municipality_code": entry["municipality_code"],
            "item_id": entry["item_id"],
            "bytes": downloaded["bytes"],
            "sha256": downloaded["sha256"],
            "validation": validation,
        })
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", required=True, help="JSON output from complete STAC discovery, including asset hrefs")
    parser.add_argument("--municipality-code", action="append", required=True, help="Explicit pilot code; one or two allowed")
    parser.add_argument("--allowed-host", action="append", default=[], help="Exact HTTPS asset hostname; required for both planning and download")
    parser.add_argument("--max-package-bytes", type=int, default=DEFAULT_MAX_PACKAGE_BYTES)
    parser.add_argument("--max-total-bytes", type=int, default=DEFAULT_MAX_TOTAL_BYTES)
    parser.add_argument("--download", action="store_true", help="Perform bounded HTTPS GETs; default is plan-only")
    parser.add_argument("--confirm-authorized-download", action="store_true", help="Acknowledge that source access, purpose, and ephemeral processing are authorized")
    args = parser.parse_args(argv)
    try:
        inventory = json.loads(Path(args.inventory).read_text(encoding="utf-8"))
        expected_codes = [
            row["municipality_code"]
            for row in __import__("csv").DictReader(DEFAULT_REFERENCE.open(encoding="utf-8"))
        ]
        plan = build_download_plan(
            inventory,
            expected_codes=expected_codes,
            selected_codes=args.municipality_code,
            allowed_hosts=set(args.allowed_host),
            max_package_bytes=args.max_package_bytes,
            max_total_bytes=args.max_total_bytes,
        )
        if not args.download:
            print(json.dumps({
                "status": "plan_only",
                "selected_count": len(plan),
                "planned_bytes": sum(item["expected_bytes"] for item in plan),
                "packages": [{k: v for k, v in item.items() if k != "asset_href"} for item in plan],
                "network_requests": 0,
                "persistent_files": 0,
                "azure_writes": 0,
            }, ensure_ascii=False, indent=2))
            return 0
        if not args.confirm_authorized_download:
            raise ValueError("--download requires --confirm-authorized-download")
        with tempfile.TemporaryDirectory(prefix="skog-lm-download-") as temp:
            results = execute_ephemeral_download_plan(
                plan,
                destination=Path(temp),
                max_package_bytes=args.max_package_bytes,
            )
        print(json.dumps({
            "status": "complete_read_only_ephemeral_validation",
            "packages": results,
            "persistent_files": 0,
            "azure_writes": 0,
            "active_versions_changed": 0,
        }, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, RuntimeError, HTTPError, URLError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "failed_closed", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
