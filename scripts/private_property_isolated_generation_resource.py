"""Separate-process synthetic v2 builder and signed v1 serving resource probe."""
import argparse
import json
import multiprocessing
import platform
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter
from queue import Empty
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.private_property_distinct_snapshot_lifecycle import (
    READERS, assert_different, assert_old_unchanged, digest, new_packages,
    next_release, observe_census, plan, validate_staged,
)
from scripts.private_property_ed25519_ledger import accept, provision
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_shared_reader_comparison import public
from scripts.private_property_shared_reader_resource import (
    build, checkpoint, disk_tree, environment, fresh,
)
from scripts.private_property_sqlite_selective_probe import create_projection
from scripts.private_property_synchronized_resource_sampler import (
    proc_identity, monitor, IncompleteSampling,
)
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import query

SIZES = (200, 200000)
PHASES = ("old_admitted", "builder_staged", "after_activation",
          "old_denied", "old_closed", "new_admitted",
          "new_closed", "temporary_cleaned")


def isolated_builder(root, rows, admitted, ready, proceed, pid_queue, startup):
    """Build and stage distinct v2 while v1 is current; activate only on signal."""
    root = Path(root)
    work = root / "builder-work"
    work.mkdir()
    store = SyntheticIndexStore(root / "index")
    started = perf_counter()
    observations = []
    def observe(phase):
        sample = checkpoint(phase, started, root, store.root, work / "unused-custody", work)
        sample["new_version"] = disk_tree(store.root / "versions" / "v2")
        sample["process_pid"] = os.getpid()
        observations.append(sample)
    try:
        if admitted.get(timeout=900) != "server_admitted":
            raise AssertionError("signed serving was not admitted before building")
        pid_queue.put(("builder", proc_identity(os.getpid())))
        try:
            initial = startup.get(timeout=60)
        except Empty as error:
            raise IncompleteSampling("sampler startup result absent") from error
        if initial.get("ok") is not True:
            raise IncompleteSampling("sampler startup rejected: " + initial.get("reason", "unknown"))
        observe("builder_start")
        packages = new_packages(rows)
        release, inventory = next_release(work, packages)
        partial = new_packages(rows)
        partial["2582"]["status"] = "partial"
        before = (store.root / "active.json").read_bytes()
        try:
            store.publish(version_id="v2", packages=partial,
                          release=release, inventory_envelope=inventory)
        except ValueError:
            pass
        else:
            raise AssertionError("incomplete generation was published")
        if (store.root / "active.json").read_bytes() != before:
            raise AssertionError("incomplete builder moved pointer")
        observe("incomplete_rejected")
        with patch("scripts.private_property_versioned_index._activate",
                   side_effect=OSError("test-only activation hold")):
            try:
                store.publish(version_id="v2", packages=packages,
                              release=release, inventory_envelope=inventory)
            except OSError:
                pass
            else:
                raise AssertionError("activation fault not exercised")
        if (store.root / "active.json").read_bytes() != before:
            raise AssertionError("faulted activation moved pointer")
        staged = validate_staged(store)
        with patch.object(store, "current", return_value=staged):
            create_projection(store)
        if (store.root / "active.json").read_bytes() != before:
            raise AssertionError("staging changed pointer")
        observe("builder_staged")
        ready.put("ready")
        if proceed.get(timeout=900) != "activate":
            raise AssertionError("serving refused activation")
        store.publish(version_id="v2", packages=packages,
                      release=release, inventory_envelope=inventory)
        if store.current()["manifest"]["version_id"] != "v2":
            raise AssertionError("complete generation not activated")
        observe("builder_activated")
        return {"observations": observations, "environment": environment(root),
                "builder_process": True}
    finally:
        # Keep no temporary builder artifacts. Never delete v1 originals or v2.
        import shutil
        shutil.rmtree(work)


def serving(root, work, built, admitted, ready, proceed, completed, pid_queue):
    """Separate process: four signed old readers and measured staged overlap."""
    root, work = Path(root), Path(work)
    store = SyntheticIndexStore(root / "index")
    pin = built["pin"]
    old_folder = store.root / "versions" / "v1"
    old_census = disk_tree(old_folder)
    old_digest = digest(old_folder / "experimental-selective.sqlite3")
    if old_digest != pin[3]:
        raise AssertionError("v1 original SHA mismatch")
    custody = work / "custody"
    custody.mkdir()
    original_tmp = tempfile.tempdir
    tempfile.tempdir = str(custody)
    key, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    pub = public(key)
    ledger = work / "ledger.sqlite3"
    readers = []
    replacement = None
    samples = []
    started = perf_counter()
    def observe(phase):
        observe_census(samples, store.root, work, custody, started, phase)
        samples[-1]["process_pid"] = os.getpid()
    try:
        provision(ledger, trusted_key=pub, admin_key=public(admin), ledger_id="a"*64)
        old_envelope = issue(pin, 2, private_key=key)
        accept(ledger, old_envelope, trusted_key=pub, expected_generation=2)
        for _ in range(READERS):
            reader = SharedLedgerReader(ledger, store, old_envelope,
                                        trusted_key=pub, expected_generation=2)
            readers.append(reader)
            if reader.search(built["cases"][0], authorized=False) != blocked():
                raise AssertionError("unauthorized old access")
            if reader.search(built["cases"][0], authorized=True) != built["expected"][0]:
                raise AssertionError("old reference mismatch")
        observe("old_admitted")
        if samples[-1]["custody"]["files"] != READERS:
            raise AssertionError("four private old copies required")
        pid_queue.put(("serving", proc_identity(os.getpid())))
        admitted.put("server_admitted")
        baseline = (store.root / "active.json").read_bytes()
        if ready.get(timeout=900) != "ready":
            raise AssertionError("builder did not stage")
        if (store.root / "active.json").read_bytes() != baseline:
            raise AssertionError("premature activation")
        assert_old_unchanged(store, pin, old_census)
        for reader in readers:
            if reader.search(built["cases"][0], authorized=True) != built["expected"][0]:
                raise AssertionError("v1 denied while builder staged")
        if not (store.root / "versions" / "v2" / "experimental-selective.sqlite3").is_file():
            raise AssertionError("sealed v2 projection missing")
        observe("builder_staged")
        proceed.put("activate")
        if completed.get(timeout=900) != "complete":
            raise AssertionError("builder did not complete")
        if store.current()["manifest"]["version_id"] != "v2":
            raise AssertionError("atomic activation missing")
        new_pin = freeze(store)
        new_query = dict(query(), kommunkod="2580", enhet=0, trakt="NEXT")
        new_expected = search(store, new_query, pin=new_pin, authorized=True)
        assert_different(pin, new_pin, built["expected"][0], new_expected)
        if disk_tree(custody)["files"] != READERS:
            raise AssertionError("old custody lost at switch")
        for reader in readers:
            if digest(Path(reader.reader._custody.name) / "verified.sqlite3") != old_digest:
                raise AssertionError("old custody changed")
        observe("after_activation")
        for reader in readers:
            if reader.search(built["cases"][0], authorized=True) != blocked():
                raise AssertionError("old signed pin still admitted")
        observe("old_denied")
        for reader in readers:
            reader.close()
        if disk_tree(custody)["files"]:
            raise AssertionError("old custody not released")
        observe("old_closed")
        new_envelope = issue(new_pin, 3, private_key=key)
        accept(ledger, new_envelope, trusted_key=pub, expected_generation=3)
        replacement = SharedLedgerReader(ledger, store, new_envelope,
                                         trusted_key=pub, expected_generation=3)
        if replacement.search(new_query, authorized=False) != blocked():
            raise AssertionError("unauthorized v2 access")
        if replacement.search(new_query, authorized=True) != new_expected:
            raise AssertionError("v2 reference mismatch")
        observe("new_admitted")
        replacement.close()
        observe("new_closed")
        if disk_tree(custody)["files"]:
            raise AssertionError("new custody leaked")
        assert_old_unchanged(store, pin, old_census)
        if any(p.name.startswith(".") for p in (store.root / "versions").iterdir()):
            raise AssertionError("staging artifacts remain")
        observe("temporary_cleaned")
        if tuple(p["phase"] for p in samples) != PHASES:
            raise AssertionError("incomplete checkpoint series")
        if [p["custody"]["files"] for p in samples] != [4,4,4,0,0,1,0,0]:
            raise AssertionError("incorrect custody census")
        return {"rows": built["rows"], "readers": READERS,
                "old_sha256": pin[3], "new_sha256": new_pin[3],
                "post_switch_old_denials": 4, "new_reference_matches": 1,
                "old_original_retained": True, "observations": samples,
                "environment": environment(root),
                "verdict": "finite_synthetic_diagnostic_only"}
    finally:
        if replacement is not None:
            replacement.close()
        for reader in readers:
            reader.close()
        tempfile.tempdir = original_tmp


def run(rows):
    plan(rows)
    if platform.system() != "Linux":
        raise RuntimeError("Linux resource diagnostic only")
    with tempfile.TemporaryDirectory(prefix="synthetic-isolated-builder-") as directory:
        root = Path(directory)
        built = fresh(build, rows, root)
        built["rows"] = rows
        with tempfile.TemporaryDirectory(dir=root, prefix="trial-") as trial:
            context = multiprocessing.get_context("spawn")
            with context.Manager() as manager:
                admitted, ready, proceed, completed = (manager.Queue() for _ in range(4))
                pids, monitor_results, startup = (manager.Queue() for _ in range(3))
                stop_sampling = manager.Event()
                with ProcessPoolExecutor(max_workers=3, mp_context=context) as pool:
                    sampler = pool.submit(monitor, root, pids, stop_sampling, monitor_results, startup)
                    builder = pool.submit(isolated_builder, root, rows, admitted, ready, proceed, pids, startup)
                    server = pool.submit(serving, root, trial, built, admitted, ready, proceed, completed, pids)
                    try:
                        builder_report = builder.result(timeout=900)
                        completed.put("complete")
                        result = server.result(timeout=900)
                    except BaseException:
                        # Release waiting workers on the error path, including
                        # a rejected initial monitor observation. No activation.
                        stop_sampling.set()
                        for channel in (admitted, ready, proceed, completed):
                            channel.put("error")
                        pids.put(("abort", None))
                        pids.put(("abort", None))
                        raise
                    stop_sampling.set()
                    sampler.result(timeout=60)
                if (builder_report["observations"][0]["process_pid"] ==
                        result["observations"][0]["process_pid"]):
                    raise AssertionError("builder and serving share process identity")
                try:
                    synchronized = monitor_results.get(timeout=10)
                except Empty as error:
                    raise IncompleteSampling("sampler result absent") from error
                if not synchronized.get("ok"):
                    raise IncompleteSampling(
                        "synchronized evidence rejected: " + str(synchronized.get("reason")))
                report = {"builder": builder_report, "serving": result,
                          "synchronized": synchronized["result"],
                          "distinct_process_measurements": True}
            print("ISOLATED_GENERATION " + json.dumps(report, sort_keys=True), flush=True)
        if Path(trial).exists() or (root / "builder-work").exists():
            raise AssertionError("temporary workspace not cleaned")
    if root.exists():
        raise AssertionError("source fixture not cleaned")
    summary = {"rows": rows, "readers": READERS, "builder_isolated": True,
               "synchronized_sample_count": report["synchronized"]["sample_count"],
               "max_sampled_combined_rss_bytes": report["synchronized"]["max_observed_combined_rss_bytes"],
               "max_sampled_allocated_file_bytes": report["synchronized"]["max_observed_allocated_file_bytes"],
               "old_denials": report["serving"]["post_switch_old_denials"],
               "distinct": report["serving"]["old_sha256"] != report["serving"]["new_sha256"],
               "workspace_cleaned": True,
               "verdict": "finite_synthetic_diagnostic_only"}
    print("ISOLATED_GENERATION_COMPLETE " + json.dumps(summary, sort_keys=True), flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, required=True, choices=SIZES)
    run(parser.parse_args().rows)

