#!/usr/bin/env python3
"""Build and verify a deterministic synthetic full/delta chain for Azure WORM tests.

No source data is read. All features are fabricated and explicitly synthetic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from scripts.audit_national_archive import audit_archive
from scripts.monitor_national import create_delta, write_gzip_json


def _feature(identifier: str, status: str, x: float) -> dict[str, Any]:
    return {
        "type": "Feature",
        "id": identifier,
        "properties": {
            "OBJECTID": identifier,
            "status": status,
            "synthetic_fixture": True,
        },
        "geometry": {"type": "Point", "coordinates": [x, 63.7]},
    }


def _snapshot(checked_at: str, features: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "checked_at": checked_at,
        "scope": "SYNTHETIC TEST DATA ONLY — not Skogsstyrelsen source data",
        "source": "synthetic://national-harvest-worm-fixture",
        "cutting_notifications": {
            "status": "ok",
            "url": "synthetic://national-harvest-worm-fixture",
            "query_scope": {"where": "synthetic", "coverage": "fabricated fixture"},
            "count": len(features),
            "features": features,
        },
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_fixture(output_dir: Path, blob_prefix: str) -> dict[str, Any]:
    if output_dir.exists():
        shutil.rmtree(output_dir)
    snapshots_dir = output_dir / "snapshots"
    snapshots_dir.mkdir(parents=True)

    full_name = "20260101T000000Z.json.gz"
    delta_one_name = "20260102T000000Z.json.gz"
    delta_two_name = "20260103T000000Z.json.gz"

    full = _snapshot("2026-01-01T00:00:00Z", [
        _feature("SYN-001", "new", 20.0),
        _feature("SYN-002", "new", 21.0),
    ])
    state_one = _snapshot("2026-01-02T00:00:00Z", [
        _feature("SYN-001", "updated", 20.5),
        _feature("SYN-003", "new", 22.0),
    ])
    state_two = _snapshot("2026-01-03T00:00:00Z", [
        _feature("SYN-001", "updated-again", 20.7),
        _feature("SYN-003", "new", 22.0),
        _feature("SYN-004", "new", 23.0),
    ])

    write_gzip_json(snapshots_dir / full_name, full)
    write_gzip_json(snapshots_dir / delta_one_name, create_delta(full, state_one, full_name))
    write_gzip_json(snapshots_dir / delta_two_name, create_delta(state_one, state_two, delta_one_name))
    write_gzip_json(output_dir / "latest.json.gz", state_two)

    payload_paths = [
        snapshots_dir / full_name,
        snapshots_dir / delta_one_name,
        snapshots_dir / delta_two_name,
        output_dir / "latest.json.gz",
    ]
    manifest = {
        "schema": "national-harvest-worm-synthetic-chain-v1",
        "synthetic_only": True,
        "source_data_used": False,
        "blob_prefix": blob_prefix,
        "snapshot_chain": [full_name, delta_one_name, delta_two_name],
        "objects": [
            {
                "file": path.relative_to(output_dir).as_posix(),
                "blob_name": f"{blob_prefix}/{path.relative_to(output_dir).as_posix()}",
                "byte_count": path.stat().st_size,
                "sha256": _sha256(path),
            }
            for path in payload_paths
        ],
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    report = audit_archive(output_dir, verify_manifest=False)
    if report["status"] != "ok" or not report["latest_matches_last_dated_snapshot"]:
        raise RuntimeError(f"Synthetic chain failed local archive audit: {report['errors']}")
    if report["full_snapshot_count"] != 1 or report["delta_snapshot_count"] != 2:
        raise RuntimeError("Synthetic fixture did not produce exactly one full and two delta snapshots")
    return {"manifest": manifest, "audit": report}


def verify_fixture(output_dir: Path) -> dict[str, Any]:
    manifest_path = output_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema") != "national-harvest-worm-synthetic-chain-v1":
        raise RuntimeError("Unexpected synthetic manifest schema")
    if manifest.get("synthetic_only") is not True or manifest.get("source_data_used") is not False:
        raise RuntimeError("Fixture is not explicitly marked synthetic-only")
    for item in manifest.get("objects", []):
        path = output_dir / item["file"]
        if not path.is_file():
            raise RuntimeError(f"Missing restored object: {item['file']}")
        if path.stat().st_size != item["byte_count"]:
            raise RuntimeError(f"Byte count mismatch: {item['file']}")
        if _sha256(path) != item["sha256"]:
            raise RuntimeError(f"SHA-256 mismatch: {item['file']}")
    report = audit_archive(output_dir, verify_manifest=False)
    if report["status"] != "ok" or not report["latest_matches_last_dated_snapshot"]:
        raise RuntimeError(f"Restored archive audit failed: {report['errors']}")
    if report["full_snapshot_count"] != 1 or report["delta_snapshot_count"] != 2:
        raise RuntimeError("Restored chain does not contain one full and two deltas")
    return {"status": "ok", "objects_verified": len(manifest["objects"]), "audit": report}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--blob-prefix", required=True)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        result = verify_fixture(args.output_dir)
    else:
        result = build_fixture(args.output_dir, args.blob_prefix)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
