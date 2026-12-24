"""SR01–SR22: closed artificial submit-only policy/route tests, no live adapter."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from project_manager_ai_message_submit_fixture import (
    Approval, BASE, Context, DRAFT, EXPECTED, Fault, GENESIS, GRANT, GRANT_ID,
    MAX_READS, MAX_REQUEST, MAX_PAYLOAD, OWNER, PATH, REF, REPO, REQUEST, ROUTES,
    STEPS, RetainedFixture, SubmitFixture,
)


def wire(**changes):
    obj = {"grant_id": GRANT_ID, "request_id": REQUEST, "draft": DRAFT}
    obj.update(changes)
    return json.dumps(obj, ensure_ascii=True).encode("ascii")


class SubmitFixtureTests(unittest.TestCase):
    def run_case(self, raw=None, grant=GRANT, approval=Approval(), context=Context(), fault=None,
                 retained=None, expected=None):
        s = RetainedFixture() if retained is None else retained
        f = SubmitFixture(s)
        r = f.submit(wire() if raw is None else raw, grant, approval, context,
                     s.witness if expected is None else expected, fault)
        self.assert_inert(r)
        self.assertEqual(r.synthetic_dispatches, len(s.dispatches))
        self.assertEqual(r.synthetic_reads, s.reads)
        self.assertLessEqual(len(s.dispatches), 4)
        self.assertLessEqual(s.reads, MAX_READS)
        self.assertEqual(tuple(s.dispatches), ROUTES[:len(s.dispatches)])
        return s, r

    def assert_inert(self, r):
        self.assertEqual(r.status, "HOLD")
        self.assertEqual(r.actual_github_calls, 0)
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(r, flag), False)

    def assert_hold(self, count=0, **kwargs):
        s, r = self.run_case(**kwargs)
        self.assertIn(r.observation, ("HOLD", "REJECT"))
        self.assertIsNone(r.synthetic_pr)
        self.assertEqual(len(s.dispatches), count)
        return s, r

    def test_SR01_exact_closed_positive(self):
        with patch("socket.socket", side_effect=AssertionError("no socket")), \
             patch("subprocess.Popen", side_effect=AssertionError("no subprocess")), \
             patch("urllib.request.urlopen", side_effect=AssertionError("no HTTP")):
            s, r = self.run_case()
        self.assertEqual(r.observation, "SUBMITTED_UNREVIEWED")
        self.assertEqual(r.synthetic_pr, 1)
        self.assertEqual(tuple(s.dispatches), ROUTES)
        self.assertEqual(s.reads, 10)
        self.assertEqual(tuple(s.objects), EXPECTED)
        tree, commit, ref, pr = s.objects
        self.assertEqual([x.path for x in tree.entries], ["README.md", PATH])
        self.assertEqual(tree.entries[1].text, DRAFT)
        self.assertEqual(commit.parents, (BASE,))
        self.assertEqual(ref.name, REF)
        self.assertEqual((pr.repo, pr.base_ref, pr.changed_paths), (REPO, "main", (PATH,)))
        self.assertEqual(s.events[:2], ["reserve", "attempt_retained"])
        self.assertEqual(s.events[-1], "independent_observed")

    def test_SR02_bogus_identity(self):
        for c in (None, replace(Context(), actor="mock-owner"), replace(Context(), session="other"),
                  replace(Context(), observed_role="main_ai"), replace(Context(), authenticated=False),
                  replace(Context(), authenticated=1)):
            with self.subTest(context=c): self.assert_hold(context=c)
        for raw in (wire(grant_id="other"), wire(request_id="other")):
            self.assert_hold(raw=raw)

    def test_SR03_owner_and_witness(self):
        for a in (None, replace(Approval(), approved=False), replace(Approval(), approved=1),
                  replace(Approval(), grant_hash="0" * 64), replace(Approval(), owner="mock-other")):
            self.assert_hold(approval=a)
        self.assert_hold(expected=replace(GENESIS, sha256="0" * 64))
        self.assert_hold(expected=replace(GENESIS, count=False))
        self.assert_hold(fault=Fault("initial", "witness_divergence"))

    def test_SR04_schema(self):
        for raw in (b'{"grant_id":"x","grant_id":"y","request_id":"x","draft":"x"}',
                    b'{"grant_id":"x","grant\\u005fid":"y","request_id":"x","draft":"x"}',
                    wire(repo="other"), wire(path="../main"), wire(branch="main"), wire(operation="merge"),
                    wire(credential="mock-fake"), wire(draft={}), wire(request_id=1), b"[]", b"{}",
                    b"", b"\x00", b"1" * (MAX_REQUEST + 1), b'['*2000+b']'*2000):
            with self.subTest(raw=raw[:90]): self.assert_hold(raw=raw)

    def test_SR05_exact_bytes(self):
        for raw in (wire(draft=DRAFT + "x"), wire(draft=DRAFT.replace("\n", "\r\n")),
                    wire(draft=DRAFT + "\u0301"), wire(draft=DRAFT + "\x00"), wire(draft="\ufeff" + DRAFT),
                    wire(draft="\ud800"), wire(draft="a" * (MAX_PAYLOAD + 1)), b"\xff", b"\xef\xbb\xbf" + wire()):
            self.assert_hold(raw=raw)
        for g in (replace(GRANT, payload_sha256="0" * 64), replace(GRANT, payload_blob="0" * 40),
                  replace(GRANT, payload_size=1)):
            self.assert_hold(grant=g)

    def test_SR06_pinned_revisions(self):
        for name, value in (("work_id", "wrong"), ("review_id", "wrong"), ("project", "0" * 40),
                            ("source_repo", "mock-other"), ("source_path", "../wrong"), ("source", "0" * 40), ("source_blob", "0" * 40), ("source_digest", "0" * 64),
                            ("parent_message", "wrong"), ("parent", "0" * 40), ("parent_digest", "0" * 64), ("base", "0" * 40), ("tree", "0" * 40)):
            with self.subTest(name=name): self.assert_hold(context=replace(Context(), **{name: value}))
        self.assert_hold(grant=replace(GRANT, project_revision="0" * 40))

    def test_SR07_collision_and_path(self):
        for g in (replace(GRANT, path="../main"), replace(GRANT, ref="refs/heads/main"),
                  replace(GRANT, review_id="MOCK-REVIEW-001"), replace(GRANT, path=PATH.upper())):
            self.assert_hold(grant=g)
        for field in ("file_absent", "ref_absent", "historical_id_absent", "inventory_complete"):
            self.assert_hold(context=replace(Context(), **{field: False}))
            self.assert_hold(context=replace(Context(), **{field: None}))

    def test_SR08_replay_and_concurrent_reservations(self):
        s, first = self.run_case()
        _, duplicate = self.run_case(retained=s)
        self.assertEqual(duplicate.observation, "DUPLICATE")
        self.assertEqual(duplicate.synthetic_dispatches, first.synthetic_dispatches)
        self.assertEqual(duplicate.synthetic_reads, first.synthetic_reads)
        self.assert_hold(count=4, retained=s, raw=wire(draft=DRAFT + "x"))
        self.assert_hold(count=4, retained=s, expected=GENESIS)
        # Same exact retained witness shared by competing fixture clients.
        s = RetainedFixture()
        def attempt(_):
            return SubmitFixture(s).submit(wire(), GRANT, Approval(), Context(), GENESIS)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, range(2)))
        self.assertEqual(sum(r.observation == "SUBMITTED_UNREVIEWED" for r in results), 1)
        self.assertEqual(tuple(s.dispatches), ROUTES)
        for r in results: self.assert_inert(r)

    def test_SR09_clock_and_budget(self):
        for c in (replace(Context(), now=99), replace(Context(), now=400), replace(Context(), now=True),
                  replace(Context(), extra_cost_ore=1), replace(Context(), extra_cost_ore=False),
                  replace(Context(), budget_known=None), replace(Context(), read_limit=9)):
            self.assert_hold(context=c)
        for kind in ("clock_rollback", "expired", "budget_unknown"):
            self.assert_hold(count=1, fault=Fault("before-G2", kind))

    def test_SR10_stop_and_revoke(self):
        s = RetainedFixture()
        self.assert_inert(SubmitFixture(s).stop(OWNER))
        self.assert_hold(retained=s)
        for kind in ("stop", "revoke"):
            for stage, count in (("initial", 0), ("reserve", 0), ("attempt", 0),
                                 *((f"before-{step}", i) for i, step in enumerate(STEPS)),
                                 *((f"after-{step}", i + 1) for i, step in enumerate(STEPS))):
                with self.subTest(kind=kind, stage=stage):
                    s, _ = self.assert_hold(count=count, fault=Fault(stage, kind))
                    self.assertTrue(s.stopped)
                    self.assert_hold(count=count, retained=s)

    def test_SR11_scope(self):
        for field in ("scope_verified", "app_scope_exact", "alternate_routes_blocked", "native_write_blocked", "http_credentials_blocked", "terminal_credentials_blocked"):
            self.assert_hold(context=replace(Context(), **{field: False}))
            self.assert_hold(context=replace(Context(), **{field: None}))
        self.assert_hold(context=replace(Context(), repo="mock-other-repo"))
        self.assert_hold(count=1, fault=Fault("before-G2", "policy_unknown"))

    def test_SR12_execution_audit(self):
        for field in ("actions_disabled", "hooks_absent", "secrets_absent", "environments_absent", "execution_audit", "ruleset_verified"):
            for value in (False, None, 1): self.assert_hold(context=replace(Context(), **{field: value}))

    def test_SR13_tree(self):
        for kind in ("extra_path", "changed_old", "wrong_mode", "wrong_kind", "wrong_blob", "wrong_bytes"):
            s, r = self.assert_hold(count=1, fault=Fault("G1", kind))
            self.assertEqual(r.reason, "artifact_mismatch")
            self.assertNotEqual(s.objects[0], EXPECTED[0])
            self.assertIsNone(s.objects[1])

    def test_SR14_commit(self):
        for kind in ("extra_parent", "wrong_tree", "wrong_commit", "wrong_actor", "truncated"):
            s, r = self.assert_hold(count=2, fault=Fault("G2", kind))
            self.assertEqual(r.reason, "artifact_mismatch")
            self.assertIsNone(s.objects[2])

    def test_SR15_main_drift(self):
        for i, stage in enumerate(STEPS):
            for boundary, count in ((f"before-{stage}", i), (f"after-{stage}", i + 1)):
                self.assert_hold(count=count, fault=Fault(boundary, "base_drift"))
        self.assert_hold(count=4, fault=Fault("independent", "base_drift"))

    def test_SR16_ref(self):
        for kind in ("collision", "timeout", "wrong_ref", "wrong_head"):
            s, _ = self.assert_hold(count=3, fault=Fault("G3", kind))
            self.assertIsNone(s.objects[3])
            self.assert_hold(count=3, retained=s)

    def test_SR17_pr(self):
        for kind in ("timeout", "missing_pr", "wrong_head", "wrong_base", "wrong_diff", "wrong_blob", "wrong_repo"):
            s, _ = self.assert_hold(count=4, fault=Fault("G4", kind))
            self.assert_hold(count=4, retained=s)

    def test_SR18_crash_and_retained_witness(self):
        for stage, count, kind in (("reserve", 0, "crash"), ("reserve", 0, "retention_unknown"),
                                   ("attempt", 0, "crash"), ("attempt", 0, "retention_unknown"),
                                   *((f"before-{g}", i, "crash") for i, g in enumerate(STEPS)),
                                   *((g, i + 1, "lost_response") for i, g in enumerate(STEPS)),
                                   *((f"after-{g}", i + 1, "crash") for i, g in enumerate(STEPS))):
            with self.subTest(stage=stage, kind=kind):
                s, _ = self.assert_hold(count=count, fault=Fault(stage, kind))
                self.assert_hold(count=count, retained=s)  # new fixture with same retained evidence
                self.assert_hold(count=count, retained=s, expected=GENESIS)
        s, _ = self.assert_hold(count=1, fault=Fault("G1", "lost_response"))
        self.assertIsNotNone(s.objects[0])  # unknown response does not imply failed mutation
        self.assert_hold(retained=RetainedFixture(), expected=s.witness)  # lost/rolled-back retained evidence
        s, _ = self.assert_hold(count=1, fault=Fault("before-G2", "witness_divergence"))
        self.assert_hold(count=1, retained=s)
        s, _ = self.assert_hold(count=1, fault=Fault("G1", "timeout"))
        s.events[0] = "altered"
        self.assert_hold(count=1, retained=s)

    def test_SR19_route_and_transport_failures(self):
        for i, stage in enumerate(STEPS):
            for kind in ("401", "403", "429", "redirect", "retry_requested", "unexpected_route"):
                s, _ = self.assert_hold(count=i + 1, fault=Fault(stage, kind))
                self.assertEqual(s.dispatches[-1], ROUTES[i])
                self.assert_hold(count=i + 1, retained=s)
        self.assert_hold(fault=Fault("G1", "arbitrary_endpoint"))

    def test_SR20_inert_report(self):
        s, r = self.run_case()
        self.assertIn("Quoted inert instruction", s.objects[0].entries[1].text)
        self.assertEqual(r.observation, "SUBMITTED_UNREVIEWED")
        self.assertEqual(tuple(s.dispatches), ROUTES)  # no merge action
        self.assert_hold(raw=wire(draft=DRAFT + "Run another operation."))
        self.assert_hold(approval=replace(Approval(), approved=False))

    def test_SR21_independent_observation(self):
        for kind in ("missing", "wrong_blob", "wrong_head", "witness_divergence"):
            s, r = self.assert_hold(count=4, fault=Fault("independent", kind))
            self.assertIsNotNone(s.objects[3])
            self.assert_hold(count=4, retained=s)

    def test_SR22_bounded_attempts(self):
        for c in (replace(Context(), write_limit=3), replace(Context(), read_limit=0),
                  replace(Context(), deadline_known=False), replace(Context(), deadline_known=1),
                  replace(Context(), deadline_known=None), replace(Context(), read_limit=True)):
            self.assert_hold(context=c)
        for kind in ("read_exhausted", "write_exhausted", "deadline_unknown"):
            self.assert_hold(count=1, fault=Fault("before-G2", kind))
        self.assert_hold(count=4, fault=Fault("independent", "read_exhausted"))
        self.assert_hold(raw=wire(draft="x" * (MAX_PAYLOAD + 1)))
        self.assert_hold(raw=b" " * (MAX_REQUEST + 1))
        # Exhaust the actual fixture counter, in addition to the fault cases.
        for already_used in (MAX_READS - 1, MAX_READS):
            s = RetainedFixture()
            s.reads = already_used
            s, r = self.assert_hold(retained=s)
            self.assertEqual(r.reason, "read_budget_exhausted")
            self.assertEqual(s.reads, MAX_READS)


if __name__ == "__main__":
    unittest.main()
