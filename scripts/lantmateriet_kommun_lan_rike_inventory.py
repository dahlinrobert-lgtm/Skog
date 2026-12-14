"""Bounded read-only STAC metadata audit for Kommun, län och rike.

Collection and item metadata only. Never fetches asset hrefs or publishes data.
"""
from __future__ import annotations

import collections
import hashlib
import re
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin

from scripts.lantmateriet_stac_item_inventory import (
    CATALOG_URL, make_requester, origin, safe_asset_host,
)
from scripts.lantmateriet_stac_discovery import (
    StacDiscoveryError, _link, _read_pages, _resolve_same_origin,
)

COLLECTION_ID = "kommun-lan-rike"
MAX_COLLECTION_PAGES = 20
MAX_ITEM_PAGES = 50
MAX_ITEMS = 5000
MAX_ASSETS = 10000


def audit(request_json, *, describe=False):
    catalog = request_json(CATALOG_URL)
    if catalog.get("type") != "Catalog":
        raise StacDiscoveryError("STAC root must be a Catalog")
    collections_url = _resolve_same_origin(CATALOG_URL, _link(catalog, "data"))
    collection_rows, collection_pages = _read_pages(
        start_url=collections_url, base_url=CATALOG_URL,
        list_key="collections", request_json=request_json,
        max_pages=MAX_COLLECTION_PAGES,
    )
    matches = [c for c in collection_rows if c.get("id") == COLLECTION_ID]
    if len(matches) != 1:
        raise StacDiscoveryError("Expected exactly one kommun-lan-rike collection")
    candidate = matches[0]
    detail_url = _resolve_same_origin(
        CATALOG_URL, CATALOG_URL.rstrip("/") + "/collections/" + COLLECTION_ID
    )
    detail = request_json(detail_url)
    if detail.get("type") != "Collection" or detail.get("id") != COLLECTION_ID:
        raise StacDiscoveryError("Collection endpoint identity mismatch")
    if candidate.get("title") != detail.get("title"):
        raise StacDiscoveryError("Collection title mismatch")
    license_id = detail.get("license")
    if not isinstance(license_id, str) or not license_id.strip():
        raise StacDiscoveryError("Collection license missing")
    items_url = _resolve_same_origin(detail_url, _link(detail, "items"))
    items, item_pages = _read_pages(
        start_url=items_url, base_url=CATALOG_URL,
        list_key="features", request_json=request_json,
        max_pages=MAX_ITEM_PAGES,
    )
    if not items or len(items) > MAX_ITEMS:
        raise StacDiscoveryError("Empty or excessive item inventory")
    descriptions = []
    seen = set()
    asset_count = 0
    asset_types = collections.Counter()
    asset_roles = collections.Counter()
    asset_hosts = set()
    missing_size = 0
    missing_checksum = 0
    for item in items:
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id or item_id in seen:
            raise StacDiscoveryError("Missing or duplicate item ID")
        seen.add(item_id)
        if item.get("collection") not in (None, COLLECTION_ID):
            raise StacDiscoveryError("Item collection mismatch")
        if not isinstance(item.get("properties"), dict):
            raise StacDiscoveryError("Item properties missing")
        assets = item.get("assets")
        if not isinstance(assets, dict) or not assets:
            raise StacDiscoveryError("Missing asset metadata")
        for key, asset in assets.items():
            if not isinstance(key, str) or not key or not isinstance(asset, dict):
                raise StacDiscoveryError("Invalid asset entry")
            host = safe_asset_host(asset.get("href"))
            if host is None:
                raise StacDiscoveryError("Asset href is not safe HTTPS")
            asset_hosts.add(host)
            typ = asset.get("type")
            asset_types[str(typ)[:120] if typ is not None else "unspecified"] += 1
            roles = asset.get("roles")
            if roles is None:
                asset_roles["unspecified"] += 1
            elif not isinstance(roles, list) or not all(isinstance(r, str) for r in roles):
                raise StacDiscoveryError("Invalid asset roles")
            else:
                asset_roles.update(roles)
            size = asset.get("file:size")
            if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
                missing_size += 1
            if not (asset.get("checksum:multihash") or asset.get("file:checksum")):
                missing_checksum += 1
            if describe:
                # Only short, plain metadata labels; never URLs or raw bodies.
                def label(value):
                    if isinstance(value, str) and re.fullmatch(r"[\w .(),+–-]{1,160}", value):
                        return value
                    return None
                descriptions.append({
                    "item_id": label(item_id),
                    "item_id_sha256": hashlib.sha256(item_id.encode()).hexdigest(),
                    "item_title": label(item["properties"].get("title")),
                    "asset_key": label(key),
                    "asset_title": label(asset.get("title")),
                    "datetime": label(item["properties"].get("datetime")),
                    "updated": label(item["properties"].get("updated")),
                    "property_keys": sorted(k for k in item["properties"] if label(k)),
                    "declared_bytes": size if type(size) is int and size > 0 else None,
                })
            asset_count += 1
            if asset_count > MAX_ASSETS:
                raise StacDiscoveryError("Asset limit exceeded")
    # Output aggregates only, with no item ids, coordinates, hrefs or raw bodies.
    return {
        **({"item_descriptions": descriptions, "national_rike_asset_selected": False} if describe else {}),
        "collection_id": COLLECTION_ID,
        "collection_title": detail["title"][:200],
        "license_declared": license_id[:100],
        "description_present": isinstance(detail.get("description"), str),
        "spatial_extent_present": isinstance(detail.get("extent"), dict)
            and isinstance(detail["extent"].get("spatial"), dict),
        "temporal_extent_present": isinstance(detail.get("extent"), dict)
            and isinstance(detail["extent"].get("temporal"), dict),
        "collection_pages": collection_pages, "item_pages": item_pages,
        "item_count": len(items), "asset_count": asset_count,
        "asset_types": dict(sorted(asset_types.items())),
        "asset_roles": dict(sorted(asset_roles.items())),
        "asset_hosts": sorted(asset_hosts),
        "assets_missing_size": missing_size,
        "assets_missing_checksum": missing_checksum,
        "item_inventory_status": "complete_reachable_pages",
        "administrative_geometry_verified": False,
        "land_boundary_verified": False,
        "product_rights_verified": False,
        "asset_downloads": 0, "azure_writes": 0,
    }


def main():
    try:
        result = audit(make_requester(), describe=True)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        print("STATUS=complete_read_only_kommun_lan_rike_metadata")
        return 0
    except HTTPError as exc:
        print(f"ERROR: HTTP {exc.code}", file=sys.stderr)
    except (URLError, TimeoutError) as exc:
        print(f"ERROR: Network failure ({type(exc).__name__})", file=sys.stderr)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
