"""Actual local SQLite commit/reopen and spawned process death, synthetic storage."""
from dataclasses import replace
from pathlib import Path
import multiprocessing as mp
import os
import sqlite3
import sys
import tempfile
import unittest

from scripts.lantmateriet_active_version_reader import ActiveReadPin
from scripts.lantmateriet_durable_reader_fence import DurableReaderFence, provision_reader_journal
from scripts.lantmateriet_pinned_activation import ActivationRejected, Predecessor
from scripts.lantmateriet_signed_activation import provision, request_bytes
from scripts.lantmateriet_version_retention_plan import Census, Delivery
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, SCOPE, CODE
from tests.test_lantmateriet_signed_activation import ID, NOW, key, pub, request, invoke
from tests.test_lantmateriet_activation_resolution import resolution_pub

REG = "b"*64
ROLES = ("reader","staging","release","rollback","audit","backup","recovery")


def open_fixture(store,census,reader,ledger,clock=lambda:NOW,reg=REG):
    return DurableReaderFence(store,census,reader_path=reader,registry_id=reg,path=ledger,
                              ledger_id=ID,trusted_key=pub(),clock=clock,grace_seconds=10)


def competing_open(store,census,reader,ledger):
    try:
        f = open_fixture(store,census,reader,ledger)
    except (BlockingIOError,ActivationRejected):
        return
    f.close()
    os._exit(83)


def crash_reader(store,census,reader,ledger,when):
    fence = open_fixture(store,census,reader,ledger)
    if when == "before-body":
        store.override = lambda *_: os._exit(81)
    with fence.read(census.active):
        os._exit(82)


@unittest.skipUnless(sys.platform=="linux","local Linux flock fixture")
class DurableReaderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.reader = Path(tmp.name)/"readers.sqlite"
        self.ledger = Path(tmp.name)/"activation.sqlite"
        provision(self.ledger,ledger_id=ID,trusted_key=pub(),resolution_key=resolution_pub())
        self.store = VersionStore()
        a = prepare(self.store,"v1")
        result = invoke(self.store,request(a),self.ledger)
        self.pin = ActiveReadPin(a,result["pointer_sha256"],result["committed_etag"])
        self.old = prepare(self.store,"v0")
        self.census = Census(SCOPE,CODE,1,NOW,self.pin,(Delivery(self.old,NOW-1000),Delivery(a)),
                             (),ROLES,True,True)
        provision_reader_journal(self.reader,self.census,registry_id=REG,ledger_id=ID,trusted_key=pub())
        self.now = NOW

    def open(self,census=None,reg=REG):
        f = open_fixture(self.store,census or self.census,self.reader,self.ledger,lambda:self.now,reg)
        self.addCleanup(f.close)
        return f

    def events(self):
        with sqlite3.connect(self.reader) as db:
            return db.execute("SELECT seq,session,kind,token FROM event ORDER BY seq").fetchall()

    def rotate(self,f,pin,delivery,nonce):
        a = prepare(self.store,delivery,Predecessor(pin.approval.activation.delivery_id,
                                                    pin.pointer_sha256,pin.pointer_etag))
        f.stage(Delivery(a))
        r = request(a,nonce*32)
        return f.rotate(r,key().sign(request_bytes(self.store,r)))

    def crash(self,when):
        p = mp.get_context("spawn").Process(target=crash_reader,
                   args=(self.store,self.census,self.reader,self.ledger,when))
        p.start()
        p.join(10)
        try:
            self.assertEqual(p.exitcode,81 if when=="before-body" else 82)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()

    def test_commit_before_body_and_clean_release_append_only(self):
        f = self.open()
        def verify(name,value):
            self.assertEqual([r[2] for r in self.events()],["START","ADMIT"])
            return value
        self.store.override = verify
        with f.read(self.pin) as result:
            self.assertEqual(result.pin,self.pin)
            self.assertEqual(self.events()[-1][2],"ADMIT")
        self.assertEqual([r[2] for r in self.events()],["START","ADMIT","RELEASE"])
        f.close()
        reopened = self.open()
        self.assertEqual(reopened.plan().status,"CANDIDATE_ONLY")
        self.assertEqual(self.events()[-1][2],"START")

    def test_crash_before_body_retains_across_reopen_two_rotations_and_age(self):
        self.crash("before-body")
        self.assertEqual([r[2] for r in self.events()],["START","ADMIT"])
        f = self.open()
        p2 = self.rotate(f,self.pin,"v2","2")
        p3 = self.rotate(f,p2,"v3","3")
        self.now += 20
        plan = f.plan()
        self.assertEqual(plan.status,"CANDIDATE_ONLY")
        self.assertIn(self.pin.approval.package,plan.retained_packages)
        self.assertIn(p2.approval.package,plan.retained_packages)
        self.assertNotIn(self.pin.approval.package,plan.candidates)
        self.assertIn(self.old.package,plan.candidates)
        with f.read(p3):
            self.assertIn(self.pin.approval.package,f.plan().retained_packages)
        self.assertEqual([r[2] for r in self.events()].count("RELEASE"),1)
        self.assertFalse(plan.deletion_authorized)

    def test_crash_after_full_bytes_never_releases_by_age(self):
        self.crash("after-body")
        self.now += 100000
        f = self.open()
        self.assertIn(self.pin.approval.package,f.plan().retained_packages)
        self.assertNotIn("RELEASE",[r[2] for r in self.events()])
        with self.assertRaises(ActivationRejected):
            f._journal.append("RELEASE",token=2)

    def test_restart_rejects_old_plan_even_without_changed_refs(self):
        f = self.open()
        p = f.plan()
        self.now += 1
        self.assertEqual(f.recheck(p).status,"CANDIDATE_ONLY")
        f.close()
        f = self.open()
        self.now += 1
        self.assertEqual(f.recheck(p).status,"HOLD")

    def test_concurrent_instance_excluded_and_close_denies_live_context(self):
        f = self.open()
        with self.assertRaises((BlockingIOError,ActivationRejected)):
            self.open()
        with f.read(self.pin):
            with self.assertRaises(ActivationRejected):
                f.close()
        f.close()
        self.assertEqual(self.open().plan().status,"CANDIDATE_ONLY")

    def test_cross_process_lock_excludes_competitor(self):
        f = self.open()
        p = mp.get_context("spawn").Process(target=competing_open,
                args=(self.store,self.census,self.reader,self.ledger))
        p.start()
        p.join(10)
        try:
            self.assertEqual(p.exitcode,0)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        self.assertEqual(f.plan().status,"CANDIDATE_ONLY")

    def test_release_failure_keeps_reservation_and_latches_hold(self):
        from unittest.mock import patch
        f = self.open()
        append = f._journal.append
        def fail(kind,*args,**kwargs):
            if kind == "RELEASE":
                raise sqlite3.OperationalError("fixture release failure")
            return append(kind,*args,**kwargs)
        with patch.object(f._journal,"append",side_effect=fail):
            with self.assertRaises(sqlite3.OperationalError):
                with f.read(self.pin):
                    pass
        self.assertNotIn("RELEASE",[r[2] for r in self.events()])
        f.close()
        self.assertEqual(self.open().plan().status,"HOLD")

    def test_independent_registry_plan_not_reusable(self):
        f = self.open()
        plan = f.plan()
        other = self.reader.with_name("other.sqlite")
        provision_reader_journal(other,self.census,registry_id="c"*64,ledger_id=ID,trusted_key=pub())
        g = open_fixture(self.store,self.census,other,self.ledger,lambda:self.now,reg="c"*64)
        self.addCleanup(g.close)
        self.now += 1
        self.assertEqual(g.recheck(plan).status,"HOLD")

    def test_missing_journal_not_recreated_wrong_identity_denied(self):
        with self.assertRaises(ActivationRejected):
            self.open(reg="c"*64)
        self.reader.unlink()
        with self.assertRaises(FileNotFoundError):
            self.open()
        self.assertFalse(self.reader.exists())

    def test_missing_inventory_pin_on_reopen_is_not_ignored(self):
        self.crash("after-body")
        # A fresh independently observed v2, but missing retained v1 row.
        b = prepare(self.store,"v2",Predecessor("v1",self.pin.pointer_sha256,self.pin.pointer_etag))
        result = invoke(self.store,request(b,"2"*32),self.ledger)
        p2 = ActiveReadPin(b,result["pointer_sha256"],result["committed_etag"])
        c = prepare(self.store,"v3",Predecessor("v2",p2.pointer_sha256,p2.pointer_etag))
        result = invoke(self.store,request(c,"3"*32),self.ledger)
        p3 = ActiveReadPin(c,result["pointer_sha256"],result["committed_etag"])
        bad = replace(self.census,active=p3,deliveries=(Delivery(c),Delivery(b,NOW),
                      Delivery(self.old,NOW-1000)))
        with self.assertRaises(ActivationRejected):
            self.open(bad)
        self.assertNotIn("RELEASE",[r[2] for r in self.events()])

    def test_reader_failure_durable_hold_after_reopen(self):
        f = self.open()
        p = self.pin.approval.package
        del self.store.versions[(p.scope,p.name,p.version_id)]
        with self.assertRaises(ActivationRejected):
            with f.read(self.pin):
                self.fail("missing version returned")
        self.assertEqual(f.plan().status,"HOLD")
        f.close()
        self.assertEqual(self.open().plan().status,"HOLD")
        self.assertNotIn("RELEASE",[r[2] for r in self.events()])

    def test_invalid_history_fails_closed(self):
        f = self.open()
        f.close()
        with sqlite3.connect(self.reader) as db:
            db.execute("INSERT INTO event VALUES (2,1,'RELEASE',999,X'')")
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_sticky_hold_after_bad_activation(self):
        f = self.open()
        a = prepare(self.store,"v2",Predecessor("v1",self.pin.pointer_sha256,self.pin.pointer_etag))
        f.stage(Delivery(a))
        with self.assertRaises(ValueError):
            f.rotate(request(a,"2"*32),b"x"*64)
        f.close()
        self.assertEqual(self.open().plan().status,"HOLD")


if __name__=="__main__":
    unittest.main()
