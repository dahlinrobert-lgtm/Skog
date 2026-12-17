"""Synthetic plan/census ZIPs; no network, authority or execution."""
import io
import json
import socket
import unittest
import warnings
import zipfile
from dataclasses import replace
from unittest.mock import patch

from scripts import rewetting_pilot_egress_review as review
from scripts import rewetting_pilot_egress_observation as census
from scripts import rewetting_pilot_plan_only as base
from scripts import rewetting_pilot_gate as gate
from test_rewetting_pilot_artifact_review import baseline,pack,expected,REV

EREV="b"*40
ERUN="987"
EART="654"


def report():
    return {
        "schema":"rewetting-egress-observation-v1","status":"local_census_only",
        "repository":base.REPOSITORY,"checkout_revision":EREV,"workflow_revision":EREV,
        "workflow_ref":f"{base.REPOSITORY}/{census.WORKFLOW}@{base.REF}",
        "run_id":ERUN,"run_attempt":"1","runner_environment":"github-hosted",
        "runner_os":"Linux","runner_arch":"X64","declared_plan_revision":REV,
        "declared_plan_sha256":base.sha256(gate.canonical_plan(REV)),
        "plan_artifact_retrieved_by_this_job":False,
        "observations":{
            "ipv4":{"status":"observed","up_nonreject_default_entries":1},
            "ipv6":{"status":"observed","up_nonreject_unqualified_default_entries":0},
            "capabilities":{"status":"observed","effective_cap_net_admin":False},
            "nss":{"status":"observed","files_token":True,"dns_token":True,"resolve_token":False},
            "resolver":{"status":"observed","nameserver_declarations":1,
                        "address_classes":{"loopback":1,"link_local":0,"global_unicast":0,"other":0}},
        },
        "all_local_observations_available":True,
        "environment_override_present":{key:False for key in base.OVERRIDES},
        "declared_candidate_transport_policy":{"authority":census.live.wire.HOST,"port":443,
                  "ipv4_only":True,"proxy":False,"redirects":False,"retries":0,"fallback":False},
        "dns_queries_performed":False,"network_probes_performed":False,"source_contact_performed":False,
        "firewall_policy_verified":False,"runner_egress_verified":False,"same_host_for_future_run_verified":False,
        "owner_approval_verified":False,"execution_allowed":False,"live_enabled":False,"publication_allowed":False,
    }


def egress(obj=None,extra=(),manifest=None):
    raw=base.canonical_json(report() if obj is None else obj)
    digest=base.sha256(raw)
    memory=io.BytesIO()
    with zipfile.ZipFile(memory,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("egress-observation.json",raw)
        z.writestr("SHA256SUMS",manifest if manifest is not None else f"{digest}  egress-observation.json\n")
        for key,value in extra:
            z.writestr(key,value)
    data=memory.getvalue()
    return data,review.EgressExpected(EREV,ERUN,"1",EART,len(data),base.sha256(data),digest)


class EgressReviewTests(unittest.TestCase):
    def setUp(self):
        for name in ("getaddrinfo","socket","create_connection"):
            guard=patch.object(socket,name,side_effect=AssertionError("network forbidden"))
            guard.start();self.addCleanup(guard.stop)
        self.plan=pack(baseline())
        self.expected=expected(self.plan)

    def verify(self,obj=None,**changes):
        raw,e=egress(obj)
        return review.review(self.plan,self.expected,raw,replace(e,**changes))

    def test_receipt_binds_two_independent_artifacts_no_permission(self):
        value=self.verify()
        self.assertEqual(value["plan"]["artifact_id"],self.expected.artifact_id)
        self.assertEqual(value["census"]["artifact_id"],EART)
        self.assertEqual(value["runner_decision"],"pending_explicit_choice")
        self.assertEqual(len(value["options"]),2)
        for flag in ("network_level_enforcement_verified","same_host_for_future_run_verified",
                     "trusted_owner_approval_verified","execution_allowed","live_enabled","publication_allowed"):
            self.assertIs(value[flag],False)

    def test_mismatched_census_contexts(self):
        for changes in ({"revision":"c"*40},{"run_id":"8"},{"run_attempt":"2"},
                        {"archive_sha256":"a"*64},{"report_sha256":"a"*64},{"archive_bytes":1}):
            with self.subTest(changes=changes),self.assertRaises(review.ReviewRejected):
                self.verify(**changes)

    def test_mismatched_plan_binding_and_overreach_rejected_even_rehashed(self):
        for changes in ({"declared_plan_revision":"c"*40},{"declared_plan_sha256":"d"*64},
                        {"execution_allowed":True},{"firewall_policy_verified":True},
                        {"runner_egress_verified":True},{"same_host_for_future_run_verified":True},
                        {"owner_approval_verified":True},{"network_probes_performed":True},
                        {"source_contact_performed":True},{"publication_allowed":True},
                        {"plan_artifact_retrieved_by_this_job":True},{"additional_data":"secret"}):
            with self.subTest(changes=changes),self.assertRaises(review.ReviewRejected):
                self.verify({**report(),**changes})

    def test_bad_declared_transport_rejected(self):
        value=report();value["declared_candidate_transport_policy"]["port"]=80
        with self.assertRaises(review.ReviewRejected):
            self.verify(value)

    def test_unknown_observation_is_not_zero_or_permission(self):
        value=report()
        value["observations"]["ipv4"]={"status":"unknown"}
        value["all_local_observations_available"]=False
        result=self.verify(value)
        self.assertIn("resolve_missing_local_observation",result["remaining_gates"])
        self.assertFalse(result["execution_allowed"])

    def test_unknown_inconsistent_summary_rejected(self):
        value=report();value["observations"]["ipv4"]={"status":"unknown"}
        with self.assertRaises(review.ReviewRejected):
            self.verify(value)

    def test_bad_observation_fields_and_counts_rejected(self):
        for key,row in (("ipv4",{"status":"observed","up_nonreject_default_entries":True}),
                        ("ipv6",{"status":"observed","up_nonreject_unqualified_default_entries":-1}),
                        ("capabilities",{"status":"observed","effective_cap_net_admin":0}),
                        ("nss",{"status":"observed","files_token":True,"dns_token":True,"resolve_token":False,"raw":"secret"}),
                        ("resolver",{"status":"observed","nameserver_declarations":5,
                                     "address_classes":{"loopback":1,"link_local":0,"global_unicast":0,"other":0}})):
            with self.subTest(key=key):
                value=report();value["observations"][key]=row
                with self.assertRaises(review.ReviewRejected):
                    self.verify(value)

    def test_override_presence_requires_review(self):
        value=report();value["environment_override_present"]["HTTP_PROXY"]=True
        self.assertIn("resolve_reported_environment_overrides",self.verify(value)["remaining_gates"])

    def test_bad_archive_members(self):
        for name in ("../egress-observation.json","other.json","egress-observation.json"):
            with self.subTest(name=name),warnings.catch_warnings():
                warnings.simplefilter("ignore")
                raw,e=egress(extra=((name,b"x"),))
                with self.assertRaises(review.ReviewRejected):
                    review.review(self.plan,self.expected,raw,e)

    def test_manifest_mismatch(self):
        raw,e=egress(manifest="invalid")
        with self.assertRaisesRegex(review.ReviewRejected,"census_manifest_mismatch"):
            review.review(self.plan,self.expected,raw,e)

    def test_reused_identity_rejected(self):
        for changes in ({"run_id":self.expected.run_id},{"artifact_id":self.expected.artifact_id}):
            with self.subTest(changes=changes),self.assertRaisesRegex(review.ReviewRejected,"reused_identity"):
                self.verify(**changes)

    def test_corrupted_plan_cannot_be_substituted(self):
        raw,e=egress()
        with self.assertRaises(review.ReviewRejected):
            review.review(self.plan+b"x",self.expected,raw,e)


if __name__=="__main__":
    unittest.main()
