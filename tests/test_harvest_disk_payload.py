import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from harvest_disk_payload import populate,verify

class DiskTests(unittest.TestCase):
    def test_roundtrip(self):
        with sqlite3.connect(":memory:") as db:
            rows=[(1,10,b"a"),(2,20,b"a"),(3,30,b"b")]
            populate(db,iter(rows),3)
            self.assertEqual(verify(db,iter(rows))[0],3)
            self.assertEqual(db.execute("SELECT count(*) FROM payload").fetchone()[0],2)
    def test_rollback(self):
        with sqlite3.connect(":memory:") as db:
            def interrupted():
                yield 1,10,b"a"
                raise RuntimeError("interrupted")
            with self.assertRaises(RuntimeError):
                populate(db,interrupted(),2)
            self.assertEqual(db.execute("SELECT count(*) FROM refs").fetchone()[0],0)
    def test_count(self):
        with sqlite3.connect(":memory:") as db:
            with self.assertRaises(ValueError):
                populate(db,iter([(1,10,b"a")]),2)
    def test_mismatch(self):
        with sqlite3.connect(":memory:") as db:
            populate(db,iter([(1,10,b"a")]),1)
            with self.assertRaises(ValueError):
                verify(db,iter([(1,10,b"b")]))

if __name__=="__main__":
    unittest.main()
