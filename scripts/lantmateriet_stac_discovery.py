"""Read-only STAC discovery for Lantmäteriet municipal delivery inventory.

The caller supplies an authenticated JSON request function. This module does
not manage credentials, download assets, write storage, or publish data.
"""
from __future__ import annotations

from typing import Any, Callable
from urllib.parse import urljoin, urlsplit

JsonRequester = Callable[[str], dict[str, Any]]


class StacDiscoveryError(RuntimeError):
    """Raised when STAC discovery cannot prove a complete, safe inventory."""


def _origin(url: str) -> tuple[str, str, int | None]:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise StacDiscoveryError(f"Only absolute HTTPS URLs are allowed: {url!r}")
    return parts.scheme, parts.hostname.lower(), parts.port


def _resolve_same_origin(base_url: str, href: str) -> str:
    if not isinstance(href, str) or not href.strip():
        raise StacDiscoveryError("STAC link href is missing")
    resolved = urljoin(base_url, href)
    if _origin(resolved) != _origin(base_url):
        raise StacDiscoveryError("Refusing to follow a STAC pagination/link URL on another origin")
    return resolved


def _link(document: dict[str, Any], rel: str) -> str:
    links = document.get("links")
    if not isinstance(links, list):
        raise StacDiscoveryError("STAC document has no valid links array")
    matches = [item for item in links if isinstance(item, dict) and item.get("rel") == rel]
    if len(matches) != 1:
        raise StacDiscoveryError(f"Expected exactly one STAC link with rel={rel!r}; found {len(matches)}")
    href = matches[0].get("href")
    if not isinstance(href, str) or not href:
        raise StacDiscoveryError(f"STAC link rel={rel!r} has no href")
    return href


def _read_pages(
    *,
    start_url: str,
    base_url: str,
    list_key: str,
    request_json: JsonRequester,
    max_pages: int,
) -> tuple[list[dict[str, Any]], int]:
    current = _resolve_same_origin(base_url, start_url)
    visited: set[str] = set()
    rows: list[dict[str, Any]] = []
    page_count = 0

    while current:
        if current in visited:
            raise StacDiscoveryError("STAC pagination loop detected")
        if page_count >= max_pages:
            raise StacDiscoveryError(f"STAC pagination exceeded max_pages={max_pages}")
        visited.add(current)
        document = request_json(current)
        if not isinstance(document, dict):
            raise StacDiscoveryError("STAC page response must be a JSON object")
        page_rows = document.get(list_key)
        if not isinstance(page_rows, list):
            raise StacDiscoveryError(f"STAC page is missing a {list_key!r} array")
        if any(not isinstance(row, dict) for row in page_rows):
            raise StacDiscoveryError(f"STAC {list_key} contains a non-object entry")
        rows.extend(page_rows)
        page_count += 1

        links = document.get("links", [])
        if not isinstance(links, list):
            raise StacDiscoveryError("STAC page links must be an array")
        next_links = [item for item in links if isinstance(item, dict) and item.get("rel") == "next"]
        if len(next_links) > 1:
            raise StacDiscoveryError("STAC page contains multiple next links")
        current = (
            _resolve_same_origin(current, next_links[0].get("href"))
            if next_links
            else ""
        )

    return rows, page_count


def discover_collection_inventory(
    *,
    catalog_url: str,
    collection_title: str,
    request_json: JsonRequester,
    max_pages: int = 1000,
    collection_id: str | None = None,
) -> dict[str, Any]:
    """Discover one exact-title collection and exhaust its item pagination.

    The result is a metadata inventory only. It deliberately does not infer
    municipality codes, select a ZIP asset, download files, or interpret
    STAC updated as a legal effective date.
    """
    if not isinstance(collection_title, str) or not collection_title.strip():
        raise ValueError("collection_title must be non-empty")
    if not isinstance(max_pages, int) or max_pages < 1:
        raise ValueError("max_pages must be a positive integer")
    base = _resolve_same_origin(catalog_url, catalog_url)
    catalog = request_json(base)
    if not isinstance(catalog, dict) or catalog.get("type") != "Catalog":
        raise StacDiscoveryError("STAC root is not a Catalog")

    collections_url = _resolve_same_origin(base, _link(catalog, "data"))
    collections, collection_pages = _read_pages(
        start_url=collections_url,
        base_url=base,
        list_key="collections",
        request_json=request_json,
        max_pages=max_pages,
    )
    if collection_id is not None:
        if not isinstance(collection_id, str) or not collection_id.strip():
            raise ValueError("collection_id must be a non-empty string when supplied")
        matches = [item for item in collections if item.get("id") == collection_id]
        identity = f"id {collection_id!r}"
    else:
        matches = [item for item in collections if item.get("title") == collection_title]
        identity = f"title {collection_title!r}"
    if len(matches) != 1:
        raise StacDiscoveryError(f"Expected exactly one collection with {identity}; found {len(matches)}")
    collection = matches[0]
    collection_id = collection.get("id")
    if not isinstance(collection_id, str) or not collection_id:
        raise StacDiscoveryError("Matched STAC collection has no id")

    items_url = _resolve_same_origin(base, _link(collection, "items"))
    items, item_pages = _read_pages(
        start_url=items_url,
        base_url=base,
        list_key="features",
        request_json=request_json,
        max_pages=max_pages,
    )
    seen_ids: set[str] = set()
    inventory_items: list[dict[str, Any]] = []
    for item in items:
        item_id = item.get("id")
        if not isinstance(item_id, str) or not item_id:
            raise StacDiscoveryError("STAC item has no id")
        if item_id in seen_ids:
            raise StacDiscoveryError(f"Duplicate STAC item id: {item_id}")
        seen_ids.add(item_id)
        item_collection = item.get("collection")
        if item_collection is not None and item_collection != collection_id:
            raise StacDiscoveryError(
                f"STAC item {item_id} declares collection {item_collection!r}, expected {collection_id!r}"
            )
        properties = item.get("properties")
        assets = item.get("assets")
        if not isinstance(properties, dict) or not isinstance(assets, dict) or not assets:
            raise StacDiscoveryError(f"STAC item {item_id} has invalid properties/assets")
        asset_rows = []
        for key, asset in sorted(assets.items()):
            if not isinstance(key, str) or not isinstance(asset, dict):
                raise StacDiscoveryError(f"STAC item {item_id} has invalid asset entry")
            href = asset.get("href")
            if not isinstance(href, str) or not href:
                raise StacDiscoveryError(f"STAC item {item_id} asset {key} has no href")
            asset_rows.append({
                "key": key,
                "href": href,
                "type": asset.get("type"),
                "title": asset.get("title"),
                "roles": asset.get("roles"),
                "file_size": asset.get("file:size"),
                "checksum": asset.get("checksum:multihash") or asset.get("file:checksum"),
            })
        inventory_items.append({
            "item_id": item_id,
            "collection_id": collection_id,
            "updated": properties.get("updated"),
            "assets": asset_rows,
        })

    if not inventory_items:
        raise StacDiscoveryError("Matched STAC collection returned no items; refusing an empty inventory")

    return {
        "status": "complete",
        "catalog_url": base,
        "collection_id": collection_id,
        "collection_title": collection_title,
        "collection_pages": collection_pages,
        "item_pages": item_pages,
        "item_count": len(inventory_items),
        "items": inventory_items,
        "interpretation": [
            "Inventory completeness means every STAC page reachable through the next-link chain was read.",
            "No municipality-code mapping or ZIP-asset selection is inferred.",
            "STAC updated is source metadata, not a legal effective date.",
            "This operation does not download assets or change stored/active versions.",
        ],
    }
