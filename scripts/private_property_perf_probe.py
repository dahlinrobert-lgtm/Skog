"""Bounded offline performance probe of the existing synthetic property search path.

No network, cloud client, real cadastral information or production authorization.
Times are GitHub-hosted-runner observations, not Azure cold-start predictions.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

from scripts.private_property_offline_api import private_search
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_versioned_index import VersionedIndexTests
from tests.test_private_property_reference_catalog import query

SAMPLES = 20
BATCH_SIZES = (1, 5, 25, 100)


def mib(bytes_value):
    return round(bytes_value / (1024 * 1024), 3)


def timing_ms(start):
    return (time.perf_counter_ns() - start) / 1e6


def summarized(samples):
    ordered = sorted(samples)
    return {
        "count": len(ordered),
        "median_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[max(0, (len(ordered) * 95 + 99) // 100 - 1)], 3),
        "max_ms": round(ordered[-1], 3),
    }


def invoke(store, designation, authorized=True):
    return private_search(store, {"designation": designation}, offline_authorized=authorized)


def run():
    # Reuse the repository's existing complete two-municipality synthetic
    # fixture: release, inventory envelope and immutable versioned index.
    fixture = VersionedIndexTests(methodName="test_create_and_readback_binds_full_provenance")
    tracemalloc.start()
    start = time.perf_counter_ns()
    fixture.setUp()
    try:
        fixture.publish()
        build_ms = timing_ms(start)
        store = fixture.store
        cold = time.perf_counter_ns()
        first = invoke(store, query())
        first_ms = timing_ms(cold)
        if first["status"] != "ambiguous":
            raise AssertionError("cold result mismatch")
        warm = []
        for _ in range(SAMPLES):
            begin = time.perf_counter_ns()
            response = invoke(store, query())
            if response["status"] != first["status"]:
                raise AssertionError("warm result mismatch")
            warm.append(timing_ms(begin))
        misses = []
        for _ in range(SAMPLES):
            begin = time.perf_counter_ns()
            response = invoke(store, query(tract="ABSENT"))
            if response["status"] != "no_match_in_synthetic_scope":
                raise AssertionError("negative fixture result mismatch")
            misses.append(timing_ms(begin))
        unauthorized = []
        for _ in range(SAMPLES):
            begin = time.perf_counter_ns()
            response = invoke(store, query(), authorized=False)
            if response["status"] != "blocked" or response.get("reason") != "offline_capability_required":
                raise AssertionError("offline capability gate failed")
            unauthorized.append(timing_ms(begin))
        batches = {}
        for count in BATCH_SIZES:
            begin = time.perf_counter_ns()
            for i in range(count):
                designation = query() if i % 2 == 0 else query(tract="ABSENT")
                result = invoke(store, designation)
                if result["status"] not in ("ambiguous", "no_match_in_synthetic_scope"):
                    raise AssertionError("batch result mismatch")
            batches[str(count)] = round(timing_ms(begin), 3)
        peak_trace = tracemalloc.get_traced_memory()[1]
        on_disk = sum(p.stat().st_size for p in fixture.root.rglob("*") if p.is_file())
        # No cache is implemented: repeat measurements reflect OS/Python warmup
        # and complete integrity readback on every request.
        report = {
            "status": "complete_synthetic_only",
            "python": sys.version.split()[0],
            "runner": os.environ.get("RUNNER_OS", "local"),
            "source_row_count": 2,
            "municipality_count": 2,
            "index_disk_mib": mib(on_disk),
            "index_publish_and_fixture_ms": round(build_ms, 3),
            "first_complete_search_ms": round(first_ms, 3),
            "warm_complete_search": summarized(warm),
            "synthetic_negative_search": summarized(misses),
            "deny_before_read": summarized(unauthorized),
            "sequential_batch_ms": batches,
            "tracemalloc_peak_mib": mib(peak_trace),
            "note": "No cache, concurrency, network, Azure memory/RSS or real multi-property API is measured.",
            "customer_publication": False,
            "source_attested": False,
        }
        return report
    finally:
        fixture.temp.cleanup()
        tracemalloc.stop()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, help="Optional create-only aggregate report path")
    args = parser.parse_args()
    report = run()
    output = json.dumps(report, sort_keys=True, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as file:
            file.write(output)
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
