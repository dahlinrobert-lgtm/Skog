"""Bounded offline evidence census; not a persistent registry or authorization.

A complete, independently approved list is supplied by the caller. The revision
pins describe the *census context*, not the claimed project's message revision.
No message is admitted, and parent matches are only structural evidence matches.
"""
from dataclasses import dataclass
from typing import Optional, Tuple

from project_manager_ai_message_parser import read_markdown_once
from project_manager_ai_message_reader import ReadPin, _valid
from project_manager_ai_message_validation import Pin, _pin_ok

MAX_BATCH = 32
MAX_REGISTRY = 256


@dataclass(frozen=True)
class Evidence:
    source: ReadPin
    claimed_parent: Optional[Pin]


@dataclass(frozen=True)
class Observation:
    source: ReadPin
    reason: str


@dataclass(frozen=True)
class Entry:
    evidence: Evidence
    lineage: str
    status: str = "HOLD"
    execution_allowed: bool = False


@dataclass(frozen=True)
class BatchResult:
    reason: str
    registry: Tuple[Evidence, ...] = ()
    observed: Tuple[Evidence, ...] = ()
    entries: Tuple[Entry, ...] = ()
    observations: Tuple[Observation, ...] = ()
    complete: bool = False
    status: str = "HOLD"
    execution_allowed: bool = False


def _source_ok(source):
    return _valid(source) and source.wire_format == "markdown-evidence"


def _evidence_ok(e):
    return (type(e) is Evidence and _source_ok(e.source)
            and (e.claimed_parent is None or
                 (_pin_ok(e.claimed_parent)
                  and e.claimed_parent.work_id == e.source.message.work_id
                  and e.claimed_parent.message_id != e.source.message.message_id)))


def _key(source):
    p = source.message
    return (p.message_id, p.work_id, p.publication_commit, p.digest,
            source.blob_sha, source.byte_count, source.repository, source.path,
            source.wire_format)


def _ekey(e):
    p = e.claimed_parent
    return (_key(e.source), () if p is None else
            (p.work_id, p.message_id, p.publication_commit, p.digest))


def _revision_ok(value):
    return (type(value) is str and len(value) == 40
            and all(c in "0123456789abcdef" for c in value))


def _entries(registry):
    by_id, by_digest = {}, {}
    for e in registry:
        p = e.source.message
        by_id.setdefault(p.message_id, []).append(e)
        by_digest.setdefault(p.digest, set()).add(p.message_id)

    def conflict(e):
        p = e.source.message
        if len(by_id[p.message_id]) != 1:
            return "id_or_pin_conflict"
        if len(by_digest[p.digest]) != 1:
            return "digest_alias"
        return None

    def lineage(e):
        seen = set()
        current = e
        while True:
            bad = conflict(current)
            if bad:
                return bad if current == e else "ancestor_conflict"
            mid = current.source.message.message_id
            if mid in seen:
                return "parent_cycle"
            seen.add(mid)
            parent = current.claimed_parent
            if parent is None:
                return "root_claim" if current == e else "parent_chain_match_only"
            hits = by_id.get(parent.message_id, ())
            if not hits:
                return "parent_missing"
            if len(hits) != 1:
                return "ancestor_conflict"
            if hits[0].source.message != parent:
                return "parent_pin_mismatch"
            current = hits[0]

    return tuple(Entry(e, lineage(e)) for e in registry)


def collect(requests, approved, prior, expected_revision, observed_revision, fetch):
    """One read per unique approved pin, no retries, no implicit lookup.

    On partial failure retain the previous registry, plus separately returned
    successful observations. On a complete census propose a union of evidence,
    including conflicts; never evict, promote, or persist records.
    """
    if (type(prior) is not tuple or len(prior) > MAX_REGISTRY
            or not all(_evidence_ok(e) for e in prior)):
        return BatchResult("registry_invalid")
    if len(set(prior)) != len(prior):
        return BatchResult("registry_invalid")
    prior = tuple(sorted(prior, key=_ekey))

    def stop(reason):
        return BatchResult(reason, prior, entries=_entries(prior))

    if not (_revision_ok(expected_revision) and _revision_ok(observed_revision)):
        return stop("census_revision_unknown")
    if expected_revision != observed_revision:
        return stop("census_revision_stale")
    if (type(requests) is not tuple or not 0 < len(requests) <= MAX_BATCH
            or not all(_source_ok(p) for p in requests)):
        return stop("manifest_invalid")
    if (type(approved) is not tuple or not 0 < len(approved) <= MAX_BATCH
            or not all(_source_ok(p) for p in approved)):
        return stop("approval_invalid")
    unique = set(requests)
    if unique != set(approved):
        return stop("approval_mismatch")
    # Conservative reserve even when a replay will consume no new slot.
    if len(prior) + len(unique) > MAX_REGISTRY:
        return stop("registry_capacity")
    observed, outcomes = [], []
    prior_set = set(prior)
    for pin in sorted(unique, key=_key):
        result = read_markdown_once(pin, pin, fetch)
        if (result.status, result.reason, result.integrity_checked,
                result.execution_allowed) != (
                "HOLD", "metadata_only_identity_unknown", True, False):
            outcomes.append(Observation(pin, result.reason))
            continue
        meta = result.metadata
        if (meta is None or meta.pin != pin.message
                or meta.identity_verified is not False
                or meta.parent_verified is not False or meta.project_revision is not None):
            outcomes.append(Observation(pin, "projection_unexpected"))
            continue
        e = Evidence(pin, meta.claimed_parent)
        if not _evidence_ok(e):
            outcomes.append(Observation(pin, "projection_unexpected"))
            continue
        observed.append(e)
        outcomes.append(Observation(pin, "exact_evidence_replay" if e in prior_set
                                    else "new_evidence"))
    observed = tuple(sorted(observed, key=_ekey))
    if len(observed) != len(unique):
        return BatchResult("partial_census", prior, observed, _entries(prior),
                           tuple(outcomes))
    union = tuple(sorted(prior_set.union(observed), key=_ekey))
    return BatchResult("complete_evidence_only", union, observed,
                       _entries(union), tuple(outcomes), True)
