"""Finite, read-only synthetic comparison; not a production capacity test."""
import argparse
import json
import random
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from threading import Barrier
from time import perf_counter

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
from scripts.lantmateriet_national_release import NationalReleaseStore
from scripts.private_property_ed25519_ledger import provision, accept
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_ed25519_reader import GenerationReader
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_sqlite_selective_probe import create_projection
from scripts.private_property_streaming_probe import freeze, search
from tests.test_private_property_reference_catalog import row, package, query
from tests.test_private_property_versioned_index import VersionedIndexTests

MODES = {"serialized": GenerationReader, "shared": SharedLedgerReader}
LEVELS = (1, 2, 4, 8)
LOOKUPS = 8
EXTENDED_LOOKUPS = 32
SUPPORTED_ROWS = (200, 20000, 200000)


def classify(result, expected):
    if expected == blocked():
        raise AssertionError("invalid reference")
    if result == expected:
        return "matched"
    if result == blocked():
        return "denied"
    raise AssertionError("reference parity mismatch")


def p95(values):
    return sorted(values)[(95 * len(values) + 99) // 100 - 1] if values else None


def ledger_state(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return [db.execute(sql).fetchall() for sql in (
            "SELECT * FROM admin_state", "SELECT * FROM issuer",
            "SELECT * FROM revoked ORDER BY fingerprint", "SELECT * FROM rotation_floor",
            "SELECT * FROM state")]


def worker(reader, index, ready, cases, expected, lookups=LOOKUPS):
    durations = []
    milestones = []
    denied = 0
    ready.wait()
    start = perf_counter()
    for step in range(lookups):
        i = (step + index) % len(cases)
        t = perf_counter()
        result = reader.search(cases[i], authorized=True)
        elapsed = (perf_counter() - t) * 1000
        if classify(result, expected[i]) == "denied":
            denied += 1
            break  # Do not retry or interpret a denied request as throughput.
        durations.append(elapsed)
        if lookups == EXTENDED_LOOKUPS and len(durations) % 8 == 0:
            milestones.append((perf_counter()-start)*1000)
    record = dict(reader=index, matched=len(durations), denied=denied,
                  unattempted=lookups-len(durations)-denied,
                  elapsed_ms=(perf_counter()-start)*1000, durations=durations)
    if lookups == EXTENDED_LOOKUPS:
        record["completion_ms_every_8"] = milestones
    return record


def summarize(mode, count, elapsed, records, lookups=LOOKUPS):
    if lookups not in (LOOKUPS, EXTENDED_LOOKUPS):
        raise ValueError("unsupported lookup count")
    if [r["reader"] for r in records] != list(range(count)):
        raise AssertionError("reader coverage")
    for record in records:
        if (len(record["durations"]) != record["matched"] or
                record["matched"] + record["denied"] + record["unattempted"] != lookups or
                not 0 <= record["denied"] <= 1 or
                min(record["matched"], record["unattempted"]) < 0 or
                (record["unattempted"] and not record["denied"])):
            raise AssertionError("reader accounting")
        if lookups == EXTENDED_LOOKUPS:
            milestones = record.get("completion_ms_every_8")
            if (not isinstance(milestones, list) or len(milestones) != record["matched"]//8 or
                    milestones != sorted(milestones) or
                    any(not 0 <= value <= record["elapsed_ms"] for value in milestones)):
                raise AssertionError("reader progress accounting")
    matched = sum(r["matched"] for r in records)
    denied = sum(r["denied"] for r in records)
    unattempted = sum(r["unattempted"] for r in records)
    durations = [v for record in records for v in record["durations"]]
    return dict(mode=mode, readers=count, scheduled=count*lookups, matched=matched,
                denied=denied, unattempted=unattempted,
                elapsed_ms=round(elapsed*1000, 3),
                matched_per_second=round(matched/elapsed, 3) if elapsed else None,
                p95_matched_ms=p95(durations),
                verdict="incomplete_denial" if denied else "all_reads_matched",
                per_reader=[{k:v for k,v in record.items() if k != "durations"} |
                            {"p95_matched_ms": p95(record["durations"])} for record in records])


def public(key):
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def trial(store, pin, cases, expected, count, mode, path, lookups=LOOKUPS, observe=None):
    if lookups not in (LOOKUPS, EXTENDED_LOOKUPS) or (lookups == EXTENDED_LOOKUPS and mode != "shared"):
        raise ValueError("unsupported trial profile")
    key, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    pub = public(key)
    provision(path, trusted_key=pub, admin_key=public(admin), ledger_id="a"*64)
    envelope = issue(pin, 2, private_key=key)
    accept(path, envelope, trusted_key=pub, expected_generation=2)
    prior = ledger_state(path)
    readers = []
    try:
        if observe is not None:
            observe("before_admission")
        # The same serial setup and independent private copies in both modes.
        for _ in range(count):
            reader = MODES[mode](path, store, envelope, trusted_key=pub, expected_generation=2)
            readers.append(reader)
            if reader.search(cases[0], authorized=False) != blocked():
                raise AssertionError("authorization boundary")
            if classify(reader.search(cases[0], authorized=True), expected[0]) != "matched":
                raise AssertionError("warmup denied")
        if observe is not None:
            observe("after_admission")
        started = [None]
        def mark():
            started[0] = perf_counter()
        ready = Barrier(count, action=mark, timeout=15)
        with ThreadPoolExecutor(max_workers=count) as pool:
            jobs = [pool.submit(worker, reader, i, ready, cases, expected, lookups)
                    for i, reader in enumerate(readers)]
            records = [job.result(timeout=180 if lookups == EXTENDED_LOOKUPS else 90) for job in jobs]
            elapsed = perf_counter() - started[0]
        if ledger_state(path) != prior:
            raise AssertionError("read-only ledger changed")
        for reader in readers:
            if reader.search(cases[0], authorized=False) != blocked():
                raise AssertionError("authorization boundary")
        if observe is not None:
            observe("after_reads")
        return summarize(mode, count, elapsed, records, lookups)
    finally:
        for reader in readers:
            reader.close()
        if observe is not None:
            observe("after_cleanup")


def trial_plan(rows):
    if type(rows) is not int or rows not in SUPPORTED_ROWS:
        raise ValueError("supported synthetic sizes")
    repeats = 1 if rows == 200 else 2
    order = list(LEVELS)
    random.Random(1535).shuffle(order)
    plan = []
    for rep in range(repeats):
        for count in (order if rep == 0 else reversed(order)):
            modes = list(MODES)
            if (LEVELS.index(count) + rep) % 2:
                modes.reverse()
            for mode in modes:
                plan.append((rep+1, count, mode))
    return plan


def extended_plan(rows):
    if type(rows) is not int or rows not in (200, 200000):
        raise ValueError("extended profile supports 200 or 200000 generated rows")
    return [entry for entry in trial_plan(rows) if entry[2] == "shared"]


@contextmanager
def synthetic_fixture(rows):
    if type(rows) is not int or rows not in SUPPORTED_ROWS:
        raise ValueError("supported synthetic sizes")
    n = rows // 2
    fixture = VersionedIndexTests()
    fixture.setUp()
    try:
        root = fixture.store.root.parent
        municipal = MunicipalPublicationStore(root/"comparison-municipal")
        national = NationalReleaseStore(root/"comparison-national", municipal)
        packages = {}
        for code in ("2580", "2582"):
            pkg = package([row(code=code, fid=i+1, ref=f"SYNTHETIC-{code}-{i}", unit=i)
                           for i in range(n)], code)
            packages[code] = pkg
            municipal.publish(municipality_code=code, version_id="v1", run_id="compare-"+code,
                source_sha256=pkg["archive_sha256"], schema_version=1, layer_count=7,
                total_layer_rows=n, validation_status="complete")
        release = national.publish(release_id="comparison-v1", inventory_envelope=fixture.envelope)
        store = fixture.store
        store.publish(version_id="v1", packages=packages, release=release,
                                 inventory_envelope=fixture.envelope)
        create_projection(store)
        pin = freeze(store)
        if store.current()["manifest"]["source_row_count"] != rows:
            raise AssertionError("fixture census")
        cases = [dict(query(), kommunkod=c, enhet=u)
                 for c in ("2580", "2582") for u in (n-1, n)]
        expected = [search(store, q, pin=pin, authorized=True) for q in cases]
        if [v["status"] for v in expected] != ["candidate", "no_match_in_synthetic_scope"]*2:
            raise AssertionError("reference parity")
        yield root, store, pin, cases, expected
    finally:
        fixture.doCleanups()


def run(rows, extended=False):
    plan = extended_plan(rows) if extended else trial_plan(rows)
    lookups = EXTENDED_LOOKUPS if extended else LOOKUPS
    prefix = "SHARED_EXTENDED" if extended else "SHARED_COMPARISON"
    with synthetic_fixture(rows) as (root, store, pin, cases, expected):
        results = []
        for rep, count, mode in plan:
            report = trial(store, pin, cases, expected, count, mode,
                           root/f"comparison-{rep}-{count}-{mode}.sqlite3", lookups)
            results.append(report)
            print(prefix + " " + json.dumps(
                dict(rows=rows, repeat=rep, **report), sort_keys=True), flush=True)
        print(prefix + "_COMPLETE " + json.dumps(dict(
            rows=rows, trials=len(results), scheduled=sum(r["scheduled"] for r in results),
            matched=sum(r["matched"] for r in results), denied=sum(r["denied"] for r in results),
            unattempted=sum(r["unattempted"] for r in results),
            verdict="inconclusive_denial" if any(r["denied"] for r in results) else "diagnostic_only"
        ), sort_keys=True), flush=True)



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", required=True, type=int, choices=SUPPORTED_ROWS)
    parser.add_argument("--extended-shared", action="store_true",
                        help="32 finite lookups per independent shared reader; synthetic only")
    args = parser.parse_args()
    run(args.rows, extended=args.extended_shared)
