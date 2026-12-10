"""Read-only parity comparison of the legacy cadastral matcher and generic overlay.

The command downloads the two approved municipal packages only after explicit
confirmation, reuses the fixed 1,631-event baseline, and emits aggregate metrics
only. It never writes to Azure, archives, or customer-facing systems.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from scripts.cadastre_spatial_matching_pilot import (
    EXPECTED_EVENT_COUNT,
    validate_baseline,
)
from scripts.lantmateriet_confirmed_pilot_download import (
    PilotHTTPDiagnostic,
    run_confirmed_pilot,
)
from scripts.match_forest_events_to_cadastral_areas import (
    match_event_features,
    read_parcels_from_archive,
)
from scripts.prepare_national_harvest_event_pilot import prepare_events
from scripts.spatial_overlay import overlay_polygon_layers


def _parcel_key(source: dict[str, Any]) -> str:
    return f"{source['package_municipality_code']}:{source['fid']}"


def compare_pair_results(
    legacy_report: dict[str, Any],
    overlay_report: dict[str, Any],
    events: list[dict[str, Any]],
    parcel_records: list[dict[str, Any]],
    *,
    min_intersection_area_m2: float,
) -> dict[str, Any]:
    """Compare pair identities/areas without returning event or parcel identifiers."""
    legacy_by_pair: dict[tuple[str, str], float] = {}
    for result in legacy_report.get("results", []):
        event_id = str(result.get("event_id") or "")
        for match in result.get("matches", []):
            key = (event_id, _parcel_key(match["source"]))
            legacy_by_pair[key] = float(match["intersection_area_m2"])

    overlay_by_pair: dict[tuple[str, str], float] = {}
    overlay_event_status = Counter()
    for result in overlay_report.get("results_layer_2", []):
        event_id = str(result.get("feature_id") or "")
        overlay_event_status[str(result.get("status") or "unknown")] += 1
        for match in result.get("matches", []):
            if match.get("status") == "matched":
                pair = (event_id, str(match["layer_1_feature_id"]))
                overlay_by_pair[pair] = float(match["intersection_area_m2"])

    if len(legacy_report.get("results", [])) != len(events):
        raise ValueError("legacy result count does not match the fixed event input")
    if len(overlay_report.get("results_layer_2", [])) != len(events):
        raise ValueError("generic overlay result count does not match the fixed event input")

    expected_legacy_pairs = set()
    for event in events:
        event_id = str(event.get("id") or (event.get("properties") or {}).get("Beteckn") or "")
        if not event_id:
            raise ValueError("event without stable identifier")
        # Keep event-key validation in-memory; no identifier is included in output.
        for parcel in parcel_records:
            if parcel.get("exclusion_class") is None:
                continue
        # The legacy matcher is the authoritative filtered pair set for this comparison.
        expected_legacy_pairs.update(pair for pair in legacy_by_pair if pair[0] == event_id)

    legacy_pairs = set(legacy_by_pair)
    generic_pairs = set(overlay_by_pair)
    missing_from_generic = legacy_pairs - generic_pairs
    area_deltas = [
        abs(legacy_by_pair[pair] - overlay_by_pair[pair])
        for pair in legacy_pairs & generic_pairs
    ]
    # The generic engine reports all positive geometric pairs. Classify the extra
    # pairs by the legacy's semantic and minimum-area rules without discarding them.
    event_ids = {
        str(event.get("id") or (event.get("properties") or {}).get("Beteckn") or "")
        for event in events
    }
    semantic_by_parcel = {
        _parcel_key(record["source"]): record.get("exclusion_class")
        for record in parcel_records
    }
    extra_pairs = generic_pairs - legacy_pairs
    extra_semantic = sum(
        1 for event_id, parcel_id in extra_pairs
        if event_id in event_ids and semantic_by_parcel.get(parcel_id) is not None
    )
    extra_above_threshold = sum(
        1 for pair in extra_pairs
        if overlay_by_pair[pair] > min_intersection_area_m2
        and semantic_by_parcel.get(pair[1]) is None
    )
    extra_at_or_below_threshold = sum(
        1 for pair in extra_pairs
        if overlay_by_pair[pair] <= min_intersection_area_m2
    )
    return {
        "status": "complete",
        "event_count": len(events),
        "parcel_feature_count": len(parcel_records),
        "legacy_eligible_pair_count": len(legacy_pairs),
        "generic_positive_pair_count": len(generic_pairs),
        "pair_identity_in_both_count": len(legacy_pairs & generic_pairs),
        "legacy_pairs_missing_from_generic_count": len(missing_from_generic),
        "generic_extra_pair_count": len(extra_pairs),
        "generic_extra_semantically_excluded_count": extra_semantic,
        "generic_extra_eligible_above_threshold_count": extra_above_threshold,
        "generic_extra_at_or_below_threshold_count": extra_at_or_below_threshold,
        "matched_pair_area_max_abs_delta_m2": round(max(area_deltas), 6) if area_deltas else 0.0,
        "matched_pair_area_mean_abs_delta_m2": round(sum(area_deltas) / len(area_deltas), 6) if area_deltas else 0.0,
        "generic_event_status_counts": dict(sorted(overlay_event_status.items())),
        "pair_identity_parity": len(missing_from_generic) == 0,
        "read_only": True,
        "source_geometry_modified": False,
        "archive_modified": False,
        "azure_writes": 0,
        "customer_publication": False,
        "identifiers_or_geometries_in_report": False,
        "interpretation": (
            "Generic positives include semantic exclusions and sub-threshold intersections; "
            "compare those categories separately before judging parity."
        ),
    }


def run_comparison() -> dict[str, Any]:
    prepared = prepare_events("data/national")
    events = validate_baseline(prepared)
    if len(events) != EXPECTED_EVENT_COUNT:
        raise RuntimeError("fixed baseline validation failed")

    parcels: list[dict[str, Any]] = []
    package_counts: dict[str, int] = {}

    def collect_package(archive_path: Path, code: str, archive_sha256: str) -> None:
        records = read_parcels_from_archive(archive_path, package_code=code)
        for record in records:
            source = record.get("source") or {}
            if (
                source.get("package_municipality_code") != code
                or str(source.get("archive_sha256", "")).lower() != archive_sha256.lower()
            ):
                raise RuntimeError("package feature provenance validation failed")
        package_counts[code] = len(records)
        parcels.extend(records)

    download = run_confirmed_pilot(package_callback=collect_package)
    if download.get("status") != "complete_read_only_ephemeral_validation":
        raise RuntimeError("fresh municipal package validation did not complete")
    if set(package_counts) != {"2580", "2582"}:
        raise RuntimeError("both municipal packages were not loaded")

    legacy = match_event_features(events, parcels, event_crs="EPSG:4326")
    layer_1 = [
        {"id": _parcel_key(record["source"]), "geometry": record["geometry"]}
        for record in parcels
    ]
    layer_2 = [
        {
            "id": str(event.get("id") or (event.get("properties") or {}).get("Beteckn") or ""),
            "geometry": __import__("shapely.geometry", fromlist=["shape"]).shape(event["geometry"]),
        }
        for event in events
    ]
    generic = overlay_polygon_layers(
        layer_1, layer_2,
        layer_1_crs="EPSG:3006",
        layer_2_crs="EPSG:4326",
        analysis_crs="EPSG:3006",
    )
    if generic.get("status") not in {"complete", "partial"}:
        raise RuntimeError("generic overlay failed closed")
    report = compare_pair_results(
        legacy, generic, events, parcels,
        min_intersection_area_m2=legacy["min_intersection_area_m2"],
    )
    report["source_snapshot_id"] = prepared["source_snapshot_id"]
    report["source_state_sha256"] = prepared["source_state_sha256"]
    report["municipality_feature_counts"] = package_counts
    report["generic_overlay_status"] = generic["status"]
    report["generic_overlay_problem_counts"] = {
        "layer_1": generic.get("layer_1_problem_counts", {}),
        "layer_2": generic.get("layer_2_problem_counts", {}),
    }
    report["package_validation_status"] = download["status"]
    report["persistent_files"] = 0
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-spatial-comparison", action="store_true")
    parser.add_argument("--confirm-authorized-download", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if not (args.confirm_spatial_comparison and args.confirm_authorized_download):
        print(json.dumps({
            "status": "not_started",
            "reason": "both explicit confirmations are required",
            "network_requests": 0,
            "azure_writes": 0,
        }, ensure_ascii=False))
        return 0
    try:
        report = run_comparison()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except PilotHTTPDiagnostic as exc:
        print(json.dumps({
            "status": "failed_closed",
            "error_type": "HTTPError",
            "phase": exc.phase,
            "http_status": exc.status,
            "municipality_code": exc.municipality_code,
            "azure_writes": 0,
            "customer_publication": False,
        }, ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as exc:
        print(json.dumps({
            "status": "failed_closed",
            "error_type": type(exc).__name__,
            "azure_writes": 0,
            "customer_publication": False,
        }, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
