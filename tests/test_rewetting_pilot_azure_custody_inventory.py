"""Offline-only fake existing Azure CLI; exact allowed GETs and sanitized output."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/"scripts/rewetting_pilot_azure_custody_inventory.py"
SUB="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
FAKE=r'''#!/usr/bin/env python3
import json,os,sys
args=sys.argv[1:]
mode=os.environ["MODE"]
sub="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
base="/subscriptions/"+sub
rid=base+"/resourceGroups/PRIVATE_RG/providers/Microsoft.Storage/storageAccounts/privatestorage"
with open(os.environ["CALLS"],"a") as f: f.write(json.dumps(args)+"\n")
assert os.environ["AZURE_EXTENSION_USE_DYNAMIC_INSTALL"]=="no"
assert os.environ["AZURE_CORE_COLLECT_TELEMETRY"]=="no"
assert args[-3:]==["--only-show-errors","-o","json"]
def emit(value): print(json.dumps(value))
if args[:2]==["account","show"]:
    emit({"id":sub if mode!="wrong_sub" else "bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee",
          "state":"Enabled","environment":"AzureCloud" if mode!="wrong_cloud" else "Other"})
    sys.exit(0)
assert args[:4]==["rest","--method","get","--url"]
assert args[5:]==["--subscription",sub,"--only-show-errors","-o","json"]
url=args[4]
prefix="https://management.azure.com"
if url==prefix+base+"/providers/Microsoft.Storage/storageAccounts?api-version=2025-06-01":
    row={"id":rid,"location":"swedencentral","kind":"StorageV2","name":"PRIVATE_NAME",
         "properties":{"allowSharedKeyAccess":False,"allowBlobPublicAccess":False,
                       "publicNetworkAccess":"Disabled","networkAcls":{"defaultAction":"Deny","ipRules":["SECRET_IP"]},
                       "isHnsEnabled":False,"immutableStorageWithVersioning":{"enabled":True}}}
    if mode=="list_denied":
        print("PRIVATE_TOKEN",file=sys.stderr);sys.exit(1)
    if mode=="invalid_id": row["id"]=rid+"?SECRET_TOKEN"
    if mode=="dot_segment": row["id"]=rid.replace("PRIVATE_RG","..")
    if mode=="wrong_account_sub": row["id"]=rid.replace(sub,"bbbbbbbb-bbbb-cccc-dddd-eeeeeeeeeeee")
    if mode=="unknown": row["properties"]={"allowSharedKeyAccess":"false","publicNetworkAccess":"PRIVATE_NAME"}
    if mode=="too_many": emit({"value":[row]*7});sys.exit(0)
    if mode=="duplicate": emit({"value":[row,dict(row,id=rid.upper())]});sys.exit(0)
    emit({"value":[row],"nextLink":"https://evil.invalid/SECRET_TOKEN" if mode=="page" else None})
elif url==prefix+rid+"/blobServices/default?api-version=2025-06-01":
    if mode=="denied": print("PRIVATE_TOKEN",file=sys.stderr);sys.exit(1)
    emit({"properties":{"isVersioningEnabled":True,"deleteRetentionPolicy":{"enabled":True,"days":14},
                        "restorePolicy":{"enabled":False},"changeFeed":{"enabled":True,"retentionInDays":30}}})
elif url==prefix+rid+"/blobServices/default/containers?api-version=2025-06-01":
    emit({"value":[{"name":"PRIVATE_CONTAINER","properties":{"hasImmutabilityPolicy":True,
           "hasLegalHold":False,"immutabilityPolicy":{"state":"Locked"},"immutableStorageWithVersioning":{"enabled":True}}},
          {"name":"PRIVATE_CONTAINER2","properties":{"hasImmutabilityPolicy":False}}],
          "nextLink":"https://evil.invalid/SECRET_TOKEN" if mode=="child_page" else None})
elif url==prefix+rid+"/providers/Microsoft.Authorization/roleAssignments?api-version=2022-04-01&%24filter=atScope%28%29":
    if mode=="role_denied": print("PRIVATE_TOKEN",file=sys.stderr);sys.exit(1)
    emit({"value":[{"properties":{"scope":rid,"principalId":"PRIVATE_PRINCIPAL","roleDefinitionId":"PRIVATE_ROLE","condition":None}},
                   {"properties":{"scope":base,"condition":"PRIVATE_CONDITION"}},
                   {"properties":{"conditionVersion":"2.0"}}]})
else:
    raise AssertionError("unexpected call")
'''


class InventoryTests(unittest.TestCase):
    def collect(self,mode,extra=("--confirm-private-subscription",),subscription=SUB):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            az=root/"az";az.write_text(FAKE);az.chmod(0o700)
            log=root/"calls"
            env={**os.environ,"PATH":td+os.pathsep+os.environ["PATH"],"MODE":mode,"CALLS":str(log)}
            p=subprocess.run(["python3",str(SCRIPT),"--subscription",subscription,*extra],
                             env=env,capture_output=True,text=True,timeout=20)
            calls=[json.loads(i) for i in log.read_text().splitlines()] if log.exists() else []
            # argparse may show option names, never a secret on normal runs.
            for fragment in ("PRIVATE_", "SECRET_", "privatestorage", SUB, "evil.invalid"):
                self.assertNotIn(fragment,p.stdout+p.stderr)
            return p,calls

    def test_exact_gets_and_report(self):
        p,calls=self.collect("ok")
        self.assertEqual(p.returncode,0)
        self.assertEqual(len(calls),5)
        report=json.loads(p.stdout)
        self.assertEqual(report["status"],"metadata_observed_not_readiness")
        a=report["accounts"][0]
        self.assertEqual(a["account"],"account_01")
        self.assertIs(a["allow_shared_key_access"],False)
        self.assertEqual(a["service"]["blob_soft_delete"]["days"],14)
        self.assertEqual(a["containers"]["reported_policy_state"],{"locked":1,"unlocked":0,"unknown":1})
        self.assertEqual(a["role_assignment_metadata"]["scope_counts"],{"account":1,"other":1,"unknown":1})
        self.assertEqual(a["role_assignment_metadata"]["condition_counts"],{"present":1,"absent":1,"unknown":1})
        for flag in ("effective_permissions_verified","independent_custody_verified","provider_selected",
                     "provisioning_authorized","source_contact_authorized","execution_allowed"):
            self.assertIs(report[flag],False)

    def test_wrong_subscription_or_cloud_stops(self):
        for mode in ("wrong_sub","wrong_cloud"):
            p,calls=self.collect(mode)
            self.assertEqual(p.returncode,1)
            self.assertEqual(len(calls),1)
            self.assertEqual(json.loads(p.stdout)["status"],"stopped")

    def test_explicit_confirmation_required(self):
        p,calls=self.collect("ok",extra=())
        self.assertNotEqual(p.returncode,0)
        self.assertEqual(calls,[])

    def test_invalid_guid_stops_without_cli(self):
        p,calls=self.collect("ok",subscription="invalid")
        self.assertEqual(p.returncode,1)
        self.assertEqual(calls,[])

    def test_account_pagination_cap_or_denial_stops_fanout(self):
        for mode,status in (("page","additional_pages_not_read"),("too_many","fixture_scope_limit"),
                            ("list_denied","unavailable_or_invalid")):
            p,calls=self.collect(mode)
            self.assertEqual(len(calls),2)
            result=json.loads(p.stdout)
            self.assertEqual(result["account_list_status"],status)
            self.assertEqual(result["accounts"],[])

    def test_invalid_foreign_or_duplicate_account_stops(self):
        for mode in ("invalid_id","dot_segment","wrong_account_sub","duplicate"):
            p,calls=self.collect(mode)
            self.assertEqual(len(calls),2)
            self.assertEqual(json.loads(p.stdout)["status"],"invalid_account_metadata")

    def test_child_pagination_is_unknown_not_zero(self):
        p,calls=self.collect("child_page")
        self.assertEqual(len(calls),5)
        result=json.loads(p.stdout)
        self.assertEqual(result["status"],"incomplete_metadata")
        self.assertEqual(result["accounts"][0]["containers"],
                         {"status":"additional_pages_not_read","count":None})

    def test_denials_are_unknown_and_sanitized(self):
        for mode,section in (("denied","service"),("role_denied","role_assignment_metadata")):
            p,calls=self.collect(mode)
            self.assertEqual(len(calls),5)
            result=json.loads(p.stdout)
            self.assertEqual(result["status"],"incomplete_metadata")
            self.assertEqual(result["accounts"][0][section]["status"],"unavailable_or_invalid")

    def test_missing_and_malformed_settings_unknown(self):
        p,_=self.collect("unknown")
        a=json.loads(p.stdout)["accounts"][0]
        self.assertIsNone(a["allow_shared_key_access"])
        self.assertIsNone(a["allow_blob_public_access"])
        self.assertIsNone(a["public_network_access"])


if __name__=="__main__":
    unittest.main()
