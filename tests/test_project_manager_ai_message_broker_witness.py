"""One-shot witness and actual local child termination, synthetic bytes only."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import multiprocessing
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from test_project_manager_ai_message_broker_fixture import A1, A2, G1, G2, FIXTURES, consent
from project_manager_ai_message_broker_custody import (
    CustodyFixture, CustodyError, FILENAME, JournalHead, RECEIPTS, Submit,
)
from project_manager_ai_message_broker_witness import (
    ATTEMPT, INTENT, OBSERVATION, Observation, WitnessFixture,
)


def broker_at(path):
    raw = (FIXTURES / "mock-shared-read-001.json").read_bytes()
    view = (FIXTURES / "mock-shared-view-001.txt").read_text(encoding="utf-8")
    return CustodyFixture(path, raw, view, (G1, G2), (consent(G1), consent(G2)))


def command(actor=A1, variant=0, now=101):
    return Submit(actor, now, "mock-request-1", RECEIPTS[variant])


def _child(path, directory, intent, stage, ready):
    """Fixed test worker; stops at a real boundary, then parent kills it."""
    broker = broker_at(path)
    witness = WitnessFixture(directory, broker)

    def stall(label):
        ready.send(label)
        # Bounded even if the test parent disappears; no fallback write.
        time.sleep(10)
        raise RuntimeError("parent did not terminate fixture child")

    if stage == "before_insert":
        with patch.object(broker, "_insert", side_effect=lambda *args: stall(stage)):
            witness.commit_once(intent, command())
    elif stage == "after_insert":
        original = broker._insert
        def hooked(db, seq, raw):
            original(db, seq, raw)
            stall(stage)
        with patch.object(broker, "_insert", side_effect=hooked):
            witness.commit_once(intent, command())
    elif stage == "after_commit":
        result = witness.commit_once(intent, command())
        if result.head != intent.candidate:
            raise RuntimeError("candidate mismatch")
        stall(stage)
    else:
        raise RuntimeError("unknown fixture stage")


@unittest.skipUnless(os.name == "posix" and hasattr(os, "O_DIRECTORY"),
                     "POSIX disposable witness directory fsync rehearsal")
class WitnessFixtureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.directory = root / "witness"
        self.directory.mkdir()
        (root / "broker").mkdir()
        self.path = root / "broker" / FILENAME
        self.broker = broker_at(self.path)
        self.broker.initialize(self.broker.genesis)
        self.witness = WitnessFixture(self.directory, self.broker)
        self.intent = self.witness.plan("mock-experiment-1", self.broker.genesis, command())

    def reopen(self):
        return WitnessFixture(self.directory, broker_at(self.path))

    def retain(self):
        self.witness.retain(self.intent, command())

    def inert(self, observation):
        self.assertEqual(observation.status, "HOLD")
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(observation, flag), False)

    def test_plan_pure_separate_directory(self):
        self.assertEqual(list(self.directory.iterdir()), [])
        self.assertEqual(self.broker.inspect(self.intent.previous).head, self.broker.genesis)
        with self.assertRaises(CustodyError):
            WitnessFixture(self.path.parent, self.broker)

    def test_exclusive_retention_and_exact_command(self):
        self.retain()
        before = (self.directory / INTENT).read_bytes()
        with self.assertRaises(CustodyError):
            self.reopen().retain(self.intent, command())
        self.assertEqual((self.directory / INTENT).read_bytes(), before)
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(self.intent, command(variant=4))
        self.assertFalse((self.directory / ATTEMPT).exists())
        self.assertEqual(self.broker.inspect(self.intent.previous).head, self.intent.previous)

    def test_wrong_candidate_and_wrong_experiment_refused(self):
        wrong = replace(self.intent, candidate=JournalHead(1, "0"*64))
        with self.assertRaises(CustodyError):
            self.witness.retain(wrong, command())
        self.retain()
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(replace(self.intent, experiment_id="mock-other"), command())
        self.assertFalse((self.directory / ATTEMPT).exists())

    def test_missing_and_partial_intent_no_attempt(self):
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(self.intent, command())
        (self.directory / INTENT).write_bytes(b"partial")
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(self.intent, command())
        self.assertFalse((self.directory / ATTEMPT).exists())

    def test_retained_intent_alone_not_attempt_evidence(self):
        self.retain()
        with self.assertRaises(CustodyError):
            self.reopen().observe(self.intent)

    def test_partial_marker_latches_no_retry(self):
        self.retain()
        (self.directory / ATTEMPT).write_bytes(b"partial")
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(self.intent, command())
        with self.assertRaises(CustodyError):
            self.reopen().observe(self.intent)
        self.assertEqual((self.directory / ATTEMPT).read_bytes(), b"partial")
        self.broker.inspect(self.intent.previous)

    def test_success_and_explicit_observation_no_recommit(self):
        self.retain()
        s = self.witness.commit_once(self.intent, command())
        self.assertEqual(s.head, self.intent.candidate)
        result = self.reopen().observe(self.intent)
        self.assertEqual(result, Observation("candidate_visible", self.intent.candidate))
        self.inert(result)
        self.reopen().retain_observation(self.intent, result)
        self.assertEqual(self.reopen().verify_observation(self.intent, result), result)
        with self.assertRaises(CustodyError):
            self.reopen().retain_observation(self.intent, result)
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(self.intent, command())

    def test_observation_tampering_and_rollback_refused(self):
        self.retain()
        before = self.path.read_bytes()
        self.witness.commit_once(self.intent, command())
        result = self.reopen().observe(self.intent)
        self.reopen().retain_observation(self.intent, result)
        self.path.write_bytes(before)  # deliberate rollback of disposable fixture
        with self.assertRaises(CustodyError):
            self.reopen().verify_observation(self.intent, result)
        self.assertEqual(self.reopen().observe(self.intent).reason, "prior_visible_unresolved")
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(self.intent, command())

    def test_changed_observation_bytes_refused(self):
        self.retain()
        self.witness.commit_once(self.intent, command())
        result = self.reopen().observe(self.intent)
        self.reopen().retain_observation(self.intent, result)
        path = self.directory / OBSERVATION
        path.write_bytes(path.read_bytes() + b"\n")
        with self.assertRaises(CustodyError):
            self.reopen().verify_observation(self.intent, result)

    def test_wrong_observation_cannot_be_retained(self):
        self.retain()
        self.witness.commit_once(self.intent, command())
        with self.assertRaises(CustodyError):
            self.reopen().retain_observation(self.intent,
                                            Observation("prior_visible_unresolved", self.intent.previous))
        self.assertFalse((self.directory / OBSERVATION).exists())
        with self.assertRaises(CustodyError):
            self.reopen().retain_observation(self.intent,
                                            Observation("candidate_visible", self.intent.candidate,
                                                        identity_verified=0))
        self.assertFalse((self.directory / OBSERVATION).exists())

    def test_different_exact_broker_successor_is_divergent(self):
        self.retain()
        # Real consumed marker with intentionally failed append.
        with patch.object(self.broker, "append", side_effect=CustodyError("fault")):
            with self.assertRaises(CustodyError):
                self.witness.commit_once(self.intent, command())
        # Deliberate direct test mutation, NOT an approved alternate route.
        other = command(A2)
        candidate = self.broker.preview(self.intent.previous, other)
        self.broker.append(self.intent.previous, candidate, other)
        result = self.reopen().observe(self.intent)
        self.assertEqual(result, Observation("divergent_or_unavailable", None))
        self.inert(result)
        with self.assertRaises(CustodyError):
            self.reopen().retain_observation(self.intent, result)

    def test_same_intent_concurrent_attempt_one_succeeds(self):
        self.retain()
        def execute(_):
            try:
                return self.reopen().commit_once(self.intent, command()).head
            except CustodyError:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(execute, (0, 1)))
        self.assertEqual(result.count(self.intent.candidate), 1)
        self.assertEqual(result.count(None), 1)
        self.broker.inspect(self.intent.candidate)

    def _kill_at(self, stage):
        self.retain()
        ctx = multiprocessing.get_context("spawn")
        rx, tx = ctx.Pipe(duplex=False)
        process = ctx.Process(target=_child, args=(self.path, self.directory, self.intent, stage, tx))
        process.start()
        tx.close()
        try:
            self.assertTrue(rx.poll(5), "child never reached actual checkpoint")
            self.assertEqual(rx.recv(), stage)
            self.assertTrue(process.is_alive())
            self.assertTrue((self.directory / ATTEMPT).is_file())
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
        result = self.reopen().observe(self.intent)
        self.inert(result)
        # Explicit retained observation, never replay the interrupted command.
        self.reopen().retain_observation(self.intent, result)
        self.assertEqual(self.reopen().verify_observation(self.intent, result), result)
        with self.assertRaises(CustodyError):
            self.reopen().commit_once(self.intent, command())
        return result

    def test_actual_process_kill_after_attempt_before_insert(self):
        result = self._kill_at("before_insert")
        self.assertEqual(result, Observation("prior_visible_unresolved", self.intent.previous))

    def test_actual_process_kill_after_insert_before_commit(self):
        result = self._kill_at("after_insert")
        self.assertEqual(result, Observation("prior_visible_unresolved", self.intent.previous))

    def test_actual_process_kill_after_commit_before_acknowledgement(self):
        result = self._kill_at("after_commit")
        self.assertEqual(result, Observation("candidate_visible", self.intent.candidate))


if __name__ == "__main__":
    unittest.main()
