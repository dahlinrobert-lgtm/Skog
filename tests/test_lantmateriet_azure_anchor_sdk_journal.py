"""Actual offline SDK chain, retained local witnesses and real process deaths."""
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import ExitStack
from urllib.parse import urlsplit, parse_qsl

from azure.storage.blob import ContainerClient
from scripts.lantmateriet_pinned_activation import ActivationRejected
from scripts.lantmateriet_azure_anchor_sdk_wire import CONTROL, EVIDENCE, CONTROL_NAME, WireHold
from scripts.lantmateriet_azure_anchor_sdk_journal import (
    SdkJournal, SdkFixtureSession, ReadGate, INTENT, OUTCOME, provision, signed_request,
)
from tests.test_lantmateriet_azure_anchor_sdk_wire import AnchorWire, OLD, OTHER, STAMP

LEDGER="1"*64
ANCHOR="2"*64
TARGET=b'{"generation":1,"head":"next","writer":"b"}'


def request(nonce="a"*32, *, ledger=LEDGER, previous=b"old", target=TARGET):
    return signed_request(ledger,nonce,previous,target,'"old"',OLD)


class ChainWire(AnchorWire):
    def __init__(self, *, fault_at=0, fault=None, crash_at=0, trace=None):
        super().__init__()
        self.etags={(CONTROL_NAME,OLD):'"old"'}
        self.fault_at,self.kind=fault_at,fault
        self.crash_at,self.trace=crash_at,trace
        self.steps=[]

    def send(self,r,**kwargs):
        self.steps.append((r.method,r.url))
        n=len(self.steps)
        fault=self.kind if n==self.fault_at else None
        if self.trace:
            with open(self.trace,"a") as f:
                f.write(r.method+"\n")
                f.flush()
                os.fsync(f.fileno())
        if r.method=="PUT":
            self.fault=fault
            if fault=="race":
                self.objects[CONTROL_NAME]=(b"winner",'"winner"',OTHER)
            try:
                result=super().send(r,**kwargs)
            finally:
                for name,(_,etag,version) in self.objects.items():
                    self.etags[name,version]=etag
        else:
            assert isinstance(self.gate,ReadGate)
            pairs=[(str(k),str(v)) for k,v in r.headers.items()]
            url=r.url if fault!="latest" else r.url.split("?")[0]
            self.gate.before_dispatch(r.method,url,pairs)
            p=self.gate.pin
            vid=dict(parse_qsl(urlsplit(r.url).query))["versionid"]
            body=self.versions.get((p.name,vid))
            if fault=="missing" or body is None:
                self.gate.accept_response(404,[],b"")
                raise AssertionError("unreachable")
            etag=self.etags[p.name,vid]
            if fault=="wrong-bytes":
                body=b"x"*len(body)
            headers={"ETag":etag,"x-ms-version-id":vid,"Last-Modified":STAMP,
                     "Content-Length":str(len(body)),"Content-Range":f"bytes 0-{len(body)-1}/{len(body)}",
                     "x-ms-blob-type":"BlockBlob","Content-Type":"application/octet-stream"}
            if fault=="wrong-version":
                headers["x-ms-version-id"]="2026-12-20T10:00:59.0000000Z"
            if fault=="wrong-etag":
                headers["ETag"]='"wrong"'
            if fault=="short":
                body=body[:-1]
            self.gate.accept_response(206,list(headers.items()),body)
            if fault=="sdk-diverges":
                headers["x-ms-version-id"]="2026-12-20T10:00:59.0000000Z"
            result=self.response(r,206,raw=body,headers=headers)
        if n==self.crash_at:
            os._exit(79)
        return result


def fixture(stack,wire):
    for target in ("socket.getaddrinfo","socket.socket.connect","socket.socket.connect_ex",
                   "requests.sessions.Session.send"):
        stack.enter_context(patch(target,side_effect=AssertionError("real network forbidden")))
    clients=[]
    for url in (CONTROL,EVIDENCE,CONTROL,EVIDENCE):
        account,container=url.rsplit("/",1)
        c=ContainerClient(account,container,credential=None,transport=wire)
        stack.callback(c.close)
        clients.append(c)
    return SdkFixtureSession(*clients,lambda gate:setattr(wire,"gate",gate))


def crash(root,anchor,trace,at):
    j=SdkJournal(root,LEDGER,anchor,ANCHOR)
    with ExitStack() as stack:
        wire=ChainWire(crash_at=at,trace=trace)
        session=fixture(stack,wire)
        if at==0:
            session.bind_gate=lambda gate:os._exit(78)
        if at==-1:
            advance=j.anchor.advance
            def witness_gap(before,after):
                advance(before,after)
                os._exit(77)
            j.anchor.advance=witness_gap
        j.run(request(),session)
        if at==-2:
            os._exit(76)
    os._exit(99)


def backup(src,dst):
    with sqlite3.connect(src) as db, sqlite3.connect(dst) as target:
        db.backup(target)


@unittest.skipUnless(sys.platform=="linux","local SQLite/flock fixture")
class SdkJournalTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"journal"
        self.anchor=Path(tmp.name)/"witness.sqlite"
        self.db=self.root/"supervisor.sqlite"
        self.trace=Path(tmp.name)/"attempts.txt"
        provision(self.root,LEDGER,self.anchor,ANCHOR)
        self.stack=ExitStack()
        self.addCleanup(self.stack.close)

    def open(self):
        j=SdkJournal(self.root,LEDGER,self.anchor,ANCHOR)
        self.addCleanup(j.close)
        return j

    def session(self,**kwargs):
        wire=ChainWire(**kwargs)
        return wire,fixture(self.stack,wire)

    def counts(self):
        with sqlite3.connect(self.db) as db, sqlite3.connect(self.anchor) as a:
            return (db.execute("SELECT COUNT(*) FROM event").fetchone()[0],
                    a.execute("SELECT COUNT(*) FROM anchor").fetchone()[0])

    def denied(self,state):
        wire,s=self.session()
        j=self.open()
        self.assertEqual(j.status().state,state)
        self.assertTrue(j.status().hold)
        self.assertFalse(j.status().release_authorized)
        for r in (request(),request("b"*32)):
            with self.assertRaises(ActivationRejected):
                j.run(r,s)
        self.assertEqual(wire.steps,[])
        j.close()

    def test_complete_exact_chain_and_restart(self):
        wire,s=self.session()
        j=self.open()
        result=j.run(request(),s)
        self.assertEqual(result.state,"READBACK_VERIFIED_KEEP_HOLD")
        self.assertTrue(result.hold)
        self.assertFalse(result.release_authorized)
        self.assertEqual([x[0] for x in wire.steps],["GET","PUT","GET","PUT","GET","PUT","GET"])
        self.assertEqual(wire.objects[CONTROL_NAME][0],TARGET)
        self.assertTrue(all("versionid=" in url for method,url in wire.steps if method=="GET"))
        self.assertEqual(self.counts(),(2,2))
        j.close()
        self.denied(result.state)

    def test_invalid_signature_no_admission(self):
        wire,s=self.session()
        j=self.open()
        with self.assertRaises(ActivationRejected):
            j.run(request()[:-1]+b"x",s)
        self.assertEqual(self.counts(),(0,0))
        self.assertEqual(wire.steps,[])

    def test_wrong_ledger_no_admission(self):
        wire,s=self.session()
        with self.assertRaises(ActivationRejected):
            self.open().run(request(ledger="3"*64),s)
        self.assertEqual(self.counts(),(0,0))
        self.assertEqual(wire.steps,[])

    def failure(self,at,fault):
        wire,s=self.session(fault_at=at,fault=fault)
        j=self.open()
        with self.assertRaises(WireHold):
            j.run(request(),s)
        self.assertEqual(len(wire.steps),at)
        self.assertEqual(self.counts(),(1,1))
        j.close()
        self.denied("PENDING_KEEP_HOLD")
        return wire

    def test_previous_missing(self): self.failure(1,"missing")
    def test_previous_wrong_bytes(self): self.failure(1,"wrong-bytes")
    def test_previous_latest_fallback_denied(self): self.failure(1,"latest")
    def test_intent_lost_ack(self):
        wire=self.failure(2,"lost")
        self.assertIn(INTENT,wire.objects)
        self.assertEqual(wire.objects[CONTROL_NAME][0],b"old")
    def test_intent_readback_wrong_version(self):
        wire=self.failure(3,"wrong-version")
        self.assertEqual(wire.objects[CONTROL_NAME][0],b"old")
    def test_control_stale_cas_conflict(self):
        wire=self.failure(4,"race")
        self.assertEqual(wire.objects[CONTROL_NAME][0],b"winner")
        self.assertNotIn(OUTCOME,wire.objects)
    def test_control_lost_ack(self):
        wire=self.failure(4,"lost")
        self.assertEqual(wire.objects[CONTROL_NAME][0],TARGET)
        self.assertNotIn(OUTCOME,wire.objects)
    def test_control_late_commit(self):
        wire=self.failure(4,"late")
        self.assertEqual(wire.objects[CONTROL_NAME][0],b"old")
        wire.deliver_late()
        self.assertEqual(wire.objects[CONTROL_NAME][0],TARGET)
        self.assertNotIn(OUTCOME,wire.objects)
    def test_control_readback_wrong_version(self): self.failure(5,"wrong-version")
    def test_control_readback_same_size_wrong_bytes(self): self.failure(5,"wrong-bytes")
    def test_control_readback_wrong_etag(self): self.failure(5,"wrong-etag")
    def test_control_readback_short(self): self.failure(5,"short")
    def test_control_sdk_readback_diverges(self): self.failure(5,"sdk-diverges")
    def test_outcome_lost_ack(self):
        wire=self.failure(6,"lost")
        self.assertIn(OUTCOME,wire.objects)
    def test_outcome_readback_missing(self): self.failure(7,"missing")

    def test_competing_open_denied(self):
        j=self.open()
        with self.assertRaises((BlockingIOError,ActivationRejected)):
            SdkJournal(self.root,LEDGER,self.anchor,ANCHOR)
        j.close()

    def test_retained_witness_rejects_journal_rollback(self):
        saved=self.root.parent/"saved.sqlite"
        backup(self.db,saved)
        wire,s=self.session()
        j=self.open()
        j.run(request(),s)
        j.close()
        backup(saved,self.db)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_retained_journal_rejects_witness_rollback(self):
        saved=self.root.parent/"saved.sqlite"
        backup(self.anchor,saved)
        wire,s=self.session()
        j=self.open()
        j.run(request(),s)
        j.close()
        backup(saved,self.anchor)
        with self.assertRaises(ActivationRejected):
            self.open()

    def process_death(self,at):
        p=mp.get_context("spawn").Process(target=crash,args=(self.root,self.anchor,self.trace,at))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,78 if at==0 else 79)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        self.assertEqual(self.counts(),(1,1))
        self.assertEqual(len(self.trace.read_text().splitlines()) if self.trace.exists() else 0,at)
        self.denied("PENDING_KEEP_HOLD")

    def test_process_death_after_admission_witness_before_commit(self):
        self.crash_special(-1,77,(0,1),0)
        with self.assertRaises(ActivationRejected):
            self.open()

    def test_process_death_after_local_outcome_commit(self):
        self.crash_special(-2,76,(2,2),7)
        self.denied("READBACK_VERIFIED_KEEP_HOLD")

    def crash_special(self,at,code,counts,steps):
        p=mp.get_context("spawn").Process(target=crash,args=(self.root,self.anchor,self.trace,at))
        p.start()
        try:
            p.join(15)
            self.assertEqual(p.exitcode,code)
        finally:
            if p.is_alive():
                p.kill()
                p.join(5)
            p.close()
        self.assertEqual(self.counts(),counts)
        self.assertEqual(len(self.trace.read_text().splitlines()) if self.trace.exists() else 0,steps)

    def test_process_death_before_first_sdk_action(self): self.process_death(0)
    def test_process_death_after_intent_put(self): self.process_death(2)
    def test_process_death_after_control_put(self): self.process_death(4)
    def test_process_death_after_outcome_readback(self): self.process_death(7)


if __name__=="__main__":
    unittest.main()
