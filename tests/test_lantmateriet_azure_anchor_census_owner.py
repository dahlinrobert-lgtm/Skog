"""Synthetic role-separated receipt/decision, no live identity provider."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from scripts import lantmateriet_azure_anchor_census_owner as owner
from scripts.lantmateriet_azure_anchor_census_plan import Rejected
from scripts.lantmateriet_azure_anchor_census_tls import TLSReply, execute_tls_fixture
from scripts.lantmateriet_azure_anchor_census_wire import WireReply
from tests.test_lantmateriet_azure_anchor_census_plan import scope, body
from tests.test_lantmateriet_azure_anchor_census_execution import REV, KEY
from tests.test_lantmateriet_azure_anchor_census_tls import tls_sign
from tests.test_lantmateriet_azure_anchor_census_wire import expected, response

VERIFIER = Ed25519PrivateKey.from_private_bytes(b"\x94"*32)
OWNER = Ed25519PrivateKey.from_private_bytes(b"\x95"*32)


def proof(s,d,e,decision="APPROVE_SYNTHETIC_TLS_REHEARSAL",verifier=VERIFIER,signer=OWNER):
    identity=verifier.sign(owner.identity_receipt_bytes(s,d,e))
    signature=signer.sign(owner.owner_decision_bytes(s,d,e,identity,decision))
    return owner.OwnerProof(identity,signature,decision)


class OwnerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        now=int(time.time())
        self.s=scope(not_before=now-1,expires=now+50)
        self.d=tls_sign(self.s)
        self.e=owner.Expectation(REV,owner.fixture_manifest_sha256(),"b"*32)
        self.p=proof(self.s,self.d,self.e)
        self.replies=[TLSReply(WireReply(expected(self.s,i),response(json.dumps(body(self.s,i)).encode())))
                      for i in range(8)]

    def run_fixture(self,*,s=None,d=None,e=None,p=None,replies=None):
        return owner.execute_owner_fixture(self.s if s is None else s,self.d if d is None else d,
                   self.e if e is None else e,self.p if p is None else p,self.root,
                   self.replies if replies is None else replies)

    def test_complete_composition_still_no_owner_authority(self):
        r=self.run_fixture()
        self.assertEqual(r["observed_requests"],8)
        self.assertTrue(r["synthetic_identity_receipt_verified"])
        self.assertTrue(r["synthetic_owner_disposition_verified"])
        self.assertTrue(r["reviewed_fixture_source_bytes_matched"])
        self.assertTrue(r["local_fixture_challenge_consumed"])
        self.assertEqual({p.name for p in self.root.iterdir()},
                         {self.s.nonce+".hold", self.e.challenge+".challenge-hold"})
        self.assertEqual(r["actual_azure_attempts"],0)
        self.assertEqual(r["decision"],"HOLD")
        for k in ("actual_owner_identity_verified","owner_authorized","code_attested",
                  "trusted_clock_verified","authoritative_reservation_verified","live_dispatch","release"):
            self.assertFalse(r[k])
        for value in (self.s.account_id,self.s.nonce,self.e.challenge,self.e.manifest_sha256,"PRIVATE_IP"):
            self.assertNotIn(value,json.dumps(r))

    def test_key_separation_and_legacy_key_not_identity(self):
        for v,o in ((OWNER,OWNER),(VERIFIER,VERIFIER),(KEY,OWNER),(VERIFIER,KEY)):
            with self.assertRaises(Rejected):
                self.run_fixture(p=proof(self.s,self.d,self.e,verifier=v,signer=o))
        self.assertFalse(list(self.root.iterdir()))

    def test_signed_deny_stops_before_marker(self):
        with self.assertRaises(Rejected):
            self.run_fixture(p=proof(self.s,self.d,self.e,"DENY"))
        self.assertFalse(list(self.root.iterdir()))

    def test_changed_challenge_or_revision_or_manifest(self):
        for e in (replace(self.e,challenge="c"*32),replace(self.e,revision="c"*40),
                  replace(self.e,manifest_sha256="c"*64)):
            with self.assertRaises(Rejected):
                self.run_fixture(e=e)
        self.assertFalse(list(self.root.iterdir()))

    def test_identity_receipt_cannot_be_substituted(self):
        new=replace(self.e,challenge="c"*32)
        other=proof(self.s,self.d,new)
        with self.assertRaises(Rejected):
            self.run_fixture(p=replace(self.p,identity_signature=other.identity_signature))
        with self.assertRaises(Rejected):
            self.run_fixture(e=new,p=replace(other,owner_signature=self.p.owner_signature))
        self.assertFalse(list(self.root.iterdir()))

    def test_wrong_signature_or_length_or_untyped_proof(self):
        for p in (replace(self.p,identity_signature=b""),replace(self.p,owner_signature=b"x"*64),
                  {},replace(self.p,decision="APPROVE")):
            with self.assertRaises(Rejected):
                self.run_fixture(p=p)
        self.assertFalse(list(self.root.iterdir()))

    def test_fresh_valid_tls_signature_cannot_rebind_owner_budget_or_scope(self):
        for s,d in ((self.s,tls_sign(self.s,per=4000,total=20000)),
                    (replace(self.s,nonce="c"*32),tls_sign(replace(self.s,nonce="c"*32))),
                    (replace(self.s,expires=self.s.expires-1),tls_sign(replace(self.s,expires=self.s.expires-1)))):
            with self.assertRaises(Rejected):
                self.run_fixture(s=s,d=d)
        self.assertFalse(list(self.root.iterdir()))

    def test_signed_incorrect_source_manifest_still_rejected(self):
        bad=replace(self.e,manifest_sha256="c"*64)
        with self.assertRaises(Rejected):
            self.run_fixture(e=bad,p=proof(self.s,self.d,bad))
        original=owner._file_bytes
        with patch.object(owner,"_file_bytes",side_effect=lambda name: original(name)+b"\n" if name.endswith("_wire.py") else original(name)):
            with self.assertRaises(Rejected):
                self.run_fixture()
        self.assertFalse(list(self.root.iterdir()))

    def test_expired_future_and_oversized_window(self):
        # Pin the validation clock: int(time.time()) + 1 can become valid
        # while signing, particularly when CI crosses a second boundary.
        # Only the clock is simulated; the real signature/window checks run.
        now=1_800_000_000
        for label,s in (
                ("expired",replace(self.s,not_before=now-40,expires=now-1)),
                ("at_expiry",replace(self.s,not_before=now-40,expires=now)),
                ("not_yet_valid",replace(self.s,not_before=now+1,expires=now+40))):
            d=tls_sign(s)
            p=proof(s,d,self.e)
            with self.subTest(case=label), patch.object(owner.time,"time",return_value=now), \
                    patch.object(owner,"execute_tls_fixture") as dispatch:
                with self.assertRaises(Rejected):
                    self.run_fixture(s=s,d=d,p=p)
                dispatch.assert_not_called()
            self.assertFalse(list(self.root.iterdir()))
        # The lower bound is inclusive, but expiry during the verification
        # sequence must still stop before either reservation or TLS dispatch.
        s=replace(self.s,not_before=now,expires=now+40)
        d=tls_sign(s)
        p=proof(s,d,self.e)
        with patch.object(owner.time,"time",return_value=now):
            owner.verify_fixture_owner(s,d,self.e,p)
        s=replace(self.s,not_before=now-39,expires=now+1)
        d=tls_sign(s)
        p=proof(s,d,self.e)
        with patch.object(owner.time,"time",side_effect=[now,now+1]), \
                patch.object(owner,"execute_tls_fixture") as dispatch:
            with self.assertRaisesRegex(Rejected,"synthetic owner window expired"):
                self.run_fixture(s=s,d=d,p=p)
            dispatch.assert_not_called()
        s=replace(self.s,not_before=now,expires=now+61)
        with self.assertRaises(Rejected):
            owner.request_bytes(s,tls_sign(s),self.e)
        self.assertFalse(list(self.root.iterdir()))

    def test_independent_challenge_and_budget_bound(self):
        for e in (replace(self.e,challenge=self.s.nonce),replace(self.e,challenge="0"*32)):
            with self.assertRaises(Rejected):
                owner.request_bytes(self.s,self.d,e)
        with self.assertRaises(Rejected):
            owner.request_bytes(self.s,tls_sign(self.s,total=60000),self.e)
        self.assertFalse(list(self.root.iterdir()))

    def test_cross_profile_and_restart_replay_existing_nonce(self):
        replies=self.replies.copy()
        replies[0]=TLSReply(replace(replies[0].wire,response=b"HTTP/1.1 403 Forbidden\r\n\r\n"))
        r=self.run_fixture(replies=replies)
        self.assertEqual(r["fixture_attempts_started"],1)
        self.assertEqual(r["decision"],"HOLD")
        with self.assertRaises(Rejected):
            self.run_fixture(p=proof(self.s,self.d,self.e))
        e=replace(self.e,challenge="c"*32)
        with self.assertRaises(Rejected):
            self.run_fixture(e=e,p=proof(self.s,self.d,e))
        with self.assertRaises(Rejected):
            execute_tls_fixture(self.s,self.d,REV,self.root,replies)

    def test_tls_rejection_keeps_consumed_hold(self):
        replies=self.replies.copy()
        replies[0]=replace(replies[0],profile="wrong_host")
        r=self.run_fixture(replies=replies)
        self.assertEqual(r["fixture_execution_stop"],"tls_rejected")
        self.assertEqual(r["observed_requests"],0)
        with self.assertRaises(Rejected):
            self.run_fixture()


    def test_consumed_challenge_rejects_fresh_signed_scope_nonce(self):
        replies=self.replies.copy()
        replies[0]=TLSReply(replace(replies[0].wire,response=b"HTTP/1.1 403 Forbidden\r\n\r\n"))
        self.run_fixture(replies=replies)
        s=replace(self.s,nonce="d"*32)
        d=tls_sign(s)
        with patch.object(owner,"execute_tls_fixture") as dispatch:
            with self.assertRaises(Rejected):
                self.run_fixture(s=s,d=d,p=proof(s,d,self.e))
            dispatch.assert_not_called()
        self.assertFalse((self.root/(s.nonce+".hold")).exists())

    def test_partial_or_symlink_challenge_marker_blocks_without_dispatch(self):
        marker=self.root/(self.e.challenge+".challenge-hold")
        marker.write_bytes(b"")
        with patch.object(owner,"execute_tls_fixture") as dispatch:
            with self.assertRaises(Rejected):
                self.run_fixture()
            self.assertEqual(marker.read_bytes(),b"")
            marker.unlink()  # Fixture setup only; never repaired by application.
            target=self.root/"untouched"
            target.write_bytes(b"sentinel")
            marker.symlink_to(target)
            with self.assertRaises(Rejected):
                self.run_fixture()
            self.assertEqual(target.read_bytes(),b"sentinel")
            dispatch.assert_not_called()

    def test_fsync_failure_leaves_challenge_consumed_without_dispatch(self):
        with patch("scripts.lantmateriet_azure_anchor_census_execution.os.fsync",
                   side_effect=OSError("simulated failure")), patch.object(owner,"execute_tls_fixture") as dispatch:
            with self.assertRaises(Rejected):
                self.run_fixture()
            dispatch.assert_not_called()
        self.assertTrue((self.root/(self.e.challenge+".challenge-hold")).exists())
        with self.assertRaises(Rejected):
            self.run_fixture()

    def test_failure_after_challenge_reservation_is_not_retried(self):
        with patch.object(owner,"execute_tls_fixture",side_effect=RuntimeError("simulated crash")):
            with self.assertRaises(RuntimeError):
                self.run_fixture()
        self.assertTrue((self.root/(self.e.challenge+".challenge-hold")).exists())
        self.assertFalse((self.root/(self.s.nonce+".hold")).exists())
        with patch.object(owner,"execute_tls_fixture") as dispatch:
            with self.assertRaises(Rejected):
                self.run_fixture()
            dispatch.assert_not_called()

    def test_concurrent_distinct_nonce_challenge_has_one_dispatch_candidate(self):
        # Actual create-only contention; mocked terminal avoids two TLS runs.
        s=replace(self.s,nonce="d"*32)
        d=tls_sign(s)
        p=proof(s,d,self.e)
        def attempt(args):
            ss,dd,pp=args
            try:
                self.run_fixture(s=ss,d=dd,p=pp)
                return True
            except Rejected:
                return False
        with patch.object(owner,"execute_tls_fixture",return_value={"decision":"HOLD"}) as dispatch:
            with ThreadPoolExecutor(max_workers=2) as pool:
                results=list(pool.map(attempt,[(self.s,self.d,self.p),(s,d,p)]))
            self.assertEqual(sorted(results),[False,True])
            dispatch.assert_called_once()
        self.assertEqual(len(list(self.root.iterdir())),1)


if __name__=="__main__":
    unittest.main()
