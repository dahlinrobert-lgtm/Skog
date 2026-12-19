"""Offline-only municipal package retention rehearsal; never authorizes deletion.

Inputs are a trusted synthetic, coherent census, not a discovery mechanism or
an attestation of storage retention. Shared manifests and all non-package
objects are outside removal scope. No storage client, clock or delete API.
"""
from dataclasses import asdict, dataclass, field
from types import SimpleNamespace

from scripts.lantmateriet_active_version_reader import ActiveReadPin
from scripts.lantmateriet_pinned_activation import (
    ActivationRejected, _canonical, _hash, _pointer_payload,
)
from scripts.lantmateriet_pinned_version_custody import (
    CustodyApproval, Scope, VersionPin, _CODE, _ETAG, _match, _scope,
    _validate_approval, _version_pointer_fields, _custody,
)

_MAX_ROWS = 4096
_ROLES = ("reader", "staging", "release", "rollback", "audit", "backup", "recovery")
_MAX_TIME = 253402300799


@dataclass(frozen=True)
class Delivery:
    approval: CustodyApproval
    retired_at: int | None = None  # trusted explicit retirement, never version creation time


@dataclass(frozen=True)
class Protection:
    role: str
    approval: CustodyApproval


@dataclass(frozen=True)
class Census:
    scope: Scope
    municipality_code: str
    revision: int
    observed_at: int
    active: ActiveReadPin
    deliveries: tuple[Delivery, ...]
    protections: tuple[Protection, ...]
    # Explicit coverage of each role, including empty sets, and inventory.
    complete_roles: tuple[str, ...]
    inventory_complete: bool
    activation_clear: bool  # false/unknown pending/UNKNOWN/unfenced => HOLD


@dataclass(frozen=True)
class Plan:
    status: str
    reason: str
    observed_at: int | None = None
    evidence_sha256: str | None = None
    grace_seconds: int | None = None
    candidates: tuple[VersionPin, ...] = ()
    retained_packages: tuple[VersionPin, ...] = ()
    retained_manifests: tuple[VersionPin, ...] = ()
    deletion_authorized: bool = field(default=False, init=False)
    live_readiness_verified: bool = field(default=False, init=False)


def _require(condition, reason):
    if not condition:
        raise ActivationRejected(reason)


def _time(value):
    return type(value) is int and 0 <= value <= _MAX_TIME


def _check_approval(census, approval):
    _validate_approval(SimpleNamespace(scope=census.scope), approval)
    p = approval.activation
    _require(p.municipality_code == census.municipality_code, "foreign municipality")
    _require(approval.custody_sha256 == _hash(_canonical(_custody(
        approval.package, p.municipality_code, p.delivery_id, p.qa_candidate_sha256))),
        "custody digest differs")


def _pointer_hash(approval):
    return _hash(_canonical(_pointer_payload(
        approval.activation, _version_pointer_fields(approval))))


def plan_retention(census: Census, *, grace_seconds: int) -> Plan:
    """Return exact package candidates or HOLD; grace is a fixture input.

    A single-delivery-per-ID census intentionally holds ambiguous alternatives.
    Even a candidate remains retained until a different, approved system
    proves storage retention, complete cross-reference discovery and fencing.
    """
    try:
        _require(type(census) is Census, "missing census")
        _scope(census.scope)
        _require(_match(_CODE, census.municipality_code), "invalid municipality")
        _require(type(census.revision) is int and 0 < census.revision <= 2**63 - 1
                 and _time(census.observed_at), "invalid census revision/time")
        _require(type(grace_seconds) is int and 0 < grace_seconds <= _MAX_TIME,
                 "invalid grace")
        _require(census.inventory_complete is True and census.activation_clear is True,
                 "incomplete inventory or unresolved activation")
        _require(type(census.complete_roles) is tuple
                 and len(census.complete_roles) == len(_ROLES)
                 and all(type(r) is str for r in census.complete_roles)
                 and set(census.complete_roles) == set(_ROLES), "incomplete reference census")
        _require(type(census.deliveries) is tuple and 0 < len(census.deliveries) <= _MAX_ROWS
                 and type(census.protections) is tuple and len(census.protections) <= _MAX_ROWS,
                 "invalid census rows")
        inventory = {}
        for row in census.deliveries:
            _require(type(row) is Delivery, "invalid delivery row")
            _check_approval(census, row.approval)
            key = row.approval.activation.delivery_id
            _require(key not in inventory, "ambiguous delivery version")
            _require(row.retired_at is None or
                     (_time(row.retired_at) and row.retired_at <= census.observed_at),
                     "invalid retirement time")
            inventory[key] = row

        def lookup(approval):
            _check_approval(census, approval)
            key = approval.activation.delivery_id
            _require(key in inventory and inventory[key].approval == approval,
                     "reference not in exact inventory")
            return key

        active = census.active
        _require(type(active) is ActiveReadPin and _match(_ETAG, active.pointer_etag),
                 "missing active pointer pin")
        key = lookup(active.approval)
        _require(active.pointer_sha256 == _pointer_hash(active.approval)
                 and inventory[key].retired_at is None, "inconsistent active pin")
        held = {key}
        # Always keep the immediate predecessor, even outside the grace window.
        previous = active.approval.activation.predecessor
        if previous is not None:
            _require(previous.delivery_id in inventory, "missing predecessor")
            predecessor = inventory[previous.delivery_id].approval
            _require(previous.pointer_sha256 == _pointer_hash(predecessor),
                     "predecessor custody mismatch")
            held.add(previous.delivery_id)
        unique_refs = set()
        for ref in census.protections:
            _require(type(ref) is Protection and type(ref.role) is str
                     and ref.role in _ROLES, "invalid protection")
            key = lookup(ref.approval)
            _require((ref.role, key) not in unique_refs, "duplicate protection")
            unique_refs.add((ref.role, key))
            held.add(key)

        candidates, retained, manifests = [], [], []
        for key, row in sorted(inventory.items()):
            manifests.append(row.approval.manifest)
            if (key in held or row.retired_at is None
                    or census.observed_at - row.retired_at < grace_seconds):
                retained.append(row.approval.package)
            else:
                candidates.append(row.approval.package)
        # Bind every input except observation time, which must advance at recheck.
        evidence = asdict(census)
        del evidence["observed_at"]
        evidence["complete_roles"] = sorted(census.complete_roles)
        evidence["deliveries"] = [asdict(r) for _, r in sorted(inventory.items())]
        evidence["protections"] = [asdict(r) for r in sorted(
            census.protections, key=lambda r: (r.role, r.approval.activation.delivery_id))]
        digest = _hash(_canonical({"census": evidence, "grace_seconds": grace_seconds}))
        return Plan("CANDIDATE_ONLY", "no delete authority", census.observed_at, digest,
                    grace_seconds, tuple(candidates), tuple(retained), tuple(manifests))
    except (ActivationRejected, TypeError, ValueError, AttributeError) as exc:
        return Plan("HOLD", str(exc))


def recheck_retention(original: Plan, fresh: Census, *, grace_seconds: int) -> Plan:
    """Re-evaluate, never authorize use of an old plan after a new observation.

    A changed revision, reference, inventory, policy or candidate set requires
    a new independent plan. This comparison is NOT an atomic delete fence.
    """
    checked = plan_retention(fresh, grace_seconds=grace_seconds)
    if (type(original) is not Plan or original.status != "CANDIDATE_ONLY"
            or checked.status != "CANDIDATE_ONLY" or not _time(original.observed_at)
            or checked.observed_at <= original.observed_at
            or original.evidence_sha256 != checked.evidence_sha256
            or original.grace_seconds != checked.grace_seconds
            or original.candidates != checked.candidates
            or original.retained_packages != checked.retained_packages
            or original.retained_manifests != checked.retained_manifests):
        return Plan("HOLD", "plan or fresh observation changed")
    return checked
