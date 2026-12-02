#!/usr/bin/env python3
"""Safely synchronize immutable regional monitor snapshots with a durable Git branch.

The history branch is the append-only source for data/snapshots. Files are copied
only when absent; an existing path with different bytes is a hard conflict.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shutil
from pathlib import Path

try:
    from scripts.snapshot_store import read_snapshot_rows
    from scripts.completed_snapshot_store import read_completed_archives
except ModuleNotFoundError:  # Direct execution as scripts/regional_monitor_history.py
    from snapshot_store import read_snapshot_rows
    from completed_snapshot_store import read_completed_archives


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_snapshot_directory(directory: Path) -> dict[str, int]:
    """Fail closed if any stored delta lacks a reconstructable base."""
    directory.mkdir(parents=True, exist_ok=True)
    json_paths = {path.name: path for path in directory.glob("*.json") if path.is_file()}
    reconstructed_json = {name for name, _ in read_snapshot_rows(directory)}
    planned_deltas = 0
    for name, path in json_paths.items():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Unreadable planned snapshot {name}") from exc
        if raw.get("snapshot_format") == "feature-delta-v1":
            planned_deltas += 1
            base = str(raw.get("base_snapshot") or "")
            if base not in json_paths or name not in reconstructed_json:
                raise RuntimeError(f"Planned snapshot chain is incomplete: {name} -> {base}")

    completed_paths = {
        path.name: path for path in directory.glob("completed_*.geojson.gz") if path.is_file()
    }
    reconstructed_completed = {name for name, _ in read_completed_archives(directory)}
    completed_deltas = 0
    for name, path in completed_paths.items():
        try:
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                raw = json.load(stream)
        except (OSError, EOFError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Unreadable completed snapshot {name}") from exc
        if raw.get("snapshot_format") == "completed-feature-delta-v1":
            completed_deltas += 1
            base = str(raw.get("base_snapshot") or "")
            if base not in completed_paths or name not in reconstructed_completed:
                raise RuntimeError(f"Completed snapshot chain is incomplete: {name} -> {base}")

    return {
        "planned_snapshots": len(json_paths),
        "planned_deltas": planned_deltas,
        "completed_snapshots": len(completed_paths),
        "completed_deltas": completed_deltas,
    }


def sync_immutable(source: Path, target: Path) -> dict[str, int]:
    """Copy missing files only; identical existing files are idempotent."""
    source.mkdir(parents=True, exist_ok=True)
    target.mkdir(parents=True, exist_ok=True)
    copied = unchanged = 0
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise RuntimeError(f"Symlinks are not allowed in snapshot history: {path}")
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_symlink():
            raise RuntimeError(f"Symlinks are not allowed in snapshot history target: {destination}")
        if destination.exists():
            if not destination.is_file() or sha256(path) != sha256(destination):
                raise RuntimeError(f"Immutable snapshot conflict at {relative}")
            unchanged += 1
            continue
        shutil.copy2(path, destination)
        if sha256(path) != sha256(destination):
            destination.unlink(missing_ok=True)
            raise RuntimeError(f"Checksum mismatch after copying {relative}")
        copied += 1
    return {"copied": copied, "unchanged": unchanged}


def restore(history_dir: Path, working_dir: Path) -> dict[str, int]:
    before = validate_snapshot_directory(history_dir)
    result = sync_immutable(history_dir, working_dir)
    after = validate_snapshot_directory(working_dir)
    return {**result, **{f"history_{key}": value for key, value in before.items()},
            **{f"working_{key}": value for key, value in after.items()}}


def append(working_dir: Path, history_dir: Path) -> dict[str, int]:
    before = validate_snapshot_directory(working_dir)
    result = sync_immutable(working_dir, history_dir)
    after = validate_snapshot_directory(history_dir)
    return {**result, **{f"working_{key}": value for key, value in before.items()},
            **{f"history_{key}": value for key, value in after.items()}}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("restore", "append"))
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--target-dir", required=True, type=Path)
    args = parser.parse_args()
    result = (restore(args.source_dir, args.target_dir) if args.operation == "restore"
              else append(args.source_dir, args.target_dir))
    print(json.dumps({"operation": args.operation, **result}, sort_keys=True))


if __name__ == "__main__":
    main()
