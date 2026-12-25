"""C2a disposable POSIX pre-dispatch custody rehearsal; never a live gate.

Uses the existing C1 order/request/receipt and shared PCP exclusive file
primitives. No provider, real credential, executable transport or authoritative
ledger. The caller must retain the exact plan, root identities and head.
"""
from dataclasses import asdict, dataclass
import os
from pathlib import Path
import tempfile

from api_route_rehearsal import HEX, TARIFF_PIN, _integer, _shape, prepare_request, rehearse, sha
from delegation_order_rehearsal import MESSAGE_ID, prepare
from delegation_receipt_rehearsal import ATTEMPT_FIELDS, _bounded_history, digest
from delegation_selection_rehearsal import WORK_ID
from project_manager_ai_message_broker_custody import CustodyError, require
from project_manager_ai_message_broker_witness import _create, _check_exact

PILOT = "PM036-C2A-MOCK-API-CUSTODY-v1"
ROOT_PREFIX = "pm036-api-custody-"
NAMES = (("journal", "intent.json"), ("witness", "reserved.json"),
         ("journal", "attempt.json"))
FAULTS = ("none", "stop_after_intent", "revoke_after_witness", "lost_after_attempt")


@dataclass(frozen=True)
class Plan:
    kind: str
    work_id: str
    message_id: str
    prepared_at: int
    attempt_at: int
    expires_at: int
    request_sha256: str
    payload_sha256: str
    attempt_sha256: str
    tariff_sha256: str


@dataclass(frozen=True)
class Head:
    count: int
    sha256: str


@dataclass(frozen=True)
class Scope:
    root: Path
    identities: tuple  # retained device/inode pairs, not authenticated storage IDs
    genesis_sha256: str


@dataclass(frozen=True)
class Observation:
    reason: str
    visible_count: int | None = None
    retained_candidate: Head | None = None
    envelope_result: object | None = None
    status: str = "HOLD"
    provider_contacted: bool = False
    actual_usage_verified: bool = False
    actual_cost_verified: bool = False
    transport_qualified: bool = False
    independent_authority_verified: bool = False
    dispatch_allowed: bool = False
    retry_allowed: bool = False
    execution_allowed: bool = False
    integration_allowed: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False
    budget_reserved: bool = False


def preview(tasks, spec, *, prepared_at, order_history, kind, tariff_pin, attempt):
    """Pure preview, not a reservation. Recompute the exact earlier C1 contract."""
    req = prepare_request(tasks, spec, prepared_at=prepared_at, order_history=order_history,
                          kind=kind, tariff_pin=tariff_pin)
    if req is None:
        return None
    order = prepare(tasks, spec, now=prepared_at, history=order_history)
    if (not _shape(attempt, ATTEMPT_FIELDS)
            or type(attempt["work_id"]) is not str or attempt["work_id"] != order.work_id
            or type(attempt["message_id"]) is not str or attempt["message_id"] != order.message_id
            or type(attempt["mode"]) is not str or attempt["mode"] != "fixture_only"
            or not _integer(attempt["ordinal"], 1, 1)
            or not _integer(attempt["attempt_at"], prepared_at, spec["expires_at"] - 1)):
        return None
    return Plan(kind, order.work_id, order.message_id, prepared_at, attempt["attempt_at"],
                spec["expires_at"], req.request_sha256, sha(req.body),
                digest("pm036-mock-attempt-v1", attempt), tariff_pin)


def _valid(plan):
    return (type(plan) is Plan and type(plan.kind) is str and plan.kind in ("census", "completion")
            and type(plan.work_id) is str and WORK_ID.fullmatch(plan.work_id)
            and type(plan.message_id) is str and MESSAGE_ID.fullmatch(plan.message_id)
            and _integer(plan.prepared_at) and _integer(plan.attempt_at, plan.prepared_at)
            and _integer(plan.expires_at, plan.attempt_at + 1)
            and plan.expires_at - plan.prepared_at <= 300
            and all(type(getattr(plan, k)) is str and HEX.fullmatch(getattr(plan, k))
                    for k in ("request_sha256", "payload_sha256", "attempt_sha256", "tariff_sha256"))
            and plan.tariff_sha256 == TARIFF_PIN)


def _witness(plan):
    # Exactly the existing C1 witness shape, not an enrollment proof.
    return dict(namespace="mock-api-attempt-witness-v1", request_sha256=plan.request_sha256,
                attempt_sha256=plan.attempt_sha256, message_id=plan.message_id,
                state="mock_spent", reserved_at=plan.attempt_at)


def _records(plan):
    require(_valid(plan), "invalid_plan")
    genesis = Head(0, digest(PILOT + ":genesis", asdict(plan)))
    head = genesis
    records, heads = [], [genesis]
    from api_route_rehearsal import encode
    for i, (directory, filename) in enumerate(NAMES, 1):
        content = asdict(plan) if i == 1 else _witness(plan) if i == 2 else {
            "attempt_sha256": plan.attempt_sha256,
            "witness_sha256": digest("pm036-mock-api-witness-v1", _witness(plan)),
            "ordinal": 1,
        }
        raw = encode(dict(pilot=PILOT, genesis=genesis.sha256, previous=head.sha256,
                          sequence=i, directory=directory, filename=filename, content=content))
        head = Head(i, sha(raw))
        records.append(raw)
        heads.append(head)
    return tuple(records), tuple(heads)


def head_at(plan, count):
    """Pure expected head; retain separately before any mutation."""
    require(_integer(count, 0, len(NAMES)), "head_count")
    return _records(plan)[1][count]


def _root(path):
    require(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "posix_only")
    require(type(path) is type(Path()) and path.is_absolute()
            and path.name.startswith(ROOT_PREFIX) and path.parent.resolve() == Path(tempfile.gettempdir()).resolve()
            and path.is_dir() and not path.is_symlink(), "disposable_root")
    with os.scandir(path) as items:
        names = set()
        for item in items:
            require(len(names) < 2 and item.is_dir(follow_symlinks=False), "root_extent")
            names.add(item.name)
    require(names == {"journal", "witness"}, "root_directories")
    dirs = (path, path / "journal", path / "witness")
    ids = tuple((st.st_dev, st.st_ino) for st in (d.stat() for d in dirs))
    require(len(set(ids)) == 3, "separate_directories")
    return ids


def _prefix(scope, plan):
    require(type(scope) is Scope and type(scope.identities) is tuple
            and _root(scope.root) == scope.identities
            and type(scope.genesis_sha256) is str
            and scope.genesis_sha256 == head_at(plan, 0).sha256, "root_identity_or_plan")
    records, _ = _records(plan)
    found = set()
    for directory in ("journal", "witness"):
        with os.scandir(scope.root / directory) as items:
            for item in items:
                require(len(found) < len(NAMES) and item.is_file(follow_symlinks=False)
                        and item.stat(follow_symlinks=False).st_nlink == 1, "record_extent_or_type")
                found.add((directory, item.name))
    count = len(found)
    require(found == set(NAMES[:count]), "nonprefix")
    for (directory, filename), raw in zip(NAMES[:count], records[:count]):
        _check_exact(scope.root / directory / filename, raw)
    return count


def bind_empty(root, plan):
    """Explicit fresh disposable scope. Never adopt a nonempty directory."""
    path = Path(root).absolute()
    scope = Scope(path, _root(path), head_at(plan, 0).sha256)
    require(_prefix(scope, plan) == 0, "not_empty")
    return scope


def _head_valid(plan, retained):
    return (type(retained) is Head and _integer(retained.count, 0, len(NAMES))
            and type(retained.sha256) is str and retained == head_at(plan, retained.count))


def inspect(scope, plan, retained, *, quiescent=False):
    """Read-only; an older retained head cannot prove absence of a past attempt."""
    try:
        require(quiescent is True and _valid(plan) and _head_valid(plan, retained), "retained_scope")
        count = _prefix(scope, plan)
    except (CustodyError, OSError, TypeError, ValueError, RecursionError):
        return Observation("divergent_or_unavailable")
    if count < retained.count:
        return Observation("rollback_relative_to_retained_head", count)
    if count == 0:
        return Observation("empty_fixture_only", count)
    # Even the complete prefix only proves synthetic consumption visible;
    # neither a provider result nor a new authorization can be inferred.
    return Observation(("consumed_outcome_unknown" if count == len(NAMES)
                        else "partial_attempt_no_retry"), count)


def run_once(scope, plan, retained, *, tasks, spec, prepared_at, order_history,
             kind, tariff_pin, attempt, consumed_messages, exchange, now,
             stop=False, revoked=False, fault="none"):
    """Reserve intent, consume separate witness, then attempt; only then replay C1.

    Explicit synthetic fault positions exercise terminal partial state. No
    rollback/recovery writer, no callback. A new run can never resume a nonempty
    prefix. The test clock and stop/revoke inputs are not live trust signals.
    """
    if stop is not False or revoked is not False:
        return Observation("stop_or_revoke")
    if type(fault) is not str or fault not in FAULTS:
        return Observation("fault_scope")
    exact = preview(tasks, spec, prepared_at=prepared_at, order_history=order_history,
                    kind=kind, tariff_pin=tariff_pin, attempt=attempt)
    if (not _valid(plan) or exact is None or plan != exact
            or not _integer(now, plan.attempt_at, plan.expires_at - 1)
            or not _bounded_history(consumed_messages) or plan.message_id in consumed_messages):
        return Observation("plan_or_history_or_time")
    try:
        require(_head_valid(plan, retained) and retained.count == 0, "not_genesis")
        require(_prefix(scope, plan) == 0, "prior_attempt")
        records, heads = _records(plan)
        for i, ((directory, filename), raw) in enumerate(zip(NAMES, records), 1):
            require(_prefix(scope, plan) == i - 1, "prior_prefix_changed")
            _create(scope.root / directory / filename, raw)
            require(_prefix(scope, plan) == i, "candidate_prefix_changed")
            if i == 1 and fault == "stop_after_intent":
                return Observation("stop_after_intent_no_retry", i, heads[i])
            if i == 2 and fault == "revoke_after_witness":
                return Observation("revoke_after_witness_no_retry", i, heads[i])
            if i == 3 and fault == "lost_after_attempt":
                return Observation("consumed_outcome_unknown", i, heads[i])
        # Exact pre-dispatch marks are visible. Only an inert C1 *observation*
        # follows; C1 takes data, never invokes a caller or provider.
        require(_prefix(scope, plan) == len(NAMES), "attempt_not_visible")
        witness = _witness(plan)
        result = rehearse(tasks, spec, prepared_at=prepared_at, order_history=order_history,
                          kind=kind, tariff_pin=tariff_pin, attempt=attempt,
                          witness=witness, witness_pin=digest("pm036-mock-api-witness-v1", witness),
                          consumed_messages=consumed_messages, exchange=exchange, now=now)
        require(_prefix(scope, plan) == len(NAMES), "changed_after_fixture_observation")
        return Observation("consumed_fixture_observed", len(NAMES), heads[-1], result)
    except (CustodyError, OSError, TypeError, ValueError, RecursionError):
        # Never delete a marker or adopt a new floor from disk after ambiguity.
        return Observation("custody_hold_no_retry")
