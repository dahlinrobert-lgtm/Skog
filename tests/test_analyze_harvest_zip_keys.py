import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from analyze_harvest_zip_keys import census

class CensusTests(unittest.TestCase):
    def test_duplicates_and_missing(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE t (id TEXT, area TEXT)")
            db.executemany("INSERT INTO t VALUES (?, ?)", [("a","1"),("a","2"),(None,"3"),(" ","4")])
            self.assertEqual(census(db,"t",["id"])["duplicate_excess"], 1)
            self.assertEqual(census(db,"t",["id"])["missing"], 2)
            self.assertFalse(census(db,"t",["id","area"])["unique_complete"])
    def test_unique(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")
            db.executemany("INSERT INTO t VALUES (?)", [(1,), (2,)])
            self.assertTrue(census(db,"t",["id"])["unique_complete"])

if __name__ == "__main__":
    unittest.main()
