"""Offline-only companion to the evidence census; no UI or authorization.
Counts describe synthetic evidence, never verified persons, requests or grants.
"""
from dataclasses import dataclass
from typing import Optional
from project_manager_ai_message_batch import (
    BatchResult, Entry, Observation, MAX_BATCH, MAX_REGISTRY, _evidence_ok, _entries, _source_ok,
)

@dataclass(frozen=True)
class InboxEvidenceSummary:
    coverage: str
    retained_evidence: Optional[int] = None
    observed_evidence: Optional[int] = None
    distinct_message_ids: Optional[int] = None
    unresolved_evidence: Optional[int] = None
    status: str = "HOLD"
    execution_allowed: bool = False

def project(result):
    unavailable = InboxEvidenceSummary("unavailable")
    if (type(result) is not BatchResult or result.status != "HOLD"
            or result.execution_allowed is not False
            or type(result.complete) is not bool):
        return unavailable
    for records, limit in ((result.registry, MAX_REGISTRY), (result.observed, MAX_BATCH)):
        if (type(records) is not tuple or len(records) > limit
                or not all(_evidence_ok(e) for e in records)
                or len(set(records)) != len(records)):
            return unavailable
    if (type(result.entries) is not tuple or len(result.entries) > MAX_REGISTRY
            or any(type(e) is not Entry or e.status != "HOLD"
                   or e.execution_allowed is not False for e in result.entries)
            or result.entries != _entries(result.registry)):
        return unavailable
    if (type(result.observations) is not tuple or len(result.observations) > MAX_BATCH
            or any(type(o) is not Observation or not _source_ok(o.source)
                   or type(o.reason) is not str for o in result.observations)
            or len({o.source for o in result.observations}) != len(result.observations)):
        return unavailable
    successful = {o.source for o in result.observations
                  if o.reason in {"new_evidence", "exact_evidence_replay"}}
    if successful != {e.source for e in result.observed}:
        return unavailable
    if result.complete:
        if (result.reason != "complete_evidence_only" or not result.observed
                or len(result.observed) != len(result.observations)
                or not set(result.observed).issubset(result.registry)):
            return unavailable
        return InboxEvidenceSummary(
            "complete_evidence_only", len(result.registry), len(result.observed),
            len({e.source.message.message_id for e in result.registry}),
            sum(e.lineage not in {"root_claim", "parent_chain_match_only"}
                for e in result.entries),
        )
    if result.reason == "partial_census" and len(result.observed) < len(result.observations):
        return InboxEvidenceSummary("partial", len(result.registry), len(result.observed))
    if (result.reason in {"census_revision_stale", "census_revision_unknown"}
            and not result.observations and not result.observed):
        return InboxEvidenceSummary("stale_or_unknown")
    return unavailable
