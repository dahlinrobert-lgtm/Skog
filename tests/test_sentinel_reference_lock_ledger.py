from dataclasses import replace
import unittest

from scripts.sentinel_reference_lock_ledger import (
    GENESIS, MAX_ENTRIES, MAX_RESULT_BYTES, Checkpoint, Result, append_synthetic_lock,
    append_synthetic_result, verify_synthetic_result,
)
from test_sentinel_reference_selection_manifest import fixtures, quotas, sha
from scripts.sentinel_reference_selection_manifest import freeze_synthetic_selection


EMPTY = Checkpoint(0, GENESIS)
PAYLOAD = b"synthetic-result-fixture"
MODEL = sha(b"synthetic-model")
PROTOCOL = sha(b"synthetic-protocol")


class LockLedgerTest(unittest.TestCase):
    def lock(self, history=(), checkpoint=EMPTY, seed=7, plan=None, lock_id="lock1",
             run_id="run1", **changes):
        plan = quotas(3) if plan is None else plan
        manifest = freeze_synthetic_selection(fixtures(), plan, frame_version="fixture-v1",
                                              seed=seed, confirm_synthetic=True)
        args = dict(trusted_checkpoint=checkpoint, lock_id=lock_id, run_id=run_id,
                    manifest=manifest, expected_manifest_sha256=sha(manifest), candidates=fixtures(),
                    quotas=plan, frame_version="fixture-v1", seed=seed, model_sha256=MODEL,
                    protocol_sha256=PROTOCOL, confirm_synthetic=True)
        return append_synthetic_lock(history, **(args | changes))

    def result(self, history, checkpoint, claim, result_id="result1", payload=PAYLOAD):
        return append_synthetic_result(history, trusted_checkpoint=checkpoint, claim=claim,
                                       result_id=result_id, payload=payload, confirm_synthetic=True)

    def verify(self, history, checkpoint, claim, result_id="result1", payload=PAYLOAD):
        return verify_synthetic_result(history, trusted_checkpoint=checkpoint, claim=claim,
                                       result_id=result_id, payload=payload, confirm_synthetic=True)

    def test_roundtrip_receipt_and_negative_authorizations(self):
        history, checkpoint, claim = self.lock()
        self.assertEqual(claim.lock_receipt_sha256, checkpoint.head_sha256)
        self.assertEqual(checkpoint.count, 1)
        updated, head = self.result(history, checkpoint, claim)
        self.assertEqual(updated[:1], history)
        self.assertEqual(head.count, 2)
        result = self.verify(updated, head, claim)
        self.assertTrue(result["binding_verified"])
        self.assertEqual(result["result_receipt_sha256"], head.head_sha256)
        for key in ("real_reference_verified", "model_evaluation_authorized",
                    "statistical_independence_verified", "trusted_time_verified", "durable_custody_verified"):
            self.assertIs(result[key], False)

    def test_manifest_pin_and_expected_inputs(self):
        for changes in ({"expected_manifest_sha256": "0"*64}, {"manifest": b"substitution"},
                        {"frame_version": "fixture-v2"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.lock(**changes)

    def test_blocked_selection_cannot_be_locked(self):
        with self.assertRaisesRegex(ValueError, "blocked"):
            self.lock(plan=quotas(0))

    def test_result_requires_prior_lock(self):
        _, _, claim = self.lock()
        with self.assertRaises(ValueError):
            self.result((), EMPTY, claim)

    def test_each_claim_field_is_bound(self):
        history, checkpoint, claim = self.lock()
        for field in ("lock_id", "run_id", "manifest_sha256", "model_sha256",
                      "protocol_sha256", "lock_receipt_sha256"):
            value = "alternate" if field.endswith("_id") else "0"*64
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.result(history, checkpoint, replace(claim, **{field: value}))

    def test_one_result_per_lock_even_with_new_id(self):
        history, checkpoint, claim = self.lock()
        updated, head = self.result(history, checkpoint, claim)
        for result_id in ("result1", "result2"):
            with self.assertRaises(ValueError):
                self.result(updated, head, claim, result_id)

    def test_duplicate_lock_run_and_manifest_are_separately_blocked(self):
        history, checkpoint, _ = self.lock()
        for params in ({"seed": 8, "run_id": "run2"}, {"seed": 8, "lock_id": "lock2"},
                       {"run_id": "run2", "lock_id": "lock2"}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                self.lock(history, checkpoint, **params)

    def test_result_payload_substitution_and_wrong_result_id(self):
        history, checkpoint, claim = self.lock()
        updated, head = self.result(history, checkpoint, claim)
        for args in ({"payload": b"other"}, {"result_id": "unknown"},
                     {"claim": replace(claim, model_sha256="0"*64)}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.verify(updated, head, **(dict(claim=claim) | args))

    def test_truncation_stale_checkpoint_reorder_and_mutation(self):
        history, checkpoint, claim = self.lock()
        updated, head = self.result(history, checkpoint, claim)
        for entries, pin in ((history, head), (updated, checkpoint),
                             (tuple(reversed(updated)), head),
                             ((replace(updated[0], model_sha256="0"*64), updated[1]), head),
                             ((updated[0], replace(updated[1], payload_sha256="0"*64)), head)):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                self.verify(entries, pin, claim)

    def test_forged_chain_with_new_self_supplied_head_not_current_pin(self):
        history, checkpoint, claim = self.lock()
        updated, head = self.result(history, checkpoint, claim)
        alternate, alt_head = self.result(history, checkpoint, claim, payload=b"alternate")
        self.assertNotEqual(head, alt_head)
        with self.assertRaises(ValueError):
            self.verify(alternate, head, claim, payload=b"alternate")
        # A caller who substitutes its trusted checkpoint can accept an alternate
        # branch: this is an in-memory contract, not durable CAS/custody.
        self.assertTrue(self.verify(alternate, alt_head, claim, payload=b"alternate")["binding_verified"])

    def test_second_lock_and_old_result_remain_verifiable(self):
        history, checkpoint, claim = self.lock()
        history, checkpoint = self.result(history, checkpoint, claim)
        history, checkpoint, second = self.lock(history, checkpoint, seed=8,
                                                lock_id="lock2", run_id="run2")
        self.assertTrue(self.verify(history, checkpoint, claim)["binding_verified"])
        with self.assertRaises(ValueError):
            self.result(history, checkpoint, second, result_id="result1")
        with self.assertRaises(ValueError):
            self.result(history, checkpoint, second, result_id="lock1")
        history, checkpoint = self.result(history, checkpoint, second, result_id="result2")
        self.assertTrue(self.verify(history, checkpoint, second, result_id="result2")["binding_verified"])

    def test_malformed_inputs_and_limits(self):
        history, checkpoint, claim = self.lock()
        for payload in (b"", bytearray(b"payload"), b"x"*(MAX_RESULT_BYTES+1)):
            with self.assertRaises(ValueError):
                self.result(history, checkpoint, claim, payload=payload)
        for changes in ({"confirm_synthetic": 1}, {"model_sha256": "wrong"},
                        {"lock_id": "bad space"}, {"trusted_checkpoint": Checkpoint(True, GENESIS)}):
            with self.assertRaises(ValueError):
                self.lock(**changes)
        with self.assertRaises(ValueError):
            self.result(list(history), checkpoint, claim)
        with self.assertRaises(ValueError):
            self.result(history, Checkpoint(1, "0"*64), claim)

    def test_capacity_boundary_retains_verifiability(self):
        history, checkpoint = (), EMPTY
        for index in range(MAX_ENTRIES // 2):
            history, checkpoint, claim = self.lock(
                history, checkpoint, seed=index, lock_id=f"lock-{index}", run_id=f"run-{index}")
            history, checkpoint = self.result(history, checkpoint, claim, result_id=f"result-{index}")
        self.assertEqual(checkpoint.count, MAX_ENTRIES)
        self.assertTrue(self.verify(history, checkpoint, claim,
                                    result_id=f"result-{MAX_ENTRIES // 2 - 1}")["binding_verified"])
        with self.assertRaisesRegex(ValueError, "capacity"):
            self.lock(history, checkpoint, seed=MAX_ENTRIES, lock_id="overflow", run_id="overflow")

    def test_result_record_cannot_be_first(self):
        _, _, claim = self.lock()
        bad = Result(1, GENESIS, "result1", claim, sha(PAYLOAD))
        with self.assertRaises(ValueError):
            self.verify((bad,), Checkpoint(1, "0"*64), claim)


if __name__ == "__main__":
    unittest.main()
