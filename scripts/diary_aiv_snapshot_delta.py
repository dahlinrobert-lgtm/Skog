"""G2c.2: bounded synthetic snapshot replay, coverage and exact byte dedup.

No source I/O, persistence, real identity mapping, deletions or alerts.
All independent pins/coverage assertions are caller-provided fixture evidence.
"""
from dataclasses import asdict, dataclass
import hashlib
import json

from scripts.diary_aiv_observation_model import (
    MAX_BYTES, MAX_ROWS, Key, assess, pin_ok, stamp, token,
)

LAYERS = ("project", "initiative", "action", "point", "line", "polygon")
BLOCK = 512
MAX_ATTEMPTS = 32
MAX_PAGES = 64
MAX_REFS = (MAX_BYTES + BLOCK - 1) // BLOCK


@dataclass(frozen=True)
class LayerPlan:
    layer: str
    counts: tuple


@dataclass(frozen=True)
class Plan:
    scope: str
    observation: str
    observed_at: str
    raw_sha256: str
    layers: tuple


@dataclass(frozen=True)
class Page:
    plan_sha256: str
    layer: str
    number: int
    ok: bool
    terminal: bool
    members: tuple


@dataclass(frozen=True)
class Attempt:
    raw: bytes
    plan: Plan
    pages: tuple


@dataclass(frozen=True)
class Expected:
    plan_sha256: str
    attempt_sha256: str


@dataclass(frozen=True)
class Entry:
    plan: Plan
    pages: tuple
    size: int
    refs: tuple
    disposition: str


@dataclass(frozen=True)
class Archive:
    blocks: tuple  # sorted (SHA-256, exact bytes)
    entries: tuple


@dataclass(frozen=True)
class Replay:
    attempts: tuple
    dispositions: tuple
    latest_complete: str | None
    actual_coverage_verified: bool = False
    stable_identity_verified: bool = False
    source_admission_allowed: bool = False
    deletion_allowed: bool = False
    alerts_allowed: bool = False
    publication_allowed: bool = False


@dataclass(frozen=True)
class Identity:
    old_pin: str
    new_pin: str
    old_key: Key
    new_key: Key
    evidence_sha256: str
    assertion: str


@dataclass(frozen=True)
class Comparison:
    decision: str
    fields: tuple = ()
    actual_identity_verified: bool = False
    actual_change_verified: bool = False
    alerts_allowed: bool = False
    publication_allowed: bool = False


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def plan_pin(plan):
    return digest(asdict(plan))


def attempt_pin(attempt):
    return digest({"raw_sha256": sha(attempt.raw), "plan": asdict(attempt.plan),
                   "pages": [asdict(page) for page in attempt.pages]})


def identity_pin(identity):
    return digest(asdict(identity))


def graph_members(graph):
    """Hash typed projections, not original provider records or stable IDs."""
    result = {layer: [] for layer in LAYERS}
    for node in graph.nodes:
        result[node.key.layer].append(digest({"node": asdict(node)}))
    for relation in graph.relations:
        result[relation.child.layer].append(digest({"relation": asdict(relation)}))
    return {k: tuple(sorted(v)) for k, v in result.items()}


def _plan(plan):
    need(type(plan) is Plan and token(plan.scope) and token(plan.observation)
         and pin_ok(plan.raw_sha256) and type(plan.layers) is tuple
         and len(plan.layers) == len(LAYERS), "plan")
    stamp(plan.observed_at, "%Y-%m-%dT%H:%M:%SZ",
          r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
    result = {}
    for unit in plan.layers:
        need(type(unit) is LayerPlan and type(unit.layer) is str
             and unit.layer in LAYERS and unit.layer not in result
             and type(unit.counts) is tuple and 1 <= len(unit.counts) <= MAX_PAGES
             and all(type(n) is int and 0 <= n <= MAX_ROWS for n in unit.counts)
             and (unit.counts == (0,) or all(unit.counts)), "layer_plan")
        result[unit.layer] = unit.counts
    need(tuple(result) == LAYERS and sum(map(len, result.values())) <= MAX_PAGES
         and sum(map(sum, result.values())) <= MAX_ROWS, "scope_or_cap")
    return result


def classify(attempt, expected):
    """Malformed evidence raises; valid incomplete evidence is quarantined."""
    need(type(attempt) is Attempt and type(expected) is Expected
         and pin_ok(expected.plan_sha256) and pin_ok(expected.attempt_sha256)
         and type(attempt.raw) is bytes and 0 < len(attempt.raw) <= MAX_BYTES
         and type(attempt.pages) is tuple and len(attempt.pages) <= MAX_PAGES, "envelope")
    plan = attempt.plan
    slots = _plan(plan)
    need(plan_pin(plan) == expected.plan_sha256 and sha(attempt.raw) == plan.raw_sha256, "plan_or_raw_pin")
    seen, members, all_members = set(), {layer: set() for layer in LAYERS}, set()
    failed = False
    for page in attempt.pages:
        need(type(page) is Page and type(page.layer) is str and page.layer in slots
             and page.plan_sha256 == expected.plan_sha256 and type(page.number) is int
             and 1 <= page.number <= len(slots[page.layer])
             and type(page.ok) is bool and type(page.terminal) is bool
             and type(page.members) is tuple and len(page.members) <= MAX_ROWS
             and all(pin_ok(p) for p in page.members), "page_scope")
        key = page.layer, page.number
        need(key not in seen and len(set(page.members)) == len(page.members)
             and not (all_members & set(page.members)), "duplicate_page_or_member")
        seen.add(key)
        if not page.ok:
            need(not page.members and not page.terminal, "failure_claims_data")
            failed = True
        else:
            need(page.terminal == (page.number == len(slots[page.layer]))
                 and len(page.members) == slots[page.layer][page.number-1], "page_count_or_terminal")
        members[page.layer].update(page.members)
        all_members.update(page.members)
        need(len(all_members) <= MAX_ROWS, "member_cap")
    need(attempt_pin(attempt) == expected.attempt_sha256, "attempt_pin")
    result = assess(attempt.raw, plan.raw_sha256)
    if result.graph is None:
        return "QUARANTINE_MODEL"
    graph = result.graph
    need((graph.scope, graph.observation, graph.observed_at) ==
         (plan.scope, plan.observation, plan.observed_at), "observation_binding")
    graph_rows = graph_members(graph)
    need(all(members[layer] <= set(graph_rows[layer]) for layer in LAYERS), "member_binding")
    if failed or len(seen) != sum(map(len, slots.values())):
        return "QUARANTINE_COVERAGE"
    need(all(members[layer] == set(graph_rows[layer]) for layer in LAYERS), "coverage_union")
    return "COMPLETE_SYNTHETIC"


def pack(attempts, expected):
    """Build an immutable archive; no previous snapshot is overwritten."""
    need(type(attempts) is tuple and type(expected) is tuple
         and len(attempts) == len(expected) <= MAX_ATTEMPTS, "attempt_cap")
    blocks, entries, observations = {}, [], set()
    scope, previous = None, ""
    for attempt, pin in zip(attempts, expected):
        decision = classify(attempt, pin)
        plan = attempt.plan
        need((scope is None or scope == plan.scope) and plan.observation not in observations
             and plan.observed_at > previous, "history_scope_or_order")
        scope, previous = plan.scope, plan.observed_at
        observations.add(plan.observation)
        refs = []
        for offset in range(0, len(attempt.raw), BLOCK):
            chunk = attempt.raw[offset:offset+BLOCK]
            key = sha(chunk)
            need(key not in blocks or blocks[key] == chunk, "collision")
            blocks[key] = chunk
            refs.append(key)
        entries.append(Entry(plan, attempt.pages, len(attempt.raw), tuple(refs), decision))
    return Archive(tuple(sorted(blocks.items())), tuple(entries))


def restore(archive, expected):
    """Exact byte and coverage replay against external ordered fixture pins."""
    need(type(archive) is Archive and type(archive.blocks) is tuple
         and type(archive.entries) is tuple and type(expected) is tuple
         and len(archive.entries) == len(expected) <= MAX_ATTEMPTS
         and len(archive.blocks) <= MAX_ATTEMPTS * MAX_REFS, "archive_shape")
    blocks = {}
    for pair in archive.blocks:
        need(type(pair) is tuple and len(pair) == 2, "block_shape")
        key, chunk = pair
        need(pin_ok(key) and type(chunk) is bytes and 0 < len(chunk) <= BLOCK
             and sha(chunk) == key and key not in blocks, "block_pin_or_duplicate")
        blocks[key] = chunk
    attempts = []
    for entry in archive.entries:
        need(type(entry) is Entry and type(entry.size) is int and 0 < entry.size <= MAX_BYTES
             and type(entry.refs) is tuple and len(entry.refs) == (entry.size+BLOCK-1)//BLOCK
             and all(pin_ok(k) and k in blocks for k in entry.refs), "entry_refs")
        data = b"".join(blocks[k] for k in entry.refs)
        need(len(data) == entry.size, "entry_size")
        attempts.append(Attempt(data, entry.plan, entry.pages))
    # Rebuild: verifies all pins, order, exact canonical chunk split, complete
    # coverage verdict and rejects duplicate/unused blocks or forged verdicts.
    need(pack(tuple(attempts), expected) == archive, "archive_replay")
    decisions = tuple(e.disposition for e in archive.entries)
    latest = next((e.plan.raw_sha256 for e in reversed(archive.entries)
                   if e.disposition == "COMPLETE_SYNTHETIC"), None)
    return Replay(tuple(attempts), decisions, latest)


def compare(archive, expected, identity=None, reviewed_pin=None):
    """Only explicit independently pinned synthetic continuity may compare fields.

    Use adjacent complete observations; incomplete attempts cannot advance state.
    No absence/removal inference, no baseline historical alerts, no geometry change.
    """
    replay = restore(archive, expected)
    complete = [a for a, status in zip(replay.attempts, replay.dispositions)
                if status == "COMPLETE_SYNTHETIC"]
    if len(complete) < 2:
        return Comparison("BASELINE_OR_UNAVAILABLE")
    if type(identity) is not Identity or not pin_ok(reviewed_pin):
        return Comparison("ABSTAIN_IDENTITY")
    old, new = complete[-2:]
    try:
        need(identity.old_pin == old.plan.raw_sha256
             and identity.new_pin == new.plan.raw_sha256
             and identity.assertion == "synthetic-explicit-continuity"
             and pin_ok(identity.evidence_sha256) and type(identity.old_key) is Key
             and type(identity.new_key) is Key and identity_pin(identity) == reviewed_pin,
             "identity_receipt")
        old_nodes = {n.key: n for n in assess(old.raw, old.plan.raw_sha256).graph.nodes}
        new_nodes = {n.key: n for n in assess(new.raw, new.plan.raw_sha256).graph.nodes}
        a, b = old_nodes[identity.old_key], new_nodes[identity.new_key]
        need((a.key.kind, a.key.layer) == (b.key.kind, b.key.layer), "identity_type")
        fields = tuple(field for field in ("status", "reported_completion_date", "crs")
                       if getattr(a, field) != getattr(b, field))
        return Comparison("SYNTHETIC_FIELD_COMPARISON_ONLY", fields)
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OverflowError):
        return Comparison("ABSTAIN_IDENTITY")
