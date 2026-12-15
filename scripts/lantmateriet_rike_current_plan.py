"""Plan-only verification for the current Kommun, län och rike ZIP asset.

Only reads authenticated STAC JSON; never requests an asset or sends its URL to logs.
The candidate is not yet a proven Rike/land polygon.
"""
from __future__ import annotations

import hashlib
import json
import sys
from urllib.parse import urlsplit
from urllib.error import HTTPError, URLError

from scripts.lantmateriet_kommun_lan_rike_inventory import (
    CATALOG_URL, COLLECTION_ID, MAX_COLLECTION_PAGES, MAX_ITEM_PAGES,
)
from scripts.lantmateriet_stac_item_inventory import make_requester, safe_asset_host
from scripts.lantmateriet_stac_discovery import (
    StacDiscoveryError, _link, _read_pages, _resolve_same_origin,
)

ITEM_ID = "aktuell"
MAX_ITEM_COUNT = 100
MAX_PACKAGE_BYTES = 16 * 1024 * 1024
ALLOWED_HOST = "dl1.lantmateriet.se"


def _build_plan(request_json):
    catalog = request_json(CATALOG_URL)
    if not isinstance(catalog, dict) or catalog.get("type") != "Catalog":
        raise StacDiscoveryError("Expected STAC catalog")
    colls, collection_pages = _read_pages(
        start_url=_resolve_same_origin(CATALOG_URL, _link(catalog, "data")),
        base_url=CATALOG_URL, list_key="collections",
        request_json=request_json, max_pages=MAX_COLLECTION_PAGES,
    )
    matching = [x for x in colls if x.get("id") == COLLECTION_ID]
    if len(matching) != 1:
        raise StacDiscoveryError("Collection identity mismatch")
    detail_url = _resolve_same_origin(
        CATALOG_URL, CATALOG_URL.rstrip("/") + "/collections/" + COLLECTION_ID
    )
    detail = request_json(detail_url)
    if not isinstance(detail, dict) or detail.get("type") != "Collection" or detail.get("id") != COLLECTION_ID:
        raise StacDiscoveryError("Collection details mismatch")
    if detail.get("title") != matching[0].get("title"):
        raise StacDiscoveryError("Collection title mismatch")
    if detail.get("license") != "CC-BY-4.0":
        raise StacDiscoveryError("Unexpected declared license: manual review required")
    items, item_pages = _read_pages(
        start_url=_resolve_same_origin(detail_url, _link(detail, "items")),
        base_url=CATALOG_URL, list_key="features",
        request_json=request_json, max_pages=MAX_ITEM_PAGES,
    )
    if not items or len(items) > MAX_ITEM_COUNT:
        raise StacDiscoveryError("Empty or excessive item inventory")
    ids = [row.get("id") for row in items]
    if any(not isinstance(item, str) or not item for item in ids):
        raise StacDiscoveryError("Invalid item ID")
    if len(ids) != len(set(ids)) or ids.count(ITEM_ID) != 1:
        raise StacDiscoveryError("Missing or duplicate current item")
    item = next(row for row in items if row["id"] == ITEM_ID)
    if item.get("collection") not in (None, COLLECTION_ID):
        raise StacDiscoveryError("Item collection mismatch")
    if not isinstance(item.get("properties"), dict):
        raise StacDiscoveryError("Item properties missing")
    assets = item.get("assets")
    if not isinstance(assets, dict) or set(assets) != {"data"}:
        raise StacDiscoveryError("Expected exactly one data asset")
    asset = assets["data"]
    if not isinstance(asset, dict) or asset.get("type") != "application/zip" or asset.get("roles") != ["data"]:
        raise StacDiscoveryError("Unexpected data asset type/role")
    href = asset.get("href")
    if safe_asset_host(href) != ALLOWED_HOST:
        raise StacDiscoveryError("Asset host not allowed")
    parsed = urlsplit(href)
    if parsed.scheme != "https" or parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise StacDiscoveryError("Unexpected asset URL format")
    size = asset.get("file:size")
    if type(size) is not int or not 0 < size <= MAX_PACKAGE_BYTES:
        raise StacDiscoveryError("Invalid or excessive declared package size")
    # No STAC checksum is present as of run #2. If provided later, require manual review.
    if asset.get("checksum:multihash") or asset.get("file:checksum"):
        raise StacDiscoveryError("Changed checksum metadata: manual review required")
    # Deterministic identity fingerprint, not byte integrity or provenance evidence.
    digest = hashlib.sha256((COLLECTION_ID + "/" + ITEM_ID).encode()).hexdigest()
    return href, {
        "status": "plan_only",
        "collection_id": COLLECTION_ID,
        "item_id": ITEM_ID,
        "item_identity_sha256": digest,
        "license_declared": detail["license"],
        "collection_pages": collection_pages,
        "item_pages": item_pages,
        "observed_item_count": len(items),
        "asset_key": "data",
        "asset_type": "application/zip",
        "asset_host": ALLOWED_HOST,
        "declared_bytes": size,
        "max_package_bytes": MAX_PACKAGE_BYTES,
        "network_requests": "stac_metadata_only",
        "asset_requests": 0,
        "persistent_files": 0,
        "azure_writes": 0,
        "source_sha256_verified": False,
        "rike_geometry_verified": False,
        "land_geometry_verified": False,
        "commercial_rights_verified": False,
        "download_authorized": False,
    }


def build_plan(request_json):
    return _build_plan(request_json)[1]


def main():
    try:
        print(json.dumps(build_plan(make_requester()), sort_keys=True))
        return 0
    except HTTPError as exc:
        print("ERROR: STAC HTTP " + str(exc.code), file=sys.stderr)
    except (URLError, TimeoutError) as exc:
        print("ERROR: STAC transport error (" + type(exc).__name__ + ")", file=sys.stderr)
    except Exception as exc:
        # Never print raw hrefs, JSON bodies or other metadata from exception messages.
        print("ERROR: plan-only validation failed (" + type(exc).__name__ + ")", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
