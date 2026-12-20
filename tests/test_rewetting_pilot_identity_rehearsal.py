"""Role/identity separation only: all inputs, keys and time are synthetic."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import socket
import threading
import unittest
from unittest.mock import patch

from scripts import rewetting_pilot_approval_contract as approval
from scripts import rewetting_pilot_egress_review as paired
from scripts import rewetting_pilot_identity_rehearsal as identity
from scripts import rewetting_pilot_plan_only as base
from test_rewetting_pilot_artifact_review import baseline, pack, expected
from test_rewetting_pilot_egress_review import egress

NOW = 1_800_000_000
REQUESTER_KEY = b"r"*32
OWNER_KEY = b"o"*32


class IdentityTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo", "socket", "create_connection"):
            guard = patch.object(socket, name, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)
        self.plan = pack(baseline())
        self.pe = expected(self.plan)
        self.census, self.ce = egress()
        review = paired.review(self.plan, self.pe, self.census, self.ce)
        self.network = approval.DecisionBinding("c"*40, base.sha256(base.canonical_json(review)))
        self.activation = approval.ActivationClaim("d"*40, "e"*64, "789", "1", "f"*32)
        self.window = approval.Window(NOW, NOW+100, NOW+200, NOW+300)
        self.request = approval.proposal(self.plan, self.pe, self.census, self.ce,
                                         decision=self.network, activation=self.activation, window=self.window)
        self.policy = identity.Policy(1, identity.Actor("fixture-workload-issuer","fixture-broker",
                                                        "fixture-service","service"),
                                      identity.Actor("fixture-owner-issuer","fixture-owner-app",
                                                     "fixture-owner","human"))
        self.binding = identity.Binding(base.sha256(self.request),"a"*32,self.activation,self.window)
        self.requester = identity.requester_bytes(self.policy,self.binding)
        self.owner = identity.approver_bytes(self.policy,self.binding,self.requester,"allow")
        self.verifier = self.new_verifier()

    def new_verifier(self, **kw):
        return identity.SyntheticIdentityVerifier(self.policy,self.binding,**{
            "requester_test_key":REQUESTER_KEY,"approver_test_key":OWNER_KEY,**kw})

    def check(self, requester=None, owner=None, requester_mac=None, owner_mac=None, **kw):
        requester = self.requester if requester is None else requester
        owner = self.owner if owner is None else owner
        return self.verifier.verify_once(
            requester, identity.fixture_mac(REQUESTER_KEY,"requester",requester)
            if requester_mac is None else requester_mac,
            owner, identity.fixture_mac(OWNER_KEY,"approver",owner) if owner_mac is None else owner_mac,
            **{"current_policy":self.policy,"approval_revoked":False,"now_utc_epoch":NOW,
               "request_raw":self.request,"plan_raw":self.plan,"plan_expected":self.pe,
               "census_raw":self.census,"census_expected":self.ce,"network_decision":self.network,**kw})

    def test_exact_fixture_never_authorizes(self):
        r=self.check()
        self.assertEqual(r["status"],"synthetic_identity_binding_only")
        self.assertEqual(r["fixture_decision"],"allow")
        for flag in ("requester_authenticated","owner_authenticated","personal_mfa_verified",
                     "independent_persons_verified","trusted_policy_verified","trusted_revocation_verified",
                     "trusted_clock_verified","trusted_owner_approval_verified","authoritative_ledger_verified",
                     "independent_checkpoint_custody_verified","source_contact_authorized",
                     "execution_allowed","live_enabled","publication_allowed"):
            self.assertIs(r[flag],False)

    def test_same_subject_or_wrong_actor_kind_rejected(self):
        for actor in (replace(self.policy.approver,subject=self.policy.requester.subject),
                      replace(self.policy.approver,kind="service")):
            with self.assertRaises(approval.ProposalRejected):
                replace(self.policy,approver=actor)
        with self.assertRaises(approval.ProposalRejected):
            replace(self.policy,requester=replace(self.policy.requester,kind="human"))

    def test_fixture_keys_distinct_and_domain_separated(self):
        with self.assertRaises(approval.ProposalRejected):
            self.new_verifier(approver_test_key=REQUESTER_KEY)
        with self.assertRaises(approval.ProposalRejected):
            self.check(owner_mac=identity.fixture_mac(REQUESTER_KEY,"approver",self.owner))
        with self.assertRaises(approval.ProposalRejected):
            self.check(owner_mac=identity.fixture_mac(OWNER_KEY,"requester",self.owner))
        with self.assertRaises(approval.ProposalRejected):
            self.check(requester_mac=identity.fixture_mac(OWNER_KEY,"requester",self.requester))

    def test_correct_mac_wrong_requester_or_owner_claim(self):
        for which,raw in (("requester",self.requester),("owner",self.owner)):
            obj=json.loads(raw)
            for field,value in (("issuer","fixture-wrong-issuer"),("audience","fixture-wrong-aud"),
                                ("subject","fixture-broker"),("kind","service" if which=="owner" else "human")):
                forged=base.canonical_json({**obj,"actor":{**obj["actor"],field:value}})
                with self.subTest(which=which,field=field),self.assertRaises(approval.ProposalRejected):
                    self.check(**{which:forged})

    def test_correct_mac_service_impersonates_personal_approval(self):
        obj=json.loads(self.owner)
        for changes in ({"actor":json.loads(self.requester)["actor"]},{"auth_context":"fixture_workload"},
                        {"role":"requester"},{"auth_context":"none"},{"action":"provision"},
                        {"synthetic_only":False},{"execution_allowed":True},{"scope":"control-provisioning"}):
            with self.subTest(changes=changes),self.assertRaises(approval.ProposalRejected):
                self.check(owner=base.canonical_json({**obj,**changes}))

    def test_exact_request_run_nonce_approval_id_and_policy(self):
        for changes in ({"request_sha256":"b"*64},{"approval_id":"b"*32}):
            other=replace(self.binding,**changes)
            with self.assertRaises(approval.ProposalRejected):
                self.check(owner=identity.approver_bytes(self.policy,other,self.requester,"allow"))
        for changes in ({"run_id":"790"},{"revision":"a"*40},{"nonce":"a"*32},
                        {"workflow_sha256":"a"*64}):
            other=replace(self.binding,activation=replace(self.activation,**changes))
            with self.assertRaises(approval.ProposalRejected):
                self.check(owner=identity.approver_bytes(self.policy,other,self.requester,"allow"))
        with self.assertRaises(approval.ProposalRejected):
            self.check(owner=identity.approver_bytes(replace(self.policy,epoch=2),self.binding,self.requester,"allow"))
        with self.assertRaises(approval.ProposalRejected):
            self.check(owner=identity.approver_bytes(self.policy,self.binding,self.requester+b"\n","allow"))

    def test_policy_change_revocation_and_unknown_fail_closed(self):
        for kw in ({"current_policy":replace(self.policy,epoch=2)},
                   {"current_policy":replace(self.policy,approver=replace(self.policy.approver,subject="fixture-other"))},
                   {"current_policy":None},{"approval_revoked":True},{"approval_revoked":None},{"approval_revoked":0}):
            with self.subTest(kw=kw),self.assertRaises(approval.ProposalRejected):
                self.check(**kw)

    def test_expired_or_modified_request_artifacts(self):
        for case, kw in zip(('before_validity', 'expired', 'missing_time', 'boolean_time', 'modified_request_bytes', 'modified_network_revision'),
                    ({"now_utc_epoch":NOW-1},{"now_utc_epoch":NOW+100},{"now_utc_epoch":None},
                   {"now_utc_epoch":True},{"request_raw":self.request+b"\n"},
                   {"network_decision":replace(self.network,recorded_revision="a"*40)}), strict=True):
            with self.subTest(case=case),self.assertRaises(approval.ProposalRejected):
                self.check(**kw)

    def test_correct_mac_noncanonical_and_extra_fields(self):
        for raw in (self.requester+b"\n",base.canonical_json({**json.loads(self.requester),"extra":True})):
            with self.assertRaises(approval.ProposalRejected):
                self.check(requester=raw)
        with self.assertRaises(approval.ProposalRejected):
            self.check(owner=self.owner+b"\n")

    def test_personal_deny_consumes_fixture(self):
        r=self.check(owner=identity.approver_bytes(self.policy,self.binding,self.requester,"deny"))
        self.assertEqual(r["status"],"synthetic_denied")
        self.assertIs(r["execution_allowed"],False)
        with self.assertRaisesRegex(approval.ProposalRejected,"fixture_identity_decision_consumed"):
            self.check()

    def test_concurrent_one_fixture_decision(self):
        barrier=threading.Barrier(2)
        def attempt():
            barrier.wait(timeout=5)
            try:
                return self.check()["status"]
            except approval.ProposalRejected:
                return "rejected"
        with ThreadPoolExecutor(2) as pool:
            futures=[pool.submit(attempt) for _ in range(2)]
            self.assertCountEqual([f.result(timeout=10) for f in futures],
                                  ["synthetic_identity_binding_only","rejected"])

    def test_recreated_verifier_deliberately_not_durable(self):
        self.check()
        with self.assertRaises(approval.ProposalRejected):
            self.check()
        self.verifier=self.new_verifier()
        self.assertEqual(self.check()["status"],"synthetic_identity_binding_only")

    def test_malformed_fixture_id_and_binding_types(self):
        for kw in ({"issuer":"https://real.example"},{"subject":"fixture-\n"},{"audience":None}):
            with self.assertRaises(approval.ProposalRejected):
                replace(self.policy.requester,**kw)
        for kw in ({"epoch":True},{"epoch":0}):
            with self.assertRaises(approval.ProposalRejected):
                replace(self.policy,**kw)
        for kw in ({"approval_id":"0"*32},{"request_sha256":True},{"activation":None}):
            with self.assertRaises(approval.ProposalRejected):
                replace(self.binding,**kw)


if __name__=="__main__":
    unittest.main()
