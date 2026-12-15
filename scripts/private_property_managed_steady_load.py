"""Bounded synthetic managed-reader benchmark, never production data."""
import argparse
import json
import multiprocessing as mp
import random
import sqlite3
import time
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from scripts.private_property_admin_cas import apply
from scripts.private_property_admin_intent import body, issue
from scripts.private_property_ed25519_ledger import provision, accept
from scripts.private_property_ed25519_pin import issue as sign
from scripts.private_property_ed25519_reader import GenerationReader
from scripts.private_property_issuer_lifecycle import fingerprint
from scripts.private_property_reusable_snapshot_probe import blocked, digest as source_digest
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_sqlite_selective_probe import create_projection
from scripts.private_property_versioned_index import SyntheticIndexStore
from scripts.private_property_serving_perf import rss_mib
from tests.test_private_property_admin_cas import public
from tests.test_private_property_reference_catalog import row, package, query
from tests.test_private_property_versioned_index import VersionedIndexTests
from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
from scripts.lantmateriet_national_release import NationalReleaseStore


def classify_lookup(result, expected):
    """Distinguish a fail-closed denial from data inconsistency."""
    if result == expected:
        return "success"
    if result == blocked():
        return "denied"
    raise AssertionError("lookup parity mismatch: expected_status=%s observed_status=%s" %
                         (expected["status"], result.get("status")
                          if isinstance(result, dict) else type(result).__name__))


def await_gate(event, abort, timeout, phase):
    """Stop workers without treating failed setup as committed revocation."""
    deadline = time.monotonic() + timeout
    while True:
        if abort.is_set():
            return False
        if event.is_set():
            return not abort.is_set()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AssertionError(phase + " timeout")
        event.wait(min(remaining, 0.05))


def observed_sqlite_connect(original_connect, waits, conflicts, holds):
    """Instrument existing SQLite admission without changing lock policy.

    Lock-hold time covers successful BEGIN IMMEDIATE through connection close,
    including release overhead. A failed BEGIN never counts as a held lock.
    """
    class Measured(sqlite3.Connection):
        def execute(self, sql, *args):
            if sql != "BEGIN IMMEDIATE":
                return super().execute(sql, *args)
            started = time.monotonic()
            try:
                result = super().execute(sql, *args)
            except sqlite3.OperationalError as exc:
                if "locked" in str(exc).lower():
                    conflicts.append(1)
                raise
            finally:
                waits.append((time.monotonic()-started)*1000)
            self._lock_acquired_at = time.monotonic()
            return result

        def close(self):
            acquired = getattr(self, "_lock_acquired_at", None)
            try:
                return super().close()
            finally:
                if acquired is not None:
                    holds.append((time.monotonic()-acquired)*1000)
                    self._lock_acquired_at = None

    def connect(*args, **kwargs):
        kwargs["factory"] = Measured
        return original_connect(*args, **kwargs)

    return connect


def observed_digest(original_digest, metrics):
    """Time real full-byte hash calls, never alter data or accept a stale hash."""
    def measured(path):
        filename = Path(path).name
        category = ("source_sqlite" if filename == "experimental-selective.sqlite3"
                    else "private_snapshot" if filename == "verified.sqlite3"
                    else "metadata" if filename in ("active.json", "manifest.json", "catalog.json")
                    else "other")
        record = metrics.setdefault(category, {"attempts": 0, "errors": 0, "elapsed_ms": 0.0})
        started = time.monotonic()
        record["attempts"] += 1
        try:
            return original_digest(path)
        except BaseException:
            record["errors"] += 1
            raise
        finally:
            record["elapsed_ms"] += (time.monotonic() - started) * 1000
    return measured


def digest_snapshot(metrics):
    return {category: {"attempts": record["attempts"], "errors": record["errors"],
                       "elapsed_ms": round(record["elapsed_ms"], 3)}
            for category, record in sorted(metrics.items())}


def worker(path, root, envelope, key, cases, expected, start, stop, committed, abort, ready, reports, warmup_gate=None):
    reader = None
    waits, times, lock_conflicts, holds = [], [], [], []
    digest_metrics = {}
    connect = observed_sqlite_connect(sqlite3.connect, waits, lock_conflicts, holds)
    measured_digest = observed_digest(source_digest, digest_metrics)
    try:
        reader = GenerationReader(path, SyntheticIndexStore(root), envelope,
                                  trusted_key=key, expected_generation=2)
        if warmup_gate is not None and not await_gate(warmup_gate, abort, 90, "warmup gate"):
            return
        t = time.monotonic()
        with patch("scripts.private_property_ed25519_reader.sqlite3.connect", side_effect=connect), \
             patch("scripts.private_property_reusable_snapshot_probe.digest", side_effect=measured_digest):
            observed = reader.search(cases[0], authorized=True)
        warmup = classify_lookup(observed, expected[0])
        print("MANAGED_WARMUP " + json.dumps(dict(outcome=warmup,
              elapsed_ms=(time.monotonic()-t)*1000, lock_wait_ms=waits[:],
              lock_hold_ms=holds[:], digest_cost=digest_snapshot(digest_metrics),
              begin_immediate_lock_errors=len(lock_conflicts))), flush=True)
        waits.clear()
        holds.clear()
        lock_conflicts.clear()
        digest_metrics.clear()
        if warmup == "denied":
            raise AssertionError("warmup fail-closed denial")
        init_ms = (time.monotonic()-t)*1000
        ready.put(True)
        if not await_gate(start, abort, 90, "start"):
            return
        i = 0
        denied_during_load = 0
        with patch("scripts.private_property_ed25519_reader.sqlite3.connect", side_effect=connect), \
             patch("scripts.private_property_reusable_snapshot_probe.digest", side_effect=measured_digest):
            while not stop.is_set():
                t = time.monotonic()
                result = reader.search(cases[i%4], authorized=True)
                outcome = classify_lookup(result, expected[i%4])
                if outcome == "denied":
                    # Fail-closed is a capacity observation, never successful throughput.
                    # GenerationReader is terminally closed after a ledger/IO failure.
                    denied_during_load += 1
                    break
                times.append((time.monotonic()-t)*1000)
                i += 1
            steady_waits = waits[:]
            steady_holds = holds[:]
            steady_digest = digest_snapshot(digest_metrics)
            steady_conflicts = len(lock_conflicts)
            ready.put(True)
            if not await_gate(committed, abort, 90, "revoke"):
                return
            # The parent signals committed ONLY after signed CAS returned success.
            for _ in range(5):
                if reader.search(cases[0], authorized=True) != blocked():
                    raise AssertionError("post-commit access")
        reports.put(dict(times=times, waits=steady_waits, holds=steady_holds,
                         digest_cost=steady_digest, init_ms=init_ms,
                         peak_rss_mib=rss_mib(), denied_during_load=denied_during_load,
                         begin_immediate_lock_errors=steady_conflicts,
                         post_commit_blocked=5,
                         post_commit_live_reader_proof=5 if not denied_during_load else 0))
    except BaseException as exc:
        # Send errors on both queues: warmup/drain and post-commit phases.
        message = "worker_error:" + type(exc).__name__ + ":" + str(exc)[:160]
        ready.put(message)
        reports.put({"worker_error": message})
        raise
    finally:
        if reader is not None:
            reader.close()


def p95(values):
    return sorted(values)[(95*len(values)+99)//100-1] if values else None


def trial(store, pin, cases, expected, count, seconds, path, *, serial_warmup=False):
    ctx = mp.get_context("spawn")
    issuer, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    key, admin_key = public(issuer), public(admin)
    identity = "a"*64
    provision(path, trusted_key=key, admin_key=admin_key, ledger_id=identity)
    envelope = sign(pin, 2, private_key=issuer)
    accept(path, envelope, trusted_key=key, expected_generation=2)
    intent = issue(body(identity, 0, 2, fingerprint(key), None, "revoke"), private_key=admin)
    start, stop, committed, abort = ctx.Event(), ctx.Event(), ctx.Event(), ctx.Event()
    ready, reports = ctx.Queue(), ctx.Queue()
    gates = [ctx.Event() for _ in range(count)] if serial_warmup else [None]*count
    workers = [ctx.Process(target=worker, args=(path, store.root, envelope, key,
               cases, expected, start, stop, committed, abort, ready, reports, gates[i])) for i in range(count)]
    primary_error = None
    try:
        for w in workers:
            w.start()
        for i in range(count):
            if serial_warmup:
                gates[i].set()
            message = ready.get(timeout=90)
            if message is not True:
                raise AssertionError("warmup " + str(message))
        t = time.monotonic()
        start.set()
        time.sleep(seconds)
        stop.set()
        window = time.monotonic()-t
        for w in workers:
            message = ready.get(timeout=90)
            if message is not True:
                raise AssertionError("drain " + str(message))
        elapsed = time.monotonic()-t
        t = time.monotonic()
        if apply(path, intent, trusted_admin=admin_key, ledger_id=identity) != 1:
            raise AssertionError("revoke")
        revoke_ms = (time.monotonic()-t)*1000
        committed.set()
        data = [reports.get(timeout=90) for w in workers]
        for item in data:
            if "worker_error" in item:
                raise AssertionError(item["worker_error"])
        samples = [v for d in data for v in d["times"]]
        waits = [v for d in data for v in d["waits"]]
        holds = [v for d in data for v in d["holds"]]
        digest_by_category = {}
        for record in data:
            for category, bucket in record["digest_cost"].items():
                total = digest_by_category.setdefault(category,
                          {"attempts": 0, "errors": 0, "elapsed_ms": 0.0})
                for field in ("attempts", "errors", "elapsed_ms"):
                    total[field] += bucket[field]
        digest_by_category = digest_snapshot(digest_by_category)
        if sum(d["post_commit_blocked"] for d in data) != count*5:
            raise AssertionError("incomplete post-commit denial")
        denied = sum(d["denied_during_load"] for d in data)
        live_proofs = sum(d["post_commit_live_reader_proof"] for d in data)
        return dict(readers=count, window_s=window, drained_elapsed_s=elapsed, successful=len(samples),
                    successful_per_drained_s=len(samples)/elapsed,
                    p95_ms=p95(samples), lock_wait_p95_ms=p95(waits),
                    lock_hold_p95_ms=p95(holds),
                    lock_hold_total_ms=sum(holds),
                    per_reader_lock_hold_ms=[round(sum(d["holds"]), 3) for d in data],
                    digest_cost=digest_by_category,
                    per_reader_digest_total_ms=[round(sum(v["elapsed_ms"] for v in d["digest_cost"].values()), 3)
                                                for d in data],
                    revoke_ms=revoke_ms, post_commit_blocked=count*5,
                    post_commit_live_reader_proof=live_proofs,
                    denied_during_load=denied,
                    begin_immediate_lock_errors=sum(d["begin_immediate_lock_errors"] for d in data),
                    capacity_observation="inconclusive_fail_closed_denial" if denied else "all_reads_matched",
                    per_reader_successful=[len(d["times"]) for d in data],
                    per_reader_denied=[d["denied_during_load"] for d in data],
                    init_ms=[d["init_ms"] for d in data],
                    peak_rss_mib=[d["peak_rss_mib"] for d in data])
    except BaseException as exc:
        primary_error = exc
        raise
    finally:
        abort.set()
        start.set()
        stop.set()
        # Never signal committed on failure. That would simulate a revoke
        # which did not happen and make post-commit assertions meaningless.
        for w in workers:
            if w.pid is not None:
                w.join(timeout=10)
                if w.is_alive():
                    w.kill()
                    w.join(timeout=5)
        ready.close()
        reports.close()
        if primary_error is None and any(w.exitcode != 0 for w in workers):
            raise AssertionError("worker exited abnormally")


def run(n, repeats, seconds, levels=(1, 2, 4, 8), *, serial_warmup=False):
    fixture = VersionedIndexTests()
    fixture.setUp()
    try:
        root = Path(fixture.temp.name)
        municipal = MunicipalPublicationStore(root/"bench-municipal")
        national = NationalReleaseStore(root/"bench-national", municipal)
        packages = {}
        for code in ("2580", "2582"):
            pkg = package([row(code=code, fid=i+1, ref=f"SYNTHETIC-{code}-{i}", unit=i)
                           for i in range(n)], code)
            packages[code] = pkg
            municipal.publish(municipality_code=code, version_id="v1", run_id="bench-"+code,
                source_sha256=pkg["archive_sha256"], schema_version=1, layer_count=7,
                total_layer_rows=n, validation_status="complete")
        release = national.publish(release_id="bench-v1", inventory_envelope=fixture.envelope)
        store = fixture.store
        store.publish(version_id="v1", packages=packages, release=release,
                      inventory_envelope=fixture.envelope)
        create_projection(store)
        pin = freeze(store)
        cases = [dict(query(), kommunkod=c, enhet=u)
                 for c in ("2580","2582") for u in (n-1,n)]
        expected = [search(store,q,pin=pin,authorized=True) for q in cases]
        if [v["status"] for v in expected] != ["candidate","no_match_in_synthetic_scope"]*2:
            raise AssertionError("reference parity")
        rng = random.Random(1503)
        trials_with_denials = 0
        for rep in range(repeats):
            order = list(levels)
            rng.shuffle(order)
            for count in order:
                try:
                    result = trial(store,pin,cases,expected,count,seconds,root/f"ledger-{rep}-{count}", serial_warmup=serial_warmup)
                except BaseException as exc:
                    print("MANAGED_STEADY_ABORT " + json.dumps(dict(
                        rows=2*n, repeat=rep+1, readers=count, serial_warmup=serial_warmup,
                        reason=type(exc).__name__, detail=str(exc)[:180],
                        capacity_verdict="incomplete")), flush=True)
                    raise
                if result["denied_during_load"]:
                    trials_with_denials += 1
                print("MANAGED_STEADY "+json.dumps(dict(rows=2*n, repeat=rep+1, serial_warmup=serial_warmup, **result)), flush=True)
        print("MANAGED_STEADY_COMPLETE "+json.dumps(dict(rows=2*n, trials=repeats*len(levels),
              trials_with_fail_closed_denials=trials_with_denials,
              capacity_verdict="inconclusive" if trials_with_denials else "diagnostic_only")), flush=True)
    finally:
        fixture.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, choices=(200,20000,200000), required=True)
    parser.add_argument("--smoke", action="store_true",
                        help="One short 2-reader smoke trial, no performance claim")
    parser.add_argument("--warmup-diagnostic", choices=("concurrent", "serial"))
    parser.add_argument("--digest-diagnostic", choices=("solo", "serial8"),
                        help="One 2-second synthetic digest-cost diagnostic, no production SLA")
    args = parser.parse_args()
    if args.digest_diagnostic:
        run(args.rows//2, 1, 2, levels=(1,) if args.digest_diagnostic=="solo" else (8,),
            serial_warmup=True)
        raise SystemExit(0)
    if args.warmup_diagnostic:
        run(args.rows//2, 1, 2, levels=(8,), serial_warmup=args.warmup_diagnostic=="serial")
        raise SystemExit(0)
    if args.smoke:
        run(args.rows//2, 1, 0.25, levels=(2,))
    else:
        run(args.rows//2, 1 if args.rows==200 else 3, 0.25 if args.rows==200 else 10)
