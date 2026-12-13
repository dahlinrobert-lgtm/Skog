import os
import sqlite3
import tempfile
import unittest
from scripts.harvest_crs_offline_decision_ledger import digest
from scripts.harvest_crs_sqlite_replay_fixture import register, transition, inspect

def request():
    return {"synthetic":True,"endpoint":"https://example.invalid/MapServer","layer":"0",
            "ids":[1,2],"formats":["json","geojson"],"outSR":4326,"max_attempts":2}
def decision(name="SYNTHETIC123",choice="approve"):
    return {"decision_id":name,"request_sha256":digest(request()),
            "owner_decision":choice,"synthetic":True}
class SQLiteReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=os.path.join(self.temp.name,"fixture.sqlite")
        self.addCleanup(self.temp.cleanup)
        self.db=sqlite3.connect(self.path,timeout=2)
        self.addCleanup(self.db.close)
    def test_roundtrip_reopen_and_no_live(self):
        register(self.db,request(),decision())
        transition(self.db,request(),"SYNTHETIC123","consumed")
        self.db.close()
        self.db=sqlite3.connect(self.path,timeout=2)
        self.assertEqual(inspect(self.db,"SYNTHETIC123")["synthetic_state"],"consumed")
        self.assertFalse(inspect(self.db,"SYNTHETIC123")["live_authorized"])
        transition(self.db,request(),"SYNTHETIC123","stopped")
        self.assertEqual(inspect(self.db,"SYNTHETIC123")["synthetic_state"],"stopped")
    def test_reuse_consume_rejected(self):
        register(self.db,request(),decision())
        transition(self.db,request(),"SYNTHETIC123","consumed")
        with self.assertRaises(ValueError):
            transition(self.db,request(),"SYNTHETIC123","consumed")
    def test_denial_not_consumable(self):
        register(self.db,request(),decision(choice="deny"))
        with self.assertRaises(ValueError):
            transition(self.db,request(),"SYNTHETIC123","consumed")
    def test_stop_before_consume_rejected(self):
        register(self.db,request(),decision())
        with self.assertRaises(ValueError):
            transition(self.db,request(),"SYNTHETIC123","stopped")
    def test_duplicate_registration_rejected(self):
        register(self.db,request(),decision())
        with self.assertRaises(sqlite3.IntegrityError):
            register(self.db,request(),decision())
    def test_changed_request_rejected(self):
        register(self.db,request(),decision())
        modified=request()
        modified["ids"]=[1,3]
        with self.assertRaises(ValueError):
            transition(self.db,modified,"SYNTHETIC123","consumed")
    def test_transaction_rolls_back_after_rejection(self):
        register(self.db,request(),decision())
        with self.assertRaises(ValueError):
            transition(self.db,request(),"SYNTHETIC123","stopped")
        self.assertEqual(inspect(self.db,"SYNTHETIC123")["synthetic_state"],"unconsumed")
    def test_no_external_file_or_source(self):
        self.assertEqual(inspect(self.db,"MISSING")["live_budget"],0)
        self.assertFalse(inspect(self.db,"MISSING")["authentic_owner_verified"])
