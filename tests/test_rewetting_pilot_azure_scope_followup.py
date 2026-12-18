"""Bounded container-scope ARM metadata census, entirely mocked."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import rewetting_pilot_azure_custody_inventory as inventory

SUB="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
BASE="/subscriptions/"+SUB
RG=BASE+"/resourceGroups/privategroup"
RID=RG+"/providers/Microsoft.Storage/storageAccounts/privateaccount"
PREFIX=RID+"/blobServices/default/containers"
TARGET=PREFIX+"/privatecontainer0"
PID="12345678-2222-3333-4444-555555555555"


def row(scope,kind,n,**props):
    return {"id":scope.rstrip("/")+"/providers/Microsoft.Authorization/"+kind+
            f"/12345678-aaaa-bbbb-cccc-{n:012d}",
            "properties":{"scope":scope,**props}}


def fixtures():
    active={"id":SUB,"state":"Enabled","environment":"AzureCloud"}
    account={"value":[{"id":RID,"location":"swedencentral","kind":"StorageV2"}]}
    containers={"value":[{"id":PREFIX+f"/privatecontainer{i}","name":f"privatecontainer{i}",
                          "properties":{"hasImmutabilityPolicy":i==0}} for i in range(9)]}
    roles={"value":[row(TARGET,"roleAssignments",1,principalId=PID,principalType="ServicePrincipal",
                       condition="PRIVATE_CONDITION"),
                    row(RID,"roleAssignments",2,principalId=PID,principalType="User",condition=None),
                    row(RG,"roleAssignments",3,principalId=PID,principalType="Group",condition=None),
                    row(BASE,"roleAssignments",4,principalId=PID,principalType="User",condition=None)]}
    denies={"value":[row(BASE,"denyAssignments",5,condition=None,isSystemProtected=True,
                         doNotApplyToChildScopes=True,principals=[{"id":PID}],
                         excludePrincipals=[]),
                     row(TARGET,"denyAssignments",6,condition="PRIVATE_CONDITION",isSystemProtected=False,
                         doNotApplyToChildScopes=False,principals=[{"id":PID}],
                         excludePrincipals=[{"id":PID}])]}
    return [active,account,containers,roles,denies]


class ScopeFollowupTests(unittest.TestCase):
    def collect(self,responses,sub=SUB):
        with patch.object(inventory,"_az",side_effect=responses) as az:
            report=inventory.collect_scope_followup(sub)
        for flag in ("group_membership_verified","pim_verified","management_group_ancestry_verified",
                     "principal_mapping_verified","effective_permissions_verified",
                     "independent_custody_verified","provider_selected","provisioning_authorized",
                     "source_contact_authorized","execution_allowed"):
            self.assertIs(report[flag],False)
        raw=json.dumps(report,sort_keys=True)
        for secret in (SUB,PID,"privategroup","privateaccount","privatecontainer","PRIVATE_CONDITION",
                       "evil.invalid","12345678-aaaa"):
            self.assertNotIn(secret,raw)
        return report,az.call_args_list

    def test_exact_five_calls_and_aggregate_counts(self):
        r,calls=self.collect(fixtures())
        self.assertEqual(len(calls),5)
        self.assertEqual(calls[0].args[0],["account","show","--query","{id:id,state:state,environment:environmentName}"])
        paths=[BASE+"/providers/Microsoft.Storage/storageAccounts?api-version=2025-06-01",
               PREFIX+"?api-version=2025-06-01",
               TARGET+"/providers/Microsoft.Authorization/roleAssignments?api-version=2022-04-01&%24filter=atScope%28%29",
               TARGET+"/providers/Microsoft.Authorization/denyAssignments?api-version=2022-04-01&%24filter=atScope%28%29"]
        for call,path in zip(calls[1:],paths,strict=True):
            self.assertEqual(call.args[0],["rest","--method","get","--url",inventory.ARM+path,"--subscription",SUB])
        self.assertEqual(r["status"],"scope_metadata_observed_not_effective_access")
        role=r["role_assignment_metadata"]
        self.assertEqual(role["count"],4)
        self.assertEqual([role["scope_counts"][s] for s in ("container","account","resource_group","subscription")],[1]*4)
        self.assertEqual(role["principal_type_counts"]["User"],2)
        self.assertEqual(role["condition_counts"]["present"],1)
        deny=r["deny_assignment_metadata"]
        self.assertEqual(deny["count"],2)
        self.assertEqual(deny["isSystemProtected_counts"],{"true":1,"false":1,"unknown":0})
        self.assertEqual(deny["excludePrincipals_presence_counts"],{"present":1,"absent":1,"unknown":0})

    def test_empty_pages_not_effective_deny_or_absence_proof(self):
        f=fixtures();f[3]={"value":[]};f[4]={"value":[]}
        r,_=self.collect(f)
        self.assertEqual(r["role_assignment_metadata"]["count"],0)
        self.assertEqual(r["deny_assignment_metadata"]["count"],0)
        self.assertFalse(r["effective_permissions_verified"])

    def test_unknown_fields_and_unverified_ancestors(self):
        f=fixtures()
        f[3]["value"].append(row("/providers/Microsoft.Management/managementGroups/privategroup",
                                  "roleAssignments",8,principalId=PID,principalType="Alien"))
        f[4]["value"].append(row("/","denyAssignments",9))
        r,_=self.collect(f)
        self.assertEqual(r["status"],"scope_metadata_incomplete")
        self.assertEqual(r["role_assignment_metadata"]["scope_counts"]["management_group_unverified"],1)
        self.assertEqual(r["role_assignment_metadata"]["principal_type_counts"]["unknown"],1)
        self.assertEqual(r["deny_assignment_metadata"]["scope_counts"]["tenant_root_unverified"],1)
        self.assertEqual(r["deny_assignment_metadata"]["excludePrincipals_presence_counts"]["unknown"],1)

    def test_unavailable_paginated_overcap_independent_pages(self):
        for bad in (None,{"value":[],"nextLink":"https://evil.invalid"}, {"value":[{}]*33}):
            f=fixtures();f[3]=bad
            r,calls=self.collect(f)
            self.assertEqual(len(calls),5)
            self.assertEqual(r["status"],"scope_metadata_incomplete")
            self.assertIsNone(r["role_assignment_metadata"]["count"])
            self.assertEqual(r["deny_assignment_metadata"]["count"],2)
        f=fixtures();f[4]=None
        r,_=self.collect(f)
        self.assertEqual(r["role_assignment_metadata"]["count"],4)
        self.assertIsNone(r["deny_assignment_metadata"]["count"])

    def test_invalid_assignment_ids_scope_and_duplicates(self):
        for mode in ("foreign_scope","wrong_scope_id","duplicate","descendant","wrong_kind"):
            f=fixtures();a=f[3]["value"][0]
            if mode=="foreign_scope": a["properties"]["scope"]=BASE.replace(SUB,"bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee")
            if mode=="wrong_scope_id": a["id"]=a["id"].replace(TARGET,RID)
            if mode=="duplicate": f[3]["value"].append(a)
            if mode=="descendant": a["properties"]["scope"]=TARGET+"/blobs/secret"
            if mode=="wrong_kind": a["id"]=a["id"].replace("roleAssignments","denyAssignments")
            r,calls=self.collect(f)
            self.assertEqual(len(calls),5)
            self.assertEqual(r["role_assignment_metadata"],{"status":"invalid_assignment_metadata","count":None})

    def test_wrong_active_context_stops_early(self):
        f=fixtures()
        _,calls=self.collect([],"invalid")
        self.assertEqual(len(calls),0)
        for changes in ({"environment":"AzureChinaCloud"},{"state":"Disabled"},{"id":PID}):
            r,calls=self.collect([{**f[0],**changes}])
            self.assertEqual(len(calls),1)
            self.assertEqual(r["status"],"stopped")

    def test_account_shape_guard(self):
        for mode in ("extra","page","wrong_kind","wrong_region","foreign"):
            f=fixtures()
            if mode=="extra": f[1]["value"].append(f[1]["value"][0])
            if mode=="page": f[1]["nextLink"]="https://evil.invalid"
            if mode=="wrong_kind": f[1]["value"][0]["kind"]="BlobStorage"
            if mode=="wrong_region": f[1]["value"][0]["location"]="other"
            if mode=="foreign": f[1]["value"][0]["id"]=RID.replace(SUB,PID)
            r,calls=self.collect(f)
            self.assertEqual(len(calls),2)
            self.assertEqual(r["status"],"account_shape_unconfirmed")

    def test_container_shape_guard_all_rows(self):
        for mode in ("duplicate","extra","page","unsafe_name","id_mismatch","two_flags","unknown_flag"):
            f=fixtures()
            if mode=="duplicate": f[2]["value"][1]=f[2]["value"][2]
            if mode=="extra": f[2]["value"].append(f[2]["value"][0])
            if mode=="page": f[2]["nextLink"]="https://evil.invalid"
            if mode=="unsafe_name": f[2]["value"][1]["name"]="../evil"
            if mode=="id_mismatch": f[2]["value"][1]["id"]=TARGET
            if mode=="two_flags": f[2]["value"][1]["properties"]["hasImmutabilityPolicy"]=True
            if mode=="unknown_flag": f[2]["value"][1]["properties"]["hasImmutabilityPolicy"]=None
            r,calls=self.collect(f)
            self.assertEqual(len(calls),3)
            self.assertEqual(r["status"],"container_shape_unconfirmed")

    def test_deny_shape_and_unknown_list(self):
        f=fixtures()
        f[4]["value"][0]["properties"]["excludePrincipals"]=[{"id":"PRIVATE_CONDITION"}]
        r,_=self.collect(f)
        self.assertEqual(r["deny_assignment_metadata"]["excludePrincipals_presence_counts"]["unknown"],1)
        self.assertEqual(r["status"],"scope_metadata_incomplete")

    def test_cli_mode_mutually_exclusive_and_opt_in(self):
        argv=["inventory","--subscription",SUB,"--confirm-private-subscription","--scope-followup"]
        with patch.object(sys,"argv",argv),patch.object(inventory,"collect_scope_followup",
              return_value={"status":"scope_metadata_observed_not_effective_access"}) as collect,              patch("builtins.print"):
            self.assertEqual(inventory.main(),0)
        collect.assert_called_once_with(SUB)
        with patch.object(sys,"argv",argv+["--role-followup"]),patch("sys.stderr"),self.assertRaises(SystemExit):
            inventory.main()
