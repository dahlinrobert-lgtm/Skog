"""Offline-only checks of bounded policy metadata rediscovery."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rewetting_pilot_azure_custody_inventory as inventory

SUB = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
RID = f"/subscriptions/{SUB}/resourceGroups/private/providers/Microsoft.Storage/storageAccounts/privateaccount"
PREFIX = RID + "/blobServices/default/containers"
NAME = "private-container"
POLICY = PREFIX + "/" + NAME + "/immutabilityPolicies/default"


def fixture():
    active = {"id": SUB, "state": "Enabled", "environment": "AzureCloud"}
    account = {"id": RID, "location": "swedencentral", "kind": "StorageV2"}
    containers = [{"id": PREFIX + "/" + NAME, "name": NAME,
                   "properties": {"hasImmutabilityPolicy": True}}]
    containers.extend({"id": PREFIX + f"/other-{i}", "name": f"other-{i}",
                       "properties": {"hasImmutabilityPolicy": False}} for i in range(8))
    policy = {"id": POLICY, "properties": {"state": "Locked",
              "immutabilityPeriodSinceCreationInDays": 30, "allowProtectedAppendWrites": False},
              "etag": "private-etag"}
    return active, {"value": [account]}, {"value": containers}, policy


class FollowupTests(unittest.TestCase):
    def follow(self, responses, sub=SUB):
        with patch.object(inventory, "_az", side_effect=responses) as az:
            report = inventory.collect_policy_followup(sub)
        for key in ("effective_permissions_verified", "independent_custody_verified",
                    "provider_selected", "provisioning_authorized",
                    "source_contact_authorized", "execution_allowed"):
            self.assertIs(report[key], False)
        for sensitive in (SUB, RID, NAME, "private-etag", "privateaccount"):
            self.assertNotIn(sensitive, str(report))
        return report, az.call_args_list

    def test_exact_four_calls(self):
        report, calls = self.follow(fixture())
        self.assertEqual(len(calls), 4)
        self.assertEqual(calls[0].args[0], ["account","show","--query","{id:id,state:state,environment:environmentName}"])
        for call, path in zip(calls[1:3], (f"/subscriptions/{SUB}/providers/Microsoft.Storage/storageAccounts", PREFIX)):
            self.assertEqual(call.args[0], ["rest","--method","get","--url",inventory.ARM+path+"?api-version=2025-06-01","--subscription",SUB])
        self.assertEqual(calls[-1].args[0],
                         ["rest","--method","get","--url",inventory.ARM+POLICY+"?api-version=2025-06-01",
                          "--subscription",SUB])
        self.assertEqual(report["policy"], {"state":"Locked", "retention_days":30,
                         "allow_protected_append_writes":False, "allow_protected_append_writes_all":None})
        self.assertEqual(report["status"], "policy_metadata_observed_not_readiness")

    def test_wrong_subscription(self):
        active,*rest = fixture()
        active["id"] = "foreign"
        report,calls = self.follow([active])
        self.assertEqual(len(calls),1)
        self.assertEqual(report["status"],"stopped")

    def test_account_shape(self):
        active, account, *_ = fixture()
        for bad in ({"value":[]}, {"value":account["value"]*2}, {"value":account["value"],"nextLink":"https://evil.invalid"},
                    {"value":[dict(account["value"][0],id=RID+"?bad")]}):
            report,calls = self.follow([active,bad])
            self.assertEqual(len(calls),2)
            self.assertEqual(report["status"],"account_shape_unconfirmed")

    def test_container_shape(self):
        for mode in ("page","count","unknown","two","bad_name","wrong_id","duplicate"):
            a,b,c,_=fixture()
            rows=c["value"]
            if mode=="page": c["nextLink"]="https://evil.invalid"
            if mode=="count": rows.pop()
            if mode=="unknown": rows[1]["properties"]={}
            if mode=="two": rows[1]["properties"]["hasImmutabilityPolicy"]=True
            if mode=="bad_name": rows[0]["name"]="../foreign"
            if mode=="wrong_id": rows[0]["id"]=rows[1]["id"]
            if mode=="duplicate": rows[1]["id"]=rows[0]["id"]
            report,calls=self.follow([a,b,c])
            self.assertEqual(len(calls),3,mode)
            self.assertEqual(report["status"],"container_shape_unconfirmed")

    def test_denial_and_wrong_identity(self):
        a,b,c,p=fixture()
        for bad in (None, {}, dict(p,id=POLICY+"/other")):
            report,calls=self.follow([a,b,c,bad])
            self.assertEqual(len(calls),4)
            self.assertIsNone(report["policy"])
            self.assertEqual(report["status"],"policy_unavailable_or_invalid")

    def test_unknown_and_unlocked(self):
        a,b,c,p=fixture()
        p["properties"]={"state":"unexpected","immutabilityPeriodSinceCreationInDays":True}
        report,_=self.follow([a,b,c,p])
        self.assertEqual(report["status"],"policy_metadata_incomplete")
        self.assertIsNone(report["policy"]["state"])
        self.assertIsNone(report["policy"]["retention_days"])
        p["properties"]={"state":"Unlocked","immutabilityPeriodSinceCreationInDays":14}
        report,_=self.follow([a,b,c,p])
        self.assertEqual(report["policy"]["state"],"Unlocked")
        self.assertFalse(report["independent_custody_verified"])
