#!/usr/bin/env python3
"""Prepare a bounded GeoJSON event sample from the verified national archive chain.

This utility never queries the source, modifies archive files, or writes to Azure.
It refuses to select events unless the entire dated full/delta chain and manifest
reconcile to the latest complete state.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from scripts.audit_national_archive import audit_archive
from scripts.monitor_national import read_archive_rows

ALLOWED_MUNICIPALITIES = ("2580", "2582")
PROPERTY_ALLOWLIST = (
    "OBJECTID", "Beteckn", "Kommunnr", "Kommun", "Avvdatum", "Inkomdatum",
    "AnmaldHa", "Avverktyp", "ArendeStatus", "Lan",
)


def _municipality_code(feature: dict[str, Any]) -> str:
    props = feature.get("properties") or {}
    value = props.get("Kommunnr")
    if value in (None, ""):
        return ""
    try:
        return str(int(value)).zfill(4)
    except (TypeError, ValueError):
        return str(value).strip().zfill(4)


def prepare_events(
    data_dir: str | Path,
    *,
    municipalities: tuple[str, ...] = ALLOWED_MUNICIPALITIES,
) -> dict[str, Any]:
    selected = tuple(str(code).zfill(4) for code in municipalities)
    if not selected or len(selected) != len(set(selected)):
        raise ValueError("municipality selection must be non-empty and unique")
    if any(code not in ALLOWED_MUNICIPALITIES for code in selected):
        raise ValueError("pilot is restricted to municipalities 2580 and 2582")

    root = Path(data_dir)
    audit = audit_archive(root)
    if audit.get("status") != "ok" or audit.get("manifest_integrity", {}).get("status") != "ok":
        raise RuntimeError("national archive integrity audit did not pass")
    rows = read_archive_rows(root / "snapshots")
    if not rows:
        raise RuntimeError("national archive chain is empty")
    latest_name, latest_state = rows[-1]
    manifest = json.loads((root / "latest-manifest.json").read_text(encoding="utf-8"))
    archive_ref = manifest.get("archive_snapshot") or {}
    state_ref = manifest.get("latest_complete_state") or {}
    if archive_ref.get("path") != f"data/national/snapshots/{latest_name}":
        raise RuntimeError("manifest does not point to the reconstructed archive head")
    if state_ref.get("canonical_sha256") != audit.get("latest_state_sha256"):
        raise RuntimeError("manifest canonical hash does not match reconstructed state")
    features = (latest_state.get("cutting_notifications") or {}).get("features")
    if not isinstance(features, list):
        raise RuntimeError("reconstructed national state has no feature list")

    counts = {code: 0 for code in selected}
    output = []
    skipped_missing_geometry = 0
    for feature in features:
        if not isinstance(feature, dict):
            raise RuntimeError("national state contains a malformed feature")
        code = _municipality_code(feature)
        if code not in counts:
            continue
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            skipped_missing_geometry += 1
            continue
        props = feature.get("properties") or {}
        safe_props = {key: props[key] for key in PROPERTY_ALLOWLIST if key in props}
        event_id = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
        if event_id in (None, ""):
            raise RuntimeError("selected national event has no stable identifier")
        output.append({
            "type": "Feature",
            "id": str(event_id),
            "properties": safe_props,
            "geometry": geometry,
        })
        counts[code] += 1

    if any(counts[code] == 0 for code in selected):
        raise RuntimeError("no polygon events available for every selected municipality")
    output.sort(key=lambda item: (str(item["properties"].get("Kommunnr") or ""), item["id"]))
    return {
        "status": "complete",
        "source_snapshot_id": manifest.get("snapshot_id"),
        "source_captured_at_utc": manifest.get("captured_at_utc"),
        "source_record_count": audit.get("feature_count_latest"),
        "source_state_sha256": audit.get("latest_state_sha256"),
        "municipalities": list(selected),
        "selected_polygon_counts": counts,
        "skipped_non_polygon_or_missing_geometry": skipped_missing_geometry,
        "event_count": len(output),
        "geojson": {"type": "FeatureCollection", "features": output},
        "read_only": True,
        "archive_modified": False,
        "azure_writes": 0,
        "customer_publication": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/national"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = prepare_events(args.data_dir)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(result["geojson"], ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )
        result.pop("geojson")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        }, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
