"""Synthetic only: measure reader process RSS separately from index construction.

Parent builds a complete synthetic offline index in a temp dir. Each reader
subprocess starts fresh and performs validated reads through the existing API.
No Azure, network, real property information, or serving authorization claims.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

from scripts.private_property_perf_probe import invoke, summarized
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import query

SIZES = (100, 1000, 10000, 25000, 50000, 100000)
SAMPLES = 9


def rss_mib(field="VmHWM"):
    # /proc/self/status describes this Linux process's current mm, rather
    # than getrusage's potentially inherited pre-exec high-water mark.
    if field not in ("VmRSS", "VmHWM"):
        raise ValueError("unsupported memory field")
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith(field + ":"):
            parts = line.split()
            if len(parts) != 3 or parts[2] != "kB":
                raise ValueError("unexpected proc memory unit")
            return round(int(parts[1]) / 1024, 3)
    raise RuntimeError("missing proc memory field")


def phase_profile(store, designation):
    """Observe actual call boundaries without replacing validation semantics."""
    from contextlib import ExitStack
    from scripts import private_property_versioned_index as index

    phases = []
    original_read = Path.read_bytes
    original_load = json.loads
    original_digest = index._digest
    original_validate = SyntheticIndexStore._validate_bound
    original_lookup = index.lookup_catalog
    catalog_path = store.root / "versions" / "v1" / "catalog.json"
    catalog_size = catalog_path.stat().st_size

    def measured(name, fn, *args, **kwargs):
        before = rss_mib("VmRSS")
        peak_before = rss_mib()
        start = time.perf_counter_ns()
        result = fn(*args, **kwargs)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        phases.append({"phase": name, "elapsed_ms": round(elapsed, 3),
                       "rss_before_mib": before, "rss_after_mib": rss_mib("VmRSS"),
                       "hwm_before_mib": peak_before, "hwm_after_mib": rss_mib()})
        return result

    def read(path):
        if path == catalog_path:
            return measured("catalog_read", original_read, path)
        return original_read(path)

    def digest(raw):
        if len(raw) == catalog_size:
            return measured("catalog_sha256", original_digest, raw)
        return original_digest(raw)

    def loads(raw, *args, **kwargs):
        if isinstance(raw, bytes) and len(raw) == catalog_size:
            return measured("catalog_json_decode", original_load, raw, *args, **kwargs)
        return original_load(raw, *args, **kwargs)

    with ExitStack() as stack:
        stack.enter_context(patch.object(Path, "read_bytes", read))
        stack.enter_context(patch.object(index, "_digest", digest))
        stack.enter_context(patch.object(json, "loads", loads))
        stack.enter_context(patch.object(SyntheticIndexStore, "_validate_bound",
            staticmethod(lambda *a, **kw: measured("bound_validation", original_validate, *a, **kw))))
        stack.enter_context(patch.object(index, "lookup_catalog",
            lambda *a, **kw: measured("lookup", original_lookup, *a, **kw)))
        result = invoke(store, designation)
    expected = ["catalog_read", "catalog_sha256", "catalog_json_decode", "bound_validation", "lookup"]
    if [p["phase"] for p in phases] != expected:
        raise AssertionError("unexpected phase sequence")
    return result, phases


def reader(root: Path, n: int):
    store = SyntheticIndexStore(root)
    designation = dict(query(), enhet=n - 1)
    before = rss_mib("VmRSS")
    before_peak = rss_mib()
    start = time.perf_counter_ns()
    first, phases = phase_profile(store, designation)
    first_ms = (time.perf_counter_ns() - start) / 1e6
    if first.get("status") != "candidate" or first.get("candidate_count") != 1:
        raise AssertionError("reader candidate mismatch")
    after = rss_mib("VmRSS")
    after_peak = rss_mib()
    times = []
    for _ in range(SAMPLES):
        start = time.perf_counter_ns()
        response = invoke(store, designation)
        times.append((time.perf_counter_ns() - start) / 1e6)
        if response.get("status") != "candidate" or response.get("candidate_count") != 1:
            raise AssertionError("warm reader candidate mismatch")
    if invoke(store, dict(designation, enhet=n)).get("status") != "no_match_in_synthetic_scope":
        raise AssertionError("negative match mismatch")
    if invoke(store, dict(designation, kommunkod="9999")).get("status") != "blocked":
        raise AssertionError("unknown municipality not blocked")
    with patch.object(SyntheticIndexStore, "search_current", side_effect=AssertionError("unauthorized read")):
        if invoke(store, designation, authorized=False).get("status") != "blocked":
            raise AssertionError("unauthorized request was not blocked")
    # Simulate corrupt catalog bytes without modifying any file.
    # The real checksum validation must still fail closed.
    catalog = root / "versions" / "v1" / "catalog.json"
    original_read = Path.read_bytes
    def corrupt_read(path):
        return b"{}" if path == catalog else original_read(path)
    with patch.object(Path, "read_bytes", corrupt_read):
        corrupt = invoke(store, designation)
    if corrupt.get("status") != "blocked" or corrupt.get("reason") != "index_integrity_unavailable":
        raise AssertionError("integrity check was bypassed")
    return {
        "status": "complete_synthetic_only",
        "source_row_count": n * 2,
        "municipalities": 2,
        "reader_start_rss_mib": before,
        "reader_start_hwm_mib": before_peak,
        "reader_after_first_hwm_mib": after_peak,
        "memory_source": "linux_proc_self_status",
        "reader_after_first_rss_mib": after,
        "reader_peak_rss_mib": rss_mib(),
        "reader_first_ms": round(first_ms, 3),
        "first_search_phases": phases,
        "first_search_instrumented": True,
        "reader_warm": summarized(times),
        "denial_and_integrity_tests": "passed",
        "customer_publication": False,
        "cache_enabled": False,
        "note": "VmRSS is current resident memory; VmHWM is peak resident memory since exec. Includes imports, excludes parent fixture build.",
    }


def parent():
    # Use existing fixture publication workflow without altering its semantics.
    from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
    from scripts.lantmateriet_national_release import NationalReleaseStore
    from tests.test_private_property_versioned_index import VersionedIndexTests
    from tests.test_private_property_reference_catalog import row, package

    for n in SIZES:
        fixture = VersionedIndexTests()
        fixture.setUp()
        try:
            root = Path(fixture.temp.name)
            municipal = MunicipalPublicationStore(root / "reader-municipal")
            national = NationalReleaseStore(root / "reader-national", municipal)
            packages = {}
            for code in ("2580", "2582"):
                pkg = package([
                    row(code=code, fid=i + 1, ref=f"SYNTHETIC-{code}-{i}", unit=i)
                    for i in range(n)], code)
                packages[code] = pkg
                municipal.publish(municipality_code=code, version_id="v1",
                    run_id="reader-" + code, source_sha256=pkg["archive_sha256"],
                    schema_version=1, layer_count=7, total_layer_rows=n,
                    validation_status="complete")
            release = national.publish(release_id="reader-v1", inventory_envelope=fixture.envelope)
            index = SyntheticIndexStore(root / "reader-index")
            index.publish(version_id="v1", packages=packages, release=release,
                inventory_envelope=fixture.envelope)
            result = subprocess.run(
                [sys.executable, "-m", "scripts.private_property_serving_perf",
                 "--reader", str(index.root), str(n)],
                text=True, capture_output=True, check=True, timeout=120)
            report = json.loads(result.stdout)
            if report["source_row_count"] != 2 * n or report["denial_and_integrity_tests"] != "passed":
                raise AssertionError("invalid isolated reader report")
            print(json.dumps(report, sort_keys=True), flush=True)
        finally:
            fixture.doCleanups()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reader", type=Path)
    parser.add_argument("n", nargs="?", type=int)
    args = parser.parse_args()
    if args.reader is None:
        if args.n is not None:
            parser.error("n only accepted with --reader")
        parent()
    else:
        if args.n not in SIZES:
            parser.error("unsupported bounded fixture size")
        print(json.dumps(reader(args.reader, args.n), sort_keys=True))


if __name__ == "__main__":
    main()
