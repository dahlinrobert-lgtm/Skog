"""Synthetic approval request and transactional one-use rehearsal only."""
import concurrent.futures
import json
import socket
import sqlite3
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as contract
from scripts import rewetting_pilot_egress_review as paired
from scripts import rewetting_pilot_plan_only as base
from test_rewetting_pilot_artifact_review import baseline,pack,expected
from test_rewetting_pilot_egress_review import egress,report

NOW=1_800_000_000


class ApprovalContractTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo","socket","create_connection"):
            guard=patch.object(socket,name,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.plan=pack(baseline()); self.pe=expected(self.plan)
        self.census,self.ce=egress()
        receipt=paired.review(self.plan,self.pe,self.census,self.ce)
        self.decision=contract.DecisionBinding("c"*40,base.sha256(base.canonical_json(receipt)))
        self.activation=contract.ActivationClaim("d"*40,"e"*64,"789","1","f"*32)
        self.window=contract.Window(NOW,NOW+600,NOW+3600,NOW+3600)
        self.raw=self.proposal()
        self.digest=base.sha256(self.raw)

    def inputs(self,**changes):
        return {**{"decision":self.decision,"activation":self.activation,"window":self.window},**changes}

    def proposal(self,**changes):
        return contract.proposal(self.plan,self.pe,self.census,self.ce,**self.inputs(**changes))

    def validate(self,raw=None,digest=None,now=NOW,**changes):
        raw=self.raw if raw is None else raw
        return contract.validate_request(raw,base.sha256(raw) if digest is None else digest,
                          self.plan,self.pe,self.census,self.ce,now_utc_epoch=now,**self.inputs(**changes))

    def reserve(self,db,raw=None,now=NOW,**changes):
        raw=self.raw if raw is None else raw
        return contract.reserve_rehearsal_once(db,raw,base.sha256(raw),self.plan,self.pe,
                          self.census,self.ce,now_utc_epoch=now,**self.inputs(**changes))

    def test_exact_bound_scope_never_authorizes(self):
        request=json.loads(self.raw)
        self.assertEqual(self.raw,self.proposal())
        self.assertEqual(request["scope"]["max_attempts"],4)
        self.assertEqual(request["scope"]["max_ids"],500)
        self.assertEqual(request["scope"]["max_body_bytes"]["total"],11*1024*1024)
        self.assertEqual(request["scope"]["max_observation_seconds"],30)
        self.assertEqual(request["scope"]["retries"],0)
        self.assertTrue(request["scope"]["single_use"])
        self.assertEqual(request["network_choice"]["choice"],contract.NETWORK_CHOICE)
        self.assertEqual(request["activation_claim"]["revision"],self.activation.revision)
        self.assertFalse(request["activation_claim"]["activation_review_verified"])
        for flag in ("execution_allowed","live_enabled","publication_allowed",
                     "source_contact_authorized","trusted_owner_approval_verified"):
            self.assertIs(request[flag],False)

    def test_digest_and_rehashed_scope_tampering(self):
        with self.assertRaises(contract.ProposalRejected):
            self.validate(digest="a"*64)
        for key in ("execution_allowed","publication_allowed","live_enabled","trusted_owner_approval_verified"):
            request=json.loads(self.raw);request[key]=True
            with self.subTest(key=key),self.assertRaises(contract.ProposalRejected):
                self.validate(raw=base.canonical_json(request))
        request=json.loads(self.raw);request["scope"]["max_ids"]=501
        with self.assertRaises(contract.ProposalRejected):
            self.validate(raw=base.canonical_json(request))

    def test_wrong_review_binding(self):
        with self.assertRaisesRegex(contract.ProposalRejected,"decision_review_mismatch"):
            self.proposal(decision=replace(self.decision,paired_review_sha256="b"*64))

    def test_no_other_runner_choice(self):
        with self.assertRaises(contract.ProposalRejected):
            replace(self.decision,choice="require_verified_network_egress_on_separate_runner")

    def test_activation_revision_or_run_reuse_rejected(self):
        for revision in (self.pe.revision,self.ce.revision,self.decision.recorded_revision):
            with self.subTest(revision=revision),self.assertRaises(contract.ProposalRejected):
                self.proposal(activation=replace(self.activation,revision=revision))
        for run in (self.pe.run_id,self.ce.run_id):
            with self.assertRaises(contract.ProposalRejected):
                self.proposal(activation=replace(self.activation,run_id=run))
        with self.assertRaises(contract.ProposalRejected):
            replace(self.activation,run_attempt="2")

    def test_activation_claim_mutation_cannot_reuse_request(self):
        for changes in ({"revision":"1"*40},{"workflow_sha256":"2"*64},{"run_id":"790"},{"nonce":"3"*32}):
            with self.subTest(changes=changes),self.assertRaises(contract.ProposalRejected):
                self.validate(activation=replace(self.activation,**changes))

    def test_expiry_and_artifact_retention(self):
        self.validate(now=NOW)
        self.validate(now=NOW+599)
        for now in (NOW-1,NOW+600,NOW+601,True):
            with self.subTest(now=now),self.assertRaises(contract.ProposalRejected):
                self.validate(now=now)
        for changes in ({"expires_at_utc_epoch":NOW+901},
                        {"expires_at_utc_epoch":NOW},
                        {"plan_artifact_expires_at_utc_epoch":NOW+599},
                        {"census_artifact_expires_at_utc_epoch":NOW+599}):
            with self.subTest(changes=changes),self.assertRaises(contract.ProposalRejected):
                replace(self.window,**changes)

    def test_missing_observation_or_override_stops_proposal(self):
        for mode in ("unknown","override"):
            obj=report()
            if mode=="unknown":
                obj["observations"]["ipv4"]={"status":"unknown"}
                obj["all_local_observations_available"]=False
            else:
                obj["environment_override_present"]["HTTP_PROXY"]=True
            raw,expected_census=egress(obj)
            receipt=paired.review(self.plan,self.pe,raw,expected_census)
            decision=replace(self.decision,paired_review_sha256=base.sha256(base.canonical_json(receipt)))
            with self.assertRaisesRegex(contract.ProposalRejected,"unresolved_observation_or_override"):
                contract.proposal(self.plan,self.pe,raw,expected_census,decision=decision,
                                  activation=self.activation,window=self.window)

    def test_single_use_persists_across_connection_reopen(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"test.sqlite"
            with sqlite3.connect(path) as db:
                result=self.reserve(db)
            self.assertFalse(result["execution_allowed"])
            self.assertFalse(result["authoritative_ledger_verified"])
            with sqlite3.connect(path) as db:
                with self.assertRaisesRegex(contract.ProposalRejected,"rehearsal_reservation_rejected"):
                    self.reserve(db)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM rewetting_rehearsal_v1").fetchone()[0],1)

    def test_same_plan_new_nonce_and_new_run_still_rejected(self):
        with sqlite3.connect(":memory:") as db:
            self.reserve(db)
            activation=replace(self.activation,nonce="1"*32,run_id="999")
            changed=self.proposal(activation=activation)
            with self.assertRaisesRegex(contract.ProposalRejected,"rehearsal_reservation_rejected"):
                self.reserve(db,changed,activation=activation)

    def test_incompatible_ledger_schema_cannot_bypass_unique_scope(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE rewetting_rehearsal_v1(request_sha256 TEXT, plan_sha256 TEXT,"
                       "nonce TEXT,activation_run_id TEXT,observed_at INTEGER)")
            with self.assertRaises(contract.ProposalRejected):
                self.reserve(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rewetting_rehearsal_v1").fetchone()[0],0)

    def test_autocommit_explicit_transaction_still_persists(self):
        with sqlite3.connect(":memory:",autocommit=True) as db:
            self.reserve(db)
            self.assertFalse(db.in_transaction)
            with self.assertRaises(contract.ProposalRejected):
                self.reserve(db)

    def test_expired_request_never_creates_ledger(self):
        with sqlite3.connect(":memory:") as db:
            with self.assertRaises(contract.ProposalRejected):
                self.reserve(db,now=NOW+600)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='rewetting_rehearsal_v1'").fetchone())

    def test_concurrent_rehearsal_exactly_one_reservation(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"ledger.sqlite"
            barrier=threading.Barrier(2)
            def attempt():
                with sqlite3.connect(path,timeout=5) as db:
                    barrier.wait(timeout=3)
                    try:
                        return self.reserve(db)["status"]
                    except contract.ProposalRejected:
                        return "rejected"
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                results=[pool.submit(attempt) for _ in range(2)]
                self.assertCountEqual([future.result(timeout=10) for future in results],
                                      ["synthetic_reservation_only","rejected"])

    def test_alternate_encoding_and_duplicate_key_rejected(self):
        for raw in (self.raw+b"\n",b'{"status":"pending_trusted_owner_approval",'+self.raw[1:]):
            with self.assertRaises(contract.ProposalRejected):
                self.validate(raw=raw)


if __name__=="__main__":
    unittest.main()
