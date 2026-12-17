"""Offline-only checks for the targeted Azure inventory follow-up."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/private_property_azure_candidate_followup.sh"
FAKE = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
a = sys.argv[1:]
sid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
mode = os.environ["MODE"]
kind = Path(sys.argv[0]).name
with open(os.environ["CALLS"], "a") as f:
    f.write(json.dumps([kind,a])+"\n")
def emit(x):
    print(json.dumps(x))
if kind == "az":
    if a[:2] == ["account","show"]:
        if mode == "no_account":
            sys.exit(1)
        emit({"id":sid,"state":"Enabled"})
        sys.exit(0)
    assert a[-5:] == ["--subscription",sid,"--only-show-errors","-o","json"]
    if mode == "failed":
        print("PRIVATE_ERROR",file=sys.stderr)
        sys.exit(124)
    if a[:2] == ["vm","list-skus"]:
        assert "--size" in a and "Standard_D4as_v5" in a and "--all" in a
        emit([{"name":"Standard_D4as_v5","capabilities":[{"name":"vCPUs","value":"4"},{"name":"MemoryGB","value":"16"}],"restrictions":[]},{"name":"PRIVATE_NAME"}])
    elif a[:3] == ["rest","--method","get"]:
        assert a[3:5] == ["--url",f"https://management.azure.com/subscriptions/{sid}/providers/Microsoft.Compute/locations/swedencentral/usages?api-version=2025-04-01"]
        emit({"value":[{"name":{"value":"cores"},"currentValue":0,"limit":10},{"name":{"value":"standardDASv5Family"},"currentValue":0,"limit":4},{"name":{"value":"PRIVATE_NAME"},"currentValue":1,"limit":2}],"nextLink":"PRIVATE_URL"})
    elif a[:3] == ["network","route-table","list"]:
        emit([{"name":"PRIVATE_NAME","location":"swedencentral"}])
    elif a[:3] == ["vm","image","show"]:
        emit({"osDiskImage":{"sizeInGB":30},"hyperVGeneration":"V2","architecture":"x64"})
    else:
        sys.exit(91)
elif kind == "curl":
    assert a[-1] == "https://prices.azure.com/api/retail/prices" and "--get" in a and sid not in " ".join(a)
    if mode == "failed":
        sys.exit(28)
    if mode == "malformed":
        print("PRIVATE_NAME")
        sys.exit(0)
    meter = next(x for x in ("E3 LRS Disk","E4 LRS Disk","E6 LRS Disk") if x in " ".join(a))
    emit({"Items":[{"currencyCode":"SEK","meterName":meter,"retailPrice":3,"skuName":"E3 LRS"}],"NextPageLink":None})
else:
    sys.exit(92)
'''

@unittest.skipUnless(all(shutil.which(x) for x in ("bash","jq","timeout")), "tools required")
class FollowupTests(unittest.TestCase):
    def collect(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for name in ("az","curl"):
                fake=p/name
                fake.write_text(FAKE,encoding="utf-8")
                fake.chmod(0o700)
            log=p/"calls"
            env=dict(os.environ,PATH=tmp+os.pathsep+os.environ["PATH"],MODE=mode,CALLS=str(log))
            r=subprocess.run(["bash",str(SCRIPT)],env=env,text=True,capture_output=True,timeout=30)
            calls=[json.loads(line) for line in log.read_text().splitlines()]
            for secret in ("PRIVATE_NAME","PRIVATE_ERROR","PRIVATE_URL","aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"):
                self.assertNotIn(secret,r.stdout+r.stderr)
            return r,calls

    def test_targeted_success_and_partial_quota(self):
        r,calls=self.collect("ok")
        self.assertEqual(r.returncode,0,r.stderr)
        data=[json.loads(line) for line in r.stdout.splitlines()]
        self.assertEqual(len(calls),8)
        self.assertEqual(data[1]["evidence"]["rows"][0]["vcpu"],4)
        self.assertEqual(len(data[1]["evidence"]["rows"]),1)
        self.assertTrue(data[2]["evidence"]["more_pages"])
        self.assertEqual(len(data[2]["evidence"]["rows"]),2)
        self.assertEqual(data[3]["evidence"]["regional_count"],1)
        self.assertEqual(data[4]["evidence"]["disk_gib"],30)
        for row in data[5:8]:
            self.assertEqual(len(row["evidence"]["rows"]),1)
        self.assertFalse(data[-1]["pilot_ready"])

    def test_timeouts_preserve_unknowns(self):
        r,_=self.collect("failed")
        data=[json.loads(line) for line in r.stdout.splitlines()]
        self.assertEqual(data[1]["exit_code"],124)
        self.assertEqual(data[5]["exit_code"],28)
        self.assertTrue(all(x["evidence"] is None for x in data[1:-1]))
        self.assertFalse(data[-1]["provisioning_authorized"])

    def test_malformed_price_is_unknown(self):
        r,_=self.collect("malformed")
        data=[json.loads(line) for line in r.stdout.splitlines()]
        self.assertEqual(data[5]["exit_code"],0)
        self.assertIsNone(data[5]["evidence"])

    def test_no_account_stops(self):
        r,calls=self.collect("no_account")
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(len(calls),1)
