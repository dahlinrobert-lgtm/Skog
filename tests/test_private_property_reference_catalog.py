import copy
import unittest
from scripts.private_property_reference_catalog import build_catalog, lookup_catalog

def row(code="2580",layer="registerenhetsomradesyta",fid=1,
        ref="SYNTHETIC-UNIT-A",tract="TEST",unit=7):
    return {"synthetic":True,"source":{"package_municipality_code":code,
               "archive_sha256":("a" if code=="2580" else "b")*64,
               "layer":layer,"fid":fid},
            "attributes":{"fid":fid,"objektidentitet":f"SYNTHETIC-{code}-{layer}-{fid}",
               "registerenhetsreferens":ref,"objekttyp":"fastighetsomrade",
               "etikett":"TEST 1:7","kommunkod":code,"kommunnamn":"TESTKOMMUN",
               "trakt":tract,"block":"1","enhet":unit,"omradesnummer":1,
               "samjelittera":None}}
def package(rows,code="2580"):
    return {"archive_sha256":("a" if code=="2580" else "b")*64,
            "status":"complete","rows":rows}
def query(tract="test",code="2580"):
    return {"kommunkod":code,"trakt":tract,"block":"1","enhet":7}

class CatalogTests(unittest.TestCase):
    def catalog(self,rows,other=None):
        data={"2580":package(rows)}
        if other is not None:data["2582"]=package(other,"2582")
        return build_catalog(data)
    def test_all_layers_and_original_hash_preserved(self):
        rows=[row(layer=layer,fid=i+1) for i,layer in enumerate(
            ("registerenhetsomradesyta","registerenhetsomradespunkt","registerenhetsomradeslinje"))]
        c=self.catalog(rows)
        hits=lookup_catalog(c,query())
        self.assertEqual(hits["status"],"candidate")
        self.assertEqual(len(hits["candidates"][0]["representations"]),3)
        self.assertTrue(all(x["source"]["archive_sha256"]=="a"*64
                            for x in hits["candidates"][0]["representations"]))
    def test_cross_package_expansion(self):
        c=self.catalog([row()],other=[row(code="2582")])
        r=lookup_catalog(c,query())
        self.assertEqual(len(r["candidates"][0]["representations"]),2)
        self.assertEqual({x["source"]["package_municipality_code"]
             for x in r["candidates"][0]["representations"]},{"2580","2582"})
    def test_other_component_signature_retained_and_ambiguous(self):
        c=self.catalog([row(),row(fid=2,unit=8)])
        r=lookup_catalog(c,query())
        self.assertEqual(r["status"],"ambiguous")
        self.assertEqual(len(r["candidates"][0]["representations"]),2)
    def test_normalization_preserves_original_attributes(self):
        c=self.catalog([row(tract="TEST Å")])
        r=lookup_catalog(c,query(" test a\u030a "))
        self.assertEqual(r["status"],"candidate")
        self.assertEqual(r["candidates"][0]["representations"][0]["trakt"],"TEST Å")
    def test_unresolved_rows_never_dropped(self):
        c=self.catalog([row(ref=None)])
        r=lookup_catalog(c,query())
        self.assertEqual(r["status"],"missing_reference")
        self.assertEqual(c["source_row_count"],1)
        self.assertEqual(len(c["unresolved"]),1)
    def test_mixed_reference_and_unresolved_ambiguous(self):
        c=self.catalog([row(),row(fid=2,ref=None)])
        self.assertEqual(lookup_catalog(c,query())["status"],"ambiguous")
    def test_multiple_candidates_ambiguous(self):
        c=self.catalog([row(),row(fid=2,ref="SYNTHETIC-UNIT-B")])
        self.assertEqual(lookup_catalog(c,query())["status"],"ambiguous")
    def test_partial_package_rejected(self):
        p=package([row()]);p["status"]="partial"
        with self.assertRaises(ValueError):build_catalog({"2580":p})
    def test_duplicate_source_provenance_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate source provenance"):
            self.catalog([row(),copy.deepcopy(row())])
    def test_package_mismatch_rejected(self):
        with self.assertRaisesRegex(ValueError,"source mismatch"):
            self.catalog([row(code="2582")])
    def test_unindexed_municipality_blocks(self):
        c=self.catalog([row()])
        self.assertEqual(lookup_catalog(c,query(code="2582"))["status"],"blocked")
    def test_no_match_is_only_synthetic_scope(self):
        c=self.catalog([row()])
        r=lookup_catalog(c,query(tract="OTHER"))
        self.assertEqual(r["status"],"no_match_in_synthetic_scope")
        self.assertFalse(r["national_coverage_verified"])
