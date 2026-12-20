import json
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from urllib.parse import urlparse, parse_qs

from scripts import pm037_owner_identity_census as m

IDS=[f"00000000-0000-0000-0000-{x:012d}" for x in range(1,7)]
SUB,TENANT,OWNER,APP,OBJ,SP=IDS
ZERO="00000000-0000-0000-0000-000000000000"


def fixtures():
    return [
        {"id":SUB,"tenantId":TENANT,"state":"Enabled","environmentName":"AzureCloud","user":{"type":"user"}},
        {"id":OWNER},
        {"id":OBJ,"appId":APP,"displayName":m.PILOT_NAME,"signInAudience":"AzureADMyOrg",
         "requiredResourceAccess":[],"publicClient":{"redirectUris":[]},"web":{"redirectUris":[]},"spa":{"redirectUris":[]}},
        {"id":SP,"appId":APP,"appOwnerOrganizationId":TENANT,"servicePrincipalType":"Application",
         "accountEnabled":True,"appRoleAssignmentRequired":True},
        {"value":[{"principalId":OWNER,"principalType":"User","appRoleId":ZERO,"resourceId":SP}]},
        {"value":[]},{"value":[]},{"value":[]}
    ]


class PM037OwnerIdentityCensusTests(unittest.TestCase):
    def run_census(self,rows,ids=IDS[:4]):
        calls=[]
        def runner(args):
            calls.append(args)
            item=rows[len(calls)-1]
            if isinstance(item,Exception):
                raise item
            return item
        report=m.census(*ids,runner=runner)
        serialized=json.dumps(report)
        for value in IDS:
            self.assertNotIn(value,serialized)
        for k in ("fresh_mfa_verified","effective_permissions_verified",
                  "independent_verifier_verified","independent_checkpoint_verified",
                  "approval_authority_verified","person_independence_verified",
                  "publication_authorized","execution_authorized"):
            self.assertIs(report[k],False)
        return report,calls

    def test_exact_calls_complete_and_no_authority(self):
        r,calls=self.run_census(fixtures())
        self.assertEqual(r["status"],"metadata_observed_not_readiness")
        self.assertEqual(len(calls),8)
        self.assertEqual(calls[0],["account","show"])
        paths=[]
        for call in calls[1:]:
            self.assertEqual(call[:3],["rest","--method","get"])
            self.assertEqual(call[-2:],["--subscription",SUB])
            url=urlparse(call[4])
            self.assertEqual(url.scheme,"https")
            paths.append(url.path)
        self.assertEqual(paths,["/v1.0/me",f"/v1.0/applications(appId='{APP}')",
            f"/v1.0/servicePrincipals(appId='{APP}')",f"/v1.0/servicePrincipals/{SP}/appRoleAssignedTo",
            f"/v1.0/servicePrincipals/{SP}/appRoleAssignments",f"/v1.0/servicePrincipals/{SP}/oauth2PermissionGrants",
            f"/subscriptions/{SUB}/providers/Microsoft.Authorization/roleAssignments"])
        self.assertEqual(parse_qs(urlparse(calls[-1][4]).query)["$filter"],[f"principalId eq {SP}"])
        self.assertIs(r["only_owner_default_assignment"],True)
        self.assertEqual(r["returned_subscription_role_count"],0)
        self.assertIs(r["credential_metadata_checked"],False)

    def test_wrong_context_stops_before_graph(self):
        for patch_values in [{"tenantId":APP},{"id":APP},{"environmentName":"AzureUSGovernment"},
                             {"state":"Disabled"},{"user":{"type":"servicePrincipal"}}]:
            rows=fixtures(); rows[0].update(patch_values)
            r,calls=self.run_census(rows)
            self.assertEqual(len(calls),1)
            self.assertIs(r["metadata_complete"],False)
        r,calls=self.run_census(fixtures(),ids=["invalid",TENANT,OWNER,APP])
        self.assertEqual(calls,[])

    def test_wrong_owner_app_and_service_principal_stops(self):
        for index,patch_values in [(1,{"id":SP}),(2,{"displayName":"other"}),(2,{"signInAudience":"AzureADMultipleOrgs"}),
                                   (3,{"appOwnerOrganizationId":OWNER}),(3,{"appId":OWNER}),
                                   (3,{"accountEnabled":"true"})]:
            rows=fixtures(); rows[index].update(patch_values)
            r,calls=self.run_census(rows)
            self.assertEqual(len(calls),index+1)
            self.assertEqual(r["status"],"held")

    def test_pagination_denial_malformed_unknown_not_zero(self):
        for index,field in [(4,"incoming_assignment_count"),(5,"outgoing_app_role_count"),
                            (6,"delegated_grant_count"),(7,"returned_subscription_role_count")]:
            for replacement in [{"value":[],"@odata.nextLink":"https://evil.invalid"}, {"value":[None]},m.Hold("private secret")]:
                rows=fixtures();rows[index]=replacement
                r,calls=self.run_census(rows)
                self.assertEqual(len(calls),index+1)
                self.assertIsNone(r[field])
                self.assertNotIn("secret",json.dumps(r))

    def test_foreign_principal_and_nonempty_are_distinct(self):
        rows=fixtures()
        rows[7]={"value":[{"properties":{"principalId":OWNER}}]}
        r,calls=self.run_census(rows)
        self.assertIsNone(r["returned_subscription_role_count"])
        rows=fixtures()
        rows[4]["value"][0]["principalType"]="Group"
        rows[5]={"value":[{"principalId":SP,"resourceId":OBJ,"appRoleId":APP}]}
        rows[6]={"value":[{"clientId":SP,"resourceId":OBJ}]}
        rows[7]={"value":[{"properties":{"principalId":SP}}]}
        r,calls=self.run_census(rows)
        self.assertIs(r["only_owner_default_assignment"],False)
        self.assertEqual(r["outgoing_app_role_count"],1)
        self.assertEqual(r["delegated_grant_count"],1)
        self.assertEqual(r["returned_subscription_role_count"],1)
        self.assertIs(r["metadata_complete"],True)

    def test_cli_no_raw_error_and_timeout(self):
        with patch.object(m.subprocess,"run",return_value=SimpleNamespace(returncode=1,stdout=b"secret",stderr=b"secret")) as run:
            with self.assertRaisesRegex(m.Hold,"cli_failed_or_oversized"):
                m.cli(["account","show"])
            args,kwargs=run.call_args
            self.assertEqual(args[0],["az","account","show","--only-show-errors","--output","json"])
            self.assertEqual(kwargs["timeout"],25)
            self.assertEqual(kwargs["env"]["AZURE_EXTENSION_USE_DYNAMIC_INSTALL"],"no")
        with patch.object(m.subprocess,"run",return_value=SimpleNamespace(returncode=0,stdout=b"x"*(m.MAX_BYTES+1),stderr=b"")):
            with self.assertRaises(m.Hold): m.cli(["account","show"])


if __name__=="__main__":
    unittest.main()
