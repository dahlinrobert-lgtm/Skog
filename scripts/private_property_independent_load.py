"""Synthetic independent-reader burst load; no production traffic."""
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

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

LEVELS = (1, 2, 4, 8)

def reader(root, method, pin, n):
    store = SyntheticIndexStore(root)
    cases = [dict(query(), kommunkod=code, enhet=unit)
             for code in ("2580", "2582") for unit in (n-1,n)]
    expected = [search(store,q,pin=pin,authorized=True) for q in cases]
    if [r["status"] for r in expected] != ["candidate","no_match_in_synthetic_scope"]*2:
        raise AssertionError("unexpected baseline")
    workers = int(method)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        readers = []
        try:
            init_start = time.perf_counter_ns()
            for i in range(workers):
                reusable = ReusableSnapshot(store,pin)
                readers.append(reusable)
                if reusable.search(cases[i%4],authorized=True) != expected[i%4]:
                    raise AssertionError("warmup parity")
                if reusable.search(cases[0],authorized=False)["status"] != "blocked":
                    raise AssertionError("denial parity")
            init_ms = (time.perf_counter_ns()-init_start)/1e6
            if len({r._custody.name for r in readers}) != workers:
                raise AssertionError("shared custody")
            barrier = Barrier(workers+1, timeout=30)
            def task(i):
                reusable = readers[i%workers]
                q = cases[i%len(cases)]
                barrier.wait()
                start = time.perf_counter_ns()
                # Outer acquisition of the same RLock measures lock wait.
                # search reenters it; all original gates remain intact.
                with reusable._lock:
                    acquired = time.perf_counter_ns()
                    result = reusable.search(q,authorized=True)
                    end = time.perf_counter_ns()
                if result != expected[i%len(cases)]:
                    raise AssertionError("load parity")
                return [(acquired-start)/1e6,(end-acquired)/1e6,(end-start)/1e6]
            samples = []
            elapsed = 0
            for wave in range(2):
                futures = [pool.submit(task,i+wave*workers) for i in range(workers)]
                start = time.perf_counter_ns()
                barrier.wait()
                samples.extend(f.result(timeout=120) for f in futures)
                elapsed += (time.perf_counter_ns()-start)/1e9
            return {"workers":workers,"independent_readers":workers,"init_ms":init_ms,"requests":len(samples),
                    "requests_per_second":len(samples)/elapsed,
                    "lock_wait_ms":summarized([s[0] for s in samples]),
                    "service_ms":summarized([s[1] for s in samples]),
                    "response_ms":summarized([s[2] for s in samples]),
                    "peak_rss_mib":rss_mib(),"parity":True}
        finally:
            for reusable in readers:
                reusable.close()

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
        for workers in LEVELS:
            proc = subprocess.run([sys.executable,"-m","scripts.private_property_independent_load",
                str(store.root),str(workers),json.dumps(pin),str(n)],
                capture_output=True,text=True,check=True,timeout=240)
            reports.append(json.loads(proc.stdout))
        print(json.dumps({"rows":2*n,"reports":reports,
            "projection_ms":projection_ms,"freeze_ms":freeze_ms,
            "note":"Two synchronized bursts per level, one warm private reader per worker, full byte gates, per-reader lock wait measured via outer reentrant acquisition; not HTTP or steady-state load. Peak RSS includes reference checks; OS cache uncontrolled."},sort_keys=True))
    finally:
        fixture.doCleanups()

if __name__ == "__main__":
    if len(sys.argv)==1:
        parent(10000)
    elif len(sys.argv)==2 and int(sys.argv[1]) in SIZES:
        parent(int(sys.argv[1]))
    elif len(sys.argv)==5 and sys.argv[2] in tuple(map(str,LEVELS)) and int(sys.argv[4]) in SIZES:
        print(json.dumps(reader(Path(sys.argv[1]),sys.argv[2],tuple(json.loads(sys.argv[3])),int(sys.argv[4]))))
    else:
        raise SystemExit("invalid benchmark arguments")
