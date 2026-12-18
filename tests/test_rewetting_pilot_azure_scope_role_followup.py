"""Role-definition pattern review of exact owner-observed five-row shape."""
import json
import sys
import unittest
from unittest.mock import patch

import test_rewetting_pilot_azure_scope_followup as scope
import test_rewetting_pilot_azure_role_followup as role

inventory=scope.inventory
SUB=scope.SUB
BASE=scope.BASE
ROLE1=role.ROLE1
ROLE2=role.ROLE2
ROLE3=BASE+"/providers/Microsoft.Authorization/roleDefinitions/12345678-9999-9999-9999-123456789012"


def fixtures():
    f=scope.fixtures()
    f[3]={"value":[
        scope.row(scope.TARGET,"roleAssignments",1,principalId=scope.PID,principalType="ServicePrincipal",condition=None,roleDefinitionId=ROLE1),
        scope.row(scope.TARGET,"roleAssignments",2,principalId=scope.PID,principalType="ServicePrincipal",condition=None,roleDefinitionId=ROLE2),
        scope.row(scope.TARGET,"roleAssignments",3,principalId=scope.PID,principalType="ServicePrincipal",condition=None,roleDefinitionId=ROLE1),
        scope.row(scope.RID,"roleAssignments",4,principalId=scope.PID,principalType="ServicePrincipal",condition=None,roleDefinitionId=ROLE3),
        scope.row(scope.BASE,"roleAssignments",5,principalId=scope.PID,principalType="User",condition=None,roleDefinitionId=ROLE3)]}
    f[4]={"value":[]}
    defs={
        ROLE1:{"id":ROLE1,"properties":{"roleName":"PRIVATE_ROLE","permissions":[role.permission(["*"],["*/delete"],["*"],["*/delete"])]}},
        ROLE2:{"id":ROLE2,"properties":{"permissions":[role.permission(["*/read"])]}},
        ROLE3:{"id":ROLE3,"properties":{"permissions":[role.permission(["Microsoft.Storage/*"])]}},
    }
    return f,[defs[p] for p in sorted(defs)]


class ScopeRoleTests(unittest.TestCase):
    def collect(self,responses):
        with patch.object(inventory,"_az",side_effect=responses) as az:
            r=inventory.collect_scope_role_followup(SUB)
        for key in ("scope_applicability_evaluated","effective_permissions_verified",
                    "independent_custody_verified","provider_selected","provisioning_authorized",
                    "group_membership_verified","pim_verified","principal_mapping_verified",
                    "management_group_ancestry_verified","source_contact_authorized","execution_allowed"):
            self.assertIs(r[key],False)
        raw=json.dumps(r)
        for secret in (SUB,scope.PID,"privateaccount","privatecontainer","privategroup",
                       "PRIVATE_ROLE","PRIVATE_CONDITION","evil.invalid",ROLE1,ROLE2,ROLE3):
            self.assertNotIn(secret,raw)
        return r,az.call_args_list

    def test_exact_shape_dedup_classes_by_scope(self):
        f,defs=fixtures()
        r,calls=self.collect(f+defs)
        self.assertEqual(len(calls),8)
        self.assertEqual(r["status"],"scope_role_patterns_observed_not_effective_access")
        self.assertEqual(r["distinct_definitions_requested"],3)
        for call,path in zip(calls[5:],sorted((ROLE1,ROLE2,ROLE3)),strict=True):
            self.assertEqual(call.args[0],["rest","--method","get","--url",inventory.ARM+path+"?api-version=2022-04-01","--subscription",SUB])
        c=r["potential_operation_counts_by_assignment_scope"]
        self.assertEqual(c["container"]["blob_write"],{"pattern_allows":2,"pattern_not_granted":1,"unknown":0})
        self.assertEqual(c["container"]["blob_delete"],{"pattern_allows":0,"pattern_not_granted":3,"unknown":0})
        self.assertEqual(c["container"]["key_list"]["pattern_allows"],2)  # pattern only, not scope-applicable!
        self.assertEqual(c["account"]["key_list"]["pattern_allows"],1)
        self.assertEqual(c["subscription"]["blob_write"]["pattern_allows"],0)

    def test_exact_five_distinct_definitions_max_ten_calls(self):
        f,_=fixtures()
        paths=[BASE+"/providers/Microsoft.Authorization/roleDefinitions/12345678-abcd-efab-cdef-"+f"{i:012d}" for i in range(5)]
        for row,p in zip(f[3]["value"],paths,strict=True):
            row["properties"]["roleDefinitionId"]=p
        defs=[{"id":p,"properties":{"permissions":[role.permission(["*/read"])]}} for p in sorted(paths)]
        r,calls=self.collect(f+defs)
        self.assertEqual(len(calls),10)
        self.assertEqual(r["distinct_definitions_requested"],5)

    def test_changed_shape_never_reads_definitions(self):
        for mode in ("count","scope","principal","condition","deny","deny_page","role_page","role_denied"):
            f,_=fixtures()
            if mode=="count": f[3]["value"].pop()
            if mode=="scope": f[3]["value"][0]=scope.row(scope.RG,"roleAssignments",9,principalId=scope.PID,principalType="ServicePrincipal",condition=None,roleDefinitionId=ROLE1)
            if mode=="principal": f[3]["value"][0]["properties"]["principalType"]="Group"
            if mode=="condition": f[3]["value"][0]["properties"]["condition"]="PRIVATE_CONDITION"
            if mode=="deny": f[4]=scope.fixtures()[4]
            if mode=="deny_page": f[4]["nextLink"]="https://evil.invalid"
            if mode=="role_page": f[3]["nextLink"]="https://evil.invalid"
            if mode=="role_denied": f[3]=None
            r,calls=self.collect(f)
            self.assertEqual(len(calls),5)
            self.assertEqual(r["status"],"scope_role_shape_unconfirmed")
            self.assertIsNone(r["potential_operation_counts_by_assignment_scope"])

    def test_invalid_definition_reference_all_checked_before_get(self):
        for path in (ROLE1.replace(SUB,scope.PID),ROLE2+"?secret",None,"https://evil.invalid"):
            f,_=fixtures()
            f[3]["value"][-1]["properties"]["roleDefinitionId"]=path
            r,calls=self.collect(f)
            self.assertEqual(len(calls),5)
            self.assertEqual(r["status"],"scope_role_definition_reference_unconfirmed")

    def test_denied_or_mismatched_definition_unknown_in_its_rows(self):
        for value in (None,{"id":ROLE3,"properties":{"permissions":[role.permission(["*"])]}},
                      {"id":ROLE2,"properties":{"permissions":[{"actions":["*"]}]}}):
            f,defs=fixtures()
            # First in lexical order is tenant ROLE2.
            defs[0]=value
            r,calls=self.collect(f+defs)
            self.assertEqual(len(calls),8)
            self.assertEqual(r["status"],"scope_role_patterns_incomplete")
            c=r["potential_operation_counts_by_assignment_scope"]
            self.assertEqual(c["container"]["key_list"]["unknown"],1)
            self.assertEqual(c["account"]["key_list"]["unknown"],0)

    def test_wrong_active_context_no_role_calls(self):
        f,_=fixtures()
        f[0]["state"]="Disabled"
        r,calls=self.collect(f)
        self.assertEqual(len(calls),1)
        self.assertEqual(r["status"],"scope_role_shape_unconfirmed")

    def test_cli_mode_opt_in_mutually_exclusive(self):
        argv=["inventory","--subscription",SUB,"--confirm-private-subscription","--scope-role-followup"]
        with patch.object(sys,"argv",argv),patch.object(inventory,"collect_scope_role_followup",
              return_value={"status":"scope_role_patterns_observed_not_effective_access"}) as collect,patch("builtins.print"):
            self.assertEqual(inventory.main(),0)
        collect.assert_called_once_with(SUB)
        with patch.object(sys,"argv",argv+["--scope-followup"]),patch("sys.stderr"),self.assertRaises(SystemExit):
            inventory.main()
