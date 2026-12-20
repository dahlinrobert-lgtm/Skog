"""Retained ARM census fixture checkpoint tests; no real Azure operations."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import fcntl
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import lantmateriet_azure_anchor_census_retained as retained
from scripts import lantmateriet_azure_anchor_census_owner as owner
from scripts.lantmateriet_azure_anchor_census_plan import Rejected
from scripts.lantmateriet_azure_anchor_census_tls import TLSReply
from scripts.lantmateriet_azure_anchor_census_wire import WireReply
from tests import test_lantmateriet_azure_anchor_census_owner as fixtures


class RetainedTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name).resolve()
        self.local=root/"local"
        self.other=root/"retained"
        self.local.mkdir()
        self.other.mkdir()

    def inputs(self,nonce="a"*32,challenge="b"*32):
        now=int(time.time())
        s=fixtures.scope(not_before=now-1,expires=now+50,nonce=nonce)
        d=fixtures.tls_sign(s)
        e=owner.Expectation(fixtures.REV,owner.fixture_manifest_sha256(),challenge)
        p=fixtures.proof(s,d,e)
        replies=[TLSReply(WireReply(fixtures.expected(s,i),
                    fixtures.response(json.dumps(fixtures.body(s,i)).encode()))) for i in range(8)]
        replies[0]=TLSReply(replace(replies[0].wire,response=b"HTTP/1.1 403 Forbidden\r\n\r\n"))
        return s,d,e,p,replies

    def execute(self,head=retained.EMPTY_FIXTURE_HEAD,*,inputs=None,local=None,other=None):
        s,d,e,p,replies=inputs or self.inputs()
        return retained.execute_retained_owner_fixture(s,d,e,p,local or self.local,
                   other or self.other,head,replies)

    def contents(self,path):
        return {p.name:p.read_bytes() for p in path.iterdir()}

    def denied(self,head,**kwargs):
        with patch.object(owner,"execute_owner_fixture") as dispatch:
            with self.assertRaises(Rejected):
                self.execute(head,**kwargs)
            dispatch.assert_not_called()

    def test_exact_successor_and_reopen(self):
        original=owner.execute_owner_fixture
        def dispatch(*args):
            self.assertEqual(len(self.contents(self.other)),2)
            self.assertFalse(list(self.local.iterdir()))
            return original(*args)
        with patch.object(owner,"execute_owner_fixture",side_effect=dispatch):
            r=self.execute()
        self.assertEqual(r["fixture_attempts_started"],1)
        self.assertEqual(r["decision"],"HOLD")
        self.assertTrue(r["retained_fixture_checkpoint_matched"])
        self.assertFalse(r["authoritative_reservation_verified"])
        self.assertFalse(r["independent_retention_verified"])
        self.assertEqual(r["actual_azure_attempts"],0)
        self.assertEqual(self.contents(self.local),self.contents(self.other))
        self.assertEqual(len(self.contents(self.local)),2)
        head=r["retained_fixture_head_sha256"]
        self.assertNotEqual(head,retained.EMPTY_FIXTURE_HEAD)
        r2=self.execute(head,inputs=self.inputs("c"*32,"d"*32))
        self.assertNotEqual(head,r2["retained_fixture_head_sha256"])
        self.assertEqual(len(self.contents(self.local)),4)
        self.assertEqual(self.contents(self.local),self.contents(self.other))

    def test_local_rollback_detected(self):
        head=self.execute()["retained_fixture_head_sha256"]
        for p in self.local.iterdir():
            p.unlink()
        self.denied(head,inputs=self.inputs("c"*32,"d"*32))
        self.assertEqual(len(self.contents(self.other)),2)
        self.assertFalse(list(self.local.iterdir()))

    def test_retained_rollback_detected(self):
        head=self.execute()["retained_fixture_head_sha256"]
        for p in self.other.iterdir():
            p.unlink()
        self.denied(head,inputs=self.inputs("c"*32,"d"*32))
        self.assertEqual(len(self.contents(self.local)),2)

    def test_coordinated_rollback_detected_with_external_head(self):
        head=self.execute()["retained_fixture_head_sha256"]
        # Equal-but-modified inventories cannot replace the expected head.
        for path in (self.local,self.other):
            for p in path.iterdir():
                p.write_bytes(b"f"*64)
        self.denied(head,inputs=self.inputs("c"*32,"d"*32))
        for path in (self.local,self.other):
            for p in path.iterdir():
                p.unlink()
        self.denied(head,inputs=self.inputs("c"*32,"d"*32))
        self.assertFalse(list(self.local.iterdir()))
        self.assertFalse(list(self.other.iterdir()))

    def test_stale_head_and_replay_rejected_before_mutation(self):
        head=self.execute()["retained_fixture_head_sha256"]
        prior=self.contents(self.other)
        self.denied(retained.EMPTY_FIXTURE_HEAD,inputs=self.inputs("c"*32,"d"*32))
        self.denied(head,inputs=self.inputs("c"*32,"b"*32))
        self.denied(head,inputs=self.inputs("a"*32,"d"*32))
        self.assertEqual(self.contents(self.other),prior)
        self.assertEqual(self.contents(self.local),prior)

    def test_retained_ahead_after_simulated_interruption(self):
        with patch.object(owner,"execute_owner_fixture",side_effect=RuntimeError("simulated interruption")):
            with self.assertRaises(Rejected):
                self.execute()
        self.assertEqual(len(self.contents(self.other)),2)
        self.assertFalse(list(self.local.iterdir()))
        self.denied(retained.EMPTY_FIXTURE_HEAD,inputs=self.inputs("c"*32,"d"*32))

    def test_invalid_marker_and_root_alias_rejected(self):
        self.denied(retained.EMPTY_FIXTURE_HEAD,other=self.local)
        nested=self.local/"nested"
        nested.mkdir()
        self.denied(retained.EMPTY_FIXTURE_HEAD,other=nested)
        nested.rmdir()
        bad=self.other/("b"*32+".challenge-hold")
        bad.write_bytes(b"")
        self.denied(retained.EMPTY_FIXTURE_HEAD)
        bad.unlink()
        target=self.local/("a"*32+".hold")
        target.write_bytes(b"0"*64)
        bad.symlink_to(target)
        self.denied(retained.EMPTY_FIXTURE_HEAD)

    def test_invalid_owner_proof_and_partial_retained_write(self):
        s,d,e,p,replies=self.inputs()
        self.denied(retained.EMPTY_FIXTURE_HEAD,inputs=(s,d,e,replace(p,owner_signature=b"x"*64),replies))
        self.assertFalse(list(self.other.iterdir()))
        original=retained._reserve_marker
        def fail_second(path,name,raw):
            if name.endswith(".challenge-hold"):
                original(path,name,raw)
            else:
                raise Rejected("simulated second write failure")
        with patch.object(retained,"_reserve_marker",side_effect=fail_second), patch.object(owner,"execute_owner_fixture") as dispatch:
            with self.assertRaises(Rejected):
                self.execute()
            dispatch.assert_not_called()
        self.assertEqual(len(self.contents(self.other)),1)
        self.denied(retained.EMPTY_FIXTURE_HEAD)

    def test_bounded_inventory_without_append_at_capacity(self):
        for i in range(retained.MAX_MARKERS):
            for path in (self.local,self.other):
                (path/(f"{i:032x}.hold")).write_bytes(b"0"*64)
        head=retained._head(self.contents(self.local))
        self.denied(head)
        self.assertEqual(len(self.contents(self.other)),retained.MAX_MARKERS)

    def test_concurrent_checkpoint_admission_and_lock_contention(self):
        fd=os.open(self.other,os.O_RDONLY|os.O_DIRECTORY)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.denied(retained.EMPTY_FIXTURE_HEAD)
        finally:
            os.close(fd)
        args=[self.inputs(),self.inputs("c"*32,"d"*32)]
        def attempt(inp):
            try:
                return self.execute(inputs=inp)
            except Rejected:
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(attempt,args))
        self.assertEqual(sum(r is not None for r in result),1)
        self.assertEqual(self.contents(self.local),self.contents(self.other))
        self.assertEqual(len(self.contents(self.local)),2)


if __name__=="__main__":
    unittest.main()
