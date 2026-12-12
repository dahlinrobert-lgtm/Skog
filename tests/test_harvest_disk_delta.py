import hashlib
import tempfile
import json
from contextlib import closing
import sqlite3
import sys
import unittest
import zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from harvest_disk_delta import audit, build, DATASETS
from download_skogsstyrelsen_harvest_backups import sha256_file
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

    def test_file_backed_zero_delta(self):
        with tempfile.TemporaryDirectory(prefix="harvest test ") as tmp:
            root=Path(tmp)/"baseline"
            root.mkdir()
            layers=[]
            key=hashlib.sha256(b"a").hexdigest()
            for dataset in DATASETS:
                path=root/(dataset+".sqlite")
                with closing(sqlite3.connect(path)) as db:
                    with db:
                        db.execute("CREATE TABLE refs(fid INTEGER PRIMARY KEY,oid,hash)")
                        db.execute("CREATE TABLE payload(hash TEXT PRIMARY KEY,body)")
                        db.execute("CREATE TABLE metadata(body)")
                        db.execute("INSERT INTO refs VALUES(1,10,?)",(key,))
                        db.execute("INSERT INTO payload VALUES(?,?)",(key,zlib.compress(b"a")))
                        db.execute("INSERT INTO metadata VALUES(?)",(json.dumps({"schema":[],"layer":"test","geometry_column":"geom","crs":3006}),))
                layers.append({"dataset":dataset,"rows":1,"sqlite_bytes":path.stat().st_size,"sqlite_sha256":sha256_file(path),"restored_reference_sha256":hashlib.sha256(canonical([1,10,key])+b"\n").hexdigest()})
            (root/"report.json").write_text(json.dumps({"status":"complete","version":1,"retrieved_at_utc":"test","layers":layers}),encoding="utf-8")
            output=Path(tmp)/"delta"
            result=build(root,root,output)
            self.assertTrue(all(x["new_payloads"]==0 for x in result["layers"]))
            for layer in layers:
                self.assertEqual(sha256_file(root/(layer["dataset"]+".sqlite")),layer["sqlite_sha256"])
            with closing(sqlite3.connect(":memory:",uri=True)) as db:
                db.execute("ATTACH DATABASE ? AS base",((root/(DATASETS[0]+".sqlite")).as_uri()+"?mode=ro",))
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("DELETE FROM base.refs")

if __name__=="__main__":
    unittest.main()
