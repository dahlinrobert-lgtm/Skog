"""Finite generated-row normal read/write diagnostic, not a capacity test."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from threading import Barrier, Event
from time import perf_counter

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from scripts.private_property_admin_cas import apply
from scripts.private_property_admin_intent import body, issue as issue_admin
from scripts.private_property_ed25519_ledger import accept, provision
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_issuer_lifecycle import fingerprint
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_shared_reader_comparison import (
    classify, ledger_state, public, synthetic_fixture, trial_plan,
)

SUPPORTED_ROWS = (200, 20000, 200000)
PRE_LOOKUPS = 4
LOOKUPS = 8


def plan(rows):
    if type(rows) is not int or rows not in SUPPORTED_ROWS:
        raise ValueError("supported writer progress sizes")
    return [(rep, count) for rep, count, mode in trial_plan(rows) if mode == "shared"]


def summarize(count, records):
    if [r["reader"] for r in records] != list(range(count)):
        raise AssertionError("reader coverage")
    for record in records:
        matched, denied, skipped = (record[k] for k in ("matched", "denied", "unattempted"))
        if (record["pre_wave_matched"] != PRE_LOOKUPS or
                min(matched, skipped) < 0 or denied not in (0, 1) or
                matched + denied + skipped != LOOKUPS or
                (skipped and not denied) or
                not 0 <= record["call_windows_overlap_writer"] <= matched + denied or
                not 0 <= record["started_after_observed_return"] <= denied):
            raise AssertionError("reader accounting")
    return dict(readers=count, scheduled=count*LOOKUPS,
                pre_wave_matched=count*PRE_LOOKUPS,
                **{k: sum(r[k] for r in records) for k in
                   ("matched", "denied", "unattempted", "call_windows_overlap_writer")},
                per_reader=records)


def trial(store, pin, cases, expected, count, path, observe=None):
    old, new, admin = (Ed25519PrivateKey.generate() for _ in range(3))
    old_pub, new_pub, admin_pub = map(public, (old, new, admin))
    identity = "a"*64
    provision(path, trusted_key=old_pub, admin_key=admin_pub, ledger_id=identity)
    envelope = issue(pin, 2, private_key=old)
    accept(path, envelope, trusted_key=old_pub, expected_generation=2)
    prior = ledger_state(path)
    intent = issue_admin(body(identity, 0, 2, fingerprint(old_pub),
                              fingerprint(new_pub), "rotate"), private_key=admin)
    if observe is not None:
        observe("before_admission")
    with ExitStack() as stack:
        def make_reader(envelope, pub, generation):
            reader = SharedLedgerReader(path, store, envelope, trusted_key=pub,
                                        expected_generation=generation)
            stack.callback(reader.close)
            return reader

        readers = [make_reader(envelope, old_pub, 2) for _ in range(count)]
        for reader in readers:
            if (reader.search(cases[0], authorized=False) != blocked() or
                    reader.search(cases[0], authorized=True) != expected[0]):
                raise AssertionError("initial reader verification")
        if observe is not None:
            observe("after_admission")
        ready = Barrier(count, timeout=30)
        start = Barrier(count+1, timeout=90)
        returned = Event()

        def read(index):
            reader = readers[index]
            ready.wait()
            for step in range(PRE_LOOKUPS):
                i = (step + index) % len(cases)
                if reader.search(cases[i], authorized=True) != expected[i]:
                    raise AssertionError("preceding lookup mismatch")
            start.wait()
            matched = denied = after_return = 0
            windows = []
            for step in range(LOOKUPS):
                i = (step + index) % len(cases)
                after = returned.is_set()
                begin = perf_counter()
                outcome = classify(reader.search(cases[i], authorized=True), expected[i])
                windows.append((begin, perf_counter()))
                if after:
                    after_return += 1
                    if outcome != "denied":
                        raise AssertionError("unexpected old generation after observed return")
                if outcome == "denied":
                    denied += 1
                    break
                matched += 1
            return dict(reader=index, pre_wave_matched=PRE_LOOKUPS, matched=matched,
                        denied=denied, unattempted=LOOKUPS-matched-denied,
                        started_after_observed_return=after_return, windows=windows)

        def write():
            start.wait()
            begin = perf_counter()
            if apply(path, intent, trusted_admin=admin_pub, ledger_id=identity,
                     replacement=new_pub) != 1:
                raise AssertionError("ordinary rotation did not complete")
            end = perf_counter()
            returned.set()
            return begin, end

        with ThreadPoolExecutor(max_workers=count+1) as pool:
            jobs = [pool.submit(read, i) for i in range(count)]
            writer = pool.submit(write)
            write_begin, write_end = writer.result(timeout=120)
            records = [job.result(timeout=120) for job in jobs]
        for record in records:
            record["call_windows_overlap_writer"] = sum(
                begin < write_end and end > write_begin for begin, end in record.pop("windows"))
        report = summarize(count, records)
        if observe is not None:
            observe("after_rotation_wave")
        if ledger_state(path) != [[(identity, 1, fingerprint(admin_pub))],
                                  [(fingerprint(new_pub),)], [(fingerprint(old_pub),)],
                                  [(2,)], prior[4]]:
            raise AssertionError("committed state mismatch")
        for reader in readers:
            if reader.search(cases[0], authorized=True) != blocked():
                raise AssertionError("old reader after ordinary rotation")
        if observe is not None:
            observe("after_old_denied")
        fresh = issue(pin, 3, private_key=new)
        if make_reader(fresh, new_pub, 3).search(cases[0], authorized=True) != blocked():
            raise AssertionError("generation not yet admitted")
        if observe is not None:
            observe("before_replacement_admission")
        accept(path, fresh, trusted_key=new_pub, expected_generation=3)
        replacement = make_reader(fresh, new_pub, 3)
        for case, reference in zip(cases, expected):
            if replacement.search(case, authorized=True) != reference:
                raise AssertionError("replacement reference mismatch")
        if observe is not None:
            observe("after_next_generation")
        result = dict(**report, writer_return_ms=round((write_end-write_begin)*1000, 3),
                    post_commit_old_denied=count, next_generation_matched=len(cases),
                    rotation_completed=True)
    if observe is not None:
        observe("after_cleanup")
    return result


def run(rows):
    schedule = plan(rows)
    with synthetic_fixture(rows) as (root, store, pin, cases, expected):
        reports = []
        for rep, count in schedule:
            report = trial(store, pin, cases, expected, count,
                           root/f"normal-writer-{rep}-{count}.sqlite3")
            reports.append(report)
            print("SHARED_WRITER_SCALE " + json.dumps(
                dict(rows=rows, repeat=rep, **report), sort_keys=True), flush=True)
        summary = dict(rows=rows, trials=len(reports), completed_rotations=len(reports),
                       verdict="finite_diagnostic_only",
                       **{k: sum(r[k] for r in reports) for k in
                          ("scheduled", "pre_wave_matched", "matched", "denied", "unattempted",
                           "call_windows_overlap_writer", "post_commit_old_denied",
                           "next_generation_matched")})
        print("SHARED_WRITER_SCALE_COMPLETE " + json.dumps(summary, sort_keys=True), flush=True)
        return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", required=True, type=int, choices=SUPPORTED_ROWS)
    run(parser.parse_args().rows)
