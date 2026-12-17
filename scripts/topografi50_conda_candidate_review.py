"""Read-only public metadata review of the single observed OpenBLAS candidate."""
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request
from urllib.parse import quote
from scripts.topografi50_conda_metadata_plan import plan

MANIFEST = Path(__file__).resolve().parents[1] / "docs/evidence/topografi50-conda-win64-metadata-run-50121319331.json"
MANIFEST_SHA = "13bed1f10dc959405535895ae5f7aacb4b0f4e1578640bd2462c46d04b609d8a"
REGISTRY = "https://api.anaconda.org/release/conda-forge/"
OSV = "https://api.osv.dev/v1/querybatch"
PYPI_NAMES = ("numpy", "packaging", "pip", "setuptools", "shapely", "wheel")
LIMIT = 4 * 1024**2
SAFE_LICENSE = re.compile(r"[A-Za-z0-9 ._:()+/,-]{1,256}\Z")
SAFE_ID = re.compile(r"[A-Za-z0-9_.-]{1,128}\Z")


def load_candidate():
    raw = MANIFEST.read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise ValueError("manifest_digest_mismatch")
    candidate = json.loads(raw)
    rows = candidate["packages"]
    if plan({"success": True, "dry_run": True,
             "actions": {"LINK": rows, "FETCH": rows}}, openblas=True) != candidate:
        raise ValueError("manifest_contract_mismatch")
    if len(rows) != 28 or candidate["planned_package_bytes"] != 49737312:
        raise ValueError("manifest_scope_mismatch")
    return rows


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("redirect_denied")


def fetch_json(url, payload=None):
    if url != OSV and not re.fullmatch(
            r"https://api\.anaconda\.org/release/conda-forge/[A-Za-z0-9_.+-]+/[A-Za-z0-9_.+%-]+", url):
        raise ValueError("endpoint_denied")
    request = urllib.request.Request(url, data=payload,
        headers={"Accept": "application/json", "Content-Type": "application/json",
                 "User-Agent": "Skogssikt-metadata-review/1"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=10) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("http_denied")
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("response_limit")
    return json.loads(data)


def registry_record(row, release):
    if not isinstance(release, dict) or not isinstance(release.get("distributions"), list):
        raise ValueError("release_shape")
    basename = row["subdir"] + "/" + row["url"].rsplit("/", 1)[-1]
    matches = [d for d in release["distributions"] if isinstance(d, dict) and d.get("basename") == basename]
    if len(matches) != 1:
        raise ValueError("registry_record_missing_or_duplicate")
    d = matches[0]
    attrs = d.get("attrs", {})
    if not isinstance(attrs, dict):
        raise ValueError("registry_attrs_shape")
    # Require exact top-level archive identity; tolerate a redundant attr only if consistent.
    if d.get("sha256") != row["sha256"] or type(d.get("size")) is not int or d["size"] != row["size"]:
        raise ValueError("registry_identity_mismatch")
    for key, expected in (("sha256", row["sha256"]), ("size", row["size"]),
                          ("build", row["build"]), ("subdir", row["subdir"])):
        if key in attrs and attrs[key] != expected:
            raise ValueError("registry_attribute_mismatch")
    labels = d.get("labels")
    main_label = isinstance(labels, list) and "main" in labels
    dep = attrs.get("depends")
    if isinstance(dep, list) and all(isinstance(s, str) for s in dep):
        dependency_status = "equal" if sorted(dep) == sorted(row["depends"]) else "different"
    else:
        dependency_status = "unavailable"
    license_value = attrs.get("license", d.get("license"))
    license_value = license_value if isinstance(license_value, str) and SAFE_LICENSE.fullmatch(license_value) else None
    return {"name": row["name"], "registry_identity_match": True, "main_label_observed": main_label,
            "dependency_metadata": dependency_status, "registry_license_declared": license_value}


def osv_queries(rows):
    by_name = {r["name"]: r for r in rows}
    return [{"package": {"ecosystem": "PyPI", "name": name}, "version": by_name[name]["version"]}
            for name in PYPI_NAMES]


def osv_results(queries, response):
    if not isinstance(response, dict) or not isinstance(response.get("results"), list):
        raise ValueError("osv_shape")
    results = response["results"]
    if len(results) != len(queries):
        raise ValueError("osv_count")
    output = []
    for query, item in zip(queries, results):
        if not isinstance(item, dict) or item.get("next_page_token") or set(item) - {"vulns", "next_page_token"}:
            raise ValueError("osv_incomplete")
        vulns = item.get("vulns", [])
        if not isinstance(vulns, list) or len(vulns) > 256:
            raise ValueError("osv_vulns_shape")
        ids = []
        for vuln in vulns:
            ident = vuln.get("id") if isinstance(vuln, dict) else None
            if not isinstance(ident, str) or not SAFE_ID.fullmatch(ident):
                raise ValueError("osv_id_shape")
            ids.append(ident)
        output.append({"name": query["package"]["name"], "version": query["version"],
                       "ecosystem": "PyPI", "ids": sorted(set(ids))})
    return output


def review(rows, fetch=fetch_json):
    registry = []
    for row in rows:
        try:
            url = REGISTRY + quote(row["name"], safe="") + "/" + quote(row["version"], safe="")
            registry.append(registry_record(row, fetch(url)))
        except Exception:
            registry.append({"name": row["name"], "registry_identity_match": False,
                             "status": "registry_check_incomplete"})
    queries = osv_queries(rows)
    try:
        osv = osv_results(queries, fetch(OSV, json.dumps({"queries": queries}).encode()))
        osv_complete = True
    except Exception:
        osv = []
        osv_complete = False
    matched = sum(r["registry_identity_match"] for r in registry)
    return {"status": "metadata_review_observed", "manifest_sha256": MANIFEST_SHA,
            "registry_records": registry, "registry_identity_matches": matched,
            "registry_identity_complete": matched == len(rows),
            "pypi_osv_results": osv, "pypi_osv_complete": osv_complete,
            "conda_native_advisories_cleared": False, "bootstrap_cleared": False,
            "license_review_complete": False, "package_bytes_verified": False,
            "installed": False, "security_cleared": False, "accepted_reference": False}


def main():
    if sys.argv[1:] != ["--confirm-public-metadata-review"]:
        return 2
    try:
        result = review(load_candidate())
        print(json.dumps(result, sort_keys=True))
        return 0 if result["registry_identity_complete"] and result["pypi_osv_complete"] else 2
    except Exception:
        print('{"status":"failed_closed","security_cleared":false}')
        return 2


if __name__ == "__main__":
    sys.exit(main())
