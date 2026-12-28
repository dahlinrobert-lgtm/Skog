"""Synthetic graph-head and separate custody rehearsal, never actual authority.

Two trusted disposable local DBs, cooperating callers only. No actual
projection, restore, source bytes, distributed transaction or trusted clock.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path

from scripts import shared_privacy_durable_head_rehearsal as durable
from scripts import shared_privacy_lifecycle_rehearsal as lifecycle

Hold = durable.Hold
MAX_TARGETS = 8
PRIMARY = "privacy-graph-primary-v1"
CUSTODY = "privacy-graph-custody-v1"


@dataclass(frozen=True)
class Graph:
    targets: tuple
    edges: tuple  # Canonical topological order: (upstream index, dependent index)


@dataclass(frozen=True)
class Intent:
    graph_pin: str
    prior_pin: str
    next_pin: str
    plan_pin: str


@dataclass(frozen=True)
class Ticket:
    graph_pin: str
    head_pin: str
    copy: lifecycle.Copy
    staged_tick: int


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _hash(domain, raw):
    return hashlib.sha256(domain.encode("ascii") + b"\0" + raw).hexdigest()


def _vector(policy, inherited, graph, heads, tick):
    if (type(graph) is not Graph or type(graph.targets) is not tuple
            or not 1 <= len(graph.targets) <= MAX_TARGETS
            or type(graph.edges) is not tuple
            or len(graph.edges) > MAX_TARGETS * (MAX_TARGETS - 1) // 2
            or type(heads) is not tuple or len(heads) != len(graph.targets)):
        raise Hold("graph or vector shape")
    encoded = []
    for target, head in zip(graph.targets, heads):
        encoded.append(durable._encode(policy, inherited, head, tick))
        if type(target) is not lifecycle.Target or head.target != target:
            raise Hold("target roster mismatch")
    if len(set(graph.targets)) != len(graph.targets):
        raise Hold("duplicate target")
    for e in graph.edges:
        if (type(e) is not tuple or len(e) != 2 or any(type(i) is not int for i in e)
                or not 0 <= e[0] < e[1] < len(heads)):
            raise Hold("edge not topological")
    if tuple(sorted(set(graph.edges))) != graph.edges:
        raise Hold("edge roster not canonical")
    graph_pin = _hash("privacy-graph-v1", _canonical(asdict(graph)))
    raw = _canonical([json.loads(x) for x in encoded])
    return graph_pin, raw, _hash("privacy-vector-v1:" + graph_pin, raw)


def _reachable(graph, root):
    affected = {root}
    for a, b in graph.edges:
        if a in affected:
            affected.add(b)
    return tuple(sorted(affected))


def _plan(policy, inherited, graph, prior, root, expected_actions, candidates, tick):
    g, old, old_pin = _vector(policy, inherited, graph, prior, tick)
    if type(root) is not int or not 0 <= root < len(prior):
        raise Hold("root shape")
    affected = _reachable(graph, root)
    if (type(expected_actions) is not tuple or type(candidates) is not tuple
            or len(expected_actions) != len(affected) or len(candidates) != len(affected)):
        raise Hold("incomplete action fan-out")
    next_heads = list(prior)
    for i, expected, candidate in zip(affected, expected_actions, candidates):
        if i != root and (type(expected) is not lifecycle.Action or expected.kind != "restrict"):
            raise Hold("dependent must be restricted, not implicitly corrected or erased")
        result = lifecycle.propose(policy, inherited, prior[i], prior[i],
                                   expected, candidate, tick)
        if result.state is None:
            raise Hold(result.gate.reason)
        next_heads[i] = result.state
    next_heads = tuple(next_heads)
    _, new, new_pin = _vector(policy, inherited, graph, next_heads, tick)
    plan_pin = _hash("privacy-plan-v1", _canonical({
        "graph": g, "prior": old_pin, "next": new_pin, "root": root, "tick": tick,
        "actions": [asdict(x) for x in expected_actions]}))
    return Intent(g, old_pin, new_pin, plan_pin), old, new, next_heads


def _paths(primary, custody):
    if type(primary) is not type(Path()) or type(custody) is not type(Path()):
        raise Hold("fixture paths required")
    if primary.resolve() == custody.resolve() or (
            primary.exists() and custody.exists() and primary.samefile(custody)):
        raise Hold("primary and custody must be separate")


def _create(path, table, row):
    with path.open("xb"):
        pass
    conn = durable._connect(path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(table)
        conn.execute("INSERT INTO state VALUES (1, " + ",".join("?" for _ in row) + ")", row)
        conn.commit()
    finally:
        conn.close()


def initialize(primary, custody, policy, inherited, graph, heads, tick, *, confirm_synthetic):
    durable._confirm(confirm_synthetic)
    _paths(primary, custody)
    g, raw, pin = _vector(policy, inherited, graph, heads, tick)
    if any(h.generation != 1 or h.status != "active" for h in heads):
        raise Hold("active genesis required")
    if primary.exists() or custody.exists():
        raise FileExistsError("fixture pair already exists")
    _create(primary, "CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), "
            "schema_id TEXT NOT NULL, graph TEXT NOT NULL, vector BLOB NOT NULL)",
            (PRIMARY, g, raw))
    _create(custody, "CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), "
            "schema_id TEXT NOT NULL, graph TEXT NOT NULL, confirmed TEXT NOT NULL, "
            "pending TEXT, successor TEXT)", (CUSTODY, g, pin, None, None))


def _custody(conn, graph_pin):
    lengths = conn.execute("SELECT id, length(schema_id), length(graph), length(confirmed), "
                           "length(pending), length(successor) FROM state LIMIT 2").fetchall()
    if (len(lengths) != 1 or lengths[0][:4] != (1, len(CUSTODY), 64, 64)
            or lengths[0][4:] not in ((None, None), (64, 64))):
        raise Hold("custody shape")
    row = conn.execute("SELECT schema_id, graph, confirmed, pending, successor FROM state "
                       "WHERE id=1").fetchone()
    if row[:2] != (CUSTODY, graph_pin) or not lifecycle.p01._digest(row[2]):
        raise Hold("custody graph or head mismatch")
    if row[3] is not None and (not lifecycle.p01._digest(row[3])
                               or not lifecycle.p01._digest(row[4]) or row[2] == row[4]):
        raise Hold("pending shape")
    return row[2:]


def _primary(conn, graph_pin, *allowed):
    sizes = conn.execute("SELECT id, length(schema_id), length(graph), length(vector) "
                         "FROM state LIMIT 2").fetchall()
    if (len(sizes) != 1 or sizes[0][:3] != (1, len(PRIMARY), 64)
            or sizes[0][3] not in tuple(map(len, allowed))):
        raise Hold("primary shape")
    row = conn.execute("SELECT schema_id,graph,vector FROM state WHERE id=1").fetchone()
    if row[:2] != (PRIMARY, graph_pin) or row[2] not in allowed:
        raise Hold("primary not an independently pinned vector")
    return row[2]


def _pair(primary, custody, confirmed, operation):
    durable._confirm(confirmed)
    _paths(primary, custody)
    c = durable._connect(custody)
    try:
        c.execute("BEGIN IMMEDIATE")
        p = durable._connect(primary)
        try:
            p.execute("BEGIN IMMEDIATE")
            return operation(c, p)
        finally:
            p.close()
    finally:
        c.close()


def _require_pending(c, intent):
    if _custody(c, intent.graph_pin) != (intent.prior_pin, intent.plan_pin, intent.next_pin):
        raise Hold("unknown or stale pending intent")


def prepare(primary, custody, policy, inherited, graph, prior, root, expected_actions,
            candidates, tick, *, confirm_synthetic):
    intent, old, _, _ = _plan(policy, inherited, graph, prior, root, expected_actions,
                              candidates, tick)
    def operation(c, p):
        if _custody(c, intent.graph_pin) != (intent.prior_pin, None, None):
            raise Hold("unconfirmed or pending head")
        _primary(p, intent.graph_pin, old)
        changed = c.execute("UPDATE state SET pending=?,successor=? WHERE id=1 "
                            "AND confirmed=? AND pending IS NULL AND successor IS NULL",
                            (intent.plan_pin, intent.next_pin, intent.prior_pin))
        if changed.rowcount != 1:
            raise Hold("prepare CAS")
        c.commit()
        return intent
    return _pair(primary, custody, confirm_synthetic, operation)


def apply(primary, custody, policy, inherited, graph, prior, root, expected_actions,
          candidates, tick, *, confirm_synthetic):
    intent, old, new, _ = _plan(policy, inherited, graph, prior, root, expected_actions,
                                candidates, tick)
    def operation(c, p):
        _require_pending(c, intent)
        _primary(p, intent.graph_pin, old)
        changed = p.execute("UPDATE state SET vector=? WHERE id=1 AND vector=?",
                            (new, old))
        if changed.rowcount != 1:
            raise Hold("primary CAS")
        durable._commit(p)
        return intent  # still pending, not publishable
    return _pair(primary, custody, confirm_synthetic, operation)


def reconcile(primary, custody, policy, inherited, graph, prior, root, expected_actions,
              candidates, tick, *, confirm_synthetic):
    intent, old, new, next_heads = _plan(policy, inherited, graph, prior, root,
                                         expected_actions, candidates, tick)
    def operation(c, p):
        _require_pending(c, intent)
        observed = _primary(p, intent.graph_pin, old, new)
        if observed == old:
            return None  # remain pending; no automatic retry
        changed = c.execute("UPDATE state SET confirmed=?,pending=NULL,successor=NULL "
                            "WHERE id=1 AND confirmed=? AND pending=? AND successor=?",
                            (intent.next_pin, intent.prior_pin, intent.plan_pin, intent.next_pin))
        if changed.rowcount != 1:
            raise Hold("confirmation CAS")
        durable._commit(c)
        return next_heads
    return _pair(primary, custody, confirm_synthetic, operation)


def _check(primary, custody, policy, inherited, graph, heads, candidate, tick,
           confirmed, ticket=None):
    g, raw, pin = _vector(policy, inherited, graph, heads, tick)
    if type(candidate) is not lifecycle.Copy or candidate.target not in graph.targets:
        raise Hold("candidate target")
    if ticket is not None and (type(ticket) is not Ticket or ticket.graph_pin != g
            or ticket.head_pin != pin or ticket.copy != candidate
            or not lifecycle.p01._tick(ticket.staged_tick) or ticket.staged_tick > tick):
        raise Hold("stale staged ticket")
    i = graph.targets.index(candidate.target)
    def operation(c, p):
        if _custody(c, g) != (pin, None, None):
            raise Hold("unconfirmed or pending head")
        _primary(p, g, raw)
        for j, upstream in enumerate(heads):
            if j != i and i in _reachable(graph, j):
                if (upstream.status != "active" or tick >= min(upstream.retention_until_tick,
                                                             upstream.review_until_tick)):
                    raise Hold("upstream not active")
        result = lifecycle.check_copy(policy, inherited, heads[i], heads[i], candidate, tick)
        if not result.fixture_copy_consistent:
            raise Hold(result.gate.reason)
        return result if ticket is not None else Ticket(g, pin, candidate, tick)
    return _pair(primary, custody, confirmed, operation)


def stage(primary, custody, policy, inherited, graph, heads, candidate, tick, *, confirm_synthetic):
    return _check(primary, custody, policy, inherited, graph, heads, candidate, tick,
                  confirm_synthetic)


def recheck(primary, custody, policy, inherited, graph, heads, candidate, tick, ticket,
            *, confirm_synthetic):
    if type(ticket) is not Ticket:
        raise Hold("ticket required")
    return _check(primary, custody, policy, inherited, graph, heads, candidate, tick,
                  confirm_synthetic, ticket)
