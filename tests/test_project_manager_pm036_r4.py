"""Owner-approved synthetic PM-036-R4 fixture and 20 independent checks.

No production integration or authorization claim. Pin exact submitted bytes.
"""
import hashlib
from pathlib import Path
import runpy
import types
import unittest

FIXTURE = Path(__file__).parent / "fixtures" / "project_manager_pm036_r4_prototype.py"
PIN = "bbfc82d1a85807e67b84f5f722b095fb19446e74f8ff9368d9e7613aa40f8b37"
if hashlib.sha256(FIXTURE.read_bytes()).hexdigest() != PIN:
    raise RuntimeError("PM-036-R4 fixture differs from reviewed bytes")
m = types.SimpleNamespace(**runpy.run_path(str(FIXTURE)))
CandidateTests = m.StatusEngineTests


class IndependentReviewerTests(unittest.TestCase):
    def setUp(self):
        self.c = m.StatusEngineTests()
        self.c.setUp()
        self.e = self.c.engine

    def obs(self):
        return self.e.get_observation("R1", "O1")

    def add(self, k, a, target, id=None, note="test"):
        return self.c.add_ev("O1", k, a, target, note, evidence_id=id)

    def conflict(self):
        self.e.add_assessment("R1", "O1", m.Assessment("a1", "ai-2", "yes"))
        self.e.add_assessment("R1", "O1", m.Assessment("a2", "rev-1", "no"))

    def resolve(self, target=m.GODKAND_PLANERAD):
        return self.e.resolve_conflict(
            "R1", "O1", "robert", "choice", target_status=target,
            revision_pin=self.e.expected_revision_pin("R1", "O1", target),
        )

    def bundle(self, prefix="fresh", owner="robert"):
        pin = self.e.expected_revision_pin("R1", "O1", m.UNDER_UTREDNING, for_reopen=True)
        return tuple(
            m.Evidence(prefix + "-" + k, k, a, "new revision", revision_pin=pin)
            for k, a in (
                (m.E_NEW, "rev-1"), (m.E_REVIEW, "rev-1"),
                (m.E_OWNER, owner), (m.E_REVISION, "robert"),
            )
        )

    def test_01_injected_terminal_observation(self):
        with self.assertRaises((m.StatusError, ValueError, TypeError)):
            self.e.add_observation(
                "R1", m.Observation("O1", "ai-1", "revA", "a", status=m.VERIFIERAT_GENOMFORD)
            )

    def test_02_duplicate_id_different_content(self):
        self.c.add_obs()
        before = self.obs()
        with self.assertRaises((m.StatusError, ValueError)):
            self.c.add_obs("O1", "Other")
        self.assertEqual(self.obs(), before)

    def test_03_role_overwrite(self):
        with self.assertRaises((m.StatusError, ValueError)):
            self.e.register_actor(m.Actor("ai-2", m.ROLE_OWNER))
        self.assertEqual(self.e.get_actor("ai-2").role, m.ROLE_AI)

    def test_04_conflict_resolution_wrong_role(self):
        self.c.drive_to_under_utredning()
        self.conflict()
        pin = self.e.expected_revision_pin("R1", "O1", m.GODKAND_PLANERAD)
        with self.assertRaises(m.ForgedApprovalError):
            self.e.add_evidence(
                "R1", "O1", m.Evidence("x", "conflict_resolution", "ai-2", "x", ("a1", "a2"), revision_pin=pin),
                m.GODKAND_PLANERAD,
            )

    def test_05_conflict_reactivated_after_new_assessment(self):
        self.c.drive_to_under_utredning()
        self.conflict()
        self.resolve()
        self.e.add_assessment("R1", "O1", m.Assessment("a3", "ai-2", "new disagreement"))
        self.assertTrue(self.e.has_unresolved_conflict("R1", "O1"))

    def test_06_replayed_owner_decision(self):
        self.c.drive_to_godkand()
        ev = next(x for x in self.obs().evidence if x.kind == m.E_OWNER)
        with self.assertRaises(m.DuplicateEvidenceError):
            self.add(m.E_OWNER, "robert", m.IMPLEMENTERAS, ev.evidence_id, ev.note)

    def test_07_rebase_cannot_relabel_verified(self):
        self.c.drive_to_verified()
        self.e.fixture_advance_revision("revB")
        try:
            self.e.rebase("R1", "O1", "robert", "New revision")
        except (m.StatusError, ValueError):
            return
        self.assertFalse(self.obs().revision == "revB" and self.obs().status == m.VERIFIERAT_GENOMFORD)

    def test_08_rejected_transition_is_atomic(self):
        self.c.drive_to_under_utredning()
        before = (self.obs(), self.e.logical_time)
        with self.assertRaises(m.MissingEvidence):
            self.c.go("O1", m.GODKAND_PLANERAD)
        self.assertEqual(before, (self.obs(), self.e.logical_time))

    def test_09_view_read_only(self):
        self.c.add_obs()
        self.e.inbox_view("R1")["rows"][0]["status"] = "fake"
        self.assertEqual(self.obs().status, m.INKOMMEN)

    def test_10_history_required(self):
        self.c.drive_to_verified()
        h = self.obs().history
        self.assertEqual(len(h), 4)
        self.assertEqual(h[-1].to_status, m.VERIFIERAT_GENOMFORD)
        self.assertTrue(all(x.evidence_ids and x.motivation for x in h))

    def test_11_reopen_after_main_moves(self):
        self.c.drive_to_verified()
        self.e.fixture_advance_revision("revB")
        self.e.reopen_on_current_revision("R1", "O1", "robert", "Confirmed new revision", self.bundle())
        self.assertEqual((self.obs().revision, self.obs().status), ("revB", m.UNDER_UTREDNING))
        self.assertEqual(self.obs().verified_revisions, ("revA",))

    def test_12_conflict_blocks_verified_closure(self):
        self.c.drive_to_implementeras()
        self.conflict()
        for k, a in [(m.E_VERIF, "rev-1"), (m.E_REVIEW, "rev-1"), (m.E_OWNER, "robert")]:
            self.add(k, a, m.VERIFIERAT_GENOMFORD)
        with self.assertRaises(m.ConflictError):
            self.c.go("O1", m.VERIFIERAT_GENOMFORD)

    def test_13_stale_readview_explicit(self):
        self.c.drive_to_verified()
        self.e.fixture_advance_revision("revB")
        row = self.e.inbox_view("R1")["rows"][0]
        self.assertEqual(row["current_revision"], "revB")
        self.assertEqual(row["freshness"], "stale")
        self.assertFalse(row["currently_verified"])

    def test_14_cross_target_evidence_cannot_authorize(self):
        self.c.drive_to_under_utredning()
        for k, a in [(m.E_REVIEW, "rev-1"), (m.E_OWNER, "robert")]:
            self.add(k, a, m.IDEA_FORKASTAD)
        self.add(m.E_REVISION, "robert", m.GODKAND_PLANERAD)
        with self.assertRaises(m.MissingEvidence):
            self.c.go("O1", m.GODKAND_PLANERAD)

    def test_15_distinct_report_same_local_observation_id(self):
        self.c.add_obs()
        self.e.create_report("R2", "Other")
        self.c.add_obs("O1", "Other", "R2")
        self.add(m.E_TRIAGE, "rev-1", m.UNDER_UTREDNING)
        self.c.go("O1", m.UNDER_UTREDNING, actor="rev-1")
        self.assertEqual(self.e.get_observation("R2", "O1").status, m.INKOMMEN)

    def test_16_aba_freshness(self):
        self.c.drive_to_verified()
        self.e.fixture_advance_revision("revB")
        self.e.fixture_advance_revision("revA")
        row = self.e.inbox_view("R1")["rows"][0]
        self.assertEqual(row["freshness"], "stale")
        self.assertFalse(row["currently_verified"])

    def test_17_reopen_rejected_batch_no_mutation(self):
        self.c.drive_to_verified()
        self.e.fixture_advance_revision("revB")
        before = (self.obs(), self.e.logical_time, self.e.main_epoch)
        with self.assertRaises(m.ForgedApprovalError):
            self.e.reopen_on_current_revision("R1", "O1", "robert", "new", self.bundle(owner="ai-2"))
        self.assertEqual(before, (self.obs(), self.e.logical_time, self.e.main_epoch))

    def test_18_delayed_approval_pack_not_rebound(self):
        self.c.drive_to_verified()
        self.e.fixture_advance_revision("revB")
        drafts = self.bundle()
        self.e.fixture_advance_revision("revC")
        before = self.c.engine_snapshot()
        with self.assertRaises(m.StaleRevisionError):
            self.e.reopen_on_current_revision("R1", "O1", "robert", "approve revB", drafts)
        self.assertEqual(self.c.engine_snapshot(), before)
        v = self.e.reopen_on_current_revision("R1", "O1", "robert", "approve revC", self.bundle())
        self.assertEqual(v.revision, "revC")

    def test_19_conflict_after_verification_contested(self):
        self.c.drive_to_verified()
        self.conflict()
        row = self.e.inbox_view("R1")["rows"][0]
        self.assertEqual(row["verification_projection"], "contested")
        self.assertFalse(row["currently_verified"])

    def test_20_reresolution_after_new_conflict(self):
        self.c.drive_to_implementeras()
        self.conflict()
        for k, a in [(m.E_VERIF, "rev-1"), (m.E_REVIEW, "rev-1"), (m.E_OWNER, "robert")]:
            self.add(k, a, m.VERIFIERAT_GENOMFORD)
        self.resolve(m.VERIFIERAT_GENOMFORD)
        self.e.add_assessment("R1", "O1", m.Assessment("a3", "ai-2", "new"))
        with self.assertRaises(m.ConflictError):
            self.c.go("O1", m.VERIFIERAT_GENOMFORD)
