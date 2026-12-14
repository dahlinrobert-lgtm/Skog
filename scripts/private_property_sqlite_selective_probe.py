"""Isolated synthetic SQLite comparison, NOT a serving or security replacement.

The alternative intentionally runs the existing full validation first. This
proves parity of selective SQLite lookup under the original safety boundary,
but cannot establish a memory-saving production architecture.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_inventory_envelope import canonical_json
from scripts.private_property_perf_probe import invoke, summarized
from scripts.private_property_search_index import normalize
from scripts.private_property_serving_perf import rss_mib
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import query

SIZES = (100, 1000, 10000)
SCHEMA = """
CREATE TABLE entries (
 ordinal INTEGER PRIMARY KEY,
 ref TEXT, package TEXT NOT NULL, archive TEXT NOT NULL,
 layer TEXT NOT NULL, fid INTEGER NOT NULL,
 code TEXT NOT NULL, tract TEXT NOT NULL, block TEXT NOT NULL,
 unit INTEGER NOT NULL, payload TEXT NOT NULL,
 UNIQUE(package,archive,layer,fid)
);
CREATE INDEX lookup_key ON entries(code,tract,block,unit);
CREATE INDEX lookup_reference ON entries(ref,ordinal);
"""


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def create_projection(store):
    """Parent only: build a separate immutable synthetic derivative."""
    active = store.current()
    if active is None:
        raise ValueError("missing active version")
    catalog, manifest = active["catalog"], active["manifest"]
    directory = store.root / "versions" / manifest["version_id"]
    destination = directory / "experimental-selective.sqlite3"
    seal_path = directory / "experimental-selective.seal.json"
    staging = directory / "experimental-selective.stage.sqlite3"
    if any(p.exists() for p in (destination, seal_path, staging)):
        raise ValueError("experiment must be create-only")
    db = sqlite3.connect(staging)
    try:
        db.executescript(SCHEMA)
        ordinal = 0
        for ref, records in catalog["references"].items():
            for record in records:
                insert(db, ordinal, ref, record)
                ordinal += 1
        for record in catalog["unresolved"]:
            insert(db, ordinal, None, record)
            ordinal += 1
        if ordinal != catalog["source_row_count"]:
            raise ValueError("incomplete projection")
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("bad SQLite projection")
    finally:
        db.close()
    try:
        seal = {
            "format": "offline-synthetic-v1",
            "version_id": manifest["version_id"],
            "manifest_sha256": sha((directory / "manifest.json").read_bytes()),
            "catalog_sha256": manifest["catalog_sha256"],
            "sqlite_sha256": sha(staging.read_bytes()),
            "source_row_count": ordinal,
        }
        with seal_path.open("xb") as writer:
            writer.write(canonical_json(seal))
        staging.rename(destination)
    finally:
        staging.unlink(missing_ok=True)
    return destination


def insert(db, ordinal, ref, record):
    src = record["source"]
    db.execute("INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
        ordinal, ref, src["package_municipality_code"], src["archive_sha256"],
        src["layer"], src["fid"], record["kommunkod"],
        normalize(record["trakt"]), normalize(record["block"]),
        record["enhet"], canonical_json(record).decode("utf-8")))


def checked_db(store):
    """Revalidate existing pointer, manifest, complete scope, SHA and provenance."""
    active = store.current()  # Deliberately preserves the original complete JSON gate.
    if active is None:
        raise ValueError("no active version")
    catalog, manifest = active["catalog"], active["manifest"]
    directory = store.root / "versions" / manifest["version_id"]
    seal = json.loads((directory / "experimental-selective.seal.json").read_bytes())
    expected = {
        "format": "offline-synthetic-v1",
        "version_id": manifest["version_id"],
        "manifest_sha256": sha((directory / "manifest.json").read_bytes()),
        "catalog_sha256": manifest["catalog_sha256"],
        "source_row_count": catalog["source_row_count"],
    }
    if type(seal) is not dict or set(seal) != set(expected) | {"sqlite_sha256"}:
        raise ValueError("invalid projection seal")
    if any(seal[key] != value for key, value in expected.items()):
        raise ValueError("projection seal does not match release")
    if type(seal["sqlite_sha256"]) is not str or len(seal["sqlite_sha256"]) != 64:
        raise ValueError("invalid projection digest")
    path = directory / "experimental-selective.sqlite3"
    if sha(path.read_bytes()) != seal["sqlite_sha256"]:
        raise ValueError("altered projection bytes")
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        db.execute("PRAGMA query_only=ON")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity check failed")
        expected_counts = {
            code: entry["source_row_count"]
            for code, entry in catalog["packages"].items()
        }
        counts = dict(db.execute("SELECT package,COUNT(*) FROM entries GROUP BY package"))
        if counts != expected_counts:
            raise ValueError("SQLite per-package census mismatch")
        if db.execute("SELECT COUNT(*) FROM entries").fetchone()[0] != catalog["source_row_count"]:
            raise ValueError("SQLite global census mismatch")
        # A digest-only check is insufficient: preserve every full source representation.
        for ref, pkg, archive, layer, fid, code, tract, block, unit, payload in db.execute(
            "SELECT ref,package,archive,layer,fid,code,tract,block,unit,payload FROM entries"
        ):
            record = json.loads(payload)
            src = record["source"]
            if (pkg, archive, layer, fid) != (
                    src["package_municipality_code"], src["archive_sha256"],
                    src["layer"], src["fid"]):
                raise ValueError("source provenance mismatch")
            if pkg != code or archive != catalog["packages"][pkg]["archive_sha256"]:
                raise ValueError("release provenance mismatch")
            if (record["registerenhetsreferens"],record["kommunkod"],
                    normalize(record["trakt"]),normalize(record["block"]),record["enhet"]) != (
                    ref,code,tract,block,unit):
                raise ValueError("source signatures mismatch")
        return active, db
    except Exception:
        db.close()
        raise


def selective_lookup(db, catalog, designation):
    code = designation["kommunkod"]
    if code not in catalog["packages"]:
        return {"status":"blocked","candidates":[],
                "unresolved_matching_features":[],"ambiguous_reasons":[]}
    key = (code,normalize(designation["trakt"]),normalize(designation["block"]),
           designation["enhet"])
    matches = db.execute(
        "SELECT ref,payload FROM entries WHERE code=? AND tract=? AND block=? AND unit=? ORDER BY ordinal",
        key).fetchall()
    refs = {ref for ref, _ in matches if ref is not None}
    candidates = []
    reasons = []
    for ref in sorted(refs):
        records = [json.loads(r[0]) for r in db.execute(
            "SELECT payload FROM entries WHERE ref=? ORDER BY ordinal",(ref,))]
        signatures = {(r["kommunkod"],normalize(r["trakt"]),
                       normalize(r["block"]),r["enhet"]) for r in records}
        if len(signatures) > 1:
            reasons.append("reference_has_multiple_component_signatures")
        candidates.append({"reference":ref,"representations":records})
    unresolved = [json.loads(payload) for ref,payload in matches if ref is None]
    if len(refs) > 1:
        reasons.append("multiple_registerenhetsreferenser")
    if refs and unresolved:
        reasons.append("matching_features_without_reference")
    status = ("ambiguous" if reasons else "candidate" if refs else
              "missing_reference" if unresolved else "no_match_in_synthetic_scope")
    return {"status":status,"candidates":candidates,
            "unresolved_matching_features":unresolved,
            "ambiguous_reasons":sorted(set(reasons))}


KEYS = ("status","candidates","unresolved_matching_features","ambiguous_reasons")


def compare(store, designation):
    start = time.perf_counter_ns()
    baseline = invoke(store, designation)
    json_ms = (time.perf_counter_ns() - start) / 1e6
    start = time.perf_counter_ns()
    try:
        active, db = checked_db(store)
        try:
            alternative = selective_lookup(db, active["catalog"], designation)
        finally:
            db.close()
    except (ValueError,TypeError,KeyError,OSError,UnicodeError,RecursionError,
            IndexError,sqlite3.Error):
        alternative = {"status":"blocked","candidates":[],
                       "unresolved_matching_features":[],"ambiguous_reasons":[]}
    sqlite_ms = (time.perf_counter_ns() - start) / 1e6
    if {k:baseline[k] for k in KEYS} != alternative:
        raise AssertionError("SQLite result differs from existing complete JSON search")
    return json_ms, sqlite_ms


def reader(root, n):
    store = SyntheticIndexStore(root)
    cases = [dict(query(),enhet=n-1),dict(query(),enhet=n),
             dict(query(),kommunkod="9999")]
    before = rss_mib("VmRSS")
    timings = [compare(store, designation) for designation in cases]
    with patch.object(SyntheticIndexStore,"search_current",
                      side_effect=AssertionError("unauthorized index read")):
        denied = invoke(store,cases[0],authorized=False)
    if denied["status"] != "blocked" or denied["reason"] != "offline_capability_required":
        raise AssertionError("authorization denial failed")
    catalog_path = root / "versions" / "v1" / "catalog.json"
    original = Path.read_bytes
    with patch.object(Path,"read_bytes",
                      lambda p: b"{}" if p == catalog_path else original(p)):
        if invoke(store,cases[0])["status"] != "blocked":
            raise AssertionError("tampered JSON allowed")
        try:
            checked_db(store)
        except (ValueError,KeyError,TypeError):
            pass
        else:
            raise AssertionError("projection bypassed original JSON integrity gate")
    return {"status":"complete_synthetic_only","rows":2*n,
            "parity_cases":len(cases),"denial_and_integrity_tests":"passed",
            "reader_start_rss_mib":before,"reader_peak_rss_mib":rss_mib(),
            "json_ms":summarized([x[0] for x in timings]),
            "sqlite_ms":summarized([x[1] for x in timings]),
            "cache_enabled":False,"customer_publication":False,
            "limitation":"SQLite comparator still fully validates JSON on every call; no RSS reduction demonstrated"}


def parent():
    from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
    from scripts.lantmateriet_national_release import NationalReleaseStore
    from tests.test_private_property_versioned_index import VersionedIndexTests
    from tests.test_private_property_reference_catalog import row,package
    for n in SIZES:
        fixture = VersionedIndexTests()
        fixture.setUp()
        try:
            root = Path(fixture.temp.name)
            # Keep the new scaled fixture separate from VersionedIndexTests.setUp().
            municipal = MunicipalPublicationStore(root/"reader-municipal")
            national = NationalReleaseStore(root/"reader-national",municipal)
            packages = {}
            for code in ("2580","2582"):
                pkg = package([row(code=code,fid=i+1,
                                   ref=f"SYNTHETIC-{code}-{i}",unit=i)
                               for i in range(n)],code)
                packages[code] = pkg
                municipal.publish(municipality_code=code,version_id="v1",
                                  run_id="sqlite-"+code,source_sha256=pkg["archive_sha256"],
                                  schema_version=1,layer_count=7,total_layer_rows=n,
                                  validation_status="complete")
            release = national.publish(release_id="sqlite-v1",
                                       inventory_envelope=fixture.envelope)
            store = SyntheticIndexStore(root/"index")
            store.publish(version_id="v1",packages=packages,release=release,
                          inventory_envelope=fixture.envelope)
            create_projection(store)
            result = subprocess.run(
                [sys.executable,"-m","scripts.private_property_sqlite_selective_probe",
                 "--reader",str(store.root),str(n)],
                capture_output=True,text=True,check=True,timeout=120)
            report = json.loads(result.stdout)
            if report["denial_and_integrity_tests"] != "passed":
                raise AssertionError("incomplete test result")
            print(json.dumps(report,sort_keys=True),flush=True)
        finally:
            fixture.doCleanups()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reader",type=Path)
    parser.add_argument("n",nargs="?",type=int)
    args = parser.parse_args()
    if args.reader is None:
        if args.n is not None:
            parser.error("n only supported with --reader")
        parent()
    else:
        if args.n not in SIZES:
            parser.error("unsupported bounded fixture size")
        print(json.dumps(reader(args.reader,args.n),sort_keys=True))


if __name__ == "__main__":
    main()
