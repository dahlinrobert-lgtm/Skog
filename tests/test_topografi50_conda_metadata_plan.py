import copy
import unittest
from scripts import topografi50_conda_metadata_plan as m

def fixture():
    rows = []
    for name, (version, build, sha) in m.PINS.items():
        rows.append(dict(name=name, version=version, build_string=build, subdir="win-64",
                         sha256=sha, size=1, depends=[], url=f"{m.CHANNEL}/win-64/{name}-{version}-{build}.conda"))
    return {"success":True,"dry_run":True,"actions":{"LINK":rows,"FETCH":copy.deepcopy(rows)}}

class PlanTests(unittest.TestCase):
    def test_exact_pins(self):
        result=m.plan(fixture())
        self.assertEqual(result["package_count"],4)
        self.assertFalse(result["installed"])
        self.assertFalse(result["security_cleared"])
    def test_wrong_hash(self):
        f=fixture()
        for k in ("LINK","FETCH"): f["actions"][k][0]["sha256"]="0"*64
        with self.assertRaises(ValueError): m.plan(f)
    def test_external_channel(self):
        f=fixture()
        for k in ("LINK","FETCH"): f["actions"][k][0]["url"]="https://example.org/a.conda"
        with self.assertRaises(ValueError): m.plan(f)
    def test_missing_fetch(self):
        f=fixture()
        f["actions"]["FETCH"].pop()
        with self.assertRaises(ValueError): m.plan(f)
    def test_repeat(self):
        f=fixture()
        for k in ("LINK","FETCH"): f["actions"][k].append(copy.deepcopy(f["actions"][k][0]))
        with self.assertRaises(ValueError): m.plan(f)
    def test_non_dry_run(self):
        f=fixture()
        f["dry_run"]=False
        with self.assertRaises(ValueError): m.plan(f)
    def test_budget(self):
        f=fixture()
        for k in ("LINK","FETCH"): f["actions"][k][0]["size"]=m.MAX_PLAN_BYTES
        with self.assertRaises(ValueError): m.plan(f)
    def test_unlink(self):
        f=fixture()
        f["actions"]["UNLINK"]=[{}]
        with self.assertRaises(ValueError): m.plan(f)
