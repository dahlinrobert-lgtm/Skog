"""Synthetic separate-scope planning only; no real discovery."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from scripts.lantmateriet_azure_anchor_census_custody import (
    CustodyPair,pair_digest,review_pair,WorkloadDraft,workload_digest,review_workload_only,
)
from scripts.lantmateriet_azure_anchor_census_plan import Rejected
from tests import test_lantmateriet_azure_anchor_census_plan as fixture

SUB2="44444444-4444-4444-4444-444444444444"
PRINCIPAL2="55555555-5555-5555-5555-555555555555"
TENANT2="66666666-6666-6666-6666-666666666666"


class CustodyPairTests(unittest.TestCase):
    def setUp(self):
        for target in ("subprocess.run","socket.socket.connect","socket.getaddrinfo"):
            p=patch(target,side_effect=AssertionError("network/process forbidden"))
            p.start()
            self.addCleanup(p.stop)
        self.a=fixture.scope()
        self.b=fixture.scope(subscription=SUB2,principal=PRINCIPAL2,
                 account_id=fixture.ACCOUNT.replace(fixture.SUB,SUB2).replace("syntheticaccount","syntheticcustody"),
                 nonce="b"*32,not_before=fixture.NOW+300,expires=fixture.NOW+600)
        self.pair=CustodyPair(self.a,self.b)

    def obs(self,s,**kw):
        result=[]
        for i in range(8):
            body=fixture.body(s,i)
            if i>=4:
                for row in body["value"]:
                    row["properties"]["roleDefinitionId"]=row["properties"]["roleDefinitionId"].replace(fixture.SUB,s.subscription)
            if i==0:
                body["properties"].update(kw)
            result.append(fixture.observation(s,i,body,observed_at=s.not_before+i))
        return result

    def review(self,a=None,b=None,pair=None):
        p=pair or self.pair
        return review_pair(p,pair_digest(p),self.obs(p.workload) if a is None else a,
                           self.obs(p.custody) if b is None else b)

    def test_exact_draft_binding_changes_on_scope_and_identity(self):
        d=pair_digest(self.pair)
        for b in (replace(self.b,tenant=TENANT2),replace(self.b,container="other-container"),
                  replace(self.b,nonce="c"*32),replace(self.b,expires=self.b.expires-1)):
            self.assertNotEqual(d,pair_digest(CustodyPair(self.a,b)))
        with self.assertRaises(Rejected):
            review_pair(self.pair,"f"*64,[],[])

    def test_same_subscription_account_or_identity_rejected(self):
        for b in (replace(self.b,subscription=self.a.subscription,
                         account_id=self.b.account_id.replace(SUB2,self.a.subscription)),
                  replace(self.b,account_id=self.b.account_id.replace("syntheticcustody","syntheticaccount")),
                  replace(self.b,principal=self.a.principal)):
            with self.subTest(b=b),self.assertRaises(Rejected):
                CustodyPair(self.a,b)

    def test_reused_nonce_and_overlapping_window_rejected(self):
        for b in (replace(self.b,nonce=self.a.nonce),
                  replace(self.b,not_before=self.a.expires-1,expires=self.b.expires-1)):
            with self.assertRaises(Rejected):
                CustodyPair(self.a,b)

    def test_complete_metadata_is_not_independence_or_authority(self):
        r=self.review()
        self.assertEqual(r["candidate_status"],"metadata_review_required")
        self.assertEqual(r["decision"],"HOLD")
        self.assertFalse(r["different_candidate_tenants"])
        for k in ("administrative_independence_verified","person_independence_verified",
                  "effective_permissions_verified","exact_version_worm_verified","fresh_head_custody_verified",
                  "independent_restore_domain_verified","owner_authorized","live_dispatch","release"):
            self.assertIs(r[k],False)
        for value in (self.a.account_id,self.b.account_id,self.a.tenant,self.b.principal,
                      self.a.nonce,self.b.nonce,"syntheticcustody","PRIVATE_IP",pair_digest(self.pair)):
            self.assertNotIn(value,json.dumps(r))

    def test_different_tenant_does_not_prove_admin_or_restore_independence(self):
        p=CustodyPair(self.a,replace(self.b,tenant=TENANT2))
        r=self.review(pair=p)
        self.assertTrue(r["different_candidate_tenants"])
        self.assertFalse(r["administrative_independence_verified"])
        self.assertFalse(r["independent_restore_domain_verified"])

    def test_adverse_and_unknown_flags_are_distinct(self):
        r=self.review(b=self.obs(self.b,allowSharedKeyAccess=True))
        self.assertEqual(r["candidate_status"],"adverse_custody_metadata")
        self.assertIs(r["custody_metadata"]["shared_key_disabled"],False)
        r=self.review(b=self.obs(self.b,allowSharedKeyAccess=None))
        self.assertEqual(r["candidate_status"],"incomplete_or_unknown")
        self.assertIsNone(r["custody_metadata"]["shared_key_disabled"])

    def test_partial_workload_never_admits_custody_observations(self):
        self.assertEqual(self.review(a=[],b=[])["candidate_status"],"incomplete_or_unknown")
        with self.assertRaises(Rejected):
            self.review(a=self.obs(self.a)[:1])
        fail=replace(self.obs(self.a)[0],status=403,body=b"secret error")
        with self.assertRaises(Rejected):
            self.review(a=[fail])

    def test_swapped_foreign_and_unavailable_reports_rejected_or_unknown(self):
        with self.assertRaises(Rejected):
            self.review(a=self.obs(self.b),b=[])
        with self.assertRaises(Rejected):
            self.review(b=self.obs(self.a))
        unavailable=replace(self.obs(self.b)[0],status=404,body=b"private error")
        r=self.review(b=[unavailable])
        self.assertEqual(r["candidate_status"],"incomplete_or_unknown")
        self.assertNotIn("private error",json.dumps(r))


class WorkloadOnlyTests(unittest.TestCase):
    def setUp(self):
        for target in ("subprocess.run","socket.socket.connect","socket.getaddrinfo"):
            p=patch(target,side_effect=AssertionError("network/process forbidden"))
            p.start()
            self.addCleanup(p.stop)
        self.s=fixture.scope()
        self.d=WorkloadDraft(self.s,"a"*40)
        self.pin=workload_digest(self.d)
        self.obs=[fixture.observation(self.s,i) for i in range(8)]

    def review(self,observations=None):
        return review_workload_only(self.d,self.pin,self.obs if observations is None else observations)

    def test_complete_metadata_still_holds_absent_custody_and_f03(self):
        r=self.review()
        self.assertEqual(r["metadata_status"],"metadata_review_required")
        self.assertEqual(r["custody_phase"],"unavailable_hold")
        self.assertEqual(r["actual_azure_attempts"],0)
        self.assertEqual(r["decision"],"HOLD")
        for key in ("custody_candidate_available","f03_receipt_verified","reviewed_code_attested",
                    "runner_trust_verified","trusted_clock_verified","authoritative_reservation_verified",
                    "effective_permissions_verified","exact_version_worm_verified",
                    "independent_restore_domain_verified","fresh_head_custody_verified",
                    "independent_retention_verified","owner_authorized","live_dispatch","release"):
            self.assertIs(r[key],False)
        self.assertTrue(r["lifecycle_delete_action_observed"])
        self.assertIs(r["workload_metadata"]["versioning_enabled"],True)
        for private in (self.s.account_id,self.s.tenant,self.s.principal,self.s.nonce,self.pin,
                        self.d.reviewed_revision,"PRIVATE_IP"):
            self.assertNotIn(private,json.dumps(r))

    def test_pin_binds_scope_revision_and_distinct_domain(self):
        changed=(replace(self.d,workload=replace(self.s,nonce="b"*32)),
                 replace(self.d,workload=replace(self.s,container="other-container")),
                 replace(self.d,reviewed_revision="b"*40))
        for d in changed:
            self.assertNotEqual(workload_digest(d),self.pin)
            with self.assertRaises(Rejected):
                review_workload_only(d,self.pin,[])
        with self.assertRaises(Rejected):
            review_workload_only(self.d,fixture.plan_digest(self.s),[])
        for bad in (None,False,"invalid","A"*40,"a"*39):
            with self.assertRaises(Rejected):
                WorkloadDraft(self.s,bad)

    def test_unavailable_and_partial_observations_remain_unknown(self):
        for i in range(8):
            r=self.review(self.obs[:i])
            self.assertEqual(r["metadata_status"],"incomplete_or_unknown")
            self.assertFalse(r["custody_candidate_available"])
        self.assertIsNone(self.review([])["workload_metadata"]["shared_key_disabled"])
        fail=replace(self.obs[0],status=403,body=b"secret error")
        r=self.review([fail])
        self.assertEqual(r["workload"]["stop"],"metadata_unavailable")
        self.assertNotIn("secret error",json.dumps(r))

    def test_adverse_versioning_and_public_access_not_silently_green(self):
        for i,key,value in ((0,"allowSharedKeyAccess",True),(0,"allowBlobPublicAccess",True),
                            (1,"isVersioningEnabled",False),(2,"publicAccess","Blob")):
            body=fixture.body(self.s,i)
            body["properties"][key]=value
            obs=self.obs.copy()
            obs[i]=fixture.observation(self.s,i,body)
            self.assertEqual(self.review(obs)["metadata_status"],"adverse_workload_metadata")

    def test_unknown_lifecycle_is_not_no_deletion(self):
        obs=self.obs.copy()
        body=fixture.body(self.s,3)
        body["properties"]["policy"]["rules"]=[{"enabled":True,"definition":{"actions":{"unknown":{}}}}]
        obs[3]=fixture.observation(self.s,3,body)
        self.assertIsNone(self.review(obs)["lifecycle_delete_action_observed"])
        self.assertEqual(self.review(obs)["metadata_status"],"incomplete_or_unknown")
        body["properties"]["policy"]["rules"]=[]
        obs[3]=fixture.observation(self.s,3,body)
        self.assertIs(self.review(obs)["lifecycle_delete_action_observed"],False)
        self.assertFalse(self.review(obs)["exact_version_worm_verified"])

    def test_wrong_order_scope_and_after_stop_rejected(self):
        other=replace(self.s,nonce="b"*32)
        for obs in ([self.obs[1]], [fixture.observation(other,0)],
                    [replace(self.obs[0],status=404),self.obs[1]], self.obs+[self.obs[0]]):
            with self.assertRaises(Rejected):
                self.review(obs)

    def test_pair_is_not_workload_and_no_second_observation_parameter(self):
        second=fixture.scope(subscription=SUB2,principal=PRINCIPAL2,
                 account_id=fixture.ACCOUNT.replace(fixture.SUB,SUB2).replace("syntheticaccount","syntheticcustody"),
                 nonce="b"*32,not_before=fixture.NOW+300,expires=fixture.NOW+600)
        pair=CustodyPair(self.s,second)
        with self.assertRaises(Rejected):
            review_workload_only(pair,self.pin,[])
        with self.assertRaises(Rejected):
            review_workload_only(self.d,pair_digest(pair),[])
        with self.assertRaises(TypeError):
            review_workload_only(self.d,self.pin,[],[])


if __name__=="__main__":
    unittest.main()
