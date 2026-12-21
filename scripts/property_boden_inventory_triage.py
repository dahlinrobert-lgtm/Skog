"""Inert advisory phase projection of synthetic compact inventory status.

Not a new source, admission guard, report reader or owner entry point.
The existing strict handoff consumer remains the only payload validator.
No files, clock, transport, configuration, subprocess or provider access.
"""
from scripts.inventory_status_handoff import consume_status

_PHASES = (
    ("P0a", ("boden_property", "planned_harvest")),
    ("P0b", ("boden_property", "completed_harvest")),
)


def project_boden_inventory_triage(payload, now_utc):
    """Classify metadata evidence independently for each phase; always HOLD."""
    view = consume_status(payload, now_utc)
    ready = view["report_state"] == "metadata_ready"
    rows = {row["dataset_alias"]: row for row in view["datasets"]}
    phases = []
    for phase, required in _PHASES:
        uncovered, missing, observed, unassessed = [], [], [], []
        for alias in required:
            if not ready:
                unassessed.append(alias)
                continue
            row = rows[alias]
            if not row["scope_covered"]:
                uncovered.append(alias)
            elif row["candidate_count"] == 0:
                missing.append(alias)
            else:
                # The strict consumer accepts only exact count 1 here.
                # Preserve the advisory hint, not a local-residency claim.
                observed.append(dict(dataset_alias=alias, status=row["status"],
                                     reason=row["reason"]))
        if unassessed:
            next_evidence = "valid_fresh_inventory_status_required"
        elif uncovered or missing:
            next_evidence = "scope_or_candidate_metadata_required"
        else:
            next_evidence = "physical_residency_and_custody_unverified"
        phases.append(dict(phase=phase, decision="HOLD", required_datasets=list(required),
                           unassessed=unassessed, scope_not_covered=uncovered,
                           candidate_not_observed=missing, observed_candidates=observed,
                           next_evidence=next_evidence))
    return dict(schema_version="boden-inventory-triage-candidate-1",
                decision="HOLD", source_report_state=view["report_state"],
                source_reason=view["reason"],
                source_observed_at_utc=view["observed_at_utc"] if ready else None,
                phases=phases, physical_residency_verified=False,
                file_read_authorized=False, pilot_authorized=False)
