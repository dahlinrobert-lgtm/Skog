"""End-to-end, ephemeral spatial matching pilot for the 1,631-event Luleå/Boden baseline."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import secrets
import sys
from pathlib import Path
from collections import Counter
from typing import Any

from scripts.lantmateriet_confirmed_pilot_download import (
    PilotHTTPDiagnostic,
    run_confirmed_pilot,
)
from scripts.match_forest_events_to_cadastral_areas import (
    ParcelArchiveReadError,
    ParcelReadError,
    match_event_features,
    read_parcels_from_archive,
)
from scripts.prepare_national_harvest_event_pilot import prepare_events
from scripts.cadastre_private_review_export import build_private_review_export

EXPECTED_SNAPSHOT_ID = "20261202T180727Z"
EXPECTED_STATE_SHA256 = "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325"
EXPECTED_MUNICIPALITY_COUNTS = {"2580": 692, "2582": 939}
EXPECTED_EVENT_COUNT = 1631


class SpatialPilotDiagnostic(RuntimeError):
    """Safe failure metadata; deliberately excludes exception messages and source values."""

    def __init__(
        self,
        *,
        phase: str,
        error_type: str,
        municipality_code: str | None = None,
    ) -> None:
        super().__init__("spatial pilot step failed")
        self.phase = phase
        self.error_type = error_type
        self.municipality_code = municipality_code


def safe_failure_payload(exc: SpatialPilotDiagnostic) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "status": "failed_closed",
        "error_type": exc.error_type,
        "phase": exc.phase,
        "azure_writes": 0,
        "customer_publication": False,
    }
    if exc.municipality_code is not None:
        payload["municipality_code"] = exc.municipality_code
    return payload


def validate_baseline(prepared: dict[str, Any]) -> list[dict[str, Any]]:
    """Fail closed if the reconstructed source is not the documented 1,631-event baseline."""
    if prepared.get("status") != "complete" or prepared.get("read_only") is not True:
        raise RuntimeError("national event preparation was not complete and read-only")
    if prepared.get("source_snapshot_id") != EXPECTED_SNAPSHOT_ID:
        raise RuntimeError("national event snapshot differs from the approved pilot baseline")
    if prepared.get("source_state_sha256") != EXPECTED_STATE_SHA256:
        raise RuntimeError("national event state hash differs from the approved pilot baseline")
    if prepared.get("selected_polygon_counts") != EXPECTED_MUNICIPALITY_COUNTS:
        raise RuntimeError("municipality event counts differ from the approved pilot baseline")
    if prepared.get("event_count") != EXPECTED_EVENT_COUNT:
        raise RuntimeError("event count differs from the approved pilot baseline")
    features = (prepared.get("geojson") or {}).get("features")
    if not isinstance(features, list) or len(features) != EXPECTED_EVENT_COUNT:
        raise RuntimeError("prepared event geometry count is incomplete")
    return features


def build_aggregate_report(match_report: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any]:
    """Return aggregate-only metrics; never expose event IDs, property references or FIDs."""
    results = match_report.get("results") or []
    if len(results) != len(events):
        raise RuntimeError("matcher result count does not equal input event count")
    counts = Counter(item.get("status") for item in results)
    by_municipality: dict[str, Counter] = {"2580": Counter(), "2582": Counter()}
    special_intersections: Counter = Counter()
    events_with_special: Counter = Counter()
    total_candidates = 0
    total_area_features = 0
    events_with_candidate = 0

    for event, result in zip(events, results):
        props = event.get("properties") or {}
        code_value = props.get("Kommunnr")
        try:
            code = str(int(code_value)).zfill(4)
        except (TypeError, ValueError):
            raise RuntimeError("event has no valid municipality code")
        if code not in by_municipality:
            raise RuntimeError("event falls outside the approved municipality scope")
        status = str(result.get("status") or "unknown")
        by_municipality[code][status] += 1
        candidates = result.get("property_candidates") or []
        if candidates:
            events_with_candidate += 1
        total_candidates += len(candidates)
        total_area_features += len(result.get("matches") or [])
        per_event_special = result.get("excluded_semantic_intersections") or {}
        for category, count in per_event_special.items():
            safe_category = str(category)
            special_intersections[safe_category] += int(count)
            if int(count) > 0:
                events_with_special[safe_category] += 1

    if sum(counts.values()) != len(events):
        raise RuntimeError("aggregate status counts do not reconcile to the supplied event count")

    return {
        "status": "complete",
        "event_count": len(results),
        "events_with_at_least_one_property_candidate": events_with_candidate,
        "events_with_multiple_property_candidates": counts.get("multiple_matches_review", 0),
        "events_with_one_property_candidate": counts.get("matched", 0),
        "unmatched_events": counts.get("unmatched", 0),
        "boundary_touch_only_events": counts.get("boundary_touch_only", 0),
        "subthreshold_overlap_only_events": counts.get("subthreshold_overlap_only", 0),
        "event_property_candidate_associations": total_candidates,
        "area_feature_intersection_count_total": total_area_features,
        "status_counts": dict(sorted((str(k), int(v)) for k, v in counts.items())),
        "municipality_status_counts": {
            code: dict(sorted(counter.items())) for code, counter in by_municipality.items()
        },
        "special_semantic_intersections": {
            "intersection_counts": dict(sorted(special_intersections.items())),
            "events_with_intersections": dict(sorted(events_with_special.items())),
        },
        "min_intersection_area_m2": match_report.get("min_intersection_area_m2"),
        "threshold_is_analysis_parameter_not_official_tolerance": True,
        "source_geometry_modified": False,
        "repair_union_simplification_or_deduplication_performed": False,
        "persistent_files": 0,
        "azure_writes": 0,
        "customer_publication": False,
        "sensitive_identifiers_or_asset_urls_included_in_output": False,
    }



def build_review_report(
    match_report: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    pseudonym_key: bytes | None = None,
) -> dict[str, Any]:
    """Build event-level review metrics without emitting source identifiers or geometries."""
    results = match_report.get("results") or []
    if len(results) != len(events):
        raise RuntimeError("matcher result count does not equal input event count")
    key = pseudonym_key or secrets.token_bytes(32)

    def pseudonym(namespace: str, value: Any) -> str:
        digest = hmac.new(
            key, f"{namespace}:{value}".encode("utf-8"), hashlib.sha256
        ).hexdigest()
        return digest[:20]

    review_statuses = {"multiple_matches_review", "unmatched", "subthreshold_overlap_only"}
    rows = []
    for event, result in zip(events, results):
        status = str(result.get("status") or "unknown")
        if status not in review_statuses:
            continue
        props = event.get("properties") or {}
        code_value = props.get("Kommunnr")
        try:
            municipality_code = str(int(code_value)).zfill(4)
        except (TypeError, ValueError):
            raise RuntimeError("event has no valid municipality code")
        if municipality_code not in EXPECTED_MUNICIPALITY_COUNTS:
            raise RuntimeError("event falls outside the approved municipality scope")

        candidates_out = []
        for candidate in result.get("property_candidates") or []:
            reference = candidate.get("registerenhetsreferens")
            if reference in (None, ""):
                raise RuntimeError("candidate has no cadastral reference")
            feature_rows = []
            for feature_index, feature in enumerate(candidate.get("area_features") or [], start=1):
                feature_rows.append({
                    "feature_ordinal": feature_index,
                    "intersection_area_m2": feature.get("intersection_area_m2"),
                    "event_overlap_pct": feature.get("event_overlap_pct"),
                    "parcel_overlap_pct": feature.get("parcel_overlap_pct"),
                    "object_type": feature.get("objekttyp"),
                })
            areas = [
                float(item["intersection_area_m2"])
                for item in feature_rows
                if isinstance(item.get("intersection_area_m2"), (int, float))
            ]
            candidates_out.append({
                "candidate_key": pseudonym("parcel", reference),
                "source_area_feature_count": int(candidate.get("area_feature_count") or len(feature_rows)),
                "feature_intersection_area_sum_m2_not_union": round(sum(areas), 3),
                "largest_single_feature_intersection_m2": round(max(areas), 3) if areas else None,
                "area_features": feature_rows,
            })

        event_identity = event.get("id") or props.get("Beteckn") or ""
        rows.append({
            "event_key": pseudonym("event", event_identity),
            "municipality_code": municipality_code,
            "match_status": status,
            "candidate_count": len(candidates_out),
            "candidates": candidates_out,
            "excluded_semantic_intersections": dict(sorted(
                (str(name), int(count))
                for name, count in (result.get("excluded_semantic_intersections") or {}).items()
            )),
            "boundary_touch_feature_count": int(result.get("boundary_touch_count") or 0),
            "subthreshold_overlap_feature_count": int(result.get("subthreshold_overlap_count") or 0),
        })

    rows.sort(key=lambda item: (item["municipality_code"], item["event_key"]))
    counts = Counter(row["match_status"] for row in rows)
    return {
        "report_schema_version": 1,
        "status": "complete",
        "source_snapshot_id": EXPECTED_SNAPSHOT_ID,
        "analysis_crs": match_report.get("analysis_crs", "EPSG:3006"),
        "minimum_intersection_area_m2": match_report.get("min_intersection_area_m2"),
        "threshold_is_analysis_parameter_not_official_tolerance": True,
        "included_status_counts": dict(sorted(counts.items())),
        "event_count": len(rows),
        "events": rows,
        "identifier_handling": {
            "event_and_candidate_keys": "run-scoped HMAC pseudonyms",
            "pseudonym_key_included": False,
            "source_event_ids_included": False,
            "cadastral_references_included": False,
            "source_fids_or_asset_urls_included": False,
            "source_geometries_included": False,
            "warning": "Pseudonymization is not anonymization; treat this report as restricted analytical material.",
        },
        "area_semantics": {
            "feature_intersections_are_reported_separately": True,
            "candidate_feature_area_sum_is_not_a_union": True,
            "overlaps_between_candidates_must_not_be_summed_as_unique_event_area": True,
            "source_geometries_modified": False,
        },
        "read_only": True,
        "azure_writes": 0,
        "customer_publication": False,
    }

def validate_package_feature_records(
    records: Any,
    *,
    municipality_code: str,
    archive_sha256: str,
) -> list[dict[str, Any]]:
    """Validate callback output and provenance with safe, non-source diagnostics."""
    base_phase = "read_validated_package_features"
    if not isinstance(records, list):
        raise SpatialPilotDiagnostic(
            phase=f"{base_phase}:invalid_feature_collection",
            error_type="InvalidFeatureCollection",
            municipality_code=municipality_code,
        )
    if not records:
        raise SpatialPilotDiagnostic(
            phase=f"{base_phase}:empty_feature_set",
            error_type="EmptyPackageFeatures",
            municipality_code=municipality_code,
        )
    for record in records:
        if not isinstance(record, dict):
            raise SpatialPilotDiagnostic(
                phase=f"{base_phase}:invalid_feature_record",
                error_type="InvalidFeatureRecord",
                municipality_code=municipality_code,
            )
        source = record.get("source")
        if not isinstance(source, dict):
            raise SpatialPilotDiagnostic(
                phase=f"{base_phase}:invalid_feature_provenance",
                error_type="InvalidFeatureProvenance",
                municipality_code=municipality_code,
            )
        source_archive_sha256 = source.get("archive_sha256")
        if (
            source.get("package_municipality_code") != municipality_code
            or not isinstance(source_archive_sha256, str)
            or source_archive_sha256.lower() != archive_sha256.lower()
        ):
            raise SpatialPilotDiagnostic(
                phase=f"{base_phase}:feature_provenance_mismatch",
                error_type="FeatureProvenanceMismatch",
                municipality_code=municipality_code,
            )
    return records


def run_spatial_pilot(
    review_report_output: Path | None = None,
    private_review_export_output: Path | None = None,
) -> dict[str, Any]:
    phase = "prepare_national_event_archive"
    municipality_code: str | None = None
    try:
        prepared = prepare_events("data/national")
        phase = "validate_fixed_event_baseline"
        events = validate_baseline(prepared)
        parcel_records: list[dict[str, Any]] = []
        package_feature_counts: dict[str, int] = {}

        def collect_package(archive_path, code: str, archive_sha256: str) -> None:
            nonlocal phase, municipality_code
            municipality_code = code
            phase = "read_validated_package_features"
            if code not in {"2580", "2582"}:
                raise SpatialPilotDiagnostic(
                    phase="read_validated_package_features:municipality_scope",
                    error_type="PackageOutsideApprovedScope",
                    municipality_code=code,
                )
            try:
                records = read_parcels_from_archive(archive_path, package_code=code)
            except (ParcelArchiveReadError, ParcelReadError) as exc:
                raise SpatialPilotDiagnostic(
                    phase=f"{phase}:{exc.stage}",
                    error_type=exc.error_type,
                    municipality_code=code,
                ) from None
            except Exception as exc:
                raise SpatialPilotDiagnostic(
                    phase=f"{phase}:unclassified_reader_failure",
                    error_type=type(exc).__name__,
                    municipality_code=code,
                ) from None
            records = validate_package_feature_records(
                records,
                municipality_code=code,
                archive_sha256=archive_sha256,
            )
            package_feature_counts[code] = len(records)
            parcel_records.extend(records)

        phase = "download_and_validate_municipal_packages"
        municipality_code = None
        download = run_confirmed_pilot(package_callback=collect_package)
        if download.get("status") != "complete_read_only_ephemeral_validation":
            raise RuntimeError("Lantmäteriet package validation did not complete")
        if set(package_feature_counts) != {"2580", "2582"}:
            raise RuntimeError("both approved municipal packages were not processed")
        phase = "spatial_intersection_and_candidate_classification"
        municipality_code = None
        match_report = match_event_features(events, parcel_records, event_crs="EPSG:4326")
        private_export_summary = None
        if private_review_export_output is not None:
            phase = "build_private_topology_review_export"
            private_export_summary = build_private_review_export(
                match_report, events, private_review_export_output
            )
        if review_report_output is not None:
            phase = "write_pseudonymized_review_report"
            review_report = build_review_report(match_report, events)
            review_report_output.parent.mkdir(parents=True, exist_ok=True)
            review_report_output.write_text(
                json.dumps(review_report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        phase = "aggregate_report_validation"
        aggregate = build_aggregate_report(match_report, events)
        aggregate["pseudonymized_review_report_created"] = review_report_output is not None
        aggregate["private_topology_review_export_created"] = private_export_summary is not None
        if private_export_summary is not None:
            aggregate["private_topology_review_event_count"] = private_export_summary["selected_event_count"]
            aggregate["private_topology_review_feature_row_count"] = private_export_summary["candidate_feature_row_count"]
        if aggregate["event_count"] != EXPECTED_EVENT_COUNT:
            raise RuntimeError("spatial pilot did not match the complete approved event baseline")
        aggregate["source_snapshot_id"] = EXPECTED_SNAPSHOT_ID
        aggregate["source_event_counts"] = EXPECTED_MUNICIPALITY_COUNTS
        aggregate["municipalities"] = {
            code: {"area_feature_count": package_feature_counts[code]}
            for code in ("2580", "2582")
        }
        aggregate["package_validation_status"] = download["status"]
        aggregate["package_geometry_qa_complete"] = True
        return aggregate
    except (PilotHTTPDiagnostic, SpatialPilotDiagnostic):
        raise
    except Exception as exc:
        raise SpatialPilotDiagnostic(
            phase=phase,
            error_type=type(exc).__name__,
            municipality_code=municipality_code,
        ) from None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-spatial-match", action="store_true")
    parser.add_argument("--confirm-authorized-download", action="store_true")
    parser.add_argument(
        "--review-report-output",
        type=Path,
        default=None,
        help="write the pseudonymized event-level review report to this path",
    )
    parser.add_argument(
        "--private-review-export-output",
        type=Path,
        default=None,
        help="write the restricted raw-identifier topology review CSV; never upload as a GitHub artifact",
    )
    args = parser.parse_args(argv)
    if not (args.confirm_spatial_match and args.confirm_authorized_download):
        print(json.dumps({
            "status": "not_started",
            "reason": "both explicit spatial-match and one-time-download confirmations are required",
            "network_requests": 0,
            "asset_downloads": 0,
            "azure_writes": 0,
        }, ensure_ascii=False))
        return 0
    try:
        result = run_spatial_pilot(
            review_report_output=args.review_report_output,
            private_review_export_output=args.private_review_export_output,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except PilotHTTPDiagnostic as exc:
        safe = {
            "status": "failed_closed",
            "error_type": "HTTPError",
            "phase": exc.phase,
            "http_status": exc.status,
            "municipality_code": exc.municipality_code,
            "azure_writes": 0,
            "customer_publication": False,
        }
        print(json.dumps(safe, ensure_ascii=False), file=sys.stderr)
        return 2
    except SpatialPilotDiagnostic as exc:
        print(json.dumps(safe_failure_payload(exc), ensure_ascii=False), file=sys.stderr)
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
