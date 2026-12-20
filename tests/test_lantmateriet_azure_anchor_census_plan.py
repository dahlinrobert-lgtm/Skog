"""Offline-only synthetic ARM plan/response reduction, no Azure calls."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from scripts.lantmateriet_azure_anchor_census_plan import (
    Scope,Observation,Rejected,requests,plan_digest,reduce_observations,MAX_BODY,
)

SUB="11111111-1111-1111-1111-111111111111"
TENANT="22222222-2222-2222-2222-222222222222"
PRINCIPAL="33333333-3333-3333-3333-333333333333"
ACCOUNT="/subscriptions/"+SUB+"/resourceGroups/synthetic-rg/providers/Microsoft.Storage/storageAccounts/syntheticaccount"
NOW=1797638400


def scope(**kw):
    data=dict(tenant=TENANT,subscription=SUB,principal=PRINCIPAL,account_id=ACCOUNT,
              container="synthetic-container",nonce="a"*32,not_before=NOW,expires=NOW+300)
    data.update(kw)
    return Scope(**data)


def row(s,kind="roleAssignments"):
    p={"scope":s,"condition":None,"principalId":PRINCIPAL,"principalType":"ServicePrincipal",
       "roleDefinitionId":"/subscriptions/"+SUB+"/providers/Microsoft.Authorization/roleDefinitions/"+TENANT,
       "isSystemProtected":True,"doNotApplyToChildScopes":False,
       "principals":[{"id":PRINCIPAL}],"excludePrincipals":[]}
    return {"id":s+"/providers/Microsoft.Authorization/"+kind+"/"+TENANT,"properties":p}


def body(s,i):
    req=requests(s)[i]
    if i>=4:
        k="roleAssignments" if i%2==0 else "denyAssignments"
        return {"value":[row(s.account_id if i<6 else s.container_id,k)]}
    props=(
        {"allowSharedKeyAccess":False,"isHnsEnabled":False,"supportsHttpsTrafficOnly":True,
         "immutableStorageWithVersioning":{"enabled":True},"publicNetworkAccess":"Disabled"},
        {"isVersioningEnabled":True,"deleteRetentionPolicy":{"enabled":True,"days":14},
         "containerDeleteRetentionPolicy":{"enabled":True,"days":14}},
        {"publicAccess":"None","immutableStorageWithVersioning":{"enabled":True},
         "hasImmutabilityPolicy":True,"hasLegalHold":False},
        {"policy":{"rules":[{"enabled":True,"definition":{"actions":{"version":{"delete":{"daysAfterCreationGreaterThan":90}}}}},
                            {"enabled":False,"definition":{"actions":{"baseBlob":{"tierToCool":{}}}}}]}},
    )[i]
    result={"id":req.path,"properties":props}
    if i==0:
        result["sku"]={"name":"Standard_ZRS"}
        props.update(allowBlobPublicAccess=False,networkAcls={"defaultAction":"Deny","ipRules":["PRIVATE_IP"]})
    return result


def observation(s,i,obj=None,**kw):
    if obj is None:
        obj=body(s,i)
    data=dict(plan_sha256=plan_digest(s),request_sha256=requests(s)[i].digest,
              observed_at=NOW+i,status=200,body=json.dumps(obj).encode())
    data.update(kw)
    return Observation(**data)


class CensusPlanTests(unittest.TestCase):
    def setUp(self):
        self.s=scope()
        for target in ("subprocess.run","socket.socket.connect","socket.getaddrinfo"):
            p=patch(target,side_effect=AssertionError("network/process forbidden"))
            p.start()
            self.addCleanup(p.stop)

    def test_exact_arm_get_routes_and_budget(self):
        rs=requests(self.s)
        self.assertEqual(len(rs),8)
        self.assertEqual(len({r.digest for r in rs}),8)
        self.assertEqual(rs[0].url,"https://management.azure.com"+ACCOUNT+"?api-version=2025-06-01")
        self.assertEqual(rs[1].path,ACCOUNT+"/blobServices/default")
        self.assertEqual(rs[2].path,self.s.container_id)
        self.assertEqual(rs[3].path,ACCOUNT+"/managementPolicies/default")
        self.assertTrue(all(r.url.endswith("api-version=2022-04-01&%24filter=atScope%28%29") for r in rs[4:]))
        self.assertFalse(any("listKeys" in r.url or ".blob.core." in r.url for r in rs))

    def test_exact_plan_identity_binds_scope_time_identity_nonce(self):
        d=plan_digest(self.s)
        for kw in ({"container":"other-container"},{"tenant":SUB},{"principal":SUB},
                   {"expires":NOW+250},{"nonce":"b"*32}):
            self.assertNotEqual(d,plan_digest(scope(**kw)))

    def test_invalid_scope_rejected(self):
        for kw in ({"container":"x/other"},{"container":"foo--bar"},{"container":"UPPER"},
                   {"account_id":ACCOUNT+"?a=b"},{"account_id":ACCOUNT.replace("synthetic-rg","..")},
                   {"subscription":TENANT},{"tenant":"token"},{"expires":NOW+301},
                   {"not_before":True},{"nonce":"x"*32}):
            with self.subTest(kw=kw),self.assertRaises(Rejected):
                scope(**kw)

    def test_full_metadata_still_hold_and_no_private_values(self):
        obs=[observation(self.s,i) for i in range(8)]
        r=reduce_observations(self.s,obs)
        self.assertEqual(r["coverage"],"all_responses_observed_unverified")
        self.assertEqual(r["decision"],"HOLD")
        for key in ("owner_authorized","effective_permissions_verified","exact_version_worm_verified",
                    "independent_restore_domain_verified","release"):
            self.assertIs(r[key],False)
        self.assertEqual(r["rows"][0]["metadata"]["redundancy_sku"],"Standard_ZRS")
        self.assertIs(r["rows"][0]["metadata"]["public_blob_access_allowed"],False)
        self.assertEqual(r["rows"][0]["metadata"]["default_network_action"],"Deny")
        self.assertNotIn("PRIVATE_IP",json.dumps(r))
        self.assertEqual(r["rows"][3]["metadata"]["delete_action_rules"],1)
        self.assertEqual(r["rows"][4]["metadata"]["role_definition_reference_count"],1)
        for secret in (ACCOUNT,SUB,TENANT,PRINCIPAL,"synthetic-container","syntheticaccount"):
            self.assertNotIn(secret,json.dumps(r))

    def test_empty_or_prefix_never_complete(self):
        for n in range(8):
            r=reduce_observations(self.s,[observation(self.s,i) for i in range(n)])
            self.assertEqual(r["coverage"],"partial")
            self.assertEqual(r["stop"],"missing_observations")

    def test_wrong_plan_request_order_or_replay_rejected(self):
        a,b=observation(self.s,0),observation(self.s,1)
        for obs in ([b,a],[a,a],[replace(a,plan_sha256="f"*64)],[replace(a,request_sha256="f"*64)]):
            with self.assertRaises(Rejected):
                reduce_observations(self.s,obs)

    def test_stale_future_or_out_of_order_time_rejected(self):
        for t in (NOW-1,NOW+300,True):
            with self.assertRaises(Rejected):
                reduce_observations(self.s,[observation(self.s,0,observed_at=t)])
        with self.assertRaises(Rejected):
            reduce_observations(self.s,[observation(self.s,0,observed_at=NOW+2),observation(self.s,1)])

    def test_unavailable_never_assumed_absent(self):
        for status in (401,403,404,429,503,302):
            r=reduce_observations(self.s,[observation(self.s,0,status=status,body=b"secret error")])
            self.assertEqual(r["stop"],"metadata_unavailable")
            self.assertNotIn("secret",json.dumps(r))

    def test_stop_no_followup_or_extra_requests(self):
        with self.assertRaises(Rejected):
            reduce_observations(self.s,[observation(self.s,0,status=403),observation(self.s,1)])
        with self.assertRaises(Rejected):
            reduce_observations(self.s,[observation(self.s,0)]*9)

    def test_wrong_resource_and_duplicate_json_rejected(self):
        for raw in (json.dumps({"id":ACCOUNT+"x","properties":{}}).encode(),
                    b'{"a":1,"a":2}',b'{"n":NaN}',b'\xff'):
            r=reduce_observations(self.s,[observation(self.s,0,body=raw)])
            self.assertEqual(r["stop"],"invalid_or_incomplete_metadata")

    def test_response_cap(self):
        r=reduce_observations(self.s,[observation(self.s,0,body=b"x"*(MAX_BODY+1))])
        self.assertEqual(r["stop"],"response_budget_exceeded")

    def test_pagination_not_followed(self):
        obs=[observation(self.s,i) for i in range(4)]
        obj=body(self.s,4)
        obj["nextLink"]="https://example.invalid/secret"
        r=reduce_observations(self.s,obs+[observation(self.s,4,obj)])
        self.assertEqual(r["stop"],"invalid_or_incomplete_metadata")
        self.assertNotIn("example.invalid",json.dumps(r))

    def test_duplicate_assignment_and_foreign_scope_invalid(self):
        obs=[observation(self.s,i) for i in range(4)]
        v=row(ACCOUNT)
        for rows in ([v,v],[row(ACCOUNT+"x")],[row(self.s.container_id)]):
            r=reduce_observations(self.s,obs+[observation(self.s,4,{"value":rows})])
            self.assertEqual(r["stop"],"invalid_or_incomplete_metadata")

    def test_assignment_cap(self):
        obs=[observation(self.s,i) for i in range(4)]
        r=reduce_observations(self.s,obs+[observation(self.s,4,{"value":[row(ACCOUNT)]*33})])
        self.assertEqual(r["stop"],"invalid_or_incomplete_metadata")

    def test_unknown_flags_not_promoted_to_false(self):
        obj=body(self.s,0)
        obj["properties"]={"allowSharedKeyAccess":"False"}
        r=reduce_observations(self.s,[observation(self.s,0,obj)])
        self.assertIsNone(r["rows"][0]["metadata"]["shared_key_allowed"])
        self.assertIsNone(r["rows"][0]["metadata"]["version_worm_enabled"])

    def test_unknown_role_definition_and_condition_kept(self):
        obs=[observation(self.s,i) for i in range(4)]
        v=row(ACCOUNT)
        v["properties"]["roleDefinitionId"]="unknown-identifier"
        v["properties"].pop("condition")
        r=reduce_observations(self.s,obs+[observation(self.s,4,{"value":[v]})])
        m=r["rows"][4]["metadata"]
        self.assertEqual(m["unknown_role_definition_references"],1)
        self.assertEqual(m["condition_counts"]["unknown"],1)
        self.assertNotIn("unknown-identifier",json.dumps(r))

    def test_management_group_scope_is_unverified(self):
        obs=[observation(self.s,i) for i in range(4)]
        v=row("/providers/Microsoft.Management/managementGroups/synthetic-group")
        r=reduce_observations(self.s,obs+[observation(self.s,4,{"value":[v]})])
        self.assertEqual(r["rows"][4]["metadata"]["status"],"page_observed_with_unknown_metadata")

    def test_lifecycle_missing_and_unknown_actions(self):
        obs=[observation(self.s,i) for i in range(3)]
        r=reduce_observations(self.s,obs+[observation(self.s,3,status=404)])
        self.assertEqual(r["stop"],"metadata_unavailable")
        obj=body(self.s,3)
        obj["properties"]["policy"]["rules"]=[{"enabled":True,"definition":{"actions":{"unknown":{}}}}]
        r=reduce_observations(self.s,obs+[observation(self.s,3,obj)])
        self.assertEqual(r["rows"][3]["metadata"]["unknown_action_rules"],1)


if __name__=="__main__":
    unittest.main()
