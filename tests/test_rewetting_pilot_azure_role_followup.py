"""Offline role-definition pattern census, never an effective-access assertion."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rewetting_pilot_azure_custody_inventory as inventory

SUB = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
BASE = "/subscriptions/" + SUB
RID = BASE + "/resourceGroups/private/providers/Microsoft.Storage/storageAccounts/privateaccount"
ROLE1 = BASE + "/providers/Microsoft.Authorization/roleDefinitions/11111111-2222-3333-4444-555555555555"
ROLE2 = "/providers/Microsoft.Authorization/roleDefinitions/66666666-7777-8888-9999-000000000000"


def permission(actions=(), not_actions=(), data=(), not_data=()):
    return {"actions":list(actions),"notActions":list(not_actions),
            "dataActions":list(data),"notDataActions":list(not_data)}


def fixtures():
    active = {"id":SUB,"state":"Enabled","environment":"AzureCloud"}
    account = {"value":[{"id":RID,"location":"swedencentral","kind":"StorageV2"}]}
    assignments = {"value":[
        {"id":RID+"/providers/Microsoft.Authorization/roleAssignments/12345678-2222-3333-4444-555555555555",
         "properties":{"scope":RID,"roleDefinitionId":ROLE1,"principalId":"PRIVATE_PRINCIPAL"}},
        {"id":BASE+"/providers/Microsoft.Authorization/roleAssignments/12345678-7777-8888-9999-000000000000",
         "properties":{"scope":BASE,"roleDefinitionId":ROLE2,"condition":"PRIVATE_CONDITION"}}]}
    role1 = {"id":ROLE1,"properties":{"roleName":"PRIVATE_ROLE","permissions":[
        permission(["MICROSOFT.STORAGE/*"],["*/listkeys/action"],["*"],["*/delete"]),
        permission(["Microsoft.Storage/storageAccounts/listKeys/action"])]}}
    role2 = {"id":ROLE2,"properties":{"permissions":[permission(["*/read"],[],[],[])]}}
    # sorted tenant path first.
    return active, account, assignments, role2, role1


class RoleFollowupTests(unittest.TestCase):
    def collect(self, responses, sub=SUB):
        with patch.object(inventory,"_az",side_effect=responses) as az:
            report=inventory.collect_role_followup(sub)
        for flag in ("effective_permissions_verified","independent_custody_verified","provider_selected",
                     "provisioning_authorized","source_contact_authorized","execution_allowed"):
            self.assertIs(report[flag],False)
        for secret in (SUB,"privateaccount","PRIVATE_","11111111-2222","66666666-7777"):
            self.assertNotIn(secret,str(report))
        return report, az.call_args_list

    def test_exact_five_calls_and_plane_separation(self):
        report,calls=self.collect(fixtures())
        self.assertEqual(len(calls),5)
        self.assertEqual(calls[0].args[0],["account","show","--query","{id:id,state:state,environment:environmentName}"])
        paths=[BASE+"/providers/Microsoft.Storage/storageAccounts?api-version=2025-06-01",
               RID+"/providers/Microsoft.Authorization/roleAssignments?api-version=2022-04-01&%24filter=atScope%28%29",
               ROLE2+"?api-version=2022-04-01",ROLE1+"?api-version=2022-04-01"]
        for call,path in zip(calls[1:],paths):
            self.assertEqual(call.args[0],["rest","--method","get","--url",inventory.ARM+path,"--subscription",SUB])
        self.assertEqual(report["status"],"role_patterns_observed_not_effective_access")
        c=report["potential_operation_counts"]
        for name in ("key_list","restore","account_write","blob_write"):
            self.assertEqual(c[name],{"pattern_allows":1,"pattern_not_granted":1,"unknown":0})
        for name in ("role_assignment_write","blob_delete"):
            self.assertEqual(c[name],{"pattern_allows":0,"pattern_not_granted":2,"unknown":0})

    def test_same_definition_once_counts_assignments(self):
        a,b,c,_,r=fixtures()
        c["value"][1]["properties"]["roleDefinitionId"]=ROLE1
        report,calls=self.collect([a,b,c,r])
        self.assertEqual(len(calls),4)
        self.assertEqual(report["distinct_definitions_requested"],1)
        self.assertEqual(report["potential_operation_counts"]["key_list"]["pattern_allows"],2)

    def test_invalid_assignment_stops_before_definition_reads(self):
        for mode in ("foreign_scope","foreign_role","bad_path","duplicate_id","page","count","wrong_scope_id"):
            a,b,c,*_=fixtures()
            row=c["value"][1]
            if mode=="foreign_scope": row["properties"]["scope"]="/providers/Microsoft.Management/managementGroups/private"
            if mode=="foreign_role": row["properties"]["roleDefinitionId"]=ROLE1.replace(SUB,"bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee")
            if mode=="bad_path": row["properties"]["roleDefinitionId"]=ROLE2+"?secret"
            if mode=="duplicate_id": c["value"][1]=c["value"][0]
            if mode=="page": c["nextLink"]="https://evil.invalid"
            if mode=="count": c["value"].pop()
            if mode=="wrong_scope_id": row["id"]=row["id"].replace(BASE,RID)
            report,calls=self.collect([a,b,c])
            self.assertEqual(len(calls),3,mode)
            self.assertIsNone(report["potential_operation_counts"])

    def test_denial_or_malformed_role_is_unknown_not_negative(self):
        for mode in ("denial","foreign","missing","invalid_pattern","overcap"):
            a,b,c,r2,r1=fixtures()
            if mode=="denial": r1=None
            if mode=="foreign": r1["id"]=ROLE2
            if mode=="missing": del r1["properties"]["permissions"][0]["notActions"]
            if mode=="invalid_pattern": r1["properties"]["permissions"][0]["actions"]=["[abc]"]
            if mode=="overcap": r1["properties"]["permissions"][0]["actions"]=["*"]*1001
            report,calls=self.collect([a,b,c,r2,r1])
            self.assertEqual(len(calls),5)
            self.assertEqual(report["status"],"role_metadata_incomplete")
            self.assertEqual(report["potential_operation_counts"]["key_list"],
                             {"pattern_allows":0,"pattern_not_granted":1,"unknown":1})

    def test_account_and_subscription_fail_closed(self):
        a,b,*_=fixtures()
        report,calls=self.collect([], "invalid")
        self.assertEqual(len(calls),0)
        report,calls=self.collect([dict(a,environment="AzureChinaCloud")])
        self.assertEqual(len(calls),1)
        report,calls=self.collect([a,dict(b,nextLink="https://evil.invalid")])
        self.assertEqual(len(calls),2)

    def test_not_actions_do_not_cancel_other_blocks_or_data_actions(self):
        role={"id":ROLE1,"properties":{"permissions":[permission(["*"],["*/write"],["*"],[]),
                                                     permission(["Microsoft.Authorization/roleAssignments/write"])]}}
        result=inventory._role_probe_result(role,ROLE1)
        self.assertTrue(result["role_assignment_write"])
        self.assertTrue(result["blob_write"])
        self.assertFalse(result["account_write"])


if __name__=="__main__":
    unittest.main()
