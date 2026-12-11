#!/usr/bin/env python3
"""Restore the latest complete national harvest state from the local archive chain.

This is an offline, read-only source operation: it never contacts Skogsstyrelsen,
changes archive files, writes to Azure, or publishes customer data.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

# Direct execution sets sys.path[0] to scripts/, not the repository root.
# Add the root explicitly so sibling modules can be imported in CLI/workflow runs.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.audit_national_archive import audit_archive
from scripts.monitor_national import canonical_hash, read_archive_rows


def restore_state(data_dir: str | Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Audit and reconstruct the manifest-selected complete state; fail closed."""
    root = Path(data_dir).resolve()
    audit = audit_archive(root)
    if audit.get("status") != "ok":
        raise RuntimeError("national archive integrity audit did not pass")

    manifest_path = root / "latest-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("status") != "complete":
        raise RuntimeError("national archive manifest is not complete")
    if manifest.get("scope", {}).get("type") != "national":
        raise RuntimeError("manifest does not declare national scope")

    rows = read_archive_rows(root / "snapshots")
    if not rows:
        raise RuntimeError("national archive chain is empty")
    head_name, state = rows[-1]

    archive_ref = manifest.get("archive_snapshot") or {}
    state_ref = manifest.get("latest_complete_state") or {}
    expected_path = f"data/national/snapshots/{head_name}"
    if archive_ref.get("path") != expected_path:
        raise RuntimeError("manifest archive_snapshot does not point to reconstructed chain head")
    if state_ref.get("storage") != "reconstructed_from_archive_chain":
        raise RuntimeError("manifest latest_complete_state storage is unsupported")
    if state_ref.get("head_snapshot") != expected_path:
        raise RuntimeError("manifest latest_complete_state head_snapshot mismatch")

    digest = canonical_hash(state)
    features = (state.get("cutting_notifications") or {}).get("features")
    if not isinstance(features, list):
        raise RuntimeError("reconstructed national state has no feature list")
    if digest != state_ref.get("canonical_sha256") or digest != audit.get("latest_state_sha256"):
        raise RuntimeError("reconstructed state canonical SHA-256 mismatch")
    if len(features) != state_ref.get("records") or len(features) != audit.get("feature_count_latest"):
        raise RuntimeError("reconstructed state record count mismatch")

    report = {
        "status": "complete",
        "source_snapshot_id": manifest.get("snapshot_id"),
        "source_captured_at_utc": manifest.get("captured_at_utc"),
        "source_archive_path": expected_path,
        "record_count": len(features),
        "canonical_sha256": digest,
        "archive_snapshot_count": audit.get("snapshot_file_count"),
        "full_snapshot_count": audit.get("full_snapshot_count"),
        "delta_snapshot_count": audit.get("delta_snapshot_count"),
        "read_only": True,
        "source_archive_modified": False,
        "azure_writes": 0,
        "network_requests": 0,
        "customer_publication": False,
    }
    return state, report


def write_export(state: dict[str, Any], output: str | Path, *, data_dir: str | Path,
                 overwrite: bool = False) -> Path:
    """Atomically write an export outside the source archive; never overwrite by default."""
    destination = Path(output).expanduser().resolve()
    source = Path(data_dir).expanduser().resolve()
    try:
        destination.relative_to(source)
    except ValueError:
        pass
    else:
        raise ValueError("output must be outside data/national; source archive is immutable")
    if destination.exists() and not overwrite:
        raise FileExistsError(f"output already exists (use --overwrite): {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=str(destination.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(state, stream, ensure_ascii=False, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, destination)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/national"))
    parser.add_argument("--output", type=Path, required=True,
                        help="destination outside data/national; existing files are protected")
    parser.add_argument("--overwrite", action="store_true",
                        help="explicitly replace an existing export file")
    args = parser.parse_args()
    try:
        state, report = restore_state(args.data_dir)
        destination = write_export(state, args.output, data_dir=args.data_dir,
                                   overwrite=args.overwrite)
        report["output_path"] = str(destination)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "source_archive_modified": False,
            "azure_writes": 0,
            "network_requests": 0,
            "customer_publication": False,
        }, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
