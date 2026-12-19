"""Actual direct-child reap + fixed shared marker, independent synthetic signer."""
from dataclasses import replace
from pathlib import Path
import multiprocessing as mp
import os
import sqlite3
import sys
import tempfile
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_active_version_reader import ActiveReadPin
from scripts.lantmateriet_durable_reader_fence import DurableReaderFence, provision_reader_journal
from scripts.lantmateriet_pinned_activation import ActivationRejected, Predecessor, _hash, _canonical, _json
from scripts.lantmateriet_reader_orphan_resolution import (
    ExitWitness, OrphanIntent, marker_sha256, resolution_bytes,
)
from scripts.lantmateriet_signed_activation import provision, request_bytes
from scripts.lantmateriet_version_retention_plan import Census, Delivery
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare, SCOPE, CODE
from tests.test_lantmateriet_signed_activation import ID, NOW, key, pub, request, invoke
from tests.test_lantmateriet_activation_resolution import resolution_pub
from tests.test_lantmateriet_durable_reader_fence import REG, ROLES


def orphan_key():
    return Ed25519PrivateKey.from_private_bytes(b"\x03"*32)


def orphan_pub():
    return orphan_key().public_key().public_bytes_raw()


def open_fixture(store,census,reader,ledger,clock=lambda:NOW,resolver=None):
    return DurableReaderFence(store,census,reader_path=reader,registry_id=REG,path=ledger,
                    ledger_id=ID,trusted_key=pub(),clock=clock,grace_seconds=10,
                    orphan_resolution_key=resolver)


def supervised_child(store,census,reader,ledger,marker,when):
    f = open_fixture(store,census,reader,ledger,resolver=orphan_pub())
    def mark_and_exit(code):
        revision,session,held,active = f._journal.inspect()
        owner,raw = active[revision]
        if held or owner!=session:
            os._exit(79)
        digest = marker_sha256(_hash(f._journal.binding),owner,revision,_hash(raw))
        marker[:] = bytes.fromhex(digest)
        os._exit(code)
    if when == "before":
        store.override = lambda *_: mark_and_exit(81)
    with f.read(census.active):
        mark_and_exit(82)


@unittest.skipUnless(sys.platform=="linux","local Linux fixture")
class OrphanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.reader = Path(tmp.name)/"readers.sqlite"
        self.ledger = Path(tmp.name)/"activation.sqlite"
        self.store = VersionStore()
        provision(self.ledger,ledger_id=ID,trusted_key=pub(),resolution_key=resolution_pub())
        a = prepare(self.store,"v1")
        result = invoke(self.store,request(a),self.ledger)
        self.pin = ActiveReadPin(a,result["pointer_sha256"],result["committed_etag"])
        self.old = prepare(self.store,"v0")
        self.census = Census(SCOPE,CODE,1,NOW,self.pin,(Delivery(self.old,NOW-1000),Delivery(a)),
                             (),ROLES,True,True)
        provision_reader_journal(self.reader,self.census,registry_id=REG,ledger_id=ID,
                                 trusted_key=pub(),orphan_resolution_key=orphan_pub())
        self.now = NOW

    def open(self,resolver=None):
        f = open_fixture(self.store,self.census,self.reader,self.ledger,lambda:self.now,resolver)
        self.addCleanup(f.close)
        return f

    def events(self):
        with sqlite3.connect(self.reader) as db:
            return db.execute("SELECT seq,session,kind,token,payload FROM event ORDER BY seq").fetchall()

    def supervise(self,when="before"):
        checkpoint = self.open(orphan_pub())
        rev,_,held,_ = checkpoint._journal.inspect()
        binding = _hash(checkpoint._journal.binding)
        self.assertFalse(held)
        checkpoint.close()
        ctx = mp.get_context("spawn")
        marker = ctx.RawArray("B",32)
        child = ctx.Process(target=supervised_child,
                       args=(self.store,self.census,self.reader,self.ledger,marker,when))
        child.start()
        child.join(10)
        try:
            self.assertFalse(child.is_alive())
            self.assertEqual(child.exitcode,81 if when=="before" else 82)
            code = child.exitcode
            digest = bytes(marker).hex()
        finally:
            if child.is_alive():
                child.kill()
                child.join(5)
            child.close()
        f = self.open(orphan_pub())
        revision,session,held,active = f._journal.inspect()
        self.assertFalse(held)
        self.assertEqual((revision,session),(rev+3,rev+3))
        token = rev+2
        owner,raw = active[token]
        self.assertEqual(digest,marker_sha256(binding,owner,token,_hash(raw)))
        witness = ExitWitness(binding,rev,owner,token,_hash(raw),digest,code,True)
        intent = OrphanIntent(witness,session,revision,"9"*32,NOW-1,NOW+30)
        return f,intent

    def sign(self,intent):
        return orphan_key().sign(resolution_bytes(intent))

    def rotate(self,f,pin,name,nonce):
        a = prepare(self.store,name,Predecessor(pin.approval.activation.delivery_id,
                                                 pin.pointer_sha256,pin.pointer_etag))
        f.stage(Delivery(a))
        r = request(a,nonce*32)
        return f.rotate(r,key().sign(request_bytes(self.store,r)))

    def test_confirmed_direct_child_reap_then_independent_ack_and_two_rotations(self):
        f,intent = self.supervise()
        original = self.events()
        original_plan = f.plan()
        receipt = f.resolve_local_orphan(intent,self.sign(intent))
        self.assertTrue(receipt.local_reader_released)
        self.assertFalse(receipt.deletion_authorized)
        self.assertFalse(receipt.production_authorized)
        self.assertEqual(self.events()[:-1],original)
        self.assertEqual(self.events()[-1][2],"ORPHAN_ACK")
        self.now += 1
        self.assertEqual(f.recheck(original_plan).status,"HOLD")
        p2 = self.rotate(f,self.pin,"v2","2")
        self.rotate(f,p2,"v3","3")
        self.now += 20
        self.assertIn(self.pin.approval.package,f.plan().candidates)
        self.assertIn(p2.approval.package,f.plan().retained_packages)
        self.assertFalse(f.plan().deletion_authorized)

    def test_after_body_reap_ack_validates_on_reopen_and_replay_denied(self):
        f,intent = self.supervise("after")
        sig = self.sign(intent)
        f.resolve_local_orphan(intent,sig)
        with self.assertRaises(ActivationRejected):
            f.resolve_local_orphan(intent,sig)
        f.close()
        g = self.open(orphan_pub())
        self.assertEqual(g.plan().status,"CANDIDATE_ONLY")
        with self.assertRaises(ActivationRejected):
            g.resolve_local_orphan(intent,sig)

    def test_wrong_signer_invalid_witness_and_expiry_do_not_release(self):
        f,intent = self.supervise()
        before = self.events()
        with self.assertRaises(ActivationRejected):
            f.resolve_local_orphan(intent,key().sign(resolution_bytes(intent)))
        for change in ({"confirmed_reap":False},{"exit_code":0},{"marker_sha256":"0"*64},
                       {"owner_session":intent.witness.owner_session-1}):
            bad = replace(intent,witness=replace(intent.witness,**change))
            with self.assertRaises(ActivationRejected):
                resolution_bytes(bad)
        self.now += 31
        with self.assertRaises(ActivationRejected):
            f.resolve_local_orphan(intent,self.sign(intent))
        self.assertEqual(self.events(),before)

    def test_changed_revision_denies_even_correct_signature(self):
        f,intent = self.supervise()
        with f.read(self.pin):
            pass
        before = self.events()
        with self.assertRaises(ActivationRejected):
            f.resolve_local_orphan(intent,self.sign(intent))
        self.assertEqual(self.events(),before)

    def test_wrong_registry_or_exact_reservation_denied(self):
        f,intent = self.supervise()
        for change in ({"registry_sha256":"0"*64},{"reservation_sha256":"0"*64}):
            w = replace(intent.witness,**change)
            w = replace(w,marker_sha256=marker_sha256(w.registry_sha256,w.owner_session,
                                                         w.token,w.reservation_sha256))
            bad = replace(intent,witness=w)
            with self.assertRaises(ActivationRejected):
                f.resolve_local_orphan(bad,self.sign(bad))
        self.assertNotIn("ORPHAN_ACK",[r[2] for r in self.events()])

    def test_other_orphan_of_same_package_remains_protected(self):
        f,_ = self.supervise()
        f.close()
        g,intent = self.supervise()
        g.resolve_local_orphan(intent,self.sign(intent))
        p2 = self.rotate(g,self.pin,"v2","2")
        self.rotate(g,p2,"v3","3")
        self.now+=20
        self.assertIn(self.pin.approval.package,g.plan().retained_packages)
        self.assertNotIn(self.pin.approval.package,g.plan().candidates)

    def test_legacy_or_wrong_authority_never_implicitly_upgraded(self):
        with self.assertRaises(ActivationRejected):
            self.open()
        with self.assertRaises(ActivationRejected):
            self.open(resolution_pub())
        legacy = self.reader.with_name("legacy.sqlite")
        provision_reader_journal(legacy,self.census,registry_id=REG,ledger_id=ID,trusted_key=pub())
        with self.assertRaises(ActivationRejected):
            open_fixture(self.store,self.census,legacy,self.ledger,resolver=orphan_pub())
        with self.assertRaises(ActivationRejected):
            provision_reader_journal(self.reader.with_name("bad.sqlite"),self.census,
                registry_id=REG,ledger_id=ID,trusted_key=pub(),orphan_resolution_key=pub())

    def test_duplicate_nonce_across_two_distinct_orphans_is_denied(self):
        f,intent = self.supervise()
        f.resolve_local_orphan(intent,self.sign(intent))
        f.close()
        g,second = self.supervise()
        self.assertNotEqual(second.witness.token,intent.witness.token)
        with self.assertRaises(ActivationRejected):
            g.resolve_local_orphan(second,self.sign(second))
        self.assertEqual([r[2] for r in self.events()].count("ORPHAN_ACK"),1)
        self.assertEqual(g.plan().status,"HOLD")

    def test_uncertain_ack_append_keeps_old_reservation_and_holds(self):
        from unittest.mock import patch
        f,intent = self.supervise()
        append = f._journal.append
        def fail(kind,*args,**kwargs):
            if kind=="ORPHAN_ACK":
                raise sqlite3.OperationalError("fixture ACK failure")
            return append(kind,*args,**kwargs)
        with patch.object(f._journal,"append",side_effect=fail):
            with self.assertRaises(sqlite3.OperationalError):
                f.resolve_local_orphan(intent,self.sign(intent))
        self.assertNotIn("ORPHAN_ACK",[r[2] for r in self.events()])
        f.close()
        self.assertEqual(self.open(orphan_pub()).plan().status,"HOLD")

    def test_tampered_persisted_ack_denied_after_reopen(self):
        f,intent = self.supervise()
        f.resolve_local_orphan(intent,self.sign(intent))
        f.close()
        with sqlite3.connect(self.reader) as db:
            seq,_,_,_,raw = self.events()[-1]
            envelope = _json(raw)
            envelope["signature"]="0"*128
            db.execute("UPDATE event SET payload=? WHERE seq=?",(_canonical(envelope),seq))
        with self.assertRaises(ActivationRejected):
            self.open(orphan_pub())

    def test_reject_live_session_even_with_fabricated_signed_claim(self):
        checkpoint = self.open(orphan_pub())
        checkpoint.close()
        f = self.open(orphan_pub())
        with f.read(self.pin):
            rev,session,_,rows = f._journal.inspect()
            w = ExitWitness(_hash(f._journal.binding),session-1,session,rev,_hash(rows[rev][1]),
                marker_sha256(_hash(f._journal.binding),session,rev,_hash(rows[rev][1])),81,True)
            bad = OrphanIntent(w,rev+1,rev+1,"8"*32,NOW-1,NOW+30)
            # Even a synthetic signed claim cannot reference the current session.
            with self.assertRaises(ActivationRejected):
                f.resolve_local_orphan(bad,self.sign(bad))
        self.assertNotIn("ORPHAN_ACK",[r[2] for r in self.events()])


if __name__=="__main__":
    unittest.main()
