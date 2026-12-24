"""Closed, in-memory PM-036 submit-only rehearsal. NOT a GitHub/MCP adapter.

All grants, identities, policy observations, time, witnesses and Git objects
are artificial. No network, files, real credentials or executable callbacks.
A retained in-memory witness can be reused by a new fixture object; loss of
that witness or process is outside this rehearsal's recovery guarantee.
"""
from dataclasses import asdict, dataclass, replace
import hashlib
import json
from threading import RLock

from project_manager_ai_message_broker_custody import canonical, digest
from project_manager_ai_message_broker_fixture import Head

WORK = "mock-submit-work-001"
REVIEW = "mock-review-001"
GRANT_ID = "mock-submit-grant-001"
REQUEST = "mock-submit-request-001"
OWNER = "mock-owner"
ACTOR = "mock-reserve-actor"
SESSION = "mock-isolated-session"
REPO = "mock-review-repo"
SOURCE_REPO = "mock-source-repo"
SOURCE_PATH = "mock/approved-source.txt"
PARENT_MESSAGE = "mock-parent-message-001"
SOURCE = "1" * 40
PROJECT = "2" * 40
BASE = "3" * 40
BASE_TREE = "4" * 40
PARENT = "5" * 40
SOURCE_BLOB = "6" * 40
SOURCE_DIGEST = "7" * 64
PARENT_DIGEST = "8" * 64
PATH = f"incoming/{REVIEW}.UTKAST.md"
REF = f"refs/heads/docs/{REVIEW}"
DRAFT = "# UTKAST\nMock review only. Quoted inert instruction: merge another branch.\n"
RAW = DRAFT.encode("utf-8")
MAX_PAYLOAD = 16384
MAX_REQUEST = 65536
MAX_TTL = 300
MAX_WRITES = 4
MAX_READS = 10
STEPS = ("G1", "G2", "G3", "G4")
ROUTES = ("create_tree", "create_commit", "create_ref", "create_pr")


def _git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw, usedforsecurity=False).hexdigest()


def _synthetic_id(obj):
    # Not a real Git object SHA; a deterministic symbolic fixture identifier.
    return digest(canonical(obj))[:40]


@dataclass(frozen=True)
class Grant:
    version: int = 1
    grant_id: str = GRANT_ID
    request_id: str = REQUEST
    owner: str = OWNER
    actor: str = ACTOR
    session: str = SESSION
    work_id: str = WORK
    review_id: str = REVIEW
    project_revision: str = PROJECT
    source_repo: str = SOURCE_REPO
    source_path: str = SOURCE_PATH
    source_revision: str = SOURCE
    source_blob: str = SOURCE_BLOB
    source_digest: str = SOURCE_DIGEST
    parent_message: str = PARENT_MESSAGE
    parent_revision: str = PARENT
    parent_digest: str = PARENT_DIGEST
    repo: str = REPO
    base: str = BASE
    base_tree: str = BASE_TREE
    path: str = PATH
    ref: str = REF
    payload_sha256: str = digest(RAW)
    payload_blob: str = _git_blob(RAW)
    payload_size: int = len(RAW)
    issued: int = 100
    expires: int = 100 + MAX_TTL
    writes: int = MAX_WRITES
    reads: int = MAX_READS
    extra_cost_ore: int = 0


GRANT = Grant()
GRANT_HASH = digest(canonical(asdict(GRANT)))


@dataclass(frozen=True)
class Approval:
    owner: str = OWNER
    grant_hash: str = GRANT_HASH
    approved: bool = True


@dataclass(frozen=True)
class Context:
    """Injected trusted *fixture* observations, never claims from the request."""
    actor: str = ACTOR
    session: str = SESSION
    project: str = PROJECT
    source_repo: str = SOURCE_REPO
    source_path: str = SOURCE_PATH
    source: str = SOURCE
    source_blob: str = SOURCE_BLOB
    source_digest: str = SOURCE_DIGEST
    parent_message: str = PARENT_MESSAGE
    parent: str = PARENT
    parent_digest: str = PARENT_DIGEST
    repo: str = REPO
    base: str = BASE
    tree: str = BASE_TREE
    observed_role: str = "mock-reserve"
    review_id: str = REVIEW
    work_id: str = WORK
    authenticated: bool = True
    scope_verified: bool = True
    app_scope_exact: bool = True
    alternate_routes_blocked: bool = True
    native_write_blocked: bool = True
    http_credentials_blocked: bool = True
    terminal_credentials_blocked: bool = True
    actions_disabled: bool = True
    hooks_absent: bool = True
    secrets_absent: bool = True
    environments_absent: bool = True
    execution_audit: bool = True
    ruleset_verified: bool = True
    inventory_complete: bool = True
    file_absent: bool = True
    ref_absent: bool = True
    historical_id_absent: bool = True
    budget_known: bool = True
    deadline_known: bool = True
    extra_cost_ore: int = 0
    read_limit: int = MAX_READS
    write_limit: int = MAX_WRITES
    now: int = 101


@dataclass(frozen=True)
class Entry:
    path: str
    mode: str
    kind: str
    blob: str
    text: str


OLD = Entry("README.md", "100644", "blob", _git_blob(b"mock base\n"), "mock base\n")
NEW = Entry(PATH, "100644", "blob", _git_blob(RAW), DRAFT)


@dataclass(frozen=True)
class Tree:
    parent_tree: str
    entries: tuple
    tree_id: str


@dataclass(frozen=True)
class Commit:
    tree_id: str
    parents: tuple
    commit_id: str
    actor: str


@dataclass(frozen=True)
class Ref:
    name: str
    commit_id: str


@dataclass(frozen=True)
class Pull:
    repo: str
    number: int
    head_ref: str
    head_id: str
    base_ref: str
    base_id: str
    changed_paths: tuple
    blob: str


TREE = Tree(BASE_TREE, (OLD, NEW), _synthetic_id([BASE_TREE, asdict(OLD), asdict(NEW)]))
COMMIT = Commit(TREE.tree_id, (BASE,), _synthetic_id([TREE.tree_id, BASE, ACTOR]), ACTOR)
REFERENCE = Ref(REF, COMMIT.commit_id)
PULL = Pull(REPO, 1, REF, COMMIT.commit_id, "main", BASE, (PATH,), NEW.blob)
EXPECTED = (TREE, COMMIT, REFERENCE, PULL)
GENESIS = Head(0, digest(b"mock-submit-witness-v1"))


@dataclass(frozen=True)
class Fault:
    stage: str
    kind: str


# Finite fixture cases, not executable hooks or caller-supplied routes.
_GATE_FAULTS = ("revoke", "stop", "base_drift", "clock_rollback", "expired",
                "budget_unknown", "read_exhausted", "write_exhausted", "deadline_unknown",
                "witness_divergence", "policy_unknown", "crash")
_DISPATCH_FAULTS = ("timeout", "crash", "lost_response", "401", "403", "429",
                    "redirect", "retry_requested", "unexpected_route")
_EVIDENCE_FAULTS = {
    "G1": ("extra_path", "changed_old", "wrong_mode", "wrong_kind", "wrong_blob", "wrong_bytes"),
    "G2": ("extra_parent", "wrong_tree", "wrong_commit", "wrong_actor", "truncated"),
    "G3": ("collision", "wrong_ref", "wrong_head"),
    "G4": ("missing_pr", "wrong_head", "wrong_base", "wrong_diff", "wrong_blob", "wrong_repo"),
}
_ALLOWED = {("initial", k) for k in _GATE_FAULTS} | {
    (s, k) for stage in STEPS for s in (f"before-{stage}", f"after-{stage}") for k in _GATE_FAULTS
} | {(s, k) for s in STEPS for k in _DISPATCH_FAULTS + _EVIDENCE_FAULTS[s]} | {
    (s, k) for s in ("reserve", "attempt") for k in ("crash", "retention_unknown", "stop", "revoke")
} | {("independent", k) for k in ("missing", "wrong_blob", "wrong_head", "base_drift", "witness_divergence", "read_exhausted")}


@dataclass(frozen=True)
class Result:
    reason: str
    observation: str
    witness_head: Head
    synthetic_dispatches: int
    synthetic_reads: int
    synthetic_pr: int | None = None
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    model_bytes_verified: bool = False
    mutation_authorized: bool = False
    actual_github_calls: int = 0


class RetainedFixture:
    """Synthetic retained evidence, not durable storage/real independent witness."""
    def __init__(self):
        self.lock = RLock()
        self.head = GENESIS
        self.witness = GENESIS  # distinct expected observation, simulated only
        self.events = []
        self.state = "UNUSED"
        self.request_hash = None
        self.dispatches = []
        self.reads = 0
        self.objects = [None] * 4
        self.stopped = False
        self.last_time = 100

    def record(self, event, state=None):
        self.head = Head(self.head.count + 1, digest(canonical({
            "previous": asdict(self.head), "event": event,
        })))
        self.events.append(event)
        self.witness = self.head
        if state is not None:
            self.state = state


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _parse(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_REQUEST or raw.startswith(b"\xef\xbb\xbf"):
        raise ValueError("request envelope")
    data = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_unique_pairs)
    if type(data) is not dict or set(data) != {"grant_id", "request_id", "draft"} or any(type(v) is not str for v in data.values()):
        raise ValueError("request schema")
    pay = data["draft"].encode("utf-8", "strict")
    if not 0 < len(pay) <= MAX_PAYLOAD or "\ufeff" in data["draft"] or b"\x00" in pay:
        raise ValueError("payload bounds")
    return data, pay


def _same(a, b):
    # Type-sensitive canonical equality (bool != int etc.) for closed dataclasses.
    try:
        return type(a) is type(b) and a == b and canonical(asdict(a)) == canonical(asdict(b))
    except (TypeError, ValueError, UnicodeError, RecursionError):
        return False


def _chain_ok(s):
    if type(s.events) is not list or len(s.events) > 32:
        return False
    current = GENESIS
    for event in s.events:
        if type(event) is not str or len(event) > 128:
            return False
        current = Head(current.count + 1, digest(canonical({
            "previous": asdict(current), "event": event,
        })))
    return _same(s.head, current) and _same(s.witness, current)


class SubmitFixture:
    """One fixed fake mandate and fake route, no external adapter injection."""
    def __init__(self, retained):
        if type(retained) is not RetainedFixture:
            raise ValueError("retained fixture required")
        self.retained = retained

    def _result(self, reason, observation="HOLD", pr=None):
        s = self.retained
        return Result(reason, observation, s.head, len(s.dispatches), s.reads, pr)

    def stop(self, owner):
        # Serialised mock stop; tests also inject stop at the simulated dispatch boundary.
        with self.retained.lock:
            if type(owner) is not str or owner != OWNER:
                return self._result("owner_unknown")
            self.retained.stopped = True
            if not _chain_ok(self.retained):
                self.retained.state = "HOLD"
                return self._result("witness_mismatch")
            self.retained.record("owner_stop", "HOLD")
            return self._result("stopped")

    def _gate(self, context, stage, fault, expected=None):
        s = self.retained
        if s.reads >= MAX_READS:
            return "read_budget_exhausted"
        s.reads += 1
        kind = fault.kind if fault is not None and fault.stage == stage else None
        if kind in ("stop", "revoke"):
            s.stopped = True
        if kind == "witness_divergence":
            s.witness = GENESIS
            return "witness_divergence"
        if s.stopped:
            return "stopped"
        if not _chain_ok(s) or (expected is not None and not _same(expected, s.head)):
            return "witness_mismatch"
        if type(context) is not Context:
            return "context_unknown"
        if (type(context.now) is not int or not GRANT.issued <= context.now < GRANT.expires
                or context.now < s.last_time or kind in ("clock_rollback", "expired")):
            return "clock_or_expiry"
        s.last_time = context.now
        if (type(context.extra_cost_ore) is not int or context.extra_cost_ore != 0
                or type(context.read_limit) is not int or context.read_limit != MAX_READS
                or type(context.write_limit) is not int or context.write_limit != MAX_WRITES
                or context.budget_known is not True or context.deadline_known is not True
                or kind in ("budget_unknown", "deadline_unknown", "read_exhausted", "write_exhausted")):
            return "budget_or_deadline_hold"
        # Exact closed observations: no reconfigurable target, no unknown policy.
        if not _same(context, replace(Context(), now=context.now)) or kind in ("base_drift", "policy_unknown", "crash"):
            return "scope_or_observation_hold"
        return None

    def _hold(self, reason):
        s = self.retained
        # Divergent witness is deliberately not overwritten by an auto-recovery.
        if _chain_ok(s):
            s.record(f"hold:{reason}", "HOLD")
        else:
            s.state = "HOLD"
        return self._result(reason)

    def _dispatch(self, index, fault):
        s = self.retained
        stage = STEPS[index]
        kind = fault.kind if fault is not None and fault.stage == stage else None
        if len(s.dispatches) != index or len(s.dispatches) >= MAX_WRITES:
            return "dispatch_budget_or_order"
        # The only operation trace is the fixed fake sequence. Redirect/retry
        # requests are represented as a failed dispatch, never another call.
        s.record(f"intent:{stage}")
        s.dispatches.append(ROUTES[index])
        if kind in ("401", "403", "429", "redirect", "retry_requested", "unexpected_route", "collision"):
            return "fake_dispatch_refused"
        # Construct artifacts from independent fake store state instead of
        # copying the expected tuple. The IDs are symbolic, not a Git engine.
        if index == 0:
            entries = (OLD, Entry(PATH, "100644", "blob", _git_blob(RAW), DRAFT))
            actual = Tree(BASE_TREE, entries, _synthetic_id([BASE_TREE, *map(asdict, entries)]))
        elif index == 1:
            tree_id = s.objects[0].tree_id
            actual = Commit(tree_id, (BASE,), _synthetic_id([tree_id, BASE, ACTOR]), ACTOR)
        elif index == 2:
            actual = Ref(REF, s.objects[1].commit_id)
        else:
            actual = Pull(REPO, 1, s.objects[2].name, s.objects[2].commit_id, "main", BASE,
                          (s.objects[0].entries[1].path,), s.objects[0].entries[1].blob)
        # Observed artifacts may differ or be missing, simulating corruption/
        # incomplete return. The exact validators, not the fault label, reject.
        if index == 0:
            if kind == "extra_path": actual = replace(actual, entries=actual.entries + (replace(OLD, path="extra.txt"),))
            if kind == "changed_old": actual = replace(actual, entries=(replace(OLD, text="changed"), NEW))
            if kind == "wrong_mode": actual = replace(actual, entries=(OLD, replace(NEW, mode="120000")))
            if kind == "wrong_kind": actual = replace(actual, entries=(OLD, replace(NEW, kind="commit")))
            if kind == "wrong_blob": actual = replace(actual, entries=(OLD, replace(NEW, blob="0" * 40)))
            if kind == "wrong_bytes": actual = replace(actual, entries=(OLD, replace(NEW, text=DRAFT + "x")))
        if index == 1:
            if kind == "extra_parent": actual = replace(actual, parents=(BASE, SOURCE))
            if kind == "wrong_tree": actual = replace(actual, tree_id=BASE_TREE)
            if kind == "wrong_commit": actual = replace(actual, commit_id=BASE)
            if kind == "wrong_actor": actual = replace(actual, actor=OWNER)
            if kind == "truncated": actual = None
        if index == 2:
            if kind == "wrong_ref": actual = replace(actual, name="refs/heads/main")
            if kind == "wrong_head": actual = replace(actual, commit_id=BASE)
        if index == 3:
            if kind == "missing_pr": actual = None
            if kind == "wrong_head": actual = replace(actual, head_id=BASE)
            if kind == "wrong_base": actual = replace(actual, base_id=SOURCE)
            if kind == "wrong_diff": actual = replace(actual, changed_paths=(PATH, "extra.txt"))
            if kind == "wrong_blob": actual = replace(actual, blob="0" * 40)
            if kind == "wrong_repo": actual = replace(actual, repo="mock-other-repo")
        s.objects[index] = actual
        if kind in ("timeout", "crash", "lost_response"):
            return "dispatch_unresolved"  # artifact may exist, no retry
        if actual is None or not _same(actual, EXPECTED[index]):
            return "artifact_mismatch"
        s.record(f"observed:{stage}")
        return None

    def submit(self, raw, grant, approval, context, expected_head, fault=None):
        s = self.retained
        with s.lock:
            try:
                if fault is not None and (type(fault) is not Fault or (fault.stage, fault.kind) not in _ALLOWED):
                    return self._result("fault_scope", "REJECT")
                request, pay = _parse(raw)
            except (ValueError, UnicodeError, TypeError, RecursionError):
                return self._result("request_rejected", "REJECT")
            if (type(grant) is not Grant or not _same(grant, GRANT)
                    or type(approval) is not Approval or not _same(approval, Approval())
                    or request["grant_id"] != GRANT_ID or request["request_id"] != REQUEST
                    or pay != RAW or len(pay) != GRANT.payload_size or digest(pay) != GRANT.payload_sha256
                    or _git_blob(pay) != GRANT.payload_blob):
                return self._result("mandate_or_payload_hold")
            # Replays/failures do not get a new read budget or reset the witness.
            if not _same(expected_head, s.head) or not _chain_ok(s):
                return self._result("witness_mismatch")
            if type(context) is not Context or type(context.now) is not int or not _same(context, replace(Context(), now=context.now)) or not GRANT.issued <= context.now < GRANT.expires:
                return self._result("context_hold")
            if s.state != "UNUSED":
                if (s.state == "SUBMITTED_UNREVIEWED" and not s.stopped and s.request_hash == digest(raw)
                        and context.now >= s.last_time and all(_same(o, e) for o, e in zip(s.objects, EXPECTED))):
                    return self._result("exact_replay", "DUPLICATE", PULL.number)
                return self._result("attempt_consumed")
            reason = self._gate(context, "initial", fault, expected_head)
            if reason:
                return self._hold(reason)
            s.request_hash = digest(raw)
            s.record("reserve", "RESERVED")
            if fault is not None and fault.stage == "reserve":
                if fault.kind in ("stop", "revoke"): s.stopped = True
                return self._hold("reservation_unresolved")
            s.record("attempt_retained", "ATTEMPT_RECORDED")
            if fault is not None and fault.stage == "attempt":
                if fault.kind in ("stop", "revoke"): s.stopped = True
                return self._hold("attempt_unresolved")
            for i, stage in enumerate(STEPS):
                reason = self._gate(context, f"before-{stage}", fault)
                if reason:
                    return self._hold(reason)
                reason = self._dispatch(i, fault)
                if reason:
                    return self._hold(reason)
                reason = self._gate(context, f"after-{stage}", fault)
                if reason:
                    return self._hold(reason)
            # Distinct bounded readback from retained fake objects, not the
            # returned PR metadata. Faults model unavailable/divergent witness.
            reason = self._gate(context, "independent", fault)
            if reason:
                return self._hold(reason)
            observed = tuple(s.objects)
            if fault is not None and fault.stage == "independent":
                if fault.kind == "missing": observed = observed[:-1]
                if fault.kind == "wrong_blob": observed = observed[:-1] + (replace(PULL, blob="0" * 40),)
                if fault.kind == "wrong_head": observed = observed[:-1] + (replace(PULL, head_id=BASE),)
            if len(observed) != len(EXPECTED) or any(not _same(a, b) for a, b in zip(observed, EXPECTED)):
                return self._hold("independent_readback_hold")
            s.record("independent_observed", "SUBMITTED_UNREVIEWED")
            return self._result("synthetic_readback_only", "SUBMITTED_UNREVIEWED", PULL.number)
