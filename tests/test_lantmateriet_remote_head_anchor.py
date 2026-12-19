"""Authenticated bytes against a real local anchor, no network/SDK."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
from threading import Barrier
import unittest
from unittest.mock import patch
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts.lantmateriet_pinned_activation import ActivationRejected,_canonical,_hash,_json
from scripts.lantmateriet_reader_head_anchor import HeadAnchor,provision_anchor,witness_genesis
from scripts.lantmateriet_reader_head_witness import HeadWitness,provision_head,genesis
from scripts.lantmateriet_remote_head_anchor import (
    AnchorClient,SyntheticAnchorService,RESPONSE,MAX_FRAME,DEADLINE_NS,_frame,
)
from tests.test_lantmateriet_signed_activation import NOW

WRITER=Ed25519PrivateKey.from_private_bytes(b"\x05"*32)
SERVER=Ed25519PrivateKey.from_private_bytes(b"\x06"*32)
OTHER=Ed25519PrivateKey.from_private_bytes(b"\x07"*32)


def pub(key):
    return key.public_key().public_bytes_raw()


@unittest.skipUnless(sys.platform=="linux","local SQLite anchor fixture")
class RemoteAnchorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.binding=_canonical({"head_anchor_id":"e"*64,"registry_id":"d"*64})
        self.scope=_hash(self.binding)
        self.path=self.root/"anchor.sqlite"
        provision_anchor(self.path,self.binding)
        self.backend=HeadAnchor(self.path,self.binding)
        self.addCleanup(self.backend.close)
        self.now=NOW
        self.ns=100
        self.service=SyntheticAnchorService(self.backend,client_key=pub(WRITER),
                                           server_key=SERVER,clock=lambda:self.now)
        self.before=(0,witness_genesis(self.binding))
        self.after=(1,"a"*64)
        self.calls=[]
        self.client=self.make()

    def transport(self,raw):
        self.calls.append(raw)
        return self.service.dispatch(raw)

    def make(self,**kwargs):
        config=dict(scope=self.scope,client_key=WRITER,server_key=pub(SERVER),
                    transport=self.transport,clock=lambda:self.now,monotonic=lambda:self.ns)
        return AnchorClient(**dict(config,**kwargs))

    def current(self):
        with self.backend.transaction() as db:
            return self.backend.scan(db)

    def hold(self,client,before=None,after=None):
        with self.assertRaises(ActivationRejected):
            if after is None:
                client.verify(before or self.before)
            else:
                client.advance(before or self.before,after)
        self.assertTrue(client.held)

    def test_exact_signed_verify_and_cas_durable(self):
        self.client.verify(self.before)
        self.client.advance(self.before,self.after)
        self.client.verify(self.after)
        self.assertFalse(self.client.held)
        self.assertEqual(len(self.calls),3)
        self.backend.close()
        reopened=HeadAnchor(self.path,self.binding)
        try:
            reopened.verify(self.after)
        finally:
            reopened.close()

    def test_actual_concurrent_cas_one_winner(self):
        barrier=Barrier(2)
        def run(digest):
            def transport(raw):
                barrier.wait(timeout=3)
                return self.service.dispatch(raw)
            client=self.make(transport=transport)
            try:
                client.advance(self.before,(1,digest))
                return "APPLIED",digest
            except ActivationRejected:
                self.assertTrue(client.held)
                return "HOLD",digest
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(run,("a"*64,"b"*64)))
        self.assertCountEqual([state for state,_ in result],["APPLIED","HOLD"])
        winner=next(d for state,d in result if state=="APPLIED")
        self.assertEqual(self.current(),(1,winner))

    def test_drop_before_dispatch_holds_without_write_or_retry(self):
        def drop(raw):
            self.calls.append(raw)
            raise TimeoutError("before dispatch")
        client=self.make(transport=drop)
        self.hold(client,after=self.after)
        self.hold(client,after=self.after)
        self.assertEqual(self.current(),self.before)
        self.assertEqual(len(self.calls),1)

    def test_drop_after_commit_holds_without_retry(self):
        def drop(raw):
            self.transport(raw)
            raise TimeoutError("lost committed receipt")
        client=self.make(transport=drop)
        self.hold(client,after=self.after)
        self.assertEqual(self.current(),self.after)
        self.hold(client,after=self.after)
        self.hold(client,before=self.after)
        self.assertEqual(len(self.calls),1)

    def test_valid_old_signed_response_replayed_against_new_nonce(self):
        saved=[]
        def transport(raw):
            if not saved:
                saved.append(self.transport(raw))
            return saved[0]
        client=self.make(transport=transport)
        client.verify(self.before)
        self.hold(client)
        self.assertEqual(self.current(),self.before)

    def test_service_replay_rejected_after_commit(self):
        self.client.advance(self.before,self.after)
        with self.assertRaises(ActivationRejected):
            self.service.dispatch(self.calls[0])
        self.assertEqual(self.current(),self.after)

    def test_committed_cas_replay_after_service_restart_is_conflict(self):
        self.client.advance(self.before,self.after)
        frame=self.calls[0]
        self.backend.close()
        reopened=HeadAnchor(self.path,self.binding)
        self.addCleanup(reopened.close)
        restarted=SyntheticAnchorService(reopened,client_key=pub(WRITER),
                                         server_key=SERVER,clock=lambda:self.now)
        # Nonce memory is explicitly volatile. The durable predecessor check
        # still prevents a second applied write for an already committed CAS.
        receipt=_json(restarted.dispatch(frame))["body"]
        self.assertEqual(receipt["result"],"CONFLICT")
        reopened.verify(self.after)

    def test_repeated_client_nonce_rejected_before_dispatch(self):
        client=self.make(nonce=lambda:"1"*32)
        client.verify(self.before)
        self.hold(client)
        self.assertEqual(len(self.calls),1)

    def test_service_rejects_wrong_scope_key_and_audience(self):
        for config in ({"scope":"f"*64},{"client_key":OTHER},{"server_key":pub(OTHER)}):
            with self.subTest(config=list(config)):
                self.hold(self.make(**config),after=self.after)
        self.assertEqual(self.current(),self.before)
        self.assertEqual(self.service.nonces,set())

    def test_tampered_request_and_invalid_frame_rejected(self):
        def change(raw):
            body=_json(raw)
            body["body"]["after"]=[1,"b"*64]
            return self.service.dispatch(_canonical(body))
        self.hold(self.make(transport=change),after=self.after)
        for raw in (b"x"*(MAX_FRAME+1),b'{"body":{},"body":{},"signature":"x"}',
                    b"{}",bytearray(b"{}")):
            with self.assertRaises(ActivationRejected):
                self.service.dispatch(raw)
        self.assertEqual(self.current(),self.before)

    def test_malformed_or_wrong_signer_response_rejected(self):
        def bad_signature(raw):
            good=_json(self.transport(raw))
            return _frame(good["body"],OTHER,RESPONSE)
        for fn in (bad_signature,lambda _:b"x"*(MAX_FRAME+1),
                   lambda _:b'{"body":{},"body":{}}',lambda _:None):
            self.hold(self.make(transport=fn))
        self.assertEqual(self.current(),self.before)

    def test_authentic_but_nonmatching_receipts_rejected(self):
        changes={"scope":"f"*64,"issuer":"f"*64,"audience":"f"*64,
                 "nonce":"f"*32,"request_sha256":"f"*64,"state":[0,"f"*64],
                 "op":"CAS","result":"APPLIED","issued":NOW-1}
        for field,value in changes.items():
            with self.subTest(field=field):
                def change(raw):
                    body=_json(self.transport(raw))["body"]
                    body[field]=value
                    return _frame(body,SERVER,RESPONSE)
                self.hold(self.make(transport=change))
        self.assertEqual(self.current(),self.before)

    def test_expired_future_and_clock_rollback_requests(self):
        for delta in (-31,1):
            self.hold(self.make(clock=lambda:NOW+delta),after=self.after)
        self.client.verify(self.before)
        self.now-=1
        self.hold(self.client)
        # New caller with current lower time is still rejected by service watermark.
        self.hold(self.make(),after=self.after)
        self.assertEqual(self.current(),self.before)

    def test_deadline_and_wall_expiry_after_commit_never_success(self):
        def slow(raw):
            response=self.transport(raw)
            self.ns+=DEADLINE_NS
            return response
        self.hold(self.make(transport=slow),after=self.after)
        self.assertEqual(self.current(),self.after)
        def expired(raw):
            response=self.transport(raw)
            self.now+=30
            return response
        self.hold(self.make(transport=expired),before=self.after,after=(2,"b"*64))
        self.assertEqual(self.current(),(2,"b"*64))

    def test_service_expiry_during_commit_produces_unknown(self):
        original=self.backend.advance
        def slow(before,after):
            original(before,after)
            self.now+=30
        with patch.object(self.backend,"advance",side_effect=slow):
            self.hold(self.client,after=self.after)
        self.assertEqual(self.current(),self.after)

    def test_conflict_and_invalid_successor_no_automatic_catchup(self):
        self.client.advance(self.before,self.after)
        stale=self.make()
        self.hold(stale,after=(1,"b"*64))
        self.hold(stale,before=self.after)
        for bad in ((2,"b"*64),(1,self.before[1]),(True,"a"*64)):
            self.hold(self.make(),after=bad)
        self.assertEqual(self.current(),self.after)

    def test_bounded_nonce_cache_never_evicts(self):
        with patch("scripts.lantmateriet_remote_head_anchor.MAX_CALLS",1):
            self.client.verify(self.before)
            self.hold(self.client)
            self.hold(self.make(),after=self.after)
        self.assertEqual(len(self.service.nonces),1)
        self.assertEqual(self.current(),self.before)

    def test_no_same_authority(self):
        with self.assertRaises(ActivationRejected):
            self.make(server_key=pub(WRITER))
        with self.assertRaises(ActivationRejected):
            SyntheticAnchorService(self.backend,client_key=pub(SERVER),
                                   server_key=SERVER,clock=lambda:NOW)

    def test_real_witness_prefix_digest_matches_and_older_prefix_holds(self):
        witness_path=self.root/"witness.sqlite"
        local_path=self.root/"local.sqlite"
        provision_head(witness_path,self.binding)
        provision_anchor(local_path,self.binding)
        w=HeadWitness(witness_path,self.binding,anchor_path=local_path)
        try:
            self.client.verify(self.before)
            before=(0,genesis(self.binding))
            after=(1,"f"*64)
            w.prepare(before,after)
            with w.transaction() as db:
                pending=w._snapshot(db)
            self.client.advance(self.before,pending)
            w.confirm(before,after)
            with w.transaction() as db:
                confirmed=w._snapshot(db)
            self.client.advance(pending,confirmed)
            self.client.verify(confirmed)
            self.hold(self.make(),before=pending)
            self.assertEqual(self.current(),confirmed)
        finally:
            w.close()


if __name__=="__main__":
    unittest.main()
