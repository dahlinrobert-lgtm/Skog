import unittest
from scripts.private_property_search_index import build_index,search

def row(fid=1,ref="SYNTHETIC-A",tract="TEST Å",code="2580"):
    return {"synthetic":True,"kommunkod":code,"trakt":tract,"block":"3","enhet":22,
            "registerenhetsreferens":ref,"source":{"package_municipality_code":code,
            "archive_sha256":"0"*64,"layer":"registerenhetsomradesyta","fid":fid}}
def query(tract="test å",code="2580"):
    return {"kommunkod":code,"trakt":tract,"block":"3","enhet":22}
class IndexTests(unittest.TestCase):
    def lookup(self,rows,q=None):
        db=build_index(rows)
        self.addCleanup(db.close)
        return search(db,query() if q is None else q)
    def test_normalization_preserves_original(self):
        r=self.lookup([row()],query(" TEST  A\u030a "))
        self.assertEqual(r["status"],"candidate")
        self.assertEqual(r["matches"][0]["original_tract"],"TEST Å")
        self.assertFalse(r["customer_publication"])
    def test_multiple_representations(self):
        self.assertEqual(len(self.lookup([row(),row(2)])["matches"]),2)
    def test_collision(self):
        self.assertEqual(self.lookup([row(),row(2,"SYNTHETIC-B")])["status"],"ambiguous")
        self.assertEqual(self.lookup([row(),row(2,tract="test å")])["status"],"ambiguous")
    def test_missing_reference(self):
        self.assertEqual(self.lookup([row(ref=None)])["status"],"missing_reference")
        self.assertEqual(self.lookup([row(),row(2,None)])["status"],"ambiguous")
    def test_scope_and_empty(self):
        self.assertEqual(self.lookup([row()],query(code="2582"))["status"],"no_match_in_fixture")
    def test_limit(self):
        self.assertEqual(self.lookup([row(i) for i in range(101)])["status"],"too_many_candidates")
    def test_reject_real_data(self):
        r=row()
        r["synthetic"]=False
        with self.assertRaises(ValueError):
            build_index([r])
    def test_invalid_query(self):
        q=query()
        q["enhet"]=True
        with self.assertRaises(ValueError):
            self.lookup([row()],q)
