import hashlib
import sqlite3
import sys
import unittest
import zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from harvest_disk_delta import audit
from harvest_payload_delta import canonical

class DeltaAuditTests(unittest.TestCase):
    def test_readback_and_corruption(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE refs(fid,oid,hash)")
            db.execute("CREATE TABLE payload(hash,body)")
            key=hashlib.sha256(b"a").hexdigest()
            db.execute("INSERT INTO refs VALUES(1,10,?)",(key,))
            db.execute("INSERT INTO payload VALUES(?,?)",(key,zlib.compress(b"a")))
            expected={"rows":1,"restored_reference_sha256":hashlib.sha256(canonical([1,10,key])+b"\n").hexdigest()}
            args=("SELECT * FROM refs ORDER BY fid","SELECT body FROM payload WHERE hash=?",expected)
            audit(db,*args)
            db.execute("UPDATE payload SET body=?",(zlib.compress(b"b"),))
            with self.assertRaises(ValueError):
                audit(db,*args)
            db.execute("DELETE FROM payload")
            with self.assertRaises(ValueError):
                audit(db,*args)

if __name__=="__main__":
    unittest.main()
