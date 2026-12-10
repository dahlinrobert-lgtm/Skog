"""Build a restricted, source-faithful CSV for manual cadastral topology review.

The export is intended only for the private Azure delivery path. It is not a
legal property designation and does not select a winning property.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

REVIEW_THRESHOLD_PCT = 75.0
EXPECTED_DIFFUSE_EVENT_COUNT = 37


def format_fastighetsbeteckning_candidate(attributes: dict[str, Any]) -> str:
    """Format a lookup candidate as trakt block:enhet, without legal validation."""
    trakt = str(attributes.get("trakt") or "").strip()
    block = str(attributes.get("block") or "").strip()
    enhet = str(attributes.get("enhet") or "").strip()
    if not (trakt and block and enhet):
        return ""
    return f"{trakt} {block}:{enhet}"


def build_private_review_export(
    match_report: dict[str, Any],
    events: list[dict[str, Any]],
    output_path: Path,
    *,
    expected_event_count: int = EXPECTED_DIFFUSE_EVENT_COUNT,
) -> dict[str, int]:
    results = match_report.get("results") or []
    if len(results) != len(events):
        raise ValueError("Matcher result count does not equal event count")

    rows: list[dict[str, Any]] = []
    selected_events = 0
    for event, result in zip(events, results):
        if result.get("status") != "multiple_matches_review":
            continue
        candidates = result.get("property_candidates") or []
        if len(candidates) < 2:
            continue
        scored = []
        for candidate in candidates:
            features = candidate.get("area_features") or []
            share = sum(
                float(feature.get("event_overlap_pct") or 0.0)
                for feature in features
            )
            scored.append((candidate, share))
        if not scored or max(share for _, share in scored) >= REVIEW_THRESHOLD_PCT:
            continue

        selected_events += 1
        props = event.get("properties") or {}
        for candidate, candidate_share in scored:
            reference = candidate.get("registerenhetsreferens")
            if not isinstance(reference, str) or not reference:
                raise ValueError("Review candidate has no source register reference")
            for feature in candidate.get("area_features") or []:
                source = feature.get("source") or {}
                attrs = feature.get("source_attributes") or {}
                rows.append({
                    "event_id_source": str(event.get("id") or props.get("Beteckn") or ""),
                    # This pilot input is planned cutting notifications, not completed harvests.
                    # Inkomdatum is the notification receipt date; Avvdatum belongs to completed-harvest records.
                    "event_date_value_source": str(props.get("Inkomdatum") or ""),
                    "event_date_field_source": "Inkomdatum" if props.get("Inkomdatum") not in (None, "") else "",
                    "event_date_semantics": "notification_received" if props.get("Inkomdatum") not in (None, "") else "",
                    "event_municipality_code": str(props.get("Kommunnr") or ""),
                    "event_municipality_name": str(props.get("Kommun") or ""),
                    "match_status": str(result.get("status") or ""),
                    "candidate_count": len(candidates),
                    "registerenhetsreferens_source": reference,
                    "candidate_feature_event_overlap_pct_sum": round(candidate_share, 3),
                    "candidate_feature_count": int(candidate.get("area_feature_count") or len(candidate.get("area_features") or [])),
                    "feature_intersection_area_m2": feature.get("intersection_area_m2"),
                    "feature_event_overlap_pct": feature.get("event_overlap_pct"),
                    "feature_parcel_overlap_pct": feature.get("parcel_overlap_pct"),
                    "objektidentitet_source": feature.get("objektidentitet") or "",
                    "objekttyp_source": feature.get("objekttyp") or "",
                    "package_municipality_code": source.get("package_municipality_code") or "",
                    "source_layer": source.get("layer") or "",
                    "source_fid": source.get("fid") if source.get("fid") is not None else "",
                    "kommunkod_source": attrs.get("kommunkod") or "",
                    "kommunnamn_source": attrs.get("kommunnamn") or "",
                    "trakt_source": attrs.get("trakt") or "",
                    "block_source": attrs.get("block") if attrs.get("block") is not None else "",
                    "enhet_source": attrs.get("enhet") if attrs.get("enhet") is not None else "",
                    "etikett_source_exact": attrs.get("etikett") or "",
                    "fastighetsbeteckning_candidate": format_fastighetsbeteckning_candidate(attrs),
                    "omradesnummer_source": attrs.get("omradesnummer") if attrs.get("omradesnummer") is not None else "",
                    "samjelittera_source": attrs.get("samjelittera") or "",
                    "manual_min_karta_check": "NOT_CHECKED",
                })

    if selected_events != expected_event_count:
        raise ValueError(
            f"Diffuse review event count mismatch: expected {expected_event_count}, got {selected_events}"
        )
    if not rows:
        raise ValueError("Private topology review export is empty")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with output_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)

    return {"selected_event_count": selected_events, "candidate_feature_row_count": len(rows)}
