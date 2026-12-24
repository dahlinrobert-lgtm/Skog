"""Independent reading and retained witness tests, only closed synthetic data."""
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

import project_manager_ai_message_submit_retained_witness as witness
from project_manager_ai_message_broker_custody import CustodyError, canonical, digest
from project_manager_ai_message_submit_custody import (
    DIRECTORIES, MAX_RECORDS, ROOT_PREFIX, SCENARIOS, SubmitCustodyFixture, plan,
)
from project_manager_ai_message_submit_retained_witness import (
    WITNESS_PREFIX, RetainedWitness, initial_anchor, preview,
)


def worker(primary, independent, expected, intent, checkpoint, ready):
    original = witness._create

    def create(path, raw):
        if checkpoint == "before-receipt" and path.name.startswith("receipt-"):
            stall()
        original(path, raw)
        if checkpoint == "after-receipt" and path.name.startswith("receipt-"):
            stall()

    def stall():
        ready.send(checkpoint)
        time.sleep(10)  # bounded fail-stop fallback, never continue
        raise RuntimeError("parent did not terminate fixture child")

    with patch.object(witness, "_create", side_effect=create):
        RetainedWitness(primary, independent).retain_once(expected, intent, quiescent=True)


@unittest.skipUnless(os.name == "posix" and hasattr(os, "O_DIRECTORY"), "trusted POSIX rehearsal only")
class RetainedWitnessTests(unittest.TestCase):
    def setUp(self):
        p = tempfile.TemporaryDirectory(prefix=ROOT_PREFIX)
        w = tempfile.TemporaryDirectory(prefix=WITNESS_PREFIX)
        self.addCleanup(p.cleanup)
        self.addCleanup(w.cleanup)
        self.primary, self.independent = Path(p.name), Path(w.name)
        for name in DIRECTORIES:
            (self.primary / name).mkdir()
        self.expected = plan()
        self.initial = initial_anchor(self.expected)

    def observer(self):
        return RetainedWitness(self.primary, self.independent)

    def primary_pin(self, count):
        return self.expected.records[count-1].candidate if count else self.expected.genesis

    def materialize(self, count):
        # Test-only reset to an exact prefix (models rollback, not a recovery API).
        for name in DIRECTORIES:
            for path in (self.primary / name).iterdir():
                path.unlink()
        for record in self.expected.records[:count]:
            (self.primary / record.directory / record.name).write_bytes(record.raw)

    def snapshot(self, root):
        return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*')
                if p.is_file() and not p.is_symlink()}

    def inert(self, result):
        self.assertEqual(result.status, "HOLD")
        self.assertEqual(result.actual_github_calls, 0)
        for flag in ("execution_allowed", "identity_verified", "provenance_verified",
                     "model_bytes_verified", "mutation_authorized"):
            self.assertIs(getattr(result, flag), False)
        return result

    def inspect(self, anchor, reason):
        before = (self.snapshot(self.primary), self.snapshot(self.independent))
        result = self.inert(self.observer().inspect(self.expected, anchor, quiescent=True))
        self.assertEqual(result.reason, reason)
        self.assertEqual((self.snapshot(self.primary), self.snapshot(self.independent)), before)
        return result

    def reconcile(self, intent, reason):
        before = (self.snapshot(self.primary), self.snapshot(self.independent))
        result = self.inert(self.observer().reconcile(self.expected, intent, quiescent=True))
        self.assertEqual(result.reason, reason)
        self.assertEqual((self.snapshot(self.primary), self.snapshot(self.independent)), before)
        return result

    def retain(self, count, prior=None):
        if prior is None:
            prior = self.initial
        intent = preview(self.expected, prior, self.primary_pin(count))
        before = self.snapshot(self.primary)
        result = self.inert(self.observer().retain_once(self.expected, intent, quiescent=True))
        self.assertEqual(result.reason, "receipt_candidate_visible")
        self.assertEqual(result.anchor, intent.candidate)
        self.assertEqual(self.snapshot(self.primary), before)
        return intent

    def denied(self, intent, **kwargs):
        before = (self.snapshot(self.primary), self.snapshot(self.independent))
        with self.assertRaises(CustodyError):
            self.observer().retain_once(self.expected, intent, **kwargs)
        self.assertEqual((self.snapshot(self.primary), self.snapshot(self.independent)), before)

    def test_RW01_genesis_and_unwitnessed_progress(self):
        self.inspect(self.initial, "genesis_visible_unresolved")
        self.materialize(2)
        result = self.inspect(self.initial, "unwitnessed_advance")
        self.assertEqual(result.primary, self.primary_pin(2))
        self.assertEqual(self.snapshot(self.independent), {})

    def test_RW02_actual_custody_completion_independent_read_path(self):
        original = SubmitCustodyFixture(self.primary).run_once(self.expected)
        self.assertEqual(original.pin, self.primary_pin(MAX_RECORDS))
        # Witness must not call any primary fixture reader/writer, network or shell.
        with patch.object(SubmitCustodyFixture, "observe", side_effect=AssertionError("primary observer")), \
             patch.object(SubmitCustodyFixture, "_prefix", side_effect=AssertionError("primary reader")), \
             patch.object(SubmitCustodyFixture, "run_once", side_effect=AssertionError("primary writer")), \
             patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.Popen", side_effect=AssertionError("subprocess")), \
             patch("urllib.request.urlopen", side_effect=AssertionError("HTTP")):
            intent = self.retain(MAX_RECORDS)
            self.inspect(intent.candidate, "witnessed_prefix_visible")
            self.reconcile(intent, "receipt_candidate_visible")
        self.assertEqual(len(self.snapshot(self.independent)), 2)
        self.denied(intent, quiescent=True)

    def test_RW03_monotone_records_receipt_hash_chain(self):
        prior = self.initial
        for index in (1, 2, 5, 10, MAX_RECORDS):
            self.materialize(index)
            intent = self.retain(index, prior)
            seq = intent.candidate.sequence
            attempt = (self.independent / f"attempt-{seq:02d}.json").read_bytes()
            raw = (self.independent / f"receipt-{seq:02d}.json").read_bytes()
            obj = json.loads(raw)
            self.assertEqual(canonical(obj), raw)
            self.assertEqual(obj["attempt_sha256"], digest(attempt))
            self.assertEqual(obj["prior"]["sha256"], prior.sha256)
            self.assertEqual(intent.candidate.sha256, digest(raw))
            prior = intent.candidate
        self.inspect(prior, "witnessed_prefix_visible")
        self.assertEqual(len(self.snapshot(self.independent)), 10)

    def test_RW04_full_primary_root_rollback_detected(self):
        self.materialize(MAX_RECORDS)
        intent = self.retain(MAX_RECORDS)
        # Delete/recreate all primary directories, exact empty genesis still valid.
        self.materialize(0)
        for directory in DIRECTORIES:
            (self.primary / directory).rmdir()
            (self.primary / directory).mkdir()
        result = self.inspect(intent.candidate, "primary_rollback")
        self.assertEqual(result.primary, self.expected.genesis)
        self.reconcile(intent, "primary_rollback")
        self.denied(intent, quiescent=True)

    def test_RW05_valid_older_primary_prefix_rollback_detected(self):
        self.materialize(12)
        intent = self.retain(12)
        self.materialize(11)
        self.assertEqual(self.inspect(intent.candidate, "primary_rollback").primary.count, 11)
        with self.assertRaises(CustodyError):
            preview(self.expected, intent.candidate, self.primary_pin(11))

    def test_RW06_witness_rollback_with_external_anchor(self):
        self.materialize(2)
        prior = self.retain(2).candidate
        self.materialize(7)
        last = self.retain(7, prior)
        for kind in ("attempt", "receipt"):
            (self.independent / f"{kind}-02.json").unlink()
        self.inspect(last.candidate, "divergent_or_unavailable")
        # Explicit retained intent permits reading the prior only, not success.
        self.reconcile(last, "receipt_prior_unresolved")
        self.inspect(prior, "unwitnessed_advance")

    def test_RW07_both_roots_reset_with_retained_anchor(self):
        self.materialize(MAX_RECORDS)
        last = self.retain(MAX_RECORDS)
        self.materialize(0)
        for p in self.independent.iterdir():
            p.unlink()
        self.inspect(last.candidate, "divergent_or_unavailable")
        self.reconcile(last, "primary_target_unresolved")
        # If caller also rolls back its anchor, model cannot detect whole-system rollback.
        self.inspect(self.initial, "genesis_visible_unresolved")

    def test_RW08_primary_bytes_and_inventory_fail_closed(self):
        self.materialize(4)
        last = self.retain(4)
        record = self.expected.records[0]
        p = self.primary / record.directory / record.name
        for bad in (record.raw+b'\n', b'{', b'x'*4097):
            p.write_bytes(bad)
            self.inspect(last.candidate, "divergent_or_unavailable")
        self.materialize(4)
        (self.primary / 'journal' / 'unknown.json').write_bytes(b'{}')
        self.inspect(last.candidate, "divergent_or_unavailable")

    def test_RW09_receipt_mutation_or_partial_denied(self):
        self.materialize(2)
        last = self.retain(2)
        p = self.independent / 'receipt-01.json'
        raw = p.read_bytes()
        for changed in (raw+b'\n', b'{', b'x'*4097, raw.replace(b'"kind":"receipt"', b'"kind":"attempt"')):
            p.write_bytes(changed)
            self.inspect(last.candidate, "divergent_or_unavailable")
            self.reconcile(last, "divergent_or_unavailable")
        p.write_bytes(raw)
        self.inspect(last.candidate, "witnessed_prefix_visible")

    def test_RW10_attempt_tamper_missing_extra_alias(self):
        self.materialize(2)
        last = self.retain(2)
        p = self.independent / 'attempt-01.json'
        raw = p.read_bytes()
        p.unlink()
        self.inspect(last.candidate, "divergent_or_unavailable")
        p.write_bytes(raw+b'\n')
        self.inspect(last.candidate, "divergent_or_unavailable")
        p.write_bytes(raw)
        extra = self.independent / 'receipt-03.json'
        extra.write_bytes(raw)
        self.inspect(last.candidate, "divergent_or_unavailable")
        extra.unlink()
        p.unlink()
        p.symlink_to(self.independent / 'receipt-01.json')
        self.inspect(last.candidate, "divergent_or_unavailable")

    def test_RW11_intent_and_anchor_type_binding(self):
        self.materialize(2)
        intent = preview(self.expected, self.initial, self.primary_pin(2))
        for bad in (replace(intent, binding='0'*64), replace(intent, candidate=replace(intent.candidate, sequence=True)),
                    replace(intent, target=replace(intent.target, sha256='0'*64)),
                    replace(intent, prior=replace(intent.prior, sequence=False))):
            self.denied(bad, quiescent=True)
            self.reconcile(bad, "divergent_or_unavailable")
        self.inspect(replace(self.initial, sha256='0'*64), "divergent_or_unavailable")
        self.inspect(replace(self.initial, sequence=False), "divergent_or_unavailable")
        for target in (self.expected.genesis, replace(self.primary_pin(2), count=True)):
            with self.assertRaises(CustodyError):
                preview(self.expected, self.initial, target)

    def test_RW12_wrong_plan_or_primary_target_never_writes(self):
        self.materialize(3)
        intent = preview(self.expected, self.initial, self.primary_pin(2))
        self.denied(intent, quiescent=True)
        self.reconcile(intent, "primary_target_unresolved")
        other = plan("initial:stop")
        self.assertEqual(self.observer().inspect(other, self.initial, quiescent=True).reason,
                         "divergent_or_unavailable")
        with self.assertRaises(CustodyError):
            self.observer().retain_once(other, intent, quiescent=True)
        self.assertEqual(self.snapshot(self.independent), {})

    def test_RW13_quiescence_explicit_exact_bool(self):
        self.materialize(2)
        intent = preview(self.expected, self.initial, self.primary_pin(2))
        for value in (False, None, 1, 'true'):
            self.denied(intent, quiescent=value)
            self.assertEqual(self.observer().inspect(self.expected, self.initial, quiescent=value).reason,
                             "divergent_or_unavailable")
            self.assertEqual(self.observer().reconcile(self.expected, intent, quiescent=value).reason,
                             "divergent_or_unavailable")

    def test_RW14_competing_receipt_attempts_only_one(self):
        self.materialize(2)
        intent = preview(self.expected, self.initial, self.primary_pin(2))
        def attempt(_):
            try:
                return self.observer().retain_once(self.expected, intent, quiescent=True).reason
            except CustodyError:
                return "denied"
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(attempt, range(2)))
        self.assertEqual(sorted(outcomes), ['denied', 'receipt_candidate_visible'])
        self.reconcile(intent, "receipt_candidate_visible")
        self.denied(intent, quiescent=True)

    def test_RW15_all_19_receipt_pairs_bounded(self):
        prior = self.initial
        for count in range(1, MAX_RECORDS+1):
            self.materialize(count)
            prior = self.retain(count, prior).candidate
        self.assertEqual(len(self.snapshot(self.independent)), 2*MAX_RECORDS)
        self.assertLessEqual(max(map(len, self.snapshot(self.independent).values())), 4096)
        self.inspect(prior, "witnessed_prefix_visible")
        (self.independent / 'attempt-20.json').write_bytes(b'{}')
        self.inspect(prior, "divergent_or_unavailable")

    def test_RW16_all_closed_scenarios_observed_without_authority(self):
        for scenario, _ in SCENARIOS:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(prefix=ROOT_PREFIX) as p, \
                    tempfile.TemporaryDirectory(prefix=WITNESS_PREFIX) as w:
                root = Path(p)
                for name in DIRECTORIES:
                    (root / name).mkdir()
                expected = plan(scenario)
                result = SubmitCustodyFixture(root).run_once(expected)
                intent = preview(expected, initial_anchor(expected), result.pin)
                observer = RetainedWitness(root, w)
                ret = self.inert(observer.retain_once(expected, intent, quiescent=True))
                self.assertEqual(ret.anchor, intent.candidate)
                self.assertEqual(self.inert(observer.inspect(expected, intent.candidate, quiescent=True)).reason,
                                 "witnessed_prefix_visible")

    def kill_witness(self, checkpoint, reason):
        self.materialize(6)
        intent = preview(self.expected, self.initial, self.primary_pin(6))
        ctx = multiprocessing.get_context('spawn')
        recv, send = ctx.Pipe(duplex=False)
        p = ctx.Process(target=worker, args=(self.primary, self.independent, self.expected, intent, checkpoint, send))
        p.start()
        send.close()
        try:
            self.assertTrue(recv.poll(8), "child did not reach checkpoint")
            self.assertEqual(recv.recv(), checkpoint)
            self.assertTrue(p.is_alive())
            p.terminate()
            p.join(5)
            self.assertFalse(p.is_alive())
            self.assertNotEqual(p.exitcode, 0)
        finally:
            if p.is_alive():
                p.kill()
                p.join(3)
            recv.close()
        self.reconcile(intent, reason)
        self.denied(intent, quiescent=True)
        return intent

    def test_RW17_process_kill_after_attempt_before_receipt(self):
        intent = self.kill_witness('before-receipt', 'attempt_visible_receipt_unresolved')
        self.inspect(self.initial, 'divergent_or_unavailable')
        self.assertEqual(set(self.snapshot(self.independent)), {'attempt-01.json'})
        self.materialize(1)
        # Attempt-only marker is not a completed witness receipt.
        self.reconcile(intent, 'primary_target_unresolved')

    def test_RW18_process_kill_after_receipt_before_ack(self):
        intent = self.kill_witness('after-receipt', 'receipt_candidate_visible')
        self.inspect(intent.candidate, 'witnessed_prefix_visible')
        self.materialize(3)
        self.reconcile(intent, 'primary_rollback')

    def test_RW19_primary_changed_after_attempt_no_receipt(self):
        self.materialize(3)
        intent = preview(self.expected, self.initial, self.primary_pin(3))
        original = witness._create
        def create(path, raw):
            original(path, raw)
            if path.name.startswith('attempt-'):
                self.materialize(2)
        with patch.object(witness, '_create', side_effect=create), self.assertRaises(CustodyError):
            self.observer().retain_once(self.expected, intent, quiescent=True)
        self.assertEqual(set(self.snapshot(self.independent)), {'attempt-01.json'})
        self.reconcile(intent, 'primary_target_unresolved')
        self.denied(intent, quiescent=True)

    def test_RW20_pending_other_intent_cannot_be_adopted(self):
        self.materialize(5)
        intent = preview(self.expected, self.initial, self.primary_pin(5))
        original = witness._create
        def create(path, raw):
            if path.name.startswith('receipt-'):
                raise CustodyError('lost witness response')
            original(path, raw)
        with patch.object(witness, '_create', side_effect=create), self.assertRaises(CustodyError):
            self.observer().retain_once(self.expected, intent, quiescent=True)
        self.reconcile(intent, 'attempt_visible_receipt_unresolved')
        self.materialize(6)
        other = preview(self.expected, self.initial, self.primary_pin(6))
        self.reconcile(other, 'divergent_or_unavailable')
        self.denied(other, quiescent=True)

    def test_RW21_primary_changed_after_receipt_before_ack(self):
        self.materialize(4)
        intent = preview(self.expected, self.initial, self.primary_pin(4))
        original = witness._create
        def create(path, raw):
            original(path, raw)
            if path.name.startswith('receipt-'):
                self.materialize(2)
        with patch.object(witness, '_create', side_effect=create), self.assertRaises(CustodyError):
            self.observer().retain_once(self.expected, intent, quiescent=True)
        self.assertEqual(len(self.snapshot(self.independent)), 2)
        self.reconcile(intent, 'primary_rollback')
        self.denied(intent, quiescent=True)

    def test_RW22_same_count_cross_plan_transplant_denied(self):
        self.materialize(2)
        self.retain(2)
        other = plan('initial:stop')
        other_initial = initial_anchor(other)
        self.assertNotEqual(other.binding, self.expected.binding)
        # Equal index and valid format alone cannot authenticate a different plan.
        self.assertEqual(self.observer().inspect(other, other_initial, quiescent=True).reason,
                         'divergent_or_unavailable')
        other_intent = preview(other, other_initial, other.records[1].candidate)
        self.assertEqual(self.observer().reconcile(other, other_intent, quiescent=True).reason,
                         'divergent_or_unavailable')
        with self.assertRaises(CustodyError):
            self.observer().retain_once(other, other_intent, quiescent=True)


if __name__ == '__main__':
    unittest.main()
