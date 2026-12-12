"""Assemble five caller-supplied V2 controls offline; never publish returned envelopes.

This is NOT a live capture entrypoint and caller-provided metadata is not authenticated.
Only the aggregate summary is suitable for public reports.
"""
import re
from datetime import date
from scripts.analyze_sentinel_pair_screen import SOURCE_SHA
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256
from scripts.sentinel_v2_control import footprint, timestamp
from scripts.sentinel_v2_provenance import build, verify


def assemble(rows, controls, *, run_id, run_attempt, commit_sha, captured_at):
    """Return (sanitized_summary, raw_envelopes_in_memory).

    controls maps polygon indices to complete synthetic GET/POST page sequences.
    Never log, upload, or persist the raw_envelopes result in the public repo.
    """
    if not isinstance(rows, list) or len(rows) != 5 or not isinstance(controls, dict):
        raise ValueError("unexpected offline cohort")
    if set(controls) != set(range(1, 6)):
        raise ValueError("incomplete or unexpected controls")
    indices = [row.get("polygon_index") for row in rows if isinstance(row, dict)]
    if indices != list(range(1, 6)):
        raise ValueError("unexpected cohort ordering or index")
    envelopes = []
    summaries = []
    for row in rows:
        index = row["polygon_index"]
        geometry = row.get("geometry")
        footprint(geometry)
        digest = row.get("event_geometry_sha256")
        if not isinstance(digest, str) or digest != canonical_sha256(geometry):
            raise ValueError("event geometry mismatch")
        historical = row.get("historical_footprint_sha256")
        if not isinstance(historical, str) or not re.fullmatch(r"[a-f0-9]{64}", historical):
            raise ValueError("missing frozen scene digest")
        known_id = row.get("known_id")
        known_when = row.get("known_acquired_at")
        if not isinstance(known_id, str) or not known_id or not isinstance(known_when, str):
            raise ValueError("missing known control")
        acquired = timestamp(known_when)
        if not isinstance(row.get("day"), date) or row["day"] != date.fromisoformat(acquired[:10]):
            raise ValueError("known control day mismatch")
        pair = controls[index]
        if not isinstance(pair, dict) or set(pair) != {"get_pages", "post_pages"}:
            raise ValueError("incomplete page pairing")
        envelope = build(
            pair["get_pages"], pair["post_pages"],
            known_id=known_id, known_acquired_at=known_when,
            run_id=run_id, run_attempt=run_attempt, commit_sha=commit_sha,
            frozen_report_sha256=SOURCE_SHA, polygon_index=index, captured_at=captured_at,
        )
        verify(envelope, envelope["payload_sha256"])
        envelopes.append(envelope)
        summaries.append({"polygon_index": index, "payload_sha256": envelope["payload_sha256"]})
    return ({
        "schema_version": 2, "status": "offline_contract_only",
        "source": "caller_supplied_page_fixtures", "cohort_count": 5,
        "synthetic_control_count": len(envelopes), "historical_v1_status": "unresolved",
        "frozen_report_sha256": SOURCE_SHA, "payload_digests": summaries,
        "network_requests": 0, "persisted_raw_footprints": False,
    }, envelopes)
