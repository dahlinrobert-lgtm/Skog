import unittest
from scripts.harvest_crs_offline_budget import simulate

def scope():
    return {"synthetic":True,"endpoint":"https://example.invalid/MapServer","layer":"0","ids":[1,2],"budget":2}
def attempt(fmt="json",result="success"):
    return {"endpoint":scope()["endpoint"],"layer":"0","ids":[1,2],"format":fmt,"outSR":4326,"result":result}

class BudgetTests(unittest.TestCase):
    def test_default_zero(self):
        self.assertEqual(simulate()["live_budget"],0)
        with self.assertRaises(ValueError):
            simulate(None,[attempt()])
    def test_pair_never_authorizes_live(self):
        r=simulate(scope(),[attempt(),attempt("geojson")])
        self.assertTrue(r["synthetic_pair_complete"])
        self.assertFalse(r["live_authorized"])
        self.assertEqual(r["live_budget"],0)
    def test_excess_and_retry(self):
        for a in ([attempt(),attempt(),attempt("geojson")],[attempt(),attempt()]):
            with self.assertRaises(ValueError):
                simulate(scope(),a)
    def test_failure_stops(self):
        self.assertFalse(simulate(scope(),[attempt(result="failure")])["synthetic_pair_complete"])
        with self.assertRaises(ValueError):
            simulate(scope(),[attempt(result="failure"),attempt("geojson")])
    def test_scope_mismatch(self):
        for key,value in (("ids",[3]),("endpoint","https://other.invalid"),("layer","1"),("outSR",3006)):
            a=attempt()
            a[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                simulate(scope(),[a])
    def test_reject_real_scope_and_bad_budget(self):
        for key,value in (("synthetic",False),("endpoint","https://real.example"),("budget",3),("ids",[1,1])):
            s=scope()
            s[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                simulate(s)
