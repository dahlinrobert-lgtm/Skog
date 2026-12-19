"""Cooperating threads, real local signed ledger, immutable fake store."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import tempfile
import threading
import unittest

from scripts.lantmateriet_active_version_reader import ActiveReadPin
from scripts.lantmateriet_local_retention_fence import LocalRetentionFence
from scripts.lantmateriet_pinned_activation import ActivationRejected, ActivationOutcomeUnknown, Predecessor
from scripts.lantmateriet_signed_activation import ApprovalDenied, provision, request_bytes, _reserve
from scripts.lantmateriet_version_retention_plan import Census, Delivery, Protection
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, SCOPE, CODE, POINTER
from tests.test_lantmateriet_signed_activation import ID, NOW, key, pub, request, invoke
from tests.test_lantmateriet_activation_resolution import resolution_pub

ROLES = ("reader", "staging", "release", "rollback", "audit", "backup", "recovery")


class FenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"local.sqlite"
        provision(self.path, ledger_id=ID, trusted_key=pub(), resolution_key=resolution_pub())
        self.store = VersionStore()
        self.now = NOW
        self.a = prepare(self.store,"v1")
        result = invoke(self.store,request(self.a),self.path)
        self.pin = ActiveReadPin(self.a,result["pointer_sha256"],result["committed_etag"])
        self.old = prepare(self.store,"v0")
        self.census = Census(SCOPE,CODE,1,NOW,self.pin,
                             (Delivery(self.old,NOW-1000),Delivery(self.a)),(),ROLES,True,True)
        self.f = self.create(self.census)

    def create(self,census):
        return LocalRetentionFence(self.store,census,path=self.path,ledger_id=ID,
                                   trusted_key=pub(),clock=lambda:self.now,grace_seconds=10)

    def stage(self,pin,delivery):
        a = prepare(self.store,delivery,Predecessor(pin.approval.activation.delivery_id,
                                                    pin.pointer_sha256,pin.pointer_etag))
        self.f.stage(Delivery(a))
        return a

    def rotate(self,a,nonce):
        r = request(a,nonce*32)
        return self.f.rotate(r,key().sign(request_bytes(self.store,r)))

    def test_inflight_reader_survives_two_actual_signed_rotations(self):
        b = self.stage(self.pin,"v2")
        entered, release = threading.Event(),threading.Event()
        original = self.pin
        old_pkg = self.store.versions[(SCOPE,self.a.package.name,self.a.package.version_id)].raw
        def block(name,value):
            if name == self.a.package.name:
                entered.set()
                if not release.wait(5):
                    raise TimeoutError("test wait")
            return value
        self.store.override = block
        def reader():
            with self.f.read(original) as r:
                return r.package
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(reader)
            try:
                self.assertTrue(entered.wait(5))
                p2 = self.rotate(b,"2")
                c = self.stage(p2,"v3")
                p3 = self.rotate(c,"3")
                self.now += 20
                plan = self.f.plan()
                self.assertEqual(plan.status,"CANDIDATE_ONLY")
                self.assertEqual(plan.candidates,(self.old.package,))
                self.assertIn(self.a.package,plan.retained_packages)
                with self.assertRaises(ActivationRejected):
                    with self.f.read(original):
                        self.fail("stale reader admitted")
                with self.f.read(p3) as r:
                    self.assertEqual(r.pin,p3)
            finally:
                release.set()
            self.assertEqual(future.result(timeout=5),old_pkg)
        self.now += 1
        self.assertEqual(self.f.recheck(plan).status,"HOLD")
        self.assertIn(self.a.package,self.f.plan().candidates)
        self.assertIn(b.package,self.f.plan().retained_packages)
        self.assertEqual(len(self.store.writes),3)

    def test_two_leases_one_pin_first_release_does_not_unprotect(self):
        b = self.stage(self.pin,"v2")
        with self.f.read(self.pin):
            with self.f.read(self.pin):
                p2 = self.rotate(b,"2")
                c = self.stage(p2,"v3")
                self.rotate(c,"3")
            self.now += 20
            self.assertIn(self.a.package,self.f.plan().retained_packages)
        self.assertIn(self.a.package,self.f.plan().candidates)

    def test_reader_admission_release_aba_invalidates_prior_plan(self):
        p = self.f.plan()
        with self.f.read(self.pin):
            self.now += 1
            self.assertEqual(self.f.recheck(p).status,"HOLD")
        self.now += 1
        self.assertEqual(self.f.recheck(p).status,"HOLD")
        fresh = self.f.plan()
        self.now += 1
        self.assertEqual(self.f.recheck(fresh).status,"CANDIDATE_ONLY")

    def test_unknown_commit_blocks_plan_and_new_reader(self):
        b = self.stage(self.pin,"v2")
        with self.f.read(self.pin) as existing:
            self.store.unknown = True
            with self.assertRaises(ActivationOutcomeUnknown):
                self.rotate(b,"2")
            self.assertEqual(self.f.plan().status,"HOLD")
            self.assertEqual(existing.pin,self.pin)
            with self.assertRaises(ActivationRejected):
                with self.f.read(self.pin):
                    self.fail("new read admitted")
        self.assertEqual(self.f.plan().candidates,())

    def test_pending_reservation_in_existing_ledger_blocks_all_candidates(self):
        b = self.stage(self.pin,"v2")
        r = request(b,"2"*32)
        message = request_bytes(self.store,r)
        _reserve(self.path,r,pub(),lambda:self.now,message,key().sign(message))
        self.assertEqual(self.f.plan().status,"HOLD")
        self.assertEqual(self.f.plan().candidates,())

    def test_pointer_mutation_and_missing_version_hold(self):
        snapshot = self.store.store[POINTER]
        self.store.put(POINTER,snapshot.raw)
        self.assertEqual(self.f.plan().status,"HOLD")
        self.store.store[POINTER] = snapshot
        self.assertEqual(self.f.plan().status,"HOLD")
        f = self.create(self.census)
        del self.store.versions[(SCOPE,self.a.package.name,self.a.package.version_id)]
        with self.assertRaises(ActivationRejected):
            with f.read(self.pin):
                self.fail("incomplete read")
        self.assertEqual(f.plan().status,"HOLD")

    def test_ledger_missing_and_regressing_clock_hold(self):
        self.now -= 1
        self.assertEqual(self.f.plan().status,"HOLD")
        self.now = NOW
        f = self.create(self.census)
        self.path.unlink()
        self.assertEqual(f.plan().status,"HOLD")

    def test_independent_external_reference_and_invalid_staging(self):
        f = self.create(replace(self.census,protections=(Protection("release",self.old),)))
        self.assertEqual(f.plan().candidates,())
        with self.assertRaises(ActivationRejected):
            f.stage(Delivery(self.old))
        self.assertEqual(f.plan().candidates,())

    def test_bad_signed_rotation_latches_hold_without_cas(self):
        b = self.stage(self.pin,"v2")
        with self.assertRaises(ApprovalDenied):
            self.f.rotate(request(b,"2"*32),b"x"*64)
        self.assertEqual(len(self.store.writes),1)
        self.assertEqual(self.f.plan().status,"HOLD")

    def test_legacy_ledger_does_not_authorize_coordinator(self):
        legacy = self.path.with_name("legacy.sqlite")
        provision(legacy,ledger_id=ID,trusted_key=pub())
        f = LocalRetentionFence(self.store,self.census,path=legacy,ledger_id=ID,
                                trusted_key=pub(),clock=lambda:self.now,grace_seconds=10)
        self.assertEqual(f.plan().status,"HOLD")

    def test_reader_capacity_and_exception_exit(self):
        from contextlib import ExitStack
        from unittest.mock import patch
        original = self.f.plan()
        with patch("scripts.lantmateriet_local_retention_fence.MAX_READERS",2):
            with ExitStack() as stack:
                stack.enter_context(self.f.read(self.pin))
                stack.enter_context(self.f.read(self.pin))
                with self.assertRaises(ActivationRejected):
                    with self.f.read(self.pin):
                        self.fail("over-cap reader")
        with self.assertRaises(RuntimeError):
            with self.f.read(self.pin):
                raise RuntimeError("synchronous consumer stopped")
        self.now += 1
        self.assertEqual(self.f.recheck(original).status,"HOLD")
        self.assertEqual(self.f.plan().status,"CANDIDATE_ONLY")

    def test_activation_lock_serializes_plan_until_cas_finishes(self):
        b = self.stage(self.pin,"v2")
        entered, release, planning = threading.Event(),threading.Event(),threading.Event()
        def block():
            entered.set()
            if not release.wait(5):
                raise TimeoutError("test wait")
        self.store.before_write = block
        def plan():
            planning.set()
            return self.f.plan()
        with ThreadPoolExecutor(max_workers=2) as pool:
            rotating = pool.submit(self.rotate,b,"2")
            try:
                self.assertTrue(entered.wait(5))
                planned = pool.submit(plan)
                self.assertTrue(planning.wait(5))
                self.assertFalse(planned.done())
            finally:
                release.set()
            self.assertEqual(rotating.result(timeout=5).approval,b)
            result = planned.result(timeout=5)
        self.assertEqual(result.status,"CANDIDATE_ONLY")
        self.assertIn(b.package,result.retained_packages)
        self.assertIn(self.a.package,result.retained_packages)


if __name__ == "__main__":
    unittest.main()
