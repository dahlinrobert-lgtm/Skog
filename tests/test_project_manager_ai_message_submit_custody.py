"""Submit-only durable marker rehearsal: closed synthetic data, no provider."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from test_project_manager_ai_message_submit_fixture import wire
from project_manager_ai_message_broker_custody import CustodyError, canonical, digest
from project_manager_ai_message_submit_fixture import Approval, Context, GRANT, STEPS
from project_manager_ai_message_submit_custody import (
    DIRECTORIES, MAX_RECORDS, ROOT_PREFIX, SCENARIOS, WIRE, Observation,
    SubmitCustodyFixture, plan,
)


def make_root():
    tmp = tempfile.TemporaryDirectory(prefix=ROOT_PREFIX)
    root = Path(tmp.name)
    for name in DIRECTORIES:
        (root / name).mkdir()
    return tmp, root


def worker(root, expected, boundary, ready):
    """Fixed test worker: signal a real file boundary, then parent kills it."""
    fixture = SubmitCustodyFixture(root)
    original = fixture._write_record
    name, timing = boundary

    def write(record):
        if record.name == name and timing == "before":
            stall()
        original(record)
        if record.name == name and timing == "after":
            stall()

    def stall():
        ready.send(boundary)
        time.sleep(10)  # bounded fallback; never continue to a later record
        raise RuntimeError("parent did not terminate fixture child")

    with patch.object(fixture, "_write_record", side_effect=write):
        fixture.run_once(expected)


@unittest.skipUnless(os.name == "posix" and hasattr(os, "O_DIRECTORY"),
                     "POSIX trusted temporary directories only")
class SubmitCustodyTests(unittest.TestCase):
    def setUp(self):
        tmp, self.root = make_root()
        self.addCleanup(tmp.cleanup)
        self.fixture = SubmitCustodyFixture(self.root)
        self.plan = plan()

    def reopen(self):
        return SubmitCustodyFixture(self.root)

    def state(self):
        return {str(p.relative_to(self.root)): p.read_bytes()
                for d in DIRECTORIES for p in (self.root / d).iterdir()
                if p.is_file() and not p.is_symlink()}

    def inert(self, result):
        self.assertEqual(result.status, "HOLD")
        self.assertEqual(result.actual_github_calls, 0)
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(result, flag), False)

    def assert_no_replay(self, expected=None):
        expected = self.plan if expected is None else expected
        before = self.state()
        with self.assertRaises(CustodyError):
            self.reopen().run_once(expected)
        self.assertEqual(self.state(), before)

    def run_scenario(self, scenario):
        tmp, root = make_root()
        self.addCleanup(tmp.cleanup)
        expected = plan(scenario)
        f = SubmitCustodyFixture(root)
        result = f.run_once(expected)
        self.inert(result)
        self.assertEqual(result.reason, "complete_visible")
        self.assertEqual(result.pin, expected.records[-1].candidate)
        self.assertEqual(result.retained_stage_attempts, expected.mock_dispatches)
        self.assertEqual(result.mock_observation, expected.final_observation)
        self.assertEqual(SubmitCustodyFixture(root).observe(expected, result.pin), result)
        with self.assertRaises(CustodyError):
            SubmitCustodyFixture(root).run_once(expected)
        return root, expected, result

    def test_DC01_pure_closed_plan(self):
        self.assertEqual(self.state(), {})
        self.assertEqual(self.fixture.observe(self.plan).reason, "prior_visible_unresolved")
        self.assertEqual(self.fixture.observe(self.plan).pin, self.plan.genesis)
        self.assertEqual(plan(), self.plan)
        self.assertEqual(len(self.plan.records), MAX_RECORDS)
        self.assertEqual((self.plan.mock_dispatches, self.plan.mock_reads), (4, 10))
        with self.assertRaises(CustodyError):
            plan("G1:arbitrary_route")
        self.assertEqual(self.state(), {})

    def test_DC02_exact_completion_reopen_no_retry(self):
        # The actual custody operation is local files only. No shell/network.
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("subprocess")), \
             patch("urllib.request.urlopen", side_effect=AssertionError("HTTP")):
            result = self.fixture.run_once(self.plan)
        self.inert(result)
        self.assertEqual(result.mock_observation, "SUBMITTED_UNREVIEWED")
        self.assertEqual((result.retained_stage_attempts, result.retained_artifacts,
                          result.retained_stage_observations), (4, 4, 4))
        self.assertEqual(result.pin, self.plan.records[-1].candidate)
        self.assertEqual(self.reopen().observe(self.plan, result.pin), result)
        self.assert_no_replay()

    def test_DC03_order_and_hash_chain(self):
        result = self.fixture.run_once(self.plan)
        previous = self.plan.genesis
        for seq, record in enumerate(self.plan.records, 1):
            raw = (self.root / record.directory / record.name).read_bytes()
            obj = json.loads(raw)
            self.assertEqual(raw, canonical(obj))
            self.assertEqual(obj["previous"], {"count": previous.count, "sha256": previous.sha256})
            self.assertEqual(obj["sequence"], seq)
            self.assertEqual(obj["binding"], self.plan.binding)
            self.assertEqual(record.candidate.sha256, digest(raw))
            self.assertEqual(record.prior, previous)
            previous = record.candidate
        self.assertEqual(previous, result.pin)
        self.assertEqual([r.kind for r in self.plan.records],
                         ["reservation", "run_attempt"] + ["stage_intent", "stage_attempt",
                          "fake_artifact", "stage_observed"] * 4 + ["final"])
        for g in STEPS:
            attempt = next(r for r in self.plan.records if r.stage == g and r.kind == "stage_attempt")
            obj = next(r for r in self.plan.records if r.stage == g and r.kind == "fake_artifact")
            self.assertEqual(json.loads(obj.raw)["data"]["attempt_sha256"], attempt.candidate.sha256)

    def test_DC04_mandate_context_and_request_rejected_without_writes(self):
        for kwargs in ({"raw": wire(draft="not approved")}, {"raw": WIRE + b"\n"},
                       {"approval": replace(Approval(), approved=1)},
                       {"grant": replace(GRANT, base="0"*40)},
                       {"context": replace(Context(), now=102)},
                       {"context": replace(Context(), base="0"*40)},
                       {"context": replace(Context(), read_limit=True)},
                       {"context": replace(Context(), extra_cost_ore=1)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(CustodyError):
                self.fixture.run_once(self.plan, **kwargs)
            self.assertEqual(self.state(), {})

    def test_DC05_plan_record_and_pin_type_tampering(self):
        first = self.plan.records[0]
        for changed in (
            replace(self.plan, binding="0"*64),
            replace(self.plan, genesis=replace(self.plan.genesis, count=False)),
            replace(self.plan, mock_dispatches=True),
            replace(self.plan, records=self.plan.records[:-1]),
            replace(self.plan, records=(replace(first, raw=first.raw+b"\n"),)+self.plan.records[1:]),
            replace(self.plan, records=(replace(first, directory=".."),)+self.plan.records[1:]),
            replace(self.plan, records=(replace(first, name="../unsafe"),)+self.plan.records[1:]),
            replace(self.plan, records=(replace(first, candidate=replace(first.candidate, count=True)),)+self.plan.records[1:]),
        ):
            with self.subTest(changed=changed.binding), self.assertRaises(CustodyError):
                self.fixture.run_once(changed)
            self.assertEqual(self.state(), {})
            self.assertEqual(self.fixture.observe(changed).reason, "divergent_or_unavailable")

    def test_DC06_competing_reservation_one_winner(self):
        def attempt(_):
            try:
                return self.reopen().run_once(self.plan).reason
            except CustodyError:
                return "denied"
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(attempt, range(2)))
        self.assertCountEqual(result, ["complete_visible", "denied"])
        self.assertEqual(len(self.state()), MAX_RECORDS)
        self.assert_no_replay()

    def test_DC07_lost_response_and_timeout_retain_artifact_without_observation(self):
        for i, g in enumerate(STEPS, 1):
            for fault in ("lost_response", "timeout"):
                with self.subTest(stage=g, fault=fault):
                    root, expected, result = self.run_scenario(f"{g}:{fault}")
                    self.assertEqual((result.retained_stage_attempts, result.retained_artifacts,
                                      result.retained_stage_observations), (i, i, i-1))
                    self.assertTrue((root / "objects" / f"{g}-artifact.json").exists())
                    self.assertFalse((root / "journal" / f"{g}-observed.json").exists())
                    self.assertEqual(result.mock_observation, "HOLD")
                    self.assertEqual(expected.reason, "dispatch_unresolved")

    def test_DC08_denied_dispatch_does_not_invent_object(self):
        for i, g in enumerate(STEPS, 1):
            root, _, r = self.run_scenario(f"{g}:401")
            self.assertEqual((r.retained_stage_attempts, r.retained_artifacts,
                              r.retained_stage_observations), (i, i-1, i-1))
            self.assertFalse((root / "objects" / f"{g}-artifact.json").exists())
            self.assertEqual(r.mock_observation, "HOLD")

    def test_DC09_stop_revoke_drift_and_budget_prefix(self):
        for i, g in enumerate(STEPS):
            for boundary, count in (("before", i), ("after", i+1)):
                for kind in ("stop", "revoke", "base_drift"):
                    with self.subTest(stage=g, boundary=boundary, kind=kind):
                        _, _, r = self.run_scenario(f"{boundary}-{g}:{kind}")
                        self.assertEqual((r.retained_stage_attempts, r.retained_artifacts,
                                          r.retained_stage_observations), (count, count, count))
                        self.assertEqual(r.mock_observation, "HOLD")
            _, _, r = self.run_scenario(f"before-{g}:budget_unknown")
            self.assertEqual(r.retained_stage_attempts, i)
        for case in ("initial:stop", "initial:base_drift", "initial:budget_unknown",
                     "reserve:crash", "reserve:revoke", "attempt:crash", "attempt:stop"):
            _, _, result = self.run_scenario(case)
            self.assertEqual(result.retained_stage_attempts, 0)
            self.assertEqual(result.mock_observation, "HOLD")

    def test_DC10_corrupt_or_missing_synthetic_object_and_independent_readback(self):
        for i, case in enumerate(("G1:wrong_bytes", "G2:wrong_tree", "G3:wrong_head",
                                  "G4:wrong_blob"), 1):
            _, _, result = self.run_scenario(case)
            self.assertEqual((result.retained_stage_attempts, result.retained_artifacts,
                              result.retained_stage_observations), (i, i, i-1))
            self.assertEqual(result.mock_observation, "HOLD")
        _, _, result = self.run_scenario("G4:missing_pr")
        self.assertEqual((result.retained_stage_attempts, result.retained_artifacts), (4, 3))
        for kind in ("missing", "base_drift", "witness_divergence"):
            _, _, r = self.run_scenario(f"independent:{kind}")
            self.assertEqual(r.retained_stage_attempts, 4)
            self.assertEqual(r.mock_observation, "HOLD")

    def test_DC11_missing_partial_or_extra_marker_fail_closed(self):
        r = self.fixture.run_once(self.plan)
        path = self.root / "witness" / "G2-attempt.json"
        original = path.read_bytes()
        for modification in ("missing", "partial", "tampered", "extra"):
            with self.subTest(modification=modification):
                if modification == "missing":
                    path.unlink()
                elif modification == "partial":
                    path.write_bytes(original[:4])
                elif modification == "tampered":
                    path.write_bytes(original + b"\n")
                else:
                    (self.root / "journal" / "extra.json").write_bytes(b"{}")
                self.assertEqual(self.reopen().observe(self.plan, r.pin),
                                 Observation("divergent_or_unavailable", None))
                self.assert_no_replay()
                if modification == "extra":
                    (self.root / "journal" / "extra.json").unlink()
                else:
                    path.write_bytes(original)

    def test_DC12_rollback_to_prior_prefix_not_new_mandate(self):
        verified = self.fixture.run_once(self.plan)
        (self.root / "journal" / "final.json").unlink()
        observed = self.reopen().observe(self.plan)
        self.inert(observed)
        self.assertEqual(observed.reason, "prefix_visible_unresolved")
        self.assertNotEqual(observed.pin, verified.pin)
        self.assertEqual(self.reopen().observe(self.plan, verified.pin).reason,
                         "divergent_or_unavailable")
        self.assert_no_replay()
        wrong_pin = replace(observed.pin, count=True)
        self.assertEqual(self.reopen().observe(self.plan, wrong_pin).reason,
                         "divergent_or_unavailable")

    def test_DC13_cross_plan_and_substituted_object(self):
        self.fixture.run_once(self.plan)
        self.assertEqual(self.reopen().observe(plan("G1:lost_response")).reason,
                         "divergent_or_unavailable")
        self.assert_no_replay(plan("G1:lost_response"))
        first = self.root / "objects" / "G1-artifact.json"
        second = self.root / "objects" / "G2-artifact.json"
        first.write_bytes(second.read_bytes())
        self.assertEqual(self.reopen().observe(self.plan).reason, "divergent_or_unavailable")
        self.assert_no_replay()

    def test_DC14_bad_scope_symlink_and_bounded_inventory(self):
        with self.assertRaises(CustodyError):
            SubmitCustodyFixture(self.root / "journal")
        (self.root / "extra").mkdir()
        with self.assertRaises(CustodyError):
            self.reopen()
        (self.root / "extra").rmdir()
        path = self.root / "journal" / "symlink.json"
        path.symlink_to(self.root / "journal")
        self.assertEqual(self.fixture.observe(self.plan).reason, "divergent_or_unavailable")
        with self.assertRaises(CustodyError):
            self.fixture.run_once(self.plan)
        path.unlink()
        for i in range(MAX_RECORDS + 1):
            (self.root / "journal" / f"extra-{i}").write_bytes(b"x")
        self.assertEqual(self.fixture.observe(self.plan).reason, "divergent_or_unavailable")

    def test_DC15_interrupted_partial_write_is_never_repaired(self):
        original = self.fixture._write_record
        def partial(record):
            if record.name == "G2-attempt.json":
                (self.root / record.directory / record.name).write_bytes(record.raw[:20])
                raise CustodyError("injected partial write")
            original(record)
        with patch.object(self.fixture, "_write_record", side_effect=partial), self.assertRaises(CustodyError):
            self.fixture.run_once(self.plan)
        self.assertFalse((self.root / "objects" / "G2-artifact.json").exists())
        self.assertFalse((self.root / "journal" / "G3-intent.json").exists())
        self.assertEqual(self.reopen().observe(self.plan).reason, "divergent_or_unavailable")
        self.assert_no_replay()

    def test_DC16_actual_prefix_drift_stops_before_next_artifact(self):
        original = self.fixture._write_record
        def drift(record):
            original(record)
            if record.name == "G2-attempt.json":
                (self.root / "witness" / "reservation.json").write_bytes(b"changed")
        with patch.object(self.fixture, "_write_record", side_effect=drift), self.assertRaises(CustodyError):
            self.fixture.run_once(self.plan)
        self.assertFalse((self.root / "objects" / "G2-artifact.json").exists())
        self.assert_no_replay()

    def kill_at(self, boundary, expected_count):
        tmp, root = make_root()
        self.addCleanup(tmp.cleanup)
        ctx = multiprocessing.get_context("spawn")
        rx, tx = ctx.Pipe(duplex=False)
        process = ctx.Process(target=worker, args=(root, self.plan, boundary, tx))
        process.start()
        tx.close()
        try:
            self.assertTrue(rx.poll(5), "child never reached actual file boundary")
            self.assertEqual(rx.recv(), boundary)
            self.assertTrue(process.is_alive())
            process.kill()
            process.join(5)
            self.assertFalse(process.is_alive())
            self.assertNotEqual(process.exitcode, 0)
        finally:
            rx.close()
            if process.is_alive():
                process.kill()
                process.join(5)
            process.close()
        reopened = SubmitCustodyFixture(root)
        observed = reopened.observe(self.plan)
        self.inert(observed)
        self.assertEqual(observed.pin.count, expected_count)
        self.assertEqual(observed.reason, "complete_visible" if expected_count == MAX_RECORDS
                         else "prefix_visible_unresolved")
        self.assertEqual(reopened.observe(self.plan, observed.pin), observed)
        prefix = self.plan.records[:expected_count]
        self.assertEqual(observed.retained_stage_attempts, sum(r.kind == "stage_attempt" for r in prefix))
        self.assertEqual(observed.retained_artifacts, sum(r.kind == "fake_artifact" for r in prefix))
        self.assertEqual(observed.retained_stage_observations, sum(r.kind == "stage_observed" for r in prefix))
        if expected_count != MAX_RECORDS:
            self.assertEqual(observed.mock_observation, "HOLD")
        before = reopened._inventory()
        with self.assertRaises(CustodyError):
            reopened.run_once(self.plan)
        self.assertEqual(reopened._inventory(), before)

    def test_DC17_actual_kill_after_reservation_before_run_attempt(self):
        self.kill_at(("run-attempt.json", "before"), 1)

    def test_DC18_actual_kill_after_stage_intent_before_attempt(self):
        self.kill_at(("G1-attempt.json", "before"), 3)

    def test_DC19_actual_kill_after_attempt_before_fake_artifact_all_stages(self):
        for i, g in enumerate(STEPS):
            with self.subTest(g=g):
                self.kill_at((f"{g}-artifact.json", "before"), 4+4*i)

    def test_DC20_actual_kill_after_fake_artifact_before_observation_all_stages(self):
        for i, g in enumerate(STEPS):
            with self.subTest(g=g):
                self.kill_at((f"{g}-artifact.json", "after"), 5+4*i)

    def test_DC21_actual_kill_after_observation_before_later_dispatch(self):
        self.kill_at(("G2-observed.json", "after"), 10)

    def test_DC22_actual_kill_after_final_marker_before_ack(self):
        self.kill_at(("final.json", "after"), MAX_RECORDS)


if __name__ == "__main__":
    unittest.main()
