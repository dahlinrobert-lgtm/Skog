"""Linux-only bounded synthetic scaling probe; no cloud or real data."""
import json
import resource
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

from scripts.private_property_perf_probe import invoke, summarized, timing_ms
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import row, package, query
from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
from scripts.lantmateriet_national_release import NationalReleaseStore
from scripts.private_property_versioned_index import SyntheticIndexStore

SIZES = (100, 1000, 10000)

def peak_mib():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 3)

def run(n):
    if n not in SIZES:
        raise ValueError("bounded size required")
    fixture = VersionedIndexTests()
    fixture.setUp()
    try:
        root = Path(fixture.temp.name)
        municipal = MunicipalPublicationStore(root / "scaled-municipal")
        national = NationalReleaseStore(root / "scaled-national", municipal)
        packages = {}
        for code in ("2580", "2582"):
            packages[code] = package([
                row(code=code, fid=i+1, ref=f"SYNTHETIC-{code}-{i}", unit=i)
                for i in range(n)], code)
            municipal.publish(municipality_code=code, version_id="v1",
                run_id="scaled-"+code, source_sha256=packages[code]["archive_sha256"],
                schema_version=1, layer_count=7, total_layer_rows=n, validation_status="complete")
        release = national.publish(release_id="scaled-v1", inventory_envelope=fixture.envelope)
        store = SyntheticIndexStore(root / "scaled-index")
        start = time.perf_counter_ns()
        store.publish(version_id="v1", packages=packages, release=release,
                      inventory_envelope=fixture.envelope)
        publish_ms = timing_ms(start)
        del packages
        designation = dict(query(), enhet=n-1)
        start = time.perf_counter_ns()
        active = store.current()
        load_ms = timing_ms(start)
        assert active["catalog"]["source_row_count"] == 2*n
        del active
        samples = []
        for i in range(10):
            start = time.perf_counter_ns()
            result = invoke(store, designation)
            samples.append(timing_ms(start))
            assert result["status"] == "candidate" and result["candidate_count"] == 1
        assert invoke(store, dict(designation, kommunkod="9999"))["status"] == "blocked"
        assert invoke(store, dict(designation, enhet=n))["status"] == "no_match_in_synthetic_scope"
        with patch.object(SyntheticIndexStore, "search_current", side_effect=AssertionError("denied read")):
            assert invoke(store, designation, authorized=False)["status"] == "blocked"
        disk = sum(p.stat().st_size for p in store.root.rglob("*") if p.is_file())
        (store.root/"versions"/"v1"/"catalog.json").write_text("{}")
        assert invoke(store, designation)["reason"] == "index_integrity_unavailable"
        return {"synthetic": True, "rows": 2*n, "municipalities": 2,
                "publish_ms": round(publish_ms,3), "validated_load_ms": round(load_ms,3),
                "first_search_ms": round(samples[0],3), "warm": summarized(samples[1:]),
                "peak_process_rss_mib": peak_mib(), "disk_bytes": disk,
                "safety_checks": "passed", "customer_publication": False}
    finally:
        fixture.doCleanups()

if __name__ == "__main__":
    if len(sys.argv) == 2:
        print(json.dumps(run(int(sys.argv[1])), sort_keys=True))
    else:
        for size in SIZES:
            start = time.perf_counter_ns()
            subprocess.run([sys.executable, "-c", "from scripts.private_property_offline_api import private_search"], check=True, timeout=30)
            startup = timing_ms(start)
            result = subprocess.run([sys.executable, "-m", "scripts.private_property_scaled_perf", str(size)],
                                    check=True, capture_output=True, text=True, timeout=180)
            report = json.loads(result.stdout)
            report["fresh_process_import_ms"] = round(startup,3)
            print(json.dumps(report, sort_keys=True), flush=True)
