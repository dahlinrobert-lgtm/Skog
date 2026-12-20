"""Actual offline SDK + retained provider policy composition and crash gaps."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from contextlib import ExitStack

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_remote_head_anchor import _own
from scripts.lantmateriet_azure_anchor_sdk_generation import GenerationSdkJournal,provision,bundle,state_body
from scripts.lantmateriet_azure_anchor_sdk_wire import CONTROL_NAME,WireHold
from tests.test_lantmateriet_azure_anchor_sdk_journal import ChainWire,fixture,backup
from tests.test_lantmateriet_azure_anchor_sdk_wire import OLD as OLD_VERSION
from tests.test_lantmateriet_remote_anchor_provider_witness import fresh,service
from tests.test_lantmateriet_remote_anchor_writer_rotation import OLD,NEW,FENCER,NOW,make

LEDGER="3"*64
ANCHOR="4"*64


def plan(p,op="CAS",*,ledger=LEDGER,actor=None,signer=None,nonce="a"*32,change=None,**extra):
    actor=actor or (OLD if op=="CAS" else FENCER)
    raw=make(p,op,nonce,signer=signer or actor,**extra)
    with p._transaction() as db:
        prefix,_,scanned=p._history(db)
        state=scanned[0]
    before=state_body(state)
    # Construct expected transition data; existing provider validates all of it.
    after=dict(before,event_count=before["event_count"]+1)
    if op=="CAS":
        after["head"]=_json(raw)["body"]["after"]
    else:
        after["generation"]+=1
        after["writer"]=_hash(bytes.fromhex(_json(raw)["body"]["next_writer"]))
    fields={"prefix":list(prefix),"before":before,"after":after,"etag":'"old"',
            "version":OLD_VERSION,"observed":NOW}
    if change:
        change(fields)
    return bundle(ledger,p.scope,raw,actor,**fields)


def wire_for(p,**kwargs):
    w=ChainWire(**kwargs)
    raw=_canonical(state_body(p.status()))
    w.objects[CONTROL_NAME]=(raw,'"old"',OLD_VERSION)
    w.versions[CONTROL_NAME,OLD_VERSION]=raw
    return w


def crash(base,root,anchor,trace,where):
    p=service(base)
    j=GenerationSdkJournal(root,LEDGER,anchor,ANCHOR,p)
    request=plan(p)
    with ExitStack() as stack:
        wire=wire_for(p,trace=trace,crash_at=4 if where=="control" else 0)
        session=fixture(stack,wire)
        if where=="after-provider-witness":
            advance=p._advance_witness
            def stop(*args):
                advance(*args)
                os._exit(82)
            p._advance_witness=stop
        if where=="after-provider-commit":
            append=j._append
            def stop(db,seq,body):
                if seq==2:
                    os._exit(83)
                append(db,seq,body)
            j._append=stop
        j.run(request,session)
    os._exit(99)


@unittest.skipUnless(sys.platform=="linux","local SQLite/flock fixture")
class GenerationSdkTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        fresh(self.base)
        self.p=service(self.base)
        self.root=self.base/"journal"
        self.anchor=self.base/"journal-witness"
        self.trace=self.base/"wire-trace"
        provision(self.root,LEDGER,self.anchor,ANCHOR,self.p)
        self.stack=ExitStack()
        self.addCleanup(self.stack.close)

    def journal(self,p=None):
        j=GenerationSdkJournal(self.root,LEDGER,self.anchor,ANCHOR,p or self.p)
        self.addCleanup(j.close)
        return j

    def session(self,**kwargs):
        w=wire_for(self.p,**kwargs)
        return w,fixture(self.stack,w)

    def counts(self):
        paths=(self.root/"supervisor.sqlite",self.anchor,self.base/"provider",self.base/"witness")
        with ExitStack() as stack:
            dbs=[stack.enter_context(sqlite3.connect(p)) for p in paths]
            return tuple(db.execute("SELECT COUNT(*) FROM "+table).fetchone()[0]
                         for db,table in zip(dbs,("event","anchor","event","anchor")))

    def deny(self,request):
        w,s=self.session()
        j=self.journal()
        before=self.counts()
        with self.assertRaises(ActivationRejected):
            j.run(request,s)
        self.assertEqual(w.steps,[])
        self.assertEqual(self.counts(),before)
        j.close()

    def complete(self,request):
        w,s=self.session()
        j=self.journal()
        result=j.run(request,s)
        self.assertEqual(result.state,"READBACK_VERIFIED_KEEP_HOLD")
        self.assertTrue(result.hold)
        self.assertFalse(result.release_authorized)
        self.assertEqual(len(w.steps),7)
        self.assertEqual(w.objects[CONTROL_NAME][0],_canonical(state_body(self.p.status())))
        j.close()
        return w

    def test_exact_cas_and_restart(self):
        req=plan(self.p)
        self.complete(req)
        self.assertEqual(self.counts(),(2,2,1,1))
        self.assertEqual(self.p.status().head[0],1)
        self.deny(req)

    def test_exact_rotation_and_restart(self):
        req=plan(self.p,"ROTATE")
        self.complete(req)
        self.assertEqual(self.p.status().generation,2)
        self.assertEqual(self.p.status().writer_key,_own(NEW))
        self.assertEqual(self.p.status().head[0],0)
        self.deny(req)

    def test_new_writer_after_prior_rotation(self):
        self.p.dispatch(make(self.p,"ROTATE","b"*32))
        self.complete(plan(self.p,actor=NEW))
        self.assertEqual(self.counts(),(2,2,2,2))

    def test_old_writer_fresh_current_generation_denied(self):
        self.p.dispatch(make(self.p,"ROTATE","b"*32))
        self.deny(plan(self.p,actor=OLD))

    def test_stale_prefix_after_rotation_denied(self):
        req=plan(self.p)
        self.p.dispatch(make(self.p,"ROTATE","b"*32))
        self.deny(req)

    def test_wrong_actor_denied(self):
        self.deny(plan(self.p,actor=FENCER,signer=OLD))

    def test_wrong_possession_denied(self):
        self.deny(plan(self.p,"ROTATE",proof_signer=OLD))

    def test_wrong_signed_before_state_denied(self):
        self.deny(plan(self.p,change=lambda f:f["before"].update(writer="a"*64)))

    def test_wrong_signed_after_state_denied(self):
        self.deny(plan(self.p,change=lambda f:f["after"].update(head=[1,"f"*64])))

    def test_wrong_prefix_digest_denied(self):
        self.deny(plan(self.p,change=lambda f:f["prefix"].__setitem__(1,"f"*64)))

    def test_expired_provider_request_denied(self):
        self.deny(plan(self.p,issued=NOW-30,expires=NOW))

    def test_wrong_observation_denied(self):
        self.deny(plan(self.p,change=lambda f:f.update(observed=NOW+1)))

    def test_provider_rotation_between_admission_and_dispatch_denied(self):
        req=plan(self.p)
        rotation=make(self.p,"ROTATE","b"*32)
        w,s=self.session()
        j=self.journal()
        append=j._append
        def interleave(db,seq,body):
            append(db,seq,body)
            if seq==1:
                self.p.dispatch(rotation)
        j._append=interleave
        with self.assertRaises(ActivationRejected):
            j.run(req,s)
        self.assertEqual(w.steps,[])
        self.assertEqual(self.counts(),(1,1,1,1))
        j.close()
        self.deny(req)

    def test_clock_change_after_intent_blocks_control_put(self):
        req=plan(self.p)
        wire,s=self.session()
        bind=s.bind_gate
        def advance(gate):
            if len(wire.steps)==2:
                self.p.clock=lambda:NOW+30
            bind(gate)
        s.bind_gate=advance
        j=self.journal()
        with self.assertRaises(ActivationRejected):
            j.run(req,s)
        self.assertEqual(len(wire.steps),3)
        self.assertEqual(self.counts(),(1,1,0,0))
        j.close()

    def test_provider_lock_held_at_control_put(self):
        req=plan(self.p)
        w,s=self.session()
        bind=s.bind_gate
        locked=[]
        def check(gate):
            if getattr(getattr(gate,"spec",None),"name",None)==CONTROL_NAME:
                with sqlite3.connect(self.base/"provider",timeout=0) as db:
                    with self.assertRaises(sqlite3.OperationalError):
                        db.execute("BEGIN IMMEDIATE")
                    locked.append(True)
            bind(gate)
        s.bind_gate=check
        self.journal().run(req,s)
        self.assertEqual(locked,[True])

    def failure(self,at,fault):
        req=plan(self.p)
        w,s=self.session(fault_at=at,fault=fault)
        j=self.journal()
        with self.assertRaises(WireHold):
            j.run(req,s)
        self.assertEqual(len(w.steps),at)
        self.assertEqual(self.counts(),(1,1,0,0))
        j.close()
        self.deny(req)
        return w

    def test_wrong_previous_bytes_no_put(self): self.failure(1,"wrong-bytes")
    def test_control_cas_conflict_rolls_back_provider(self): self.failure(4,"race")
    def test_control_lost_ack_rolls_back_provider(self):
        w=self.failure(4,"lost")
        self.assertEqual(_json(w.objects[CONTROL_NAME][0])["head"][0],1)
        self.assertEqual(self.p.status().head[0],0)
    def test_control_readback_mismatch_rolls_back_provider(self): self.failure(5,"wrong-version")
    def test_outcome_lost_ack_rolls_back_provider(self): self.failure(6,"lost")

    def test_provider_pair_restore_detected_by_completed_journal(self):
        for name in ("provider","witness"):
            backup(self.base/name,self.base/("old-"+name))
        self.complete(plan(self.p))
        for name in ("provider","witness"):
            backup(self.base/("old-"+name),self.base/name)
        with self.assertRaises(ActivationRejected):
            self.journal(service(self.base))

    def test_admitted_prefix_retained_after_later_rotation(self):
        self.complete(plan(self.p))
        self.p.dispatch(make(self.p,"ROTATE","b"*32))
        j=self.journal()
        self.assertEqual(j.status().state,"READBACK_VERIFIED_KEEP_HOLD")

    def process_death(self,where,code,counts):
        proc=mp.get_context("spawn").Process(target=crash,args=(self.base,self.root,self.anchor,self.trace,where))
        proc.start()
        try:
            proc.join(20)
            self.assertEqual(proc.exitcode,code)
        finally:
            if proc.is_alive():
                proc.kill()
                proc.join(5)
            proc.close()
        self.assertEqual(self.counts(),counts)

    def test_actual_death_after_control_put(self):
        self.process_death("control",79,(1,1,0,0))
        self.assertEqual(len(self.trace.read_text().splitlines()),4)
        self.deny(plan(self.p))

    def test_actual_death_provider_witness_ahead(self):
        self.process_death("after-provider-witness",82,(1,1,0,1))
        self.assertEqual(len(self.trace.read_text().splitlines()),7)
        with self.assertRaises(ActivationRejected):
            service(self.base)

    def test_actual_death_provider_committed_local_pending(self):
        self.process_death("after-provider-commit",83,(1,1,1,1))
        self.assertEqual(len(self.trace.read_text().splitlines()),7)
        self.deny(plan(self.p,nonce="c"*32))


if __name__=="__main__":
    unittest.main()
