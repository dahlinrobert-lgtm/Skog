import concurrent.futures
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest

from scripts import pr_scope_reservation as r

START = "2026-12-20T17:00:00Z"
LATER = "2026-12-20T17:05:00Z"
EXPIRY = "2026-12-20T17:30:00Z"
BASE = "a" * 40


def req(key="lease-a", actor="chat-a", scope=None):
    return {"op": "acquire", "id": key, "actor": actor, "task": "ci-task",
            "base_sha": BASE, "paths": scope or ["docs/a.md"]}


def acquire():
    return r.transition(r.empty(START), req(), START, 0)


class LeaseTests(unittest.TestCase):
    def test_acquire_and_exact_match(self):
        state = acquire()
        report = r.check(state, START, "lease-a", "chat-a", BASE, ["docs/a.md"])
        self.assertEqual(report["decision"], "RESERVATION_MATCH")
        self.assertFalse(report["publication_authorized"])

    def test_overlap_denied_disjoint_allowed(self):
        state = acquire()
        for scope in (["docs/a.md"], ["DOCS/A.MD"], ["docs"], ["docs/a.md/child"]):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                r.transition(state, req("lease-b", "chat-b", scope), LATER, 1)
        result = r.transition(state, req("lease-b", "chat-b", ["docs/b.md"]), LATER, 1)
        self.assertEqual(len(result["records"]), 2)
        self.assertEqual(len(state["records"]), 1)

    def test_expiry_boundary_and_no_automatic_takeover(self):
        state = acquire()
        self.assertEqual(r.check(state, EXPIRY, "lease-a", "chat-a", BASE,
                                 ["docs/a.md"])["decision"], "HOLD")
        with self.assertRaises(ValueError):
            r.transition(state, req("lease-b", "chat-b"), EXPIRY, 1)

    def test_release_and_no_id_replay(self):
        state = acquire()
        released = r.transition(state, dict(op="release", id="lease-a", actor="chat-a"),
                                LATER, 1)
        with self.assertRaises(ValueError):
            r.transition(released, req(), LATER, 2)
        self.assertEqual(r.transition(released, req("lease-b", "chat-b"),
                          LATER, 2)["records"][1]["status"], "held")

    def test_wrong_actor_rejected(self):
        state = acquire()
        with self.assertRaises(ValueError):
            r.transition(state, dict(op="release", id="lease-a", actor="chat-b"), LATER, 1)
        self.assertEqual(r.check(state, START, "lease-a", "chat-b", BASE,
                                 ["docs/a.md"])["decision"], "HOLD")

    def test_revoke_needs_review(self):
        state = acquire()
        request = dict(op="revoke", id="lease-a", actor="owner")
        with self.assertRaises(ValueError):
            r.transition(state, request, EXPIRY, 1)
        revoked = r.transition(state, request, EXPIRY, 1, owner_review=True)
        self.assertEqual(r.transition(revoked, req("lease-b", "chat-b"),
                          EXPIRY, 2)["records"][1]["status"], "held")

    def test_renew_current_revision_only(self):
        state = acquire()
        request = dict(op="renew", id="lease-a", actor="chat-a", base_sha=BASE)
        renewed = r.transition(state, request, LATER, 1)
        self.assertEqual(renewed["records"][0]["expires_at"], "2026-12-20T17:35:00Z")
        with self.assertRaises(ValueError):
            r.transition(state, request, EXPIRY, 1)
        with self.assertRaises(ValueError):
            r.transition(state, dict(request, base_sha="b"*40), LATER, 1)

    def test_exact_scope_and_base_required(self):
        state = acquire()
        for base, scope in (("b"*40, ["docs/a.md"]), (BASE, ["docs/b.md"]),
                            (BASE, ["docs/a.md", "docs/b.md"])):
            self.assertEqual(r.check(state, LATER, "lease-a", "chat-a", base,
                                     scope)["decision"], "HOLD")

    def test_stale_version_clock_or_bad_state_refuses(self):
        state = acquire()
        for at, version in ((LATER, 0), ("2026-12-20T16:59:59Z", 1)):
            with self.assertRaises(ValueError):
                r.transition(state, req("lease-b", "chat-b", ["b"]), at, version)
        with self.assertRaises(ValueError):
            r.validate(dict(state, records=state["records"]*2))

    def test_malformed_scope_refuses(self):
        for scope in (["../x"], ["a", "A"], ["a//b"], ["a", "a"]):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                r.transition(r.empty(START), req(scope=scope), START, 0)


class LocalGitRace(unittest.TestCase):
    def test_two_sibling_updates_one_winner_and_replan(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            def git(*args, input=None, check=True):
                return subprocess.run(["git", "-C", str(root), *args], input=input,
                                      text=True, capture_output=True, check=check)
            git("init", "--bare", "--quiet")
            git("config", "user.name", "Synthetic")
            git("config", "user.email", "synthetic@example.invalid")
            ref = "refs/heads/scope-ledger"
            def commit(state, parent=None):
                blob = git("hash-object", "-w", "--stdin",
                           input=json.dumps(state, sort_keys=True)).stdout.strip()
                tree = git("mktree", input=f"100644 blob {blob}\tledger.json\n").stdout.strip()
                args = ["commit-tree", tree] + (["-p", parent] if parent else [])
                return git(*args, input="synthetic\n").stdout.strip()
            initial = r.empty(START)
            base = commit(initial)
            git("update-ref", ref, base)
            candidates = [commit(r.transition(initial, req(), START, 0), base),
                          commit(r.transition(initial, req("lease-b", "chat-b"), START, 0), base)]
            barrier = threading.Barrier(2)
            def attempt(sha):
                barrier.wait(timeout=5)
                return git("update-ref", ref, sha, base, check=False).returncode
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                codes = list(pool.map(attempt, candidates))
            self.assertEqual(sum(code == 0 for code in codes), 1)
            head = git("rev-parse", ref).stdout.strip()
            actual = json.loads(git("show", head + ":ledger.json").stdout)
            self.assertEqual(len(actual["records"]), 1)
            with self.assertRaises(ValueError):
                r.transition(actual, req("lease-c", "chat-c"), LATER, 1)
            next_state = r.transition(actual, req("lease-c", "chat-c", ["docs/b.md"]),
                                      LATER, 1)
            successor = commit(next_state, head)
            git("update-ref", ref, successor, head)
            self.assertEqual(len(json.loads(git("show", ref+":ledger.json").stdout)
                                 ["records"]), 2)


if __name__ == "__main__":
    unittest.main()
