"""D1.4e.1 test-only local persistence and exact selected-member rehearsal.

Not a provider, restore implementation, public writer or independent authority.
All paths, keys, member IDs and lane bytes are disposable synthetic fixtures.
"""
from contextlib import closing
from dataclasses import asdict, replace
import hashlib
import hmac
import multiprocessing as mp
import os
import shutil
import sqlite3
import unittest

from scripts import diary_delta_retained_witness_rehearsal as w
from scripts import diary_delta_privacy_fence_rehearsal as fence
from scripts import diary_delta_contention_rehearsal as archive
from scripts import diary_delta_capacity_rehearsal as capacity
from scripts import diary_delta_storage_rehearsal as delta
from scripts import shared_privacy_checkpoint_graph_rehearsal as graph
from test_diary_delta_retained_witness_rehearsal import WitnessTests as _WitnessTests
from test_shared_privacy_checkpoint_graph_rehearsal import action

YES = {"confirm_synthetic": True}
KEY = b"synthetic-d14e1-test-key-never-use"
SCOPE = "synthetic-d14e1-one-transition"
DOMAIN = b"D14E1-LOCAL-TEST-STATE\0"


def state(phase, old, new, mapping):
    # Independently nominated exact state, not derived from database readback.
    return delta.canonical({"scope": SCOPE, "phase": phase, "prior": old.pin,
                            "successor": new.pin, "mapping": mapping})


def seal(raw, key):
    return hmac.digest(key, DOMAIN + raw, "sha256").hex()


def initialize(path, expected):
    graph._create(path, "CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), "
                  "body BLOB NOT NULL, mac TEXT NOT NULL)", (expected, seal(expected, KEY)))


def read_exact(conn, expected, key):
    sizes = conn.execute("SELECT id,length(body),length(mac) FROM state LIMIT 2").fetchall()
    if sizes != [(1, len(expected), 64)]:
        return False
    raw, mac = conn.execute("SELECT body,mac FROM state WHERE id=1").fetchone()
    return raw == expected and isinstance(mac, str) and hmac.compare_digest(mac, seal(raw, key))


def step(path, expected, successor, key, observation, wanted, *, crash=None):
    """Reuse P0.3c local SQLite reservation; exact compare and conditional write.

    The test caller nominates the only legal ordered pair; there is no observed
    head adoption. A lost response without separately retained expected bytes
    remains HOLD. No test receipt permits any side effect outside the fixture.
    """
    if not path.is_file() or path.is_symlink() or key != KEY:
        return "HOLD"
    try:
        # Fixed test transition schema; refuse alternate scope, replay or reset.
        before, after = capacity.decode(expected), capacity.decode(successor)
        if (set(before) != {"scope", "phase", "prior", "successor", "mapping"}
                or set(after) != set(before) or before["scope"] != SCOPE or after["scope"] != SCOPE
                or (before["phase"], after["phase"]) not in
                (("confirmed_prior", "pending"), ("pending", "confirmed_successor"))
                or any(before[k] != after[k] for k in ("prior", "successor", "mapping"))):
            return "HOLD"
        required = before["prior"] if before["phase"] == "confirmed_prior" else before["successor"]
        if wanted.pin != required:
            return "HOLD"
        with closing(graph.durable._connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if (not read_exact(conn, expected, key) or w.observe(*observation, **YES) != wanted
                    or mapping_pin(wanted, observation) != before["mapping"][0 if before["phase"] == "confirmed_prior" else 1]):
                return "HOLD"
            result = conn.execute("UPDATE state SET body=?,mac=? WHERE id=1 AND body=? AND mac=?",
                                  (successor, seal(successor, key), expected, seal(expected, key)))
            if result.rowcount != 1:
                return "HOLD"
            if crash == "before_commit":
                os._exit(71)
            conn.commit()
            if crash == "after_commit":
                os._exit(72)  # real process exit before acknowledgement
            return "RECORDED"
    except (ValueError, KeyError, TypeError, IndexError, StopIteration, OSError, sqlite3.Error, archive.Busy):
        return "HOLD"


def check(path, expected, key, observation, wanted):
    if not path.is_file() or path.is_symlink() or key != KEY:
        return "HOLD"
    try:
        value = capacity.decode(expected)
        if (set(value) != {"scope", "phase", "prior", "successor", "mapping"}
                or value["scope"] != SCOPE or value["phase"] not in
                ("confirmed_prior", "confirmed_successor")
                or wanted.pin != value["prior" if value["phase"] == "confirmed_prior" else "successor"]):
            return "HOLD"
        with closing(graph.durable._connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            if (read_exact(conn, expected, key) and w.observe(*observation, **YES) == wanted
                    and mapping_pin(wanted, observation) == value["mapping"][0 if value["phase"] == "confirmed_prior" else 1]):
                return "METADATA_CURRENT"
    except (ValueError, KeyError, TypeError, IndexError, StopIteration, OSError, sqlite3.Error, archive.Busy):
        pass
    return "HOLD"


def worker(queue, *args, **kwargs):
    queue.put(step(*args, **kwargs))


def selected_row(run, selector):
    fields = ("county", "case", "query", "page", "ordinal")
    matches = [r for r in run["rows"] if tuple(r[k] for k in fields) == selector]
    if len(matches) != 1:
        raise ValueError("ambiguous member")
    return matches[0]


def rows_for(snapshot, run, selector, target, head):
    # One explicit invented member at attempt 1, two representations and six
    # lanes. Every other member/artifact is out of this intentionally tiny roster.
    member = selected_row(run, selector)
    rows = []
    for artifact in snapshot.artifacts:
        if artifact.role not in ("original", "active"):
            continue
        # The full source attempt is in seg-01; delta7 and delta30 in seg-00.
        name = "seg-01.gz" if artifact.role == "original" else "seg-00.gz"
        pin = next(x for x in artifact.files if x[0] == name)
        for lane in fence.lifecycle.LANES:
            # Bytes of an invented lane projection, not real provider or cache bytes.
            payload = delta.canonical({"lane": lane, "status": member["projection"]["status"]})
            rows.append({"archive": snapshot.pin, "catalog": snapshot.catalog,
                         "anchor": snapshot.anchor, "revision": snapshot.revision,
                         "artifact": artifact.directory, "role": artifact.role,
                         "file": pin, "attempt": 1, "selector": selector,
                         "coverage": delta.digest(run["receipt"]), "run": delta.digest(run),
                         "target": asdict(target), "generation": head.generation,
                         "graph": snapshot.graph, "vector": snapshot.vector,
                         "decision": head.decision_receipt, "lane": lane,
                         "payload_bytes": len(payload), "payload_sha256": hashlib.sha256(payload).hexdigest(),
                         "derivation": "synthetic-status-projection-v1"})
    return rows


def match_mapping(expected, observed):
    # Bounded exact roster, including distinct file/member/lane identities.
    def key(r):
        return (r["artifact"], r["file"][0], tuple(r["selector"]), r["lane"])
    try:
        if len(expected) != 12 or len(observed) != 12:
            return False
        ek, ok = [key(r) for r in expected], [key(r) for r in observed]
        return (len(set(ek)) == len(set(ok)) == 12 and set(ek) == set(ok)
                and sorted(map(delta.canonical, expected)) == sorted(map(delta.canonical, observed)))
    except (TypeError, KeyError, ValueError, IndexError):
        return False


def exact_mapping(snapshot, observation):
    root, _, _, _, _, _, heads, anchor_pin, _, _ = observation
    run = list(capacity.generated(32, 32, 40))[1]
    row = run["rows"][0]
    selector = tuple(row[k] for k in ("county", "case", "query", "page", "ordinal"))
    h = heads[0]
    expected = rows_for(snapshot, run, selector, h.target, h)
    observed = []
    anchor = capacity.anchor_read(root / "external-anchor.json", anchor_pin)
    for role in ("original", "active"):
        artifact = next(a for a in snapshot.artifacts if a.role == role)
        actual = next(capacity.runs_read(root / artifact.directory, anchor, 1, 2))
        observed += [r for r in rows_for(snapshot, actual, selector, h.target, h)
                     if r["role"] == role]
    if not match_mapping(expected, observed):
        raise ValueError("selected fixture mapping mismatch")
    return expected, observed


def mapping_pin(snapshot, observation):
    expected, _ = exact_mapping(snapshot, observation)
    return delta.digest(expected)


@unittest.skipUnless(os.name == "posix", "POSIX disposable process fixtures")
class DurableWitnessGapTests(unittest.TestCase):
    # Reuse D1.4d exact setup without duplicating its test suite.
    setUp = _WitnessTests.setUp
    args = _WitnessTests.args

    def successor(self):
        clone = self.base / "clone"
        shutil.copytree(self.root, clone)
        cp, cc = self.base / "cp.sqlite", self.base / "cc.sqlite"
        shutil.copyfile(self.p, cp)
        shutil.copyfile(self.c, cc)
        pin = archive.attempt(clone, self.anchor, self.pin)["observed_head"]["pin"]
        h = self.heads[0]
        bound = tuple((lane, fence.lane_binding(self.anchor, pin, h.target, 2, lane))
                      for lane in fence.lifecycle.LANES)
        act = (replace(action(h, "correct"), replacement_digests=bound),)
        args = (cp, cc, self.policy, self.inherited, self.roster, self.heads, 0, act, act, 10)
        graph.prepare(*args, **YES)
        graph.apply(*args, **YES)
        heads = graph.reconcile(*args, **YES)
        obs = self.args(clone, cp, cc, heads, pin)
        return w.observe(*obs, **YES), obs

    def mapping(self):
        self.assertEqual(w.observe(*self.args(), **YES), self.old)
        return exact_mapping(self.old, self.args())

    def setup_transition(self):
        expected, _ = self.mapping()
        new, obs = self.successor()
        path = self.base / "witness.sqlite"
        maps = (delta.digest(expected), mapping_pin(new, obs))
        self.assertNotEqual(*maps)
        pins = tuple(state(phase, self.old, new, maps) for phase in
                     ("confirmed_prior", "pending", "confirmed_successor"))
        initialize(path, pins[0])
        return path, pins, new, obs

    def child(self, path, prior, successor, obs, wanted, fault):
        ctx = mp.get_context("fork")
        q = ctx.Queue()
        p = ctx.Process(target=worker, args=(q, path, prior, successor, KEY, obs, wanted),
                        kwargs={"crash": fault})
        p.start()
        p.join(15)
        if p.is_alive():
            p.kill()
            p.join(5)
        self.assertFalse(p.is_alive())
        self.assertEqual(p.exitcode, {"before_commit": 71, "after_commit": 72}[fault])
        q.close()

    def test_exact_selected_member_and_all_lanes(self):
        expected, observed = self.mapping()
        self.assertEqual(len(expected), 12)
        h = self.heads[0]
        for lane in fence.lifecycle.LANES:
            copy = fence.lifecycle.Copy(h.target, h.generation, lane, dict(h.lane_digests)[lane])
            outcome = fence.stage(*self.args()[:-1], copy, 10, **YES)
            self.assertIsNotNone(outcome.ticket)
            self.assertFalse(outcome.restore_allowed or outcome.production_allowed)
        for lane in ("raw", "log"):
            tampered = [dict(r) for r in observed]
            tampered[0]["lane"] = lane
            self.assertFalse(match_mapping(expected, tampered))

    def test_member_gaps_duplicates_scope_and_payload(self):
        expected, observed = self.mapping()
        self.assertFalse(match_mapping(expected, observed[:-1]))
        self.assertFalse(match_mapping(expected, observed[:-1] + observed[:1]))
        for field in ("selector", "target", "coverage", "decision", "payload_sha256",
                      "payload_bytes", "artifact", "generation", "vector", "derivation"):
            modified = [dict(r) for r in observed]
            modified[0][field] = "foreign"
            self.assertFalse(match_mapping(expected, modified), field)

    def test_restart_pending_and_lost_confirmation(self):
        path, pins, new, obs = self.setup_transition()
        prior, pending, confirmed = pins
        self.child(path, prior, pending, self.args(), self.old, "before_commit")
        self.assertEqual(check(path, prior, KEY, self.args(), self.old), "METADATA_CURRENT")
        self.child(path, prior, pending, self.args(), self.old, "after_commit")
        self.assertEqual(check(path, prior, KEY, self.args(), self.old), "HOLD")
        self.assertEqual(check(path, pending, KEY, self.args(), self.old), "HOLD")
        self.assertEqual(step(path, prior, pending, KEY, self.args(), self.old), "HOLD")
        self.assertEqual(step(path, pending, confirmed, KEY, self.args(), new), "HOLD")
        # A third, otherwise readable old catalog with extra quarantined bytes
        # must not be adopted as the nominated successor.
        extra = self.root / ("delta30-" + "0"*32)
        extra.mkdir()
        (extra / "seg-00.gz").write_bytes(b"synthetic partial")
        third = w.observe(*self.args(), **YES)
        self.assertNotEqual(third.pin, self.old.pin)
        self.assertEqual(step(path, pending, confirmed, KEY, self.args(), third), "HOLD")
        self.child(path, pending, confirmed, obs, new, "before_commit")
        self.assertEqual(check(path, confirmed, KEY, obs, new), "HOLD")
        self.child(path, pending, confirmed, obs, new, "after_commit")
        self.assertEqual(check(path, pending, KEY, obs, new), "HOLD")
        self.assertEqual(check(path, confirmed, KEY, obs, new), "METADATA_CURRENT")
        self.assertEqual(step(path, pending, confirmed, KEY, obs, new), "HOLD")
        self.assertEqual(check(path, confirmed, KEY, self.args(), new), "HOLD")
        altered = capacity.decode(confirmed)
        altered["mapping"][1] = "f"*64
        altered_raw = delta.canonical(altered)
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("UPDATE state SET body=?,mac=?", (altered_raw, seal(altered_raw, KEY)))
            conn.commit()
        self.assertEqual(check(path, altered_raw, KEY, obs, new), "HOLD")
        foreign = capacity.decode(confirmed)
        foreign["scope"] = "foreign-fixture"
        foreign_raw = delta.canonical(foreign)
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("UPDATE state SET body=?,mac=?", (foreign_raw, seal(foreign_raw, KEY)))
            conn.commit()
        self.assertEqual(check(path, foreign_raw, KEY, obs, new), "HOLD")

    def test_loss_rollback_and_authentication_limits(self):
        path, pins, new, obs = self.setup_transition()
        oldbytes = path.read_bytes()
        prior, pending, confirmed = pins
        self.assertEqual(step(path, prior, pending, KEY, self.args(), self.old), "RECORDED")
        self.assertEqual(step(path, pending, confirmed, KEY, obs, new), "RECORDED")
        self.assertEqual(check(path, confirmed, b"wrong", obs, new), "HOLD")
        lost = path.with_suffix(".missing")
        path.rename(lost)
        self.assertEqual(check(path, confirmed, KEY, obs, new), "HOLD")
        self.assertFalse(path.exists())
        path.write_bytes(oldbytes)
        self.assertEqual(check(path, confirmed, KEY, self.args(), self.old), "HOLD")
        # All-domain rollback including caller expectation can pass; not independence.
        self.assertEqual(check(path, prior, KEY, self.args(), self.old), "METADATA_CURRENT")
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("UPDATE state SET mac=?", ("0"*64,))
            conn.commit()
        self.assertEqual(check(path, prior, KEY, self.args(), self.old), "HOLD")

    def test_concurrent_reservations_one_winner(self):
        path, pins, _, _ = self.setup_transition()
        ctx = mp.get_context("fork")
        q = ctx.Queue()
        children = [ctx.Process(target=worker, args=(q, path, pins[0], pins[1], KEY,
                                                      self.args(), self.old)) for _ in range(2)]
        for p in children:
            p.start()
        try:
            for p in children:
                p.join(15)
                self.assertEqual(p.exitcode, 0)
            self.assertEqual(sorted(q.get(timeout=2) for _ in children), ["HOLD", "RECORDED"])
        finally:
            for p in children:
                if p.is_alive():
                    p.kill()
                    p.join(5)
            q.close()


# Unittest discovery would otherwise collect the imported TestCase again.
del _WitnessTests
