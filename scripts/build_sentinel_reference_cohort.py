#!/usr/bin/env python3
"""Build a read-only candidate inventory for retrospective Sentinel calibration.

The Skogsstyrelsen completed-harvest layer is not treated as independent ground
truth: many records are themselves derived from satellite image analysis.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from shapely.geometry import shape

try:
    from scripts.completed_snapshot_store import (
        canonical_hash,
        read_latest_completed_archive,
    )
except ModuleNotFoundError:
    from completed_snapshot_store import canonical_hash, read_latest_completed_archive


STOCKHOLM = ZoneInfo("Europe/Stockholm")
SATELLITE_SOURCES = {"Bildanalys", "Förändringsanalys"}
UNSPECIFIED_SOURCES = {"Uppgift saknas"}
OTHER_SOURCES = {"SKS annan uppgift", "Extern uppgift"}


def _feature_id(feature: dict[str, Any]) -> str:
    props = feature.get("properties") or {}
    value = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
    return str(value) if value not in (None, "") else ""


def _source_tier(source: Any) -> str:
    value = str(source or "").strip()
    if value in SATELLITE_SOURCES:
        return "weak_satellite_derived_label"
    if value in UNSPECIFIED_SOURCES:
        return "source_unspecified"
    if value in OTHER_SOURCES:
        return "potential_non_satellite_source_unverified"
    return "unknown_source"


def _method_regime(local_date: str | None) -> str:
    if not local_date:
        return "unknown"
    year = int(local_date[:4])
    return "pre_2022_mixed_detection" if year < 2022 else "2022_plus_automated_detection"


def _reported_date(raw: Any) -> dict[str, str | None]:
    if raw in (None, ""):
        return {"reported_date_utc": None, "reported_date_local": None}
    try:
        # Skogsstyrelsen Avvdatum is stored as epoch milliseconds.
        instant = datetime.fromtimestamp(float(raw) / 1000, tz=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return {"reported_date_utc": None, "reported_date_local": None}
    return {
        "reported_date_utc": instant.isoformat().replace("+00:00", "Z"),
        "reported_date_local": instant.astimezone(STOCKHOLM).date().isoformat(),
    }


def _geometry_status(raw_geometry: Any) -> str:
    if not isinstance(raw_geometry, dict):
        return "missing"
    try:
        geometry = shape(raw_geometry)
    except Exception:
        return "unreadable"
    if geometry.is_empty:
        return "empty"
    if geometry.geom_type not in {"Polygon", "MultiPolygon"}:
        return "unsupported_geometry_type"
    if not geometry.is_valid:
        return "invalid"
    return "valid_polygon"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_report(
    compact_latest: dict[str, Any],
    archive_name: str,
    archive_collection: dict[str, Any],
    *,
    archive_sha256: str | None = None,
    repository_revision: str | None = None,
) -> dict[str, Any]:
    """Cross-check compact latest metadata against reconstructed geometry archive."""
    compact_features = compact_latest.get("features_by_id")
    archive_features = archive_collection.get("features")
    if not isinstance(compact_features, dict) or not isinstance(archive_features, list):
        raise RuntimeError("compact latest or reconstructed archive has an invalid shape")

    for field in ("checked_at", "query_scope_sha256"):
        if compact_latest.get(field) != archive_collection.get(field):
            raise RuntimeError(f"compact latest and archive disagree on {field}")

    expected_count = compact_latest.get("count")
    if expected_count != len(compact_features) or expected_count != len(archive_features):
        raise RuntimeError("compact latest count does not match reconstructed archive")

    archive_by_id: dict[str, dict[str, Any]] = {}
    for feature in archive_features:
        key = _feature_id(feature)
        if not key or key in archive_by_id:
            raise RuntimeError("reconstructed archive contains missing or duplicate feature IDs")
        archive_by_id[key] = feature
    if set(archive_by_id) != set(compact_features):
        raise RuntimeError("compact latest and reconstructed archive feature IDs differ")

    source_counts: dict[str, int] = {}
    tier_counts: dict[str, int] = {}
    regime_counts: dict[str, int] = {}
    geometry_counts: dict[str, int] = {}
    pair_groups: dict[str, dict[str, Any]] = {}
    candidate_records: list[dict[str, Any]] = []

    for key in sorted(archive_by_id):
        feature = archive_by_id[key]
        props = feature.get("properties") or {}
        compact = compact_features[key]
        geometry_hash = canonical_hash(feature.get("geometry"))
        if compact.get("geometry_sha256") != geometry_hash:
            raise RuntimeError(f"geometry hash mismatch for completed feature {key}")

        geometry_status = _geometry_status(feature.get("geometry"))
        geometry_counts[geometry_status] = geometry_counts.get(geometry_status, 0) + 1
        source = str(props.get("KallaDatum") or "unknown")
        source_counts[source] = source_counts.get(source, 0) + 1
        tier = _source_tier(props.get("KallaDatum"))
        tier_counts[tier] = tier_counts.get(tier, 0) + 1

        dates = _reported_date(props.get("Avvdatum"))
        local_date = dates["reported_date_local"]
        regime = _method_regime(local_date)
        regime_counts[regime] = regime_counts.get(regime, 0) + 1

        before = str(props.get("Forebild") or "").strip()
        after = str(props.get("Efterbild") or "").strip()
        is_sentinel_pair = before.startswith(("S2A", "S2B")) and after.startswith(("S2A", "S2B"))
        pair_id = canonical_hash([before, after]) if is_sentinel_pair else None
        if is_sentinel_pair:
            group = pair_groups.setdefault(pair_id, {
                "image_pair_id": pair_id,
                "forebild_raw": before,
                "efterbild_raw": after,
                "record_count": 0,
                "source_tiers": {},
                "reported_date_min": None,
                "reported_date_max": None,
                "sample_record_ids": [],
            })
            group["record_count"] += 1
            group["source_tiers"][tier] = group["source_tiers"].get(tier, 0) + 1
            if local_date:
                group["reported_date_min"] = min(
                    filter(None, [group["reported_date_min"], local_date])
                )
                group["reported_date_max"] = max(
                    filter(None, [group["reported_date_max"], local_date])
                )
            if len(group["sample_record_ids"]) < 5:
                group["sample_record_ids"].append(key)

        if geometry_status != "valid_polygon" or not dates["reported_date_local"]:
            continue

        candidate_records.append({
            "source_record_id": key,
            "municipality_code": str(props.get("Kommunnr") or "").zfill(4),
            "municipality": props.get("Kommun"),
            "reported_harvest_date_raw_epoch_ms": props.get("Avvdatum"),
            **dates,
            "reported_date_is_exact_change_onset": False,
            "source_category": source,
            "reference_tier": tier,
            "method_regime": regime,
            "area_ha": props.get("Arealha"),
            "notified_area_ha": props.get("AnmaldHa"),
            "harvest_type": props.get("Avverktyp"),
            "forest_type": props.get("Skogstyp"),
            "forebild_raw": before or None,
            "efterbild_raw": after or None,
            "sentinel2_image_pair_id": pair_id,
            "geometry_sha256": geometry_hash,
            "geometry_source_archive": archive_name,
            "geometry_included": False,
        })

    pair_rows = sorted(pair_groups.values(), key=lambda row: (-row["record_count"], row["image_pair_id"]))
    pair_record_count = sum(row["record_count"] for row in pair_rows)
    valid_geometry_count = geometry_counts.get("valid_polygon", 0)

    return {
        "schema_version": 1,
        "status": "candidate_inventory_complete",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "repository_revision": repository_revision,
        "source": {
            "layer": compact_latest.get("source"),
            "checked_at": compact_latest.get("checked_at"),
            "query_scope": compact_latest.get("query_scope"),
            "query_scope_sha256": compact_latest.get("query_scope_sha256"),
            "compact_record_count": expected_count,
            "reconstructed_archive": archive_name,
            "reconstructed_archive_sha256": archive_sha256,
        },
        "summary": {
            "record_count": expected_count,
            "geometry_status_counts": geometry_counts,
            "valid_polygon_count": valid_geometry_count,
            "records_with_reported_date_and_valid_polygon": len(candidate_records),
            "source_category_counts": source_counts,
            "reference_tier_counts": tier_counts,
            "method_regime_counts": regime_counts,
            "sentinel2_image_pair_count": len(pair_rows),
            "records_with_sentinel2_image_pair": pair_record_count,
            "negative_controls_included": 0,
            "independent_ground_truth_records_verified": 0,
        },
        "sentinel2_image_pairs": pair_rows,
        "candidate_records": candidate_records,
        "interpretation": {
            "skogs_styrelsen_satellite_labels_are_independent_ground_truth": False,
            "avvdatum_is_exact_change_onset": False,
            "image_pair_records_are_independent_samples": False,
            "negative_controls_are_available": False,
            "spatial_or_temporal_validation_performed": False,
            "pixel_analysis_performed": False,
        },
        "safety": {
            "read_only": True,
            "external_requests": 0,
            "asset_requests": 0,
            "raster_downloads": 0,
            "archive_modified": False,
            "azure_writes": 0,
            "customer_publication": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    latest_path = args.data_dir / "completed_latest.json"
    snapshots_dir = args.data_dir / "snapshots"
    compact_latest = json.loads(latest_path.read_text(encoding="utf-8"))
    latest_archive = read_latest_completed_archive(snapshots_dir)
    if latest_archive is None:
        raise RuntimeError("no complete reconstructable completed-harvest archive found")
    archive_name, archive_collection = latest_archive
    archive_path = snapshots_dir / archive_name
    report = build_report(
        compact_latest,
        archive_name,
        archive_collection,
        archive_sha256=_sha256_file(archive_path),
        repository_revision=__import__("os").environ.get("GITHUB_SHA"),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "record_count": report["summary"]["record_count"],
        "valid_polygon_count": report["summary"]["valid_polygon_count"],
        "sentinel2_image_pair_count": report["summary"]["sentinel2_image_pair_count"],
        "records_with_sentinel2_image_pair": report["summary"]["records_with_sentinel2_image_pair"],
        "read_only": True,
        "external_requests": 0,
        "asset_requests": 0,
        "raster_downloads": 0,
        "archive_modified": False,
        "azure_writes": 0,
        "customer_publication": False,
        "output": str(args.output),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
