"""Explicitly authorized, single-package ephemeral administrative ZIP audit."""
import argparse
import base64
import os
import json
from urllib.error import HTTPError
import tempfile
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from urllib.parse import urlsplit
from scripts.lantmateriet_rike_current_plan import _build_plan, MAX_PACKAGE_BYTES, ALLOWED_HOST
from scripts.lantmateriet_stac_item_inventory import make_requester
from scripts.validate_lantmateriet_rike_zip import inspect_archive

EXPECTED_BYTES = 6005729
# Pin observed in successful authorized run #4; integrity reference, NOT provider attestation.
EXPECTED_SOURCE_SHA256 = "d20aef9375e2c0b06b982806051b21242ce19900d92f0f31bf81a85fbfebc610"

class AuditHTTPFailure(RuntimeError):
    """Sanitized failure: keep only audited stage and numeric HTTP status."""
    def __init__(self, stage, status_code):
        if stage not in ("stac_metadata", "asset_get"):
            raise ValueError("Invalid diagnostic stage")
        self.stage = stage
        self.status_code = status_code if type(status_code) is int and 100 <= status_code <= 599 else None
        super().__init__("Sanitized HTTP failure at " + stage)

def _open_asset(opener, request):
    try:
        return opener.open(request, timeout=30)
    except HTTPError as exc:
        # Never pass URL, headers, request or response body to a public job log.
        raise AuditHTTPFailure("asset_get", exc.code) from None

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Asset redirect refused")

def _asset_basic_header(username, password, *, confirmed, href):
    """Only for separately authorized reuse of the existing account on exact host."""
    if confirmed is not True:
        raise ValueError("Asset authentication was not approved")
    parsed = urlsplit(href)
    if (parsed.scheme != "https" or parsed.hostname != ALLOWED_HOST
            or parsed.port not in (None, 443) or parsed.username or parsed.password
            or parsed.fragment or parsed.query):
        raise ValueError("Asset authentication host policy failed")
    if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
        raise ValueError("Asset credentials are missing")
    if any(ord(c) < 33 or ord(c) > 126 for c in username) or ":" in username or any(ord(c) < 32 for c in password):
        raise ValueError("Asset credentials have invalid syntax")
    token = base64.b64encode((username + ":" + password).encode("utf-8")).decode("ascii")
    return "Basic " + token


def audit(request_json, *, authorized=False, asset_basic_confirmed=False,
          asset_username=None, asset_password=None, geometry_census_confirmed=False,
          topology_qa_confirmed=False, coverage_qa_confirmed=False,
          opener=None, validator=inspect_archive):
    if authorized is not True:
        raise ValueError("Explicit authorization required")
    if topology_qa_confirmed is True and geometry_census_confirmed is not True:
        raise ValueError("Topology QA requires separate structural census approval")
    if coverage_qa_confirmed is True and topology_qa_confirmed is not True:
        raise ValueError("Coverage QA requires separately approved topology QA")
    try:
        href, plan = _build_plan(request_json)
    except HTTPError as exc:
        raise AuditHTTPFailure("stac_metadata", exc.code) from None
    size = plan["declared_bytes"]
    if size != EXPECTED_BYTES or size > MAX_PACKAGE_BYTES:
        raise ValueError("Current package size changed; review required")
    if opener is None:
        opener = build_opener(ProxyHandler({}), NoRedirect())
    headers = {"Accept":"application/zip,application/octet-stream", "Accept-Encoding":"identity"}
    if asset_basic_confirmed:
        headers["Authorization"] = _asset_basic_header(
            asset_username, asset_password, confirmed=True, href=href
        )
    request = Request(href, headers=headers, method="GET")
    with tempfile.TemporaryDirectory(prefix="skog-rike-live-") as tmp:
        path = Path(tmp) / "current.zip"
        with _open_asset(opener, request) as response:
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
        if coverage_qa_confirmed is True:
            result = validator(path, expected_bytes=size, expected_sha256=EXPECTED_SOURCE_SHA256,
                               geometry_census=True, topology_qa=True, coverage_qa=True)
        elif topology_qa_confirmed is True:
            result = validator(path, expected_bytes=size, expected_sha256=EXPECTED_SOURCE_SHA256,
                               geometry_census=True, topology_qa=True)
        elif geometry_census_confirmed is True:
            result = validator(path, expected_bytes=size, expected_sha256=EXPECTED_SOURCE_SHA256, geometry_census=True)
        else:
            result = validator(path, expected_bytes=size, expected_sha256=EXPECTED_SOURCE_SHA256)
        if result.get("status") != "complete_offline_schema_inventory":
            raise ValueError("Schema audit incomplete")
        if result.get("source_zip_sha256") != EXPECTED_SOURCE_SHA256:
            raise ValueError("Current ZIP SHA256 differs from reviewed source; manual review required")
        if geometry_census_confirmed is True and result.get("geometry_census", {}).get("status") != "complete_header_census":
            raise ValueError("Structural census incomplete")
        if topology_qa_confirmed is True and result.get("topology_qa", {}).get("status") != "complete_topology_qa":
            raise ValueError("Topological review is incomplete")
        if coverage_qa_confirmed is True and result.get("coverage_qa", {}).get("status") != "complete_coverage_qa":
            raise ValueError("Inter-layer coverage review is incomplete")
    return {"status":"complete_ephemeral_audit", "collection_id":plan["collection_id"],
            "item_id":plan["item_id"], "license_declared":plan["license_declared"],
            "asset_downloads":1, "persistent_files":0, "azure_writes":0,
            "commercial_rights_verified":False, "validation":result}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-authorized-download", action="store_true")
    parser.add_argument("--confirm-asset-basic", action="store_true",
                        help="Separately permit existing account credentials to approved asset host")
    parser.add_argument("--confirm-geometry-census", action="store_true",
                        help="Separately approve aggregate Rike geometry-header census")
    parser.add_argument("--confirm-topology-qa", action="store_true",
                        help="Separately approve bounded GEOS topology audit without publishing geometry")
    parser.add_argument("--confirm-coverage-qa", action="store_true",
                        help="Separately approve bounded administrative union and coverage metrics")
    args = parser.parse_args()
    if not args.confirm_authorized_download:
        parser.error("Explicit authorization required")
    try:
        print(json.dumps(audit(
            make_requester(), authorized=True,
            asset_basic_confirmed=args.confirm_asset_basic,
            geometry_census_confirmed=args.confirm_geometry_census,
            topology_qa_confirmed=args.confirm_topology_qa,
            coverage_qa_confirmed=args.confirm_coverage_qa,
            asset_username=os.environ.get("LANTMATERIET_USERNAME"),
            asset_password=os.environ.get("LANTMATERIET_PASSWORD"),
        ), sort_keys=True))
        return 0
    except AuditHTTPFailure as exc:
        print(json.dumps({
            "status": "failed_closed",
            "stage": exc.stage,
            "http_status": exc.status_code,
            "source_sha256_verified": False,
            "customer_publication": False,
            "azure_writes": 0,
        }, sort_keys=True))
        return 2
    except Exception as exc:
        print("ERROR: ephemeral audit failed (" + type(exc).__name__ + ")")
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
