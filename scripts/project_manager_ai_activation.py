"""Offline level-zero readiness rehearsal; never authorizes or invokes a model."""
from dataclasses import dataclass
from threading import Lock

import project_manager_ai_coordination as coordination
from project_manager_ai_routing import (
    COMMIT, _amount, _check, _currency, _hash, _ident, _sha,
)

REQUIRED = ("identity", "provider_terms", "synthetic_data", "isolated_runtime",
            "budget_metering", "independent_review", "stop_and_revocation")
MAX_EVIDENCE_AGE = 86400
MAX_APPROVAL_AGE = 1800


def _fixture_id(value):
    return _ident(value) and value.startswith("fixture/") and len(value) > 8


def _time(value):
    return type(value) is int and 0 <= value <= 253402300799


@dataclass(frozen=True)
class Manifest:
    pilot_id: str
    provider_id: str
    model_id: str
    model_version: str
    owner_id: str
    reviewer_id: str
    scope: str
    source_commit: str
    level: int
    capability: str
    data_class: str
    token_limit: int
    cost_limit_micros: int
    currency: str
    coordination_plan_sha256: str
    coordination_snapshot_sha256: str


@dataclass(frozen=True)
class Attestation:
    manifest_sha256: str
    kind: str
    reviewer_id: str
    artifact_sha256: str
    observed_at: int
    passed: bool


@dataclass(frozen=True)
class Revocation:
    manifest_sha256: str
    reporter_id: str
    evidence_sha256: str


@dataclass(frozen=True)
class State:
    manifest_sha256: str
    attestations: tuple[Attestation, ...]
    revocation: Revocation | None


@dataclass(frozen=True)
class OwnerDecision:
    manifest_sha256: str
    readiness_head_sha256: str
    owner_id: str
    issued_at: int
    expires_at: int
    approved: bool


@dataclass(frozen=True)
class Result:
    status: str
    missing: tuple[str, ...] = ()
    simulated_ready: bool = False
    execution_allowed: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False


def manifest_sha256(m):
    _check(type(m) is Manifest and all(_fixture_id(x) for x in
           (m.pilot_id, m.provider_id, m.model_id, m.model_version, m.owner_id,
            m.reviewer_id)) and len({m.model_id, m.model_version, m.owner_id, m.reviewer_id}) == 4
           and _ident(m.scope) and type(m.source_commit) is str
           and COMMIT.fullmatch(m.source_commit) and type(m.level) is int and m.level == 0
           and m.capability == "synthetic_review" and m.data_class == "synthetic"
           and _amount(m.token_limit) and m.token_limit > 0
           and _amount(m.cost_limit_micros) and m.cost_limit_micros > 0
           and _currency(m.currency) and _sha(m.coordination_plan_sha256)
           and _sha(m.coordination_snapshot_sha256), "initial synthetic manifest")
    return _hash(m)


def coordination_snapshot_sha256(snapshot):
    _check(type(snapshot) is coordination.Snapshot, "coordination snapshot type")
    return _hash(snapshot)


class ReadinessFixture:
    """One local append-only checklist and irreversible revocation.

    Retained head and clock are fixture inputs, not an authenticated time or
    cross-process trust boundary. No operation creates a Grant.
    """

    def __init__(self, manifest, retained_manifest_sha256, rehearsal):
        pin = manifest_sha256(manifest)
        _check(pin == retained_manifest_sha256 and type(rehearsal) is coordination.CoordinationFixture,
               "retained manifest or rehearsal")
        self._manifest, self._pin, self._rehearsal = manifest, pin, rehearsal
        self._state = State(pin, (), None)
        self._lock = Lock()

    def snapshot(self):
        with self._lock:
            return self._state, _hash(self._state)

    def append(self, expected_head, a):
        _check(type(a) is Attestation and a.manifest_sha256 == self._pin
               and type(a.kind) is str and a.kind in REQUIRED
               and a.reviewer_id == self._manifest.reviewer_id
               and _sha(a.artifact_sha256) and _time(a.observed_at)
               and type(a.passed) is bool, "attestation schema or binding")
        with self._lock:
            s = self._state
            _check(expected_head == _hash(s) and s.revocation is None
                   and all(x.kind != a.kind and x.artifact_sha256 != a.artifact_sha256
                           for x in s.attestations), "stale head, revoked or replayed attestation")
            self._state = State(self._pin, s.attestations + (a,), None)
            return _hash(self._state)

    def revoke(self, expected_head, r):
        _check(type(r) is Revocation and r.manifest_sha256 == self._pin
               and r.reporter_id in (self._manifest.owner_id, self._manifest.reviewer_id)
               and _sha(r.evidence_sha256), "revocation schema or binding")
        with self._lock:
            s = self._state
            _check(expected_head == _hash(s) and s.revocation is None,
                   "stale head or already revoked")
            self._state = State(self._pin, s.attestations, r)
            return _hash(self._state)

    def assess(self, expected_head, now, owner=None):
        _check(_time(now), "fixture clock")
        with self._lock:
            m, s = self._manifest, self._state
            if s.revocation is not None:
                return Result("revoked_hold")
            if expected_head != _hash(s):
                return Result("head_hold")
            snap = self._rehearsal.snapshot()
            if (snap.status != "synthetic_complete" or snap.budget.hold or snap.incidents
                    or snap.plan_sha256 != m.coordination_plan_sha256
                    or coordination_snapshot_sha256(snap) != m.coordination_snapshot_sha256):
                return Result("coordination_hold")
            # This is public synthetic rehearsal evidence, not actual qualification.
            selected = tuple(r for r in snap.budget.reservations if r.model_id == m.model_version)
            if (not selected or any(r.task.scope != m.scope or r.task.source_commit != m.source_commit
                    or r.task.reviewer_id != m.reviewer_id or r.task.data_class != m.data_class
                    or r.task.capability != m.capability or r.task.currency != m.currency
                    for r in selected)):
                return Result("coordination_scope_hold")
            return assess_evidence(m, s, expected_head, now, owner)


def assess_evidence(m, s, expected_head, now, owner):
    """Historical fixture checks only; caller must also enforce live coordination."""
    _check(_time(now), "fixture clock")
    if s.revocation is not None:
        return Result("revoked_hold")
    if expected_head != _hash(s):
        return Result("head_hold")
    missing = tuple(k for k in REQUIRED if all(a.kind != k for a in s.attestations))
    if missing:
        return Result("missing_evidence_hold", missing)
    if any(not a.passed for a in s.attestations):
        return Result("failed_evidence_hold")
    if any(not 0 <= now-a.observed_at <= MAX_EVIDENCE_AGE for a in s.attestations):
        return Result("freshness_hold")
    if (type(owner) is not OwnerDecision or owner.manifest_sha256 != s.manifest_sha256
            or owner.readiness_head_sha256 != expected_head or owner.owner_id != m.owner_id
            or owner.approved is not True or not _time(owner.issued_at)
            or not _time(owner.expires_at) or not
            owner.issued_at <= now < owner.expires_at
            or not 0 < owner.expires_at-owner.issued_at <= MAX_APPROVAL_AGE
            or any(owner.issued_at < a.observed_at for a in s.attestations)):
        return Result("owner_hold")
    return Result("synthetic_ready", simulated_ready=True)
