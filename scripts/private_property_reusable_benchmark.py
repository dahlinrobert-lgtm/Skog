"""Synthetic cold-instance versus reused snapshot comparison; OS cache uncontrolled."""
import json
import subprocess
import sys
import time
from pathlib import Path
from scripts.private_property_sqlite_selective_probe import create_projection, KEYS
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_reusable_snapshot_probe import ReusableSnapshot
from scripts.private_property_perf_probe import invoke, summarized
from scripts.private_property_serving_perf import rss_mib
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import query, row, package

SIZES = (10000, 25000, 50000, 100000)

def reader(root, method, pin, n):
    store = SyntheticIndexStore(root)
    cases = [dict(query(), enhet=n-1), dict(query(), enhet=n),
             dict(query(), kommunkod="9999")]
    before = rss_mib("VmRSS")
    timings, results = [], []
    reusable = None
    try:
        for q in cases * 3:
            start = time.perf_counter_ns()
            if method == "json":
                result = invoke(store,q)
            elif method == "sqlite":
                result = search(store,q,pin=pin,authorized=True)
            else:
                if reusable is None:
                    reusable = ReusableSnapshot(store,pin)
                result = reusable.search(q,authorized=True)
            timings.append((time.perf_counter_ns()-start)/1e6)
            results.append({k:result[k] for k in KEYS})
    finally:
        if reusable is not None:
            start = time.perf_counter_ns()
            reusable.close()
            cleanup_ms = (time.perf_counter_ns()-start)/1e6
        else:
            cleanup_ms = None
    return {"method":method,"start_rss_mib":before,"peak_rss_mib":rss_mib(),
            "first_ms":timings[0],"warm_ms":summarized(timings[1:]),
            "cleanup_ms":cleanup_ms,"individual_ms":timings,"all_search_ms":summarized(timings),
            "repeat_hit_ms":summarized(timings[3::3]),"results":results}

def parent(n):
    from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
    from scripts.lantmateriet_national_release import NationalReleaseStore
    from tests.test_private_property_versioned_index import VersionedIndexTests
    fixture = VersionedIndexTests()
    fixture.setUp()
    try:
        root = Path(fixture.temp.name)
        municipal = MunicipalPublicationStore(root/"bench-municipal")
        national = NationalReleaseStore(root/"bench-national",municipal)
        packages = {}
        for code in ("2580","2582"):
            pkg = package([row(code=code,fid=i+1,ref=f"SYNTHETIC-{code}-{i}",unit=i)
                           for i in range(n)],code)
            packages[code] = pkg
            municipal.publish(municipality_code=code,version_id="v1",run_id="bench-"+code,
                source_sha256=pkg["archive_sha256"],schema_version=1,layer_count=7,
                total_layer_rows=n,validation_status="complete")
        release = national.publish(release_id="bench-v1",inventory_envelope=fixture.envelope)
        store = SyntheticIndexStore(root/"index")
        store.publish(version_id="v1",packages=packages,release=release,inventory_envelope=fixture.envelope)
        start = time.perf_counter_ns()
        path = create_projection(store)
        projection_ms = (time.perf_counter_ns()-start)/1e6
        start = time.perf_counter_ns()
        pin = freeze(store)
        freeze_ms = (time.perf_counter_ns()-start)/1e6
        reports = []
        for method in ("json","sqlite","reusable","reusable","sqlite","json"):
            proc = subprocess.run([sys.executable,"-m","scripts.private_property_reusable_benchmark",
                str(store.root),method,json.dumps(pin),str(n)],capture_output=True,text=True,check=True,timeout=180)
            reports.append(json.loads(proc.stdout))
        expected = reports[0]["results"]
        if [x["status"] for x in expected[:3]] != ["candidate","no_match_in_synthetic_scope","blocked"]:
            raise AssertionError("unexpected baseline")
        for report in reports:
            if report.pop("results") != expected:
                raise AssertionError("result parity failed")
        print(json.dumps({"rows":2*n,"parity_cases_per_reader":9,"readers":reports,
            "catalog_bytes":(path.parent/"catalog.json").stat().st_size,
            "sqlite_bytes":path.stat().st_size,"customer_publication":False,
            "source_attested":False,"production_cache_enabled":False,"projection_ms":projection_ms,"freeze_ms":freeze_ms,
            "note":"Fresh processes; OS cache uncontrolled; first reusable query includes admission, warm queries retain all byte gates; builder timings separate, builder RSS excluded; core result parity only."},sort_keys=True))
    finally:
        fixture.doCleanups()

if __name__ == "__main__":
    if len(sys.argv)==1:
        parent(10000)
    elif len(sys.argv)==2 and int(sys.argv[1]) in SIZES:
        parent(int(sys.argv[1]))
    elif len(sys.argv)==5 and sys.argv[2] in ("json","sqlite","reusable") and int(sys.argv[4]) in SIZES:
        print(json.dumps(reader(Path(sys.argv[1]),sys.argv[2],tuple(json.loads(sys.argv[3])),int(sys.argv[4]))))
    else:
        raise SystemExit("invalid benchmark arguments")
