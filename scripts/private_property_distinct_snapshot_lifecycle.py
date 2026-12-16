"""Offline two-distinct-generation custody and atomic pointer diagnostic.

Uses the existing synthetic publisher, sealed SQLite projections and signed
shared readers. This is a finite test-only model, not an administrative
migration, active-reader continuity guarantee or production capacity claim.
"""
import argparse
import hashlib
import json
import platform
import tempfile
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.private_property_shared_reader_resource import (
    checkpoint, disk_tree, environment, file_usage, fresh,
)
from scripts.private_property_shared_reader_comparison import (
    public, synthetic_fixture,
)
from scripts.private_property_ed25519_ledger import accept, provision
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_sqlite_selective_probe import create_projection
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import package, query, row

SIZES = (200, 200000)
READERS = 4
PHASES = (
    "old_admitted", "new_incomplete_rejected", "new_staged",
    "after_activation", "old_closed", "new_admitted",
    "new_closed", "temporary_cleaned",
)


def plan(rows):
    if type(rows) is not int or rows not in SIZES:
        raise ValueError("supported distinct generation sizes only")
    return READERS


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def new_packages(rows):
    """Same complete scope and row count, but independently different values."""
    half = rows // 2
    return {
        code: package([
            row(code=code, fid=i + 1,
                ref=f"SYNTHETIC-NEW-{code}-{i}", unit=i, tract="NEXT")
            for i in range(half)
        ], code) for code in ("2580", "2582")
    }


def assert_different(old_pin, new_pin, old_result, new_result):
    if old_pin[4] == new_pin[4] or old_pin[3] == new_pin[3]:
        raise AssertionError("not distinct immutable projections")
    if old_result == new_result or old_result["status"] != "candidate" or new_result["status"] != "candidate":
        raise AssertionError("old/new references not distinguishable")


def assert_old_unchanged(store, pin, before):
    folder = store.root / "versions" / pin[4]
    paths = (store.root / "active.json", folder / "manifest.json",
             folder / "catalog.json", folder / "experimental-selective.sqlite3")
    for path, digest_before in zip(paths[1:], pin[1:4]):
        if digest(path) != digest_before:
            raise AssertionError("immutable old source changed")
    if disk_tree(folder) != before:
        raise AssertionError("old source census changed")


def observe_census(observations, source, work, custody, started, phase):
    sample = checkpoint(phase, started, source.parent, source, custody, work)
    sample["old_version"] = disk_tree(source / "versions" / "v1")
    sample["new_version"] = disk_tree(source / "versions" / "v2")
    sample["ledger"] = file_usage(work / "ledger.sqlite3")
    observations.append(sample)


def serve(root, work, built):
    """Called in a fresh spawned process. No production writer is modified."""
    root, work = Path(root), Path(work)
    store = SyntheticIndexStore(root / "index")
    old_pin, cases, expected = built["pin"], built["cases"], built["expected"]
    if store.current()["manifest"]["version_id"] != "v1":
        raise AssertionError("old baseline absent")
    old_folder = store.root / "versions" / "v1"
    old_census = disk_tree(old_folder)
    old_projection = old_folder / "experimental-selective.sqlite3"
    old_digest = digest(old_projection)
    if old_digest != old_pin[3]:
        raise AssertionError("old projection integrity")
    custody = work / "custody"
    custody.mkdir()
    original_tmp = tempfile.tempdir
    tempfile.tempdir = str(custody)
    key, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    pub = public(key)
    ledger = work / "ledger.sqlite3"
    readers = []
    new_reader = None
    observations = []
    started = perf_counter()
    def observe(phase):
        observe_census(observations, store.root, work, custody, started, phase)
    try:
        provision(ledger, trusted_key=pub, admin_key=public(admin), ledger_id="a"*64)
        old_envelope = issue(old_pin, 2, private_key=key)
        accept(ledger, old_envelope, trusted_key=pub, expected_generation=2)
        for _ in range(READERS):
            reader = SharedLedgerReader(ledger, store, old_envelope,
                                        trusted_key=pub, expected_generation=2)
            readers.append(reader)
            if reader.search(cases[0], authorized=False) != blocked():
                raise AssertionError("old authorization bypass")
            if reader.search(cases[0], authorized=True) != expected[0]:
                raise AssertionError("old reference mismatch")
        observe("old_admitted")
        if observations[-1]["custody"]["files"] != READERS:
            raise AssertionError("old private copies missing")
        old_held = [digest(Path(r.reader._custody.name) / "verified.sqlite3") for r in readers]
        if old_held != [old_digest] * READERS:
            raise AssertionError("old private custody integrity")

        # An actually incomplete NEW content set must not move active.json.
        partial = new_packages(built["rows"])
        partial["2582"]["status"] = "partial"
        old_pointer = (store.root / "active.json").read_bytes()
        try:
            store.publish(version_id="v2", packages=partial,
                          release=built["release"],
                          inventory_envelope=built["envelope"])
        except ValueError:
            pass
        else:
            raise AssertionError("incomplete version published")
        if (store.root / "active.json").read_bytes() != old_pointer:
            raise AssertionError("incomplete publication moved pointer")
        assert_old_unchanged(store, old_pin, old_census)
        for r in readers:
            if r.search(cases[0], authorized=True) != expected[0]:
                raise AssertionError("old reader lost access before commit")
        observe("new_incomplete_rejected")

        # Stage a truly distinct complete synthetic version, but fail the
        # final pointer replace. The previously active version must survive.
        packages = new_packages(built["rows"])
        new_query = dict(query(), kommunkod="2580", enhet=0, trakt="NEXT")
        with patch("scripts.private_property_versioned_index._activate",
                   side_effect=OSError("test-only pointer hold")):
            try:
                store.publish(version_id="v2", packages=packages,
                              release=built["release"],
                              inventory_envelope=built["envelope"])
            except OSError:
                pass
            else:
                raise AssertionError("activation fault not exercised")
        if (store.root / "active.json").read_bytes() != old_pointer:
            raise AssertionError("failed activation moved pointer")
        if not (store.root / "versions" / "v2" / "catalog.json").is_file():
            raise AssertionError("new complete content was not staged")
        if store.current()["manifest"]["version_id"] != "v1":
            raise AssertionError("staging changed active generation")
        assert_old_unchanged(store, old_pin, old_census)
        # Repeated admission remains possible until the real activation.
        for r in readers:
            if r.search(cases[0], authorized=True) != expected[0]:
                raise AssertionError("old reader blocked during staging")
        observe("new_staged")

        # The complete v2 is activated via the actual atomic pointer replace.
        # Its SQLite projection is prepared while the v1 pointer is active:
        # only this isolated test uses a temporary activation to build the
        # existing projection, then restores v1 before admitting old readers.
        # The production builder API is not changed.
        store.publish(version_id="v2", packages=packages,
                      release=built["release"],
                      inventory_envelope=built["envelope"])
        if store.current()["manifest"]["version_id"] != "v2":
            raise AssertionError("complete version did not activate")
        create_projection(store)
        new_pin = freeze(store)
        new_expected = search(store, new_query, pin=new_pin, authorized=True)
        assert_different(old_pin, new_pin, expected[0], new_expected)
        # With pinned pointer, old requests MUST fail closed after activation,
        # although the pre-existing private bytes remain intact until close.
        for r in readers:
            if r.search(cases[0], authorized=True) != blocked():
                raise AssertionError("old reader still admitted after switch")
        if [digest(Path(p)) for p in (old_projection,)] != [old_digest]:
            raise AssertionError("old immutable original removed")
        observe("after_activation")
        # Closing old handles is the first safe point for old private custody.
        for r in readers:
            r.close()
        if disk_tree(custody)["files"]:
            raise AssertionError("old copies not cleaned")
        observe("old_closed")
        new_envelope = issue(new_pin, 3, private_key=key)
        accept(ledger, new_envelope, trusted_key=pub, expected_generation=3)
        new_reader = SharedLedgerReader(ledger, store, new_envelope,
                                        trusted_key=pub, expected_generation=3)
        if new_reader.search(new_query, authorized=False) != blocked():
            raise AssertionError("new authorization bypass")
        if new_reader.search(new_query, authorized=True) != new_expected:
            raise AssertionError("new generation parity")
        if digest(Path(new_reader.reader._custody.name) / "verified.sqlite3") != new_pin[3]:
            raise AssertionError("new private custody changed")
        observe("new_admitted")
        new_reader.close()
        observe("new_closed")
        if disk_tree(custody)["files"] != 0:
            raise AssertionError("new custody leaked")
        # Never delete the old immutable source automatically: a separate
        # verified retention decision and reader coordination are missing.
        # Cleanup is restricted to obsolete test staging/temp artifacts.
        staged = [p for p in (store.root / "versions").iterdir()
                  if p.name.startswith(".")]
        if staged:
            raise AssertionError("stale staging remains")
        assert_old_unchanged(store, old_pin, old_census)
        observe("temporary_cleaned")
        if tuple(r["phase"] for r in observations) != PHASES:
            raise AssertionError("incomplete checkpoint series")
        if (observations[0]["custody"]["files"] != READERS
                or observations[3]["custody"]["files"] != 0
                or observations[5]["custody"]["files"] != 1
                or observations[-1]["custody"]["files"] != 0):
            raise AssertionError("invalid private lifecycle census")
        return {
            "rows": built["rows"], "readers": READERS,
            "old_projection_sha256": old_pin[3],
            "new_projection_sha256": new_pin[3],
            "distinct": True, "incomplete_rejected": True,
            "atomic_activation": True, "post_switch_old_denials": READERS,
            "new_reference_matches": 1,
            "old_original_retained": True, "custody_cleaned": True,
            "observations": observations, "environment": environment(root),
            "verdict": "finite_synthetic_diagnostic_only",
        }
    finally:
        if new_reader is not None:
            new_reader.close()
        for r in readers:
            r.close()
        tempfile.tempdir = original_tmp


def run(rows):
    plan(rows)
    if platform.system() != "Linux":
        raise RuntimeError("Linux synthetic resource checkpoints only")
    with tempfile.TemporaryDirectory(prefix="synthetic-distinct-generations-") as directory:
        root = Path(directory)
        # The old source is built in a separate process as in prior resource work.
        from scripts.private_property_shared_reader_resource import build
        built = fresh(build, rows, root)
        built["rows"] = rows
        # The release and inventory needed for v2 are carried explicitly from
        # the same validated synthetic v1, not forged at admission.
        with tempfile.TemporaryDirectory(dir=root, prefix="trial-") as work:
            source = SyntheticIndexStore(root / "index")
            active = source.current()
            built["release"] = active["manifest"]["release"]
            built["envelope"] = active["manifest"]["inventory_envelope"]
            report = fresh(serve, root, work, built)
        if Path(work).exists():
            raise AssertionError("trial workspace not removed")
        report["workspace_cleaned"] = True
        print("DISTINCT_SNAPSHOT " + json.dumps(report, sort_keys=True), flush=True)
    if root.exists():
        raise AssertionError("source fixture not removed")
    summary = {"rows": rows, "readers": READERS, "distinct": True,
               "incomplete_rejected": report["incomplete_rejected"],
               "atomic_activation": report["atomic_activation"],
               "old_original_retained": report["old_original_retained"],
               "custody_cleaned": report["custody_cleaned"],
               "workspace_cleaned": True,
               "verdict": "finite_synthetic_diagnostic_only"}
    print("DISTINCT_SNAPSHOT_COMPLETE " + json.dumps(summary, sort_keys=True), flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, required=True, choices=SIZES)
    run(parser.parse_args().rows)
