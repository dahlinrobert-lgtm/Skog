"""Offline contract checks: fake Azure CLI and public price endpoint only."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "private_property_azure_candidate_inventory.sh"

FAKE = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
kind = Path(sys.argv[0]).name
mode = os.environ["INVENTORY_TEST_MODE"]
sid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
with open(os.environ["INVENTORY_TEST_LOG"], "a") as f:
    f.write(json.dumps([kind, args]) + "\n")
def emit(value):
    print(json.dumps(value))
if kind == "az":
    if args[:2] == ["account", "show"]:
        assert "--subscription" not in args
        if mode == "no_account":
            sys.exit(1)
        emit({"id": sid, "state": "Enabled", "name": "PRIVATE_NAME"})
        sys.exit(0)
    assert args[-5:] == ["--subscription", sid, "--only-show-errors", "-o", "json"]
    if args[:2] == ["provider", "show"]:
        if mode == "denied":
            print("PRIVATE_TOKEN", file=sys.stderr)
            sys.exit(1)
        emit("Registered")
    elif args[:2] == ["vm", "list-skus"]:
        emit([{"name":"Standard_D4as_v5","family":"standardDASv5Family","capabilities":[{"name":"vCPUs","value":"4"},{"name":"MemoryGB","value":"16"}],"restrictions":[]},
              {"name":"Standard_D4ds_v5","family":"standardDDSv5Family","capabilities":[],"restrictions":[{"type":"Zone","reasonCode":"PRIVATE_NAME"}]},
              {"name":"Standard_E4bds_v5","family":"standardEBDsv5Family","capabilities":[],"restrictions":None}])
    elif args[:2] == ["vm", "list-usage"]:
        emit([{"family":"cores","used":0,"limit":10},{"family":"standardDASv5Family","used":0,"limit":4},{"family":"PRIVATE_NAME","used":0,"limit":99}])
    elif args[0] == "network" and "list" in args:
        if mode == "denied" and args[1] == "nsg":
            sys.exit(3)
        emit(0)
    elif args[:3] == ["vm", "image", "show"]:
        emit({"diskGiB":30,"hyperVGeneration":"V2","architecture":"x64"})
    elif args[0] == "rest":
        assert args[1:3] == ["--method","get"]
        assert args[3:5] == ["--url",f"https://management.azure.com/subscriptions/{sid}/providers/Microsoft.Consumption/budgets?api-version=2024-08-01"]
        emit({"budgets":[{"amount":200,"timeGrain":"Monthly","currentSpend":4,"unit":"SEK","name":"PRIVATE_NAME"}],"next":None})
    else:
        sys.exit(91)
elif kind == "curl":
    assert args[-1] == "https://prices.azure.com/api/retail/prices"
    assert "--get" in args and sid not in " ".join(args)
    assert "currencyCode='SEK'" in args
    if mode == "denied":
        sys.exit(1)
    row = {"currencyCode":"SEK","retailPrice":1,"meterName":"D4as v5","productName":"Virtual Machines","skuName":"D4as v5","unitOfMeasure":"1 Hour"}
    emit({"Items":[row,dict(row,productName="Windows"),dict(row,meterName="Spot"),dict(row,currencyCode="USD")],"NextPageLink":"https://prices.azure.com/next"})
else:
    sys.exit(92)
'''

@unittest.skipUnless(all(shutil.which(x) for x in ("bash", "jq", "timeout")), "Bash, jq and timeout required")
class InventoryTests(unittest.TestCase):
    def collect(self, mode):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in ("az", "curl"):
                fake = directory / name
                fake.write_text(FAKE, encoding="utf-8")
                fake.chmod(0o700)
            log = directory / "calls"
            env = dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"],
                       INVENTORY_TEST_MODE=mode, INVENTORY_TEST_LOG=str(log))
            result = subprocess.run(["bash", str(SCRIPT)], env=env, text=True,
                                    capture_output=True, timeout=30)
            calls = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertNotIn("PRIVATE_NAME", result.stdout + result.stderr)
            self.assertNotIn("PRIVATE_TOKEN", result.stdout + result.stderr)
            self.assertNotIn("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", result.stdout + result.stderr)
            return result, calls

    def test_complete_read_only_inventory(self):
        result, calls = self.collect("ok")
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(rows), 20)
        self.assertEqual(len(calls), 19)
        self.assertFalse(rows[0]["pilot_ready"])
        self.assertFalse(rows[-1]["provisioning_authorized"])
        self.assertFalse(rows[-1]["data_transfer_authorized"])
        self.assertEqual(rows[5]["rows"][0]["vcpu"], 4)
        self.assertEqual(rows[5]["rows"][1]["restrictions"]["zone_count"], 1)
        self.assertEqual(len(rows[6]["rows"]), 2)
        self.assertEqual(rows[7]["count"], 0)
        self.assertEqual(rows[13]["evidence"]["rows"][0]["amount"], 200)
        for row in rows[14:19]:
            self.assertTrue(row["evidence"]["more_pages"])
            self.assertEqual(len(row["evidence"]["rows"]), 1)
            self.assertFalse(row["quote_verified"])

    def test_denials_are_unknown_and_never_approval(self):
        result, _ = self.collect("denied")
        self.assertEqual(result.returncode, 0)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertIsNone(rows[1]["state"])
        self.assertIsNone(rows[8]["count"])
        self.assertIsNone(rows[14]["evidence"])
        self.assertFalse(rows[-1]["pilot_ready"])

    def test_missing_account_stops_before_other_calls(self):
        result, calls = self.collect("no_account")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(calls), 1)
        self.assertIn("STOP:", result.stdout)

if __name__ == "__main__":
    unittest.main()
