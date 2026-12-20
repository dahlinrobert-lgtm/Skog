import json
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlparse, parse_qs

from scripts import pm037_owner_arm_role_diagnostic as m

IDS=[f"00000000-0000-0000-0000-{x:012d}" for x in range(1,6)]
SUB,TENANT,OWNER,APP,SP=IDS


def fixtures():
    return [
        {"id":SUB,"tenantId":TENANT,"state":"Enabled","environmentName":"AzureCloud","user":{"type":"user"}},
        {"id":OWNER},
        {"id":SP,"appId":APP,"displayName":m.PILOT_NAME,"appOwnerOrganizationId":TENANT,
         "accountEnabled":True,"appRoleAssignmentRequired":True,"servicePrincipalType":"Application"},
        {"value":[]}
    ]


class RoleDiagnosticTests(unittest.TestCase):
    def replay(self,rows,ids=IDS[:4]):
        calls=[]
        def runner(args):
            calls.append(args)
            item=rows[len(calls)-1]
            if isinstance(item,Exception):
                raise item
            return item
        r=m.diagnostic(*ids,runner=runner)
        serialized=json.dumps(r)
        for value in IDS:
            self.assertNotIn(value,serialized)
        for key in ("effective_permissions_verified","fresh_mfa_verified","independent_verifier_verified",
                    "independent_checkpoint_verified","approval_authority_verified","publication_authorized","execution_authorized"):
            self.assertIs(r[key],False)
        return r,calls

    def test_exact_four_reads(self):
        r,calls=self.replay(fixtures())
        self.assertEqual(len(calls),4)
        self.assertEqual(calls[0],["account","show"])
        for call in calls[1:]:
            self.assertEqual(call[:3],["rest","--method","get"])
            self.assertEqual(call[-2:],["--subscription",SUB])
        self.assertEqual([urlparse(c[4]).path for c in calls[1:]],["/v1.0/me",
            f"/v1.0/servicePrincipals(appId='{APP}')",
            f"/subscriptions/{SUB}/providers/Microsoft.Authorization/roleAssignments"])
        self.assertEqual(parse_qs(urlparse(calls[-1][4]).query),{"api-version":["2022-04-01"],"$filter":[f"principalId eq {SP}"]})
        self.assertEqual(r["status"],"metadata_observed_not_readiness")
        self.assertEqual(r["returned_subscription_role_count"],0)

    def test_guards_before_arm(self):
        for index,changes in [(0,{"tenantId":OWNER}),(0,{"environmentName":"AzureUSGovernment"}),
                              (1,{"id":SP}),(2,{"appOwnerOrganizationId":OWNER}),
                              (2,{"displayName":"other"}),(2,{"accountEnabled":False}),
                              (2,{"appRoleAssignmentRequired":False})]:
            rows=fixtures();rows[index].update(changes)
            r,calls=self.replay(rows)
            self.assertEqual(len(calls),index+1)
            self.assertEqual(r["status"],"held")
        r,calls=self.replay(fixtures(),ids=["invalid",TENANT,OWNER,APP])
        self.assertEqual(calls,[])

    def test_unknown_not_zero_and_no_pagination(self):
        for replacement,category in [
            ({"value":[],"nextLink":"https://private.invalid"},"pagination_or_continuation"),
            ({"value":[None]},"response_shape"),
            ({}, "response_shape"),
            ({"value":[{}]*101},"row_bound"),
            ({"value":[{"properties":{"principalId":OWNER}}]},"principal_mismatch"),
            (m.Hold("cli_nonzero","AuthorizationFailed"),"cli_nonzero"),
            (m.Hold("cli_timeout"),"cli_timeout")]:
            rows=fixtures();rows[3]=replacement
            r,calls=self.replay(rows)
            self.assertEqual(len(calls),4)
            self.assertIsNone(r["returned_subscription_role_count"])
            self.assertFalse(r["role_page_complete"])
            self.assertEqual(r["diagnostic_category"],category)
            self.assertNotIn("private.invalid",json.dumps(r))

    def test_positive_role_count_not_effective_access(self):
        rows=fixtures();rows[3]={"value":[{"properties":{"principalId":SP}}]}
        r,calls=self.replay(rows)
        self.assertEqual(r["returned_subscription_role_count"],1)
        self.assertTrue(r["role_page_complete"])
        self.assertFalse(r["effective_permissions_verified"])

    def test_sanitized_cli_error_token(self):
        for stderr,code in [(b"ERROR: AuthorizationFailed: secret ID", "AuthorizationFailed"),
                            (b"secret no known token",None),
                            (b"AuthorizationFailed InvalidFilter",None),
                            (b"xAuthorizationFailedx",None)]:
            with patch.object(m.subprocess,"run",return_value=SimpleNamespace(returncode=1,stdout=b"",stderr=stderr)):
                with self.assertRaises(m.Hold) as e:
                    m.cli(["account","show"])
                self.assertEqual(e.exception.category,"cli_nonzero")
                self.assertEqual(e.exception.code,code)
                self.assertNotIn("secret",str(e.exception))

    def test_cli_malformed_and_oversized(self):
        for raw,category in [(b"no json","invalid_json"),(b'{"x":1,"x":2}',"invalid_json"),
                             (b'{"x":NaN}',"invalid_json"),(b"[]","response_shape"),(b"x"*(m.MAX_BYTES+1),"response_oversized")]:
            with patch.object(m.subprocess,"run",return_value=SimpleNamespace(returncode=0,stdout=raw,stderr=b"")):
                with self.assertRaises(m.Hold) as e: m.cli(["account","show"])
                self.assertEqual(e.exception.category,category)

    def test_cli_timeout_and_unavailable(self):
        for exception,category in [(subprocess.TimeoutExpired("az",25),"cli_timeout"),(OSError("private"),"cli_unavailable")]:
            with patch.object(m.subprocess,"run",side_effect=exception):
                with self.assertRaises(m.Hold) as e: m.cli(["account","show"])
                self.assertEqual(e.exception.category,category)

    def test_cli_fixed_arguments_and_environment(self):
        with patch.object(m.subprocess,"run",return_value=SimpleNamespace(returncode=0,stdout=b"{}",stderr=b"")) as run:
            self.assertEqual(m.cli(["account","show"]),{})
            args,kwargs=run.call_args
            self.assertEqual(args[0],["az","account","show","--only-show-errors","--output","json"])
            self.assertEqual(kwargs["timeout"],25)
            self.assertEqual(kwargs["env"]["AZURE_EXTENSION_USE_DYNAMIC_INSTALL"],"no")


if __name__=="__main__":
    unittest.main()
