"""Bounded observation of installed dependency bytes; no install or attestation.

Compare fresh observed package fingerprints only after owner-reviewed pinning.
RECORD-derived installed files are not original wheel archives or OS libs.
"""
import base64
import hashlib
from importlib.metadata import distribution
from pathlib import Path
import platform
import sys

PACKAGES = {"shapely": "2.2.0", "pyproj": "3.8.0", "jsonschema": "4.26.0",
            "numpy": "2.6.0", "attrs": "26.1.0", "referencing": "0.37.0",
            "rpds-py": "2026.12.2", "jsonschema-specifications": "2025.9.1",
            "certifi": "2026.11.20"}
GEOS = "3.14.1"
PROJ = "9.8.1"
PROJ_DB_SHA256 = "757fb871cfd6192c3e246967e179873f8372f89fcd6cacc2878c895e86d1a194"
MAX_TOTAL = 256*1024*1024
MAX_FILE = 64*1024*1024
MAX_FILES = 20_000
CHUNK = 64*1024


def need(ok):
    if not ok:
        raise ValueError("combined_runtime_hold")


def file_digest(path, expected_size, budget):
    need(type(expected_size) is int and 0 <= expected_size <= MAX_FILE
         and budget["bytes"] + expected_size <= MAX_TOTAL)
    h = hashlib.sha256()
    count = 0
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(min(CHUNK, expected_size-count+1))
            if not chunk:
                break
            count += len(chunk)
            need(count <= expected_size)
            h.update(chunk)
    need(count == expected_size)
    budget["bytes"] += count
    return h


def fingerprint_distribution(dist, budget):
    """Verify all hashed, package-root relative RECORD entries.

    Exclude unrecorded pyc/RECORD and out-of-root console scripts, count both.
    Reject duplicate or symlinked paths, bad hash, size or budget. Never report
    paths or individual file contents. No claim OS/shared-library completeness.
    """
    root = Path(dist.locate_file("")).resolve(strict=True)
    records = dist.files
    need(records is not None and 0 < len(records) <= MAX_FILES)
    h = hashlib.sha256()
    seen = set()
    verified = skipped = outside = 0
    for item in sorted(records, key=str):
        key = str(item)
        need(key not in seen)
        seen.add(key)
        rel = Path(key)
        if rel.is_absolute() or ".." in rel.parts:
            outside += 1
            continue
        if item.hash is None:
            skipped += 1
            continue
        need(item.hash.mode == "sha256" and item.size is not None)
        path = Path(dist.locate_file(item))
        need(path.resolve(strict=True) == root / rel and path.is_file())
        budget["files"] += 1
        need(budget["files"] <= MAX_FILES)
        digest = file_digest(path, item.size, budget)
        value = base64.urlsafe_b64encode(digest.digest()).decode("ascii").rstrip("=")
        need(value == item.hash.value)
        h.update((key + "\0" + str(item.size) + "\0" + digest.hexdigest() + "\n").encode())
        verified += 1
    need(verified > 0)
    return {"installed_files_sha256": h.hexdigest(), "verified_files": verified,
            "unhashed_entries": skipped, "outside_root_entries": outside}


def observe_runtime():
    """Only on pre-installed GIS CI host; no network, no wheel retrieval."""
    report = {"status": "HOLD", "reason": "runtime_observation_hold",
              "runtime_identity_qualified": False, "data_read_authorized": False,
              "publication_authorized": False}
    try:
        need(platform.system() == "Linux" and platform.machine() == "x86_64"
             and sys.implementation.name == "cpython" and sys.version_info[:2] == (3,12))
        import pyproj
        import shapely
        pyproj.network.set_network_enabled(False)
        need(not pyproj.network.is_network_enabled() and shapely.geos_version_string == GEOS
             and pyproj.proj_version_str == PROJ)
        db = Path(pyproj.datadir.get_data_dir()) / "proj.db"
        budget = {"bytes": 0, "files": 0}
        need(file_digest(db, db.stat().st_size, budget).hexdigest() == PROJ_DB_SHA256)
        packages = {}
        for name, expected in PACKAGES.items():
            dist = distribution(name)
            need(dist.version == expected)
            packages[name] = {"version": dist.version, **fingerprint_distribution(dist, budget)}
        report.update(status="PASS_RUNTIME_OBSERVATION_ONLY", reason="record_bytes_and_prior_versions_match",
                      python_version=platform.python_version(), geos=GEOS, proj=PROJ,
                      proj_db_sha256=PROJ_DB_SHA256, proj_network=False,
                      packages=packages, verified_bytes=budget["bytes"], verified_files=budget["files"])
    except Exception:
        pass
    return report


if __name__ == "__main__":
    import json
    from .samrad_history_host import apply_host_limits
    apply_host_limits()
    result = observe_runtime()
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["status"] == "PASS_RUNTIME_OBSERVATION_ONLY" else 1)
