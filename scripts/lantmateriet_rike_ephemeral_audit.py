"""Explicitly authorized, single-package ephemeral administrative ZIP audit."""
import argparse
import json
import tempfile
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from scripts.lantmateriet_rike_current_plan import _build_plan, MAX_PACKAGE_BYTES
from scripts.lantmateriet_stac_item_inventory import make_requester
from scripts.validate_lantmateriet_rike_zip import inspect_archive

EXPECTED_BYTES = 6005729

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Asset redirect refused")

def audit(request_json, *, authorized=False, opener=None, validator=inspect_archive):
    if authorized is not True:
        raise ValueError("Explicit authorization required")
    href, plan = _build_plan(request_json)
    size = plan["declared_bytes"]
    if size != EXPECTED_BYTES or size > MAX_PACKAGE_BYTES:
        raise ValueError("Current package size changed; review required")
    if opener is None:
        opener = build_opener(ProxyHandler({}), NoRedirect())
    request = Request(href, headers={"Accept":"application/zip,application/octet-stream",
                                    "Accept-Encoding":"identity"}, method="GET")
    with tempfile.TemporaryDirectory(prefix="skog-rike-live-") as tmp:
        path = Path(tmp) / "current.zip"
        with opener.open(request, timeout=30) as response:
            if response.status != 200 or response.geturl() != href:
                raise ValueError("Unexpected response")
            if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("Unexpected content encoding")
            length = response.headers.get("Content-Length")
            if length is not None and length != str(size):
                raise ValueError("Content length mismatch")
            count = 0
            with path.open("xb") as target:
                while True:
                    chunk = response.read(min(65536, size-count+1))
                    if not chunk:
                        break
                    count += len(chunk)
                    if count > size:
                        raise ValueError("Asset exceeds approved size")
                    target.write(chunk)
            if count != size:
                raise ValueError("Incomplete asset")
        result = validator(path, expected_bytes=size)
        if result.get("status") != "complete_offline_schema_inventory":
            raise ValueError("Schema audit incomplete")
    return {"status":"complete_ephemeral_audit", "collection_id":plan["collection_id"],
            "item_id":plan["item_id"], "license_declared":plan["license_declared"],
            "asset_downloads":1, "persistent_files":0, "azure_writes":0,
            "commercial_rights_verified":False, "validation":result}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-authorized-download", action="store_true")
    args = parser.parse_args()
    if not args.confirm_authorized_download:
        parser.error("Explicit authorization required")
    try:
        print(json.dumps(audit(make_requester(), authorized=True), sort_keys=True))
        return 0
    except Exception as exc:
        print("ERROR: ephemeral audit failed (" + type(exc).__name__ + ")")
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
