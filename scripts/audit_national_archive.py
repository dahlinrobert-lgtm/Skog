#!/usr/bin/env python3
"""Read-only integrity and storage benchmark for the national harvest archive."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

try:
    from scripts.monitor_national import apply_delta, canonical_hash, feature_map, read_gzip_json
except ModuleNotFoundError:  # direct execution from the scripts/ directory
    from monitor_national import apply_delta, canonical_hash, feature_map, read_gzip_json


def read_raw(path: Path) -> tuple[dict[str, Any], int]:
    with gzip.open(path, "rb") as stream:
        payload = stream.read()
    value = json.loads(payload.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name}: top-level JSON value is not an object")
    return value, len(payload)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_manifest_payloads(data_dir: Path) -> tuple[dict[str, Any], list[str]]:
    """Verify manifest-declared compressed payload bytes and SHA-256 without writing."""
    manifest_path = data_dir / "latest-manifest.json"
    errors: list[str] = []
    checks: list[dict[str, Any]] = []
    result: dict[str, Any] = {
        "status": "failed",
        "manifest_file": str(manifest_path),
        "checks": checks,
        "errors": errors,
    }

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"latest-manifest.json: unreadable: {type(exc).__name__}: {exc}")
        return result, errors

    if not isinstance(manifest, dict):
        errors.append("latest-manifest.json: top-level JSON value is not an object")
        return result, errors
    if manifest.get("status") != "complete":
        errors.append("latest-manifest.json: status is not complete")

    resolved_data_dir = data_dir.resolve()
    if resolved_data_dir.name != "national" or resolved_data_dir.parent.name != "data":
        errors.append("data directory must be the repository's data/national directory")
        return result, errors
    repo_root = resolved_data_dir.parent.parent
    schema_version = manifest.get("schema_version", 1)
    if schema_version not in (1, 2):
        errors.append(f"latest-manifest.json: unsupported schema_version {schema_version!r}")
        return result, errors

    if schema_version == 2:
        state_ref = manifest.get("latest_complete_state")
        archive_ref = manifest.get("archive_snapshot")
        if not isinstance(state_ref, dict):
            errors.append("latest-manifest.json: missing or invalid latest_complete_state reference")
        else:
            if state_ref.get("storage") != "reconstructed_from_archive_chain":
                errors.append("latest-manifest.json: unsupported latest_complete_state storage")
            if not isinstance(archive_ref, dict) or state_ref.get("head_snapshot") != archive_ref.get("path"):
                errors.append("latest-manifest.json: latest_complete_state head_snapshot must match archive_snapshot.path")
            count = state_ref.get("records")
            if isinstance(count, bool) or not isinstance(count, int) or count < 1:
                errors.append("latest-manifest.json: latest_complete_state.records is missing or invalid")
            digest = state_ref.get("canonical_sha256")
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                errors.append("latest-manifest.json: latest_complete_state.canonical_sha256 is missing or invalid")

    roles = ("archive_snapshot",) if schema_version == 2 else ("latest_complete_state", "archive_snapshot")
    for role in roles:
        reference = manifest.get(role)
        if not isinstance(reference, dict):
            errors.append(f"latest-manifest.json: missing or invalid {role} reference")
            continue

        raw_path = reference.get("path")
        declared_bytes = reference.get("bytes")
        declared_hash = reference.get("sha256")
        if not isinstance(raw_path, str) or not raw_path:
            errors.append(f"latest-manifest.json: {role}.path is missing or invalid")
            continue
        if "\\" in raw_path or raw_path.startswith("/"):
            errors.append(f"latest-manifest.json: unsafe {role}.path {raw_path!r}")
            continue
        parts = raw_path.split("/")
        if any(part in ("", ".", "..") for part in parts) or parts[:2] != ["data", "national"]:
            errors.append(f"latest-manifest.json: unsafe {role}.path {raw_path!r}")
            continue

        if role == "latest_complete_state" and raw_path != "data/national/latest.json.gz":
            errors.append("latest-manifest.json: latest_complete_state must reference data/national/latest.json.gz")
            continue
        if role == "archive_snapshot" and (
            not raw_path.startswith("data/national/snapshots/") or not raw_path.endswith(".json.gz")
        ):
            errors.append(f"latest-manifest.json: archive_snapshot must reference a dated gzip under data/national/snapshots/: {raw_path!r}")
            continue

        relative_path = PurePosixPath(raw_path)
        try:
            payload_path = (repo_root / Path(*relative_path.parts)).resolve(strict=True)
            payload_path.relative_to(resolved_data_dir)
        except (OSError, ValueError):
            errors.append(f"latest-manifest.json: {role}.path is missing or outside data/national: {raw_path!r}")
            continue
        if not payload_path.is_file():
            errors.append(f"latest-manifest.json: {role}.path is not a file: {raw_path!r}")
            continue

        if isinstance(declared_bytes, bool) or not isinstance(declared_bytes, int) or declared_bytes < 0:
            errors.append(f"latest-manifest.json: {role}.bytes is missing or invalid")
            continue
        if not isinstance(declared_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", declared_hash):
            errors.append(f"latest-manifest.json: {role}.sha256 is missing or invalid")
            continue

        actual_bytes = payload_path.stat().st_size
        actual_hash = sha256_file(payload_path)
        bytes_match = actual_bytes == declared_bytes
        hash_match = actual_hash == declared_hash
        check = {
            "role": role,
            "path": raw_path,
            "declared_bytes": declared_bytes,
            "actual_bytes": actual_bytes,
            "bytes_match": bytes_match,
            "declared_sha256": declared_hash,
            "actual_sha256": actual_hash,
            "sha256_match": hash_match,
            "status": "ok" if bytes_match and hash_match else "failed",
        }
        checks.append(check)
        if not bytes_match:
            errors.append(
                f"{role}: byte count mismatch (manifest={declared_bytes}, actual={actual_bytes})"
            )
        if not hash_match:
            errors.append(f"{role}: SHA-256 mismatch")

    expected_checks = 1 if schema_version == 2 else 2
    result["status"] = "ok" if not errors and len(checks) == expected_checks else "failed"
    return result, errors


def audit_archive(data_dir: Path, *, verify_manifest: bool = True) -> dict[str, Any]:
    snapshots_dir = data_dir / "snapshots"
    latest_path = data_dir / "latest.json.gz"
    if not snapshots_dir.is_dir():
        raise RuntimeError(f"Snapshot directory not found: {snapshots_dir}")
    files = sorted(snapshots_dir.glob("*.json.gz"))
    if not files:
        raise RuntimeError("No dated snapshots found")

    states: dict[str, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    try:
        manifest = json.loads((data_dir / "latest-manifest.json").read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            manifest = {}
    except Exception:
        manifest = {}
    if verify_manifest:
        manifest_integrity, manifest_errors = verify_manifest_payloads(data_dir)
        errors.extend(manifest_errors)
    else:
        manifest_integrity = {
            "status": "not_applicable",
            "reason": "Synthetic fixture uses its own WORM manifest contract",
            "checks": [],
            "errors": [],
        }
    seen_checked_at: set[str] = set()

    for path in files:
        try:
            raw, uncompressed_bytes = read_raw(path)
        except Exception as exc:
            errors.append(f"{path.name}: unreadable gzip/JSON: {type(exc).__name__}: {exc}")
            continue

        checked_at = str(raw.get("checked_at") or "")
        if not checked_at:
            errors.append(f"{path.name}: missing checked_at")
        if checked_at in seen_checked_at:
            errors.append(f"{path.name}: duplicate checked_at {checked_at}")
        seen_checked_at.add(checked_at)

        compressed_bytes = path.stat().st_size
        row: dict[str, Any] = {
            "file": path.name,
            "checked_at": checked_at,
            "format": raw.get("snapshot_format", "full"),
            "compressed_bytes": compressed_bytes,
            "uncompressed_bytes": uncompressed_bytes,
            "compressed_mib": round(compressed_bytes / 1024 / 1024, 3),
        }

        if raw.get("snapshot_format") == "feature-delta-v1":
            base_name = str(raw.get("base_snapshot") or "")
            base = states.get(base_name)
            if base is None:
                errors.append(f"{path.name}: missing or invalid base_snapshot {base_name!r}")
                rows.append(row)
                continue
            delta = raw.get("feature_delta") or {}
            before_count = len(feature_map(base))
            declared_before = delta.get("feature_count_before")
            if declared_before != before_count:
                errors.append(
                    f"{path.name}: feature_count_before={declared_before}, reconstructed base has {before_count}"
                )
            try:
                state = apply_delta(base, raw)
            except Exception as exc:
                errors.append(f"{path.name}: delta apply failed: {type(exc).__name__}: {exc}")
                rows.append(row)
                continue
            after_count = len(feature_map(state))
            declared_after = delta.get("feature_count_after")
            if declared_after != after_count:
                errors.append(
                    f"{path.name}: feature_count_after={declared_after}, reconstructed state has {after_count}"
                )
            row.update({
                "base_snapshot": base_name,
                "added": len(delta.get("added") or []),
                "updated": len(delta.get("updated") or []),
                "removed": len(delta.get("removed") or []),
                "feature_count_before": before_count,
                "feature_count_after": after_count,
            })
        else:
            cuts = raw.get("cutting_notifications") or {}
            if not isinstance(cuts.get("features"), list):
                errors.append(f"{path.name}: full snapshot has no feature list")
                rows.append(row)
                continue
            state = raw
            row.update({
                "feature_count_before": None,
                "feature_count_after": len(feature_map(state)),
                "added": None,
                "updated": None,
                "removed": None,
            })

        states[path.name] = state
        row["reconstructed_state_sha256"] = canonical_hash(state)
        rows.append(row)

    latest = None
    latest_uncompressed_bytes = None
    latest_features: dict[str, dict[str, Any]] = {}
    latest_hash = ""
    # Schema v2 treats the dated archive chain as authoritative. A legacy
    # latest.json.gz may remain in Git history/tree during migration, but it is
    # deliberately ignored so a stale duplicate cannot invalidate the new head.
    if manifest.get("schema_version", 1) == 1 and latest_path.is_file():
        try:
            latest, latest_uncompressed_bytes = read_raw(latest_path)
            latest_features = feature_map(latest)
            latest_hash = canonical_hash(latest)
        except Exception as exc:
            errors.append(f"latest.json.gz: unreadable: {type(exc).__name__}: {exc}")

    valid_rows = [row for row in rows if row["file"] in states]
    valid_rows.sort(key=lambda row: row["checked_at"] or row["file"])
    latest_archive = states.get(valid_rows[-1]["file"]) if valid_rows else None
    manifest_archive = next(
        (item for item in manifest_integrity["checks"] if item["role"] == "archive_snapshot"),
        None,
    )
    if latest_archive is not None and manifest_archive is not None:
        expected_archive_path = (
            data_dir.resolve() / "snapshots" / valid_rows[-1]["file"]
        ).relative_to(data_dir.resolve().parent.parent).as_posix()
        if manifest_archive["path"] != expected_archive_path:
            message = "latest-manifest.json archive_snapshot does not reference the latest dated archive snapshot"
            errors.append(message)
            manifest_integrity["errors"].append(message)
            manifest_integrity["status"] = "failed"
    reconstructed_hash = canonical_hash(latest_archive) if latest_archive is not None else ""
    if latest is None and latest_archive is not None:
        latest_features = feature_map(latest_archive)
    if latest is not None:
        latest_matches_archive = bool(latest_archive is not None and reconstructed_hash == latest_hash)
        if latest_archive is not None and not latest_matches_archive:
            errors.append("latest.json.gz does not match the last reconstructed dated archive state")
    else:
        latest_matches_archive = bool(latest_archive is not None)
    if verify_manifest and manifest.get("schema_version", 1) == 2 and latest_archive is not None:
        state_ref = manifest.get("latest_complete_state") or {}
        state_checks = (
            ("canonical_sha256", state_ref.get("canonical_sha256"), reconstructed_hash),
            ("records", state_ref.get("records"), len(feature_map(latest_archive))),
        )
        state_matches = True
        for field, declared, actual in state_checks:
            if declared != actual:
                message = f"latest-manifest.json {field} does not match reconstructed latest state"
                errors.append(message)
                manifest_integrity["errors"].append(message)
                state_matches = False
        if not state_matches:
            manifest_integrity["status"] = "failed"
        latest_matches_archive = state_matches
    if verify_manifest and manifest.get("schema_version", 1) == 1 and latest is None:
        errors.append("latest.json.gz is required by manifest schema_version 1")

    full_rows = [row for row in valid_rows if row["format"] != "feature-delta-v1"]
    delta_rows = [row for row in valid_rows if row["format"] == "feature-delta-v1"]
    total_compressed = sum(row["compressed_bytes"] for row in rows)
    total_uncompressed = sum(row["uncompressed_bytes"] for row in rows)
    total_delta_bytes = sum(row["compressed_bytes"] for row in delta_rows)
    total_full_bytes = sum(row["compressed_bytes"] for row in full_rows)
    latest_size = (
        latest_path.stat().st_size
        if latest_path.is_file() and manifest.get("schema_version", 1) == 1
        else 0
    )

    return {
        "status": "failed" if errors else "ok",
        "data_dir": str(data_dir),
        "manifest_integrity": manifest_integrity,
        "snapshot_file_count": len(files),
        "valid_snapshot_count": len(valid_rows),
        "full_snapshot_count": len(full_rows),
        "delta_snapshot_count": len(delta_rows),
        "feature_count_latest": len(latest_features),
        "latest_compressed_bytes": latest_size,
        "latest_uncompressed_bytes": latest_uncompressed_bytes,
        "dated_snapshots_compressed_bytes": total_compressed,
        "dated_snapshots_uncompressed_bytes": total_uncompressed,
        "dated_full_compressed_bytes": total_full_bytes,
        "dated_delta_compressed_bytes": total_delta_bytes,
        "latest_matches_last_dated_snapshot": latest_matches_archive,
        "latest_state_sha256": reconstructed_hash if latest is None else latest_hash,
        "snapshots": rows,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/national"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit_archive(args.data_dir)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
