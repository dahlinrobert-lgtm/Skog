"""Read-only authenticated smoke test for the Lantmäteriet STAC catalog.

Reads only the catalog root and paginated collection metadata. It never
requests items/assets, follows download links, or writes to external systems.
Credentials are read from environment variables and are never printed.
"""
from __future__ import annotations

import base64
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import (
    HTTPRedirectHandler,
    HTTPSHandler,
    Request,
    build_opener,
)

CATALOG_URL = "https://api.lantmateriet.se/stac-vektor/v1"
COLLECTION_TITLE = "Fastighetsindelning Nedladdning, vektor"
MAX_PAGES = 100


def origin(url: str) -> tuple[str, str, int | None]:
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise RuntimeError("Only absolute HTTPS URLs are allowed")
    return parts.scheme, parts.hostname.lower(), parts.port


class SameOriginRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved = urljoin(req.full_url, newurl)
        if origin(resolved) != origin(req.full_url):
            raise RuntimeError("Refusing cross-origin HTTP redirect")
        return super().redirect_request(req, fp, code, msg, headers, resolved)



def collection_inventory_rows(collections: list[dict], limit: int = 100) -> list[dict[str, str | None]]:
    """Return a bounded summary of collection identity fields only.

    Links, descriptions, licenses, and all item/asset metadata are excluded.
    """
    if limit < 1:
        raise ValueError("limit must be positive")

    def safe_text(value: object) -> str | None:
        return value[:200] if isinstance(value, str) else None

    return [
        {"id": safe_text(item.get("id")), "title": safe_text(item.get("title"))}
        for item in collections[:limit]
    ]

def main() -> int:
    username = os.environ.get("LANTMATERIET_USERNAME", "")
    password = os.environ.get("LANTMATERIET_PASSWORD", "")
    if not username or not password:
        print("ERROR: Required GitHub Actions secrets are missing or empty.", file=sys.stderr)
        return 2

    basic_token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    opener = build_opener(SameOriginRedirectHandler(), HTTPSHandler())

    def get_json(url: str) -> dict:
        if origin(url) != origin(CATALOG_URL):
            raise RuntimeError("Refusing request outside the configured STAC origin")
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "Skogskoll-Lantmateriet-STAC-readonly/1.0",
                "Authorization": f"Basic {basic_token}",
            },
            method="GET",
        )
        with opener.open(request, timeout=30) as response:
            if response.status != 200:
                raise RuntimeError(f"Unexpected HTTP status: {response.status}")
            content_type = response.headers.get("Content-Type", "")
            if "json" not in content_type.lower():
                raise RuntimeError("STAC endpoint did not return a JSON content type")
            payload = response.read(5 * 1024 * 1024 + 1)
            if len(payload) > 5 * 1024 * 1024:
                raise RuntimeError("STAC metadata response exceeded 5 MiB safety limit")
        value = json.loads(payload)
        if not isinstance(value, dict):
            raise RuntimeError("STAC response must be a JSON object")
        return value

    try:
        catalog = get_json(CATALOG_URL)
        if catalog.get("type") != "Catalog":
            raise RuntimeError("STAC root response is not a Catalog")
        data_links = [
            link for link in catalog.get("links", [])
            if isinstance(link, dict) and link.get("rel") == "data"
        ]
        if len(data_links) != 1 or not data_links[0].get("href"):
            raise RuntimeError("Expected exactly one catalog data link")
        current = urljoin(CATALOG_URL, data_links[0]["href"])
        if origin(current) != origin(CATALOG_URL):
            raise RuntimeError("Collection link points outside the STAC origin")

        visited: set[str] = set()
        collections: list[dict] = []
        pages = 0
        while current:
            if current in visited:
                raise RuntimeError("Collection pagination loop detected")
            if pages >= MAX_PAGES:
                raise RuntimeError(f"Collection pagination exceeded {MAX_PAGES} pages")
            visited.add(current)
            page = get_json(current)
            rows = page.get("collections")
            if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                raise RuntimeError("Collection page has an invalid collections array")
            collections.extend(rows)
            pages += 1
            next_links = [
                link for link in page.get("links", [])
                if isinstance(link, dict) and link.get("rel") == "next"
            ]
            if len(next_links) > 1:
                raise RuntimeError("Collection page contains multiple next links")
            current = urljoin(current, next_links[0]["href"]) if next_links else ""
            if current and origin(current) != origin(CATALOG_URL):
                raise RuntimeError("Pagination link points outside the STAC origin")

        matches = [item for item in collections if item.get("title") == COLLECTION_TITLE]
        if len(matches) != 1:
            print(f"COLLECTION_PAGES={pages}")
            print(f"COLLECTION_COUNT={len(collections)}")
            print("COLLECTION_INVENTORY_BEGIN")
            for row in collection_inventory_rows(collections):
                print(json.dumps(row, ensure_ascii=False, sort_keys=True))
            if len(collections) > 100:
                print(f"COLLECTION_INVENTORY_TRUNCATED={len(collections) - 100}")
            print("COLLECTION_INVENTORY_END")
            raise RuntimeError(
                f"Expected exactly one collection titled {COLLECTION_TITLE!r}; found {len(matches)}"
            )
        collection_id = matches[0].get("id")
        if not isinstance(collection_id, str) or not collection_id:
            raise RuntimeError("Matched collection has no valid id")

        print("STATUS=success")
        print("BASIC_AUTH_STAC_READ=success")
        print(f"COLLECTION_PAGES={pages}")
        print(f"COLLECTION_COUNT={len(collections)}")
        print(f"TARGET_COLLECTION_ID={collection_id}")
        print(f"TARGET_COLLECTION_TITLE={COLLECTION_TITLE}")
        print("READ_SCOPE=catalog_root_and_collection_metadata_only")
        print("ASSET_DOWNLOADS=0")
        print("AZURE_WRITES=0")
        return 0
    except HTTPError as exc:
        # Do not print response bodies or request headers; they may contain sensitive data.
        print(f"ERROR: Lantmäteriet returned HTTP {exc.code}.", file=sys.stderr)
    except (URLError, TimeoutError) as exc:
        print(f"ERROR: Network/TLS request failed ({type(exc).__name__}).", file=sys.stderr)
    except (RuntimeError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
    except Exception as exc:  # Fail closed without dumping request/session internals.
        print(f"ERROR: Unexpected failure ({type(exc).__name__}).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
