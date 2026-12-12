import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from compare_harvest_hash_indexes import metrics, load

class ComparisonTests(unittest.TestCase):
    def test_renumbering_duplicates_and_changes(self):
        with sqlite3.connect(":memory:") as db:
            for side in ("old","new"):
                db.execute(f"CREATE TABLE {side}(fid,oid,raw,norm,attr,content,canonical)")
            db.executemany("INSERT INTO old VALUES(?,?,?,?,?,?,?)",[(1,1,"g","n","a","x","y"),(2,2,"g","n","a","x","y"),(3,3,"g","n","a","x","y")])
            db.executemany("INSERT INTO new VALUES(?,?,?,?,?,?,?)",[(1,10,"g","n","a","x","y"),(2,2,"h","n","a","z","y"),(3,3,"g","n","b","w","v")])
            r=metrics(db)
            self.assertEqual(r["shared_oid"],2)
            self.assertEqual(r["shared_oid_attribute_changed"],1)
            self.assertEqual(r["shared_oid_raw_geometry_changed"],1)
            self.assertEqual(r["shared_oid_normalized_geometry_changed"],0)
            self.assertEqual(r["content"]["matched_occurrences"],1)
            self.assertEqual(r["canonical"]["matched_occurrences"],2)
            self.assertEqual(r["canonical"]["old_unmatched"],1)

if __name__=="__main__":
    unittest.main()
