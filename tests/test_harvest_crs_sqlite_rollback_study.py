import os
import sqlite3
import tempfile
import unittest
from scripts.harvest_crs_offline_decision_ledger import digest
from scripts.harvest_crs_sqlite_replay_fixture import register,transition,inspect
from scripts.harvest_crs_sqlite_rollback_study import detect_snapshot_rollback,attempt_across_connections

def req():
    return {"synthetic":True,"endpoint":"https://example.invalid/MapServer","layer":"0",
            "ids":[1,2],"formats":["json","geojson"],"outSR":4326,"max_attempts":2}
def approval():
    return {"decision_id":"SYNTHETIC123","request_sha256":digest(req()),
            "owner_decision":"approve","synthetic":True}

class SQLiteRollbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dbpath=os.path.join(self.tmp.name,"fixture.sqlite")
    def open(self):
        return sqlite3.connect(self.dbpath,timeout=2)
    def test_sequential_connections_one_consume(self):
        with self.open() as db:
            register(db,req(),approval())
        result=attempt_across_connections(self.dbpath,req(),"SYNTHETIC123")
        self.assertEqual(result["second"],"rejected")
        self.assertFalse(result["cross_process_safety_proven"])
    def test_snapshot_rollback_detected_with_untrusted_witness(self):
        with self.open() as db:
            register(db,req(),approval())
        with self.open() as db:
            transition(db,req(),"SYNTHETIC123","consumed")
        with self.open() as db:
            db.execute("UPDATE synthetic_decisions SET state='unconsumed' WHERE decision_id='SYNTHETIC123'")
            db.commit()
        result=detect_snapshot_rollback(self.dbpath,{"decision_id":"SYNTHETIC123","state":"consumed"})
        self.assertTrue(result["rollback_suspected_by_untrusted_witness"])
        self.assertFalse(result["rollback_prevention"])
    def test_no_independent_witness_cannot_detect_restore(self):
        with self.open() as db:
            register(db,req(),approval())
        r=detect_snapshot_rollback(self.dbpath,{"decision_id":"SYNTHETIC123","state":"consumed"})
        self.assertTrue(r["rollback_suspected_by_untrusted_witness"])
        self.assertFalse(r["trusted_external_witness"])
        # An attacker could replace the caller-provided witness with a matching old state.
        r=detect_snapshot_rollback(self.dbpath,{"decision_id":"SYNTHETIC123","state":"stopped"})
        self.assertTrue(r["rollback_suspected_by_untrusted_witness"])
    def test_unmodified_state_no_rollback_evidence(self):
        with self.open() as db:
            register(db,req(),approval())
            transition(db,req(),"SYNTHETIC123","consumed")
        r=detect_snapshot_rollback(self.dbpath,{"decision_id":"SYNTHETIC123","state":"consumed"})
        self.assertFalse(r["rollback_suspected_by_untrusted_witness"])
        self.assertFalse(r["live_authorized"])
    def test_stopped_to_consumed_classified(self):
        with self.open() as db:
            register(db,req(),approval())
            transition(db,req(),"SYNTHETIC123","consumed")
            transition(db,req(),"SYNTHETIC123","stopped")
        with self.open() as db:
            db.execute("UPDATE synthetic_decisions SET state='consumed' WHERE decision_id='SYNTHETIC123'")
            db.commit()
        r=detect_snapshot_rollback(self.dbpath,{"decision_id":"SYNTHETIC123","state":"stopped"})
        self.assertTrue(r["rollback_suspected_by_untrusted_witness"])
    def test_reject_invalid_untrusted_witness(self):
        with self.open() as db:
            register(db,req(),approval())
        for witness in ({"decision_id":"SYNTHETIC123","state":"approved"},
                        {"state":"consumed"},{"decision_id":"SYNTHETIC123","state":"consumed","trusted":True}):
            with self.subTest(witness=witness),self.assertRaises(ValueError):
                detect_snapshot_rollback(self.dbpath,witness)
