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
from scripts.private_property_shared_reader_comparison import public
from scripts.private_property_ed25519_ledger import accept, provision
from scripts.private_property_ed25519_pin import issue
from scripts.private_property_reusable_snapshot_probe import blocked
from scripts.private_property_shared_ledger_reader import SharedLedgerReader
from scripts.private_property_sqlite_selective_probe import create_projection
from scripts.private_property_streaming_probe import freeze, search
from scripts.private_property_versioned_index import SyntheticIndexStore
from scripts.lantmateriet_inventory_envelope import build_inventory_envelope
from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
from scripts.lantmateriet_national_release import NationalReleaseStore
from tests.test_private_property_reference_catalog import package, query, row

SIZES = (200, 200000)
READERS = 4
PHASES = (
    "old_admitted", "new_incomplete_rejected", "new_staged",
    "after_activation", "old_denied", "old_closed", "new_admitted",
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
    """Complete independent synthetic values and distinct provenance digests."""
    half = rows // 2
    result = {}
    for code, letter in (("2580", "c"), ("2582", "d")):
        records = [row(code=code, fid=i + 1,
                       ref=f"SYNTHETIC-NEW-{code}-{i}",
                       unit=i, tract="NEXT")
                   for i in range(half)]
        for record in records:
            record["source"]["archive_sha256"] = letter * 64
        pkg = package(records, code)
        pkg["archive_sha256"] = letter * 64
        result[code] = pkg
    return result


def next_release(work, packages):
    """Build matching fully synthetic municipal and national provenance."""
    inventory = build_inventory_envelope(
        source_id="lantmateriet.fastighetsindelning",
        collection_id="fastighetsindelning-nedladdning-vektor",
        inventory_run_id="synthetic-distinct-generation-v2",
        created_at="2026-12-16T00:00:00Z",
        items=[{"municipality_code": code,
                "asset_key": "synthetic-new-" + code, "bytes": 200}
               for code in sorted(packages)],
    )
    municipal = MunicipalPublicationStore(work / "next-municipal")
    for code, pkg in packages.items():
        municipal.publish(
            municipality_code=code, version_id="v2",
            run_id="distinct-" + code, source_sha256=pkg["archive_sha256"],
            schema_version=1, layer_count=7,
            total_layer_rows=len(pkg["rows"]), validation_status="complete",
        )
    release = NationalReleaseStore(work / "next-national", municipal).publish(
        release_id="distinct-v2", inventory_envelope=inventory,
    )
    return release, inventory


def validate_staged(store):
    """Validate immutable v2 prior to activation without moving active pointer."""
    folder = store.root / "versions" / "v2"
    manifest_bytes = (folder / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    catalog_bytes = (folder / "catalog.json").read_bytes()
    catalog = json.loads(catalog_bytes)
    if (manifest.get("version_id") != "v2"
            or manifest.get("status") != "complete"
            or hashlib.sha256(catalog_bytes).hexdigest() != manifest.get("catalog_sha256")
            or catalog.get("source_row_count") != manifest.get("source_row_count")
            or catalog.get("packages") != manifest.get("packages")):
        raise AssertionError("invalid unactivated complete generation")
    store._validate_bound(catalog, manifest["release"], manifest["inventory_envelope"])
    return {"catalog": catalog, "manifest": manifest}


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
        packages = new_packages(built["rows"])
        release, inventory = next_release(work, packages)
        partial = new_packages(built["rows"])
        partial["2582"]["status"] = "partial"
        old_pointer = (store.root / "active.json").read_bytes()
        try:
            store.publish(version_id="v2", packages=partial,
                          release=release,
                          inventory_envelope=inventory)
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
        new_query = dict(query(), kommunkod="2580", enhet=0, trakt="NEXT")
        with patch("scripts.private_property_versioned_index._activate",
                   side_effect=OSError("test-only pointer hold")):
            try:
                store.publish(version_id="v2", packages=packages,
                              release=release,
                              inventory_envelope=inventory)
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
        # Existing projection builder expects current(). Substitute the
        # validated staged v2 only inside this offline experiment. The actual
        # active pointer remains v1 until the complete projection exists.
        staged = validate_staged(store)
        with patch.object(store, "current", return_value=staged):
            create_projection(store)
        if (store.root / "active.json").read_bytes() != old_pointer:
            raise AssertionError("projection staging changed active pointer")
        assert_old_unchanged(store, old_pin, old_census)
        observe("new_staged")

        # Existing publisher performs the single atomic activation after
        # complete original, manifest and SQLite derivative are all staged.
        store.publish(version_id="v2", packages=packages,
                      release=release, inventory_envelope=inventory)
        if store.current()["manifest"]["version_id"] != "v2":
            raise AssertionError("complete version did not activate")
        new_pin = freeze(store)
        new_expected = search(store, new_query, pin=new_pin, authorized=True)
        assert_different(old_pin, new_pin, expected[0], new_expected)
        # Old private snapshots remain byte-identical immediately following
        # activation. A subsequent search using an old pin must fail closed;
        # existing reader policy closes private custody on that denial.
        if (disk_tree(custody)["files"] != READERS
                or any(digest(Path(r.reader._custody.name) / "verified.sqlite3") != old_digest
                       for r in readers)):
            raise AssertionError("old private custody lost at activation")
        if digest(old_projection) != old_digest:
            raise AssertionError("old immutable original removed")
        observe("after_activation")
        for r in readers:
            if r.search(cases[0], authorized=True) != blocked():
                raise AssertionError("old reader still admitted after switch")
        observe("old_denied")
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
                or observations[3]["custody"]["files"] != READERS
                or observations[4]["custody"]["files"] != 0
                or observations[6]["custody"]["files"] != 1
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
        with tempfile.TemporaryDirectory(dir=root, prefix="trial-") as work:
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
