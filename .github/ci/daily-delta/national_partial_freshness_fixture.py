"""PM-033 synthetic-only as-of availability projection.

Read exactly the separately pinned custody or committed restart fixture,
not a production feed. Quarantined packets cannot contribute observations.
Capture age is not source event age, geographical coverage or a freshness SLA.
"""
from national_partial_observation_fixture import SCOPE, _ids, _timestamp
from national_partial_custody_fixture import (
    PRODUCT, LAYER, RIGHTS, baseline_pin, read,
)
from national_partial_restart_fixture import audit as audit_committed


def _age_seconds(as_of, instant):
    return int((as_of - _timestamp(instant)).total_seconds())


def project(conn, *, scope, product, layer, rights, baseline, pin,
            expected_head, as_of, recent_window_hours, requested_ids):
    """Project a bounded synthetic roster at an explicit historical cutoff.

    The caller holds a synthetic external baseline pin and custody checkpoint.
    No source discovery, attempt ledger, customer view, event or alert.
    """
    return _project_verified_read(
        lambda: read(conn, pin=pin, expected_head=expected_head)["captures"],
        scope=scope, product=product, layer=layer, rights=rights, baseline=baseline,
        pin=pin, as_of=as_of, recent_window_hours=recent_window_hours,
        requested_ids=requested_ids,
    )


def project_committed(writer, reader, anchor, *, scope, product, layer, rights,
                      baseline, pin, expected_head, as_of, recent_window_hours,
                      requested_ids):
    """Same as-of semantics over only audited, committed SQLite receipts.

    The caller provides a separately retained expected checkpoint. The audit
    verifies the entire committed lineage, including captures after the cutoff.
    Its quarantine roster is deliberately not exposed to the projection.
    No extra ledger, write, event authority or current source/presence claim.
    """
    return _project_verified_read(
        lambda: audit_committed(writer, reader, anchor, pin=pin,
                                expected_head=expected_head)["packets"],
        scope=scope, product=product, layer=layer, rights=rights, baseline=baseline,
        pin=pin, as_of=as_of, recent_window_hours=recent_window_hours,
        requested_ids=requested_ids,
    )


def _project_verified_read(read_verified, *, scope, product, layer, rights,
                           baseline, pin, as_of, recent_window_hours, requested_ids):
    """Private shared reduction; both public wrappers own the verified read."""
    if (scope, product, layer, rights) != (SCOPE, PRODUCT, LAYER, RIGHTS):
        raise ValueError("fixture provenance mismatch")
    cutoff = _timestamp(as_of)
    if type(recent_window_hours) is not int or not 1 <= recent_window_hours <= 720:
        raise ValueError("invalid illustrative age window")
    roster = sorted(_ids(requested_ids))
    if baseline is not None:
        if type(baseline) is not dict or set(baseline) != {"scope", "observed_at", "ids"}:
            raise ValueError("invalid baseline")
        if baseline["scope"] != scope:
            raise ValueError("baseline scope mismatch")
        captured = _timestamp(baseline["observed_at"])
        baseline_ids = _ids(baseline["ids"])
        baseline = {**baseline, "ids": sorted(baseline_ids)}
    else:
        captured = None
        baseline_ids = set()
    if baseline_pin(baseline) != pin:
        raise ValueError("baseline pin mismatch")

    # The wrapper selects a fixed audited read; no public raw-list input.
    visible = [p for p in read_verified()
               if _timestamp(p["decision"]["observed_at"]) <= cutoff]
    latest = visible[-1] if visible else None
    latest_ids = set(latest["decision"]["positive_fixture_ids"]) if latest else set()
    baseline_visible = captured is not None and captured <= cutoff
    if not baseline_visible:
        baseline_ids = set()

    history = {key: [] for key in roster}
    for packet in visible:
        timestamp = packet["decision"]["observed_at"]
        for row in packet["records"]:
            key = row["content"]["id"]
            if key in history:
                history[key].append((timestamp, row["sha256"]))
    rows = []
    for key in roster:
        evidence = history[key]
        positive_at, positive_sha = evidence[-1] if evidence else (None, None)
        if evidence:
            age = _age_seconds(cutoff, positive_at)
            category = "positive_recent" if age <= recent_window_hours * 3600 else "positive_older"
            evidence_at = positive_at
        elif key in baseline_ids:
            evidence_at = baseline["observed_at"]
            age = _age_seconds(cutoff, evidence_at)
            category = "baseline_only"
        else:
            evidence_at, age = None, None
            category = "unknown"
        membership = None if not baseline_visible else key in baseline_ids
        rows.append({
            "fixture_id": key,
            "availability": category,
            "evidence_at": evidence_at,
            "evidence_age_seconds": age,
            "latest_positive_at": positive_at,
            "latest_positive_sha256": positive_sha,
            "positive_capture_count": len(evidence),
            "distinct_observed_payload_count": len({sha for _, sha in evidence}),
            "listed_at_complete_fixture": membership,
            "observed_in_latest_retained_partial": None if latest is None else key in latest_ids,
            "current_presence_verified": False,
            "source_event_at": None,
        })
    last_complete = None if not baseline_visible else {
        "observed_at": baseline["observed_at"],
        "age_seconds": _age_seconds(cutoff, baseline["observed_at"]),
        "fixture_inventory_count": len(baseline_ids),
    }
    last_partial = None if latest is None else {
        "observed_at": latest["decision"]["observed_at"],
        "age_seconds": _age_seconds(cutoff, latest["decision"]["observed_at"]),
        "status": latest["decision"]["status"],
        "observed_count": latest["decision"]["diagnostic"]["observed_count"],
        "initial_count": latest["decision"]["diagnostic"]["initial_count"],
        "unresolved_count": latest["decision"]["diagnostic"]["unresolved_count"],
    }
    return {
        "scope": scope, "product": product, "layer": layer,
        "as_of": as_of, "illustrative_recent_window_hours": recent_window_hours,
        "last_complete_fixture": last_complete,
        "last_retained_partial": last_partial,
        "attempt_status": "unknown_no_attempt_ledger",
        "source_event_at": None,
        "geographic_coverage": None,
        "whole_day_verified": False,
        "requested_fixture_count": len(roster),
        "rows": rows,
        "absence_is_removal": False,
        "change_event_allowed": False,
        "customer_publication_allowed": False,
        "alerts_allowed": False,
        "production_authority": False,
    }
