"""Authenticated, read-only STAC item and asset-metadata inventory."""
from __future__ import annotations
import argparse, base64, json, os, sys
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener
from pathlib import Path
from scripts.lantmateriet_stac_coverage_audit import audit_inventory_coverage, load_expected_municipality_codes
from scripts.lantmateriet_bounded_readonly_download import build_download_plan
from scripts.lantmateriet_stac_discovery import discover_collection_inventory

CATALOG_URL = "https://api.lantmateriet.se/stac-vektor/v1"
COLLECTION_ID = "fastighetsindelning"
COLLECTION_TITLE = "Fastighetsindelning"
MAX_RESPONSE_BYTES = 5 * 1024 * 1024

def origin(url):
    p=urlsplit(url)
    if p.scheme != "https" or not p.hostname: raise RuntimeError("Only absolute HTTPS URLs are allowed")
    return p.scheme,p.hostname.lower(),p.port

class SameOriginRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        resolved=urljoin(req.full_url,newurl)
        if origin(resolved)!=origin(req.full_url): raise RuntimeError("Refusing cross-origin HTTP redirect")
        return super().redirect_request(req,fp,code,msg,headers,resolved)

def make_requester():
    username=os.environ.get("LANTMATERIET_USERNAME","")
    password=os.environ.get("LANTMATERIET_PASSWORD","")
    if not username or not password: raise RuntimeError("Required GitHub Actions secrets are missing or empty")
    token=base64.b64encode(f"{username}:{password}".encode()).decode("ascii")
    opener=build_opener(SameOriginRedirectHandler(),HTTPSHandler())
    def request_json(url):
        if origin(url)!=origin(CATALOG_URL): raise RuntimeError("Refusing request outside configured STAC origin")
        req=Request(url,headers={"Accept":"application/json","User-Agent":"Skogskoll-Lantmateriet-STAC-item-inventory/1.0","Authorization":f"Basic {token}"},method="GET")
        with opener.open(req,timeout=30) as response:
            if response.status!=200: raise RuntimeError(f"Unexpected HTTP status: {response.status}")
            if "json" not in response.headers.get("Content-Type","").lower(): raise RuntimeError("STAC endpoint did not return JSON")
            payload=response.read(MAX_RESPONSE_BYTES+1)
            if len(payload)>MAX_RESPONSE_BYTES: raise RuntimeError("STAC metadata response exceeded 5 MiB")
        value=json.loads(payload)
        if not isinstance(value,dict): raise RuntimeError("STAC response must be a JSON object")
        return value
    return request_json


def safe_asset_host(href):
    """Return only a validated HTTPS hostname; never expose the asset URL."""
    try:
        parts = urlsplit(href)
        if (
            parts.scheme != "https"
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.port not in (None, 443)
            or parts.fragment
        ):
            return None
        return parts.hostname.lower()
    except (TypeError, ValueError):
        return None

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plan-only-municipality-code",
        action="append",
        default=[],
        help="Also build a no-network plan for this municipality; repeat for up to two codes",
    )
    parser.add_argument(
        "--plan-allowed-host",
        action="append",
        default=[],
        help="Exact HTTPS host allowlist for the optional plan-only step",
    )
    args = parser.parse_args(argv)
    try:
        result=discover_collection_inventory(catalog_url=CATALOG_URL,collection_title=COLLECTION_TITLE,collection_id=COLLECTION_ID,request_json=make_requester())
        print(f"COLLECTION_ID={result['collection_id']}")
        print(f"COLLECTION_PAGES={result['collection_pages']}")
        print(f"ITEM_PAGES={result['item_pages']}")
        print(f"ITEM_COUNT={result['item_count']}")
        asset_hosts = sorted({
            host
            for item in result["items"]
            for asset in item["assets"]
            for host in [safe_asset_host(asset.get("href"))]
            if host
        })
        invalid_asset_host_count = sum(
            1
            for item in result["items"]
            for asset in item["assets"]
            if safe_asset_host(asset.get("href")) is None
        )
        print(f"ASSET_HTTPS_HOSTS={json.dumps(asset_hosts)}")
        print(f"ASSETS_WITHOUT_VALID_HTTPS_HOST={invalid_asset_host_count}")
        print("ITEM_INVENTORY_BEGIN")
        for item in result["items"]:
            assets=[
                {
                    "key":a.get("key"),
                    "type":a.get("type"),
                    "title":a.get("title"),
                    "roles":a.get("roles"),
                    "file_size":a.get("file_size"),
                    "checksum":a.get("checksum"),
                    "asset_host":safe_asset_host(a.get("href")),
                }
                for a in item["assets"]
            ]
            print(json.dumps({"item_id":item["item_id"],"collection_id":item["collection_id"],"updated":item["updated"],"assets":assets},ensure_ascii=False,sort_keys=True))
        print("ITEM_INVENTORY_END")
        reference_path = Path(__file__).resolve().parents[1] / "data-platform/reference/municipality_codes_scb_2026.csv"
        expected_codes = load_expected_municipality_codes(reference_path.read_text(encoding="utf-8"))
        coverage = audit_inventory_coverage(result["items"], expected_codes)
        print(f"EXPECTED_MUNICIPALITIES={coverage['expected_count']}")
        print(f"OBSERVED_ITEM_COUNT={coverage['observed_item_count']}")
        print(f"DISTINCT_VALID_CODES={coverage['distinct_valid_code_count']}")
        print(f"COVERAGE_EXACT={str(coverage['coverage_exact']).lower()}")
        print(f"DUPLICATE_CODES={json.dumps(coverage['duplicate_codes'])}")
        print(f"INVALID_ITEM_IDS={json.dumps(coverage['invalid_item_ids'])}")
        print(f"MISSING_CODES={json.dumps(coverage['missing_codes'])}")
        print(f"UNKNOWN_CODES={json.dumps(coverage['unknown_codes'])}")
        print(f"ASSET_COUNT={coverage['asset_count']}")
        print(f"KNOWN_ASSET_SIZE_BYTES={coverage['known_asset_size_bytes']}")
        print(f"ASSETS_MISSING_SIZE={coverage['assets_missing_size']}")
        print(f"ITEMS_WITHOUT_EXACTLY_ONE_DATA_ASSET={json.dumps(coverage['items_without_exactly_one_data_asset'])}")
        if args.plan_only_municipality_code:
            plan = build_download_plan(
                {
                    "status": "complete" if coverage["coverage_exact"] else "partial",
                    "item_count": result["item_count"],
                    "items": result["items"],
                },
                expected_codes=expected_codes,
                selected_codes=args.plan_only_municipality_code,
                allowed_hosts=set(args.plan_allowed_host),
            )
            safe_plan = [
                {key: value for key, value in item.items() if key != "asset_href"}
                for item in plan
            ]
            print("PLAN_ONLY_BEGIN")
            print(json.dumps({
                "status": "plan_only",
                "selected_count": len(plan),
                "planned_bytes": sum(item["expected_bytes"] for item in plan),
                "packages": safe_plan,
                "network_requests": 0,
                "persistent_files": 0,
                "azure_writes": 0,
            }, ensure_ascii=False, indent=2, sort_keys=True))
            print("PLAN_ONLY_END")
        print("ITEMS_READ=1")
        print("ASSET_DOWNLOADS=0")
        print("AZURE_WRITES=0")
        print("STATUS=complete_read_only_item_inventory")
        return 0
    except HTTPError as exc: print(f"ERROR: Lantmäteriet returned HTTP {exc.code}.",file=sys.stderr)
    except (URLError,TimeoutError) as exc: print(f"ERROR: Network/TLS request failed ({type(exc).__name__}).",file=sys.stderr)
    except Exception as exc: print(f"ERROR: {type(exc).__name__}: {exc}",file=sys.stderr)
    return 1

if __name__=="__main__": raise SystemExit(main())
