import copy
import unittest
from scripts.harvest_crs_offline_decision_ledger import digest,replay

def request():
    return {"synthetic":True,"endpoint":"https://example.invalid/MapServer","layer":"0",
            "ids":[1,2],"formats":["json","geojson"],"outSR":4326,"max_attempts":2}
def decision(req=None,owner_decision="approve"):
    r=request() if req is None else req
    return {"request_sha256":digest(r),"decision_id":"SYNTHETIC123","owner_decision":owner_decision,"synthetic":True}
def event(kind,number=1,request_hash=None):
    return {"sequence":number,"kind":kind,"decision_id":"SYNTHETIC123",
            "request_sha256":request_hash or digest(request())}

class OfflineDecisionLedgerTests(unittest.TestCase):
    def test_default_no_events_no_live(self):
        r=replay(request(),decision(),[])
        self.assertEqual(r["synthetic_decision_replay_state"],"unconsumed")
        self.assertEqual(r["live_budget"],0)
        self.assertFalse(r["live_authorized"])
        self.assertFalse(r["authentic_owner_verified"])
        self.assertFalse(r["durable_replay_protection"])
    def test_single_synthetic_consume_stop(self):
        r=replay(request(),decision(),[event("consume"),event("stop",2)])
        self.assertEqual(r["synthetic_decision_replay_state"],"stopped")
        self.assertFalse(r["live_authorized"])
    def test_denial_never_consumed(self):
        self.assertFalse(replay(request(),decision(owner_decision="deny"),[])["synthetic_decision_approved"])
        with self.assertRaises(ValueError):
            replay(request(),decision(owner_decision="deny"),[event("consume")])
    def test_reject_duplicate_and_reordered(self):
        for events in ([event("consume"),event("consume",2)],
                       [event("stop")],[event("consume",2)],
                       [event("consume"),event("stop",2),event("consume",3)]):
            with self.subTest(events=events),self.assertRaises(ValueError):
                replay(request(),decision(),events)
    def test_changed_request_rejected(self):
        for key,value in (("ids",[1,3]),("endpoint","https://else.invalid"),("layer","1"),
                          ("outSR",3006),("formats",["geojson","json"]),("max_attempts",3)):
            r=request()
            r[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):
                replay(r,decision(),[])
    def test_mismatched_event_and_decision_rejected(self):
        for change in (("decision_id","OTHER"),("request_sha256","0"*64)):
            e=event("consume")
            e[change[0]]=change[1]
            with self.subTest(change=change),self.assertRaises(ValueError):
                replay(request(),decision(),[e])
        d=decision()
        d["request_sha256"]="0"*64
        with self.assertRaises(ValueError):
            replay(request(),d,[])
    def test_reject_extra_fields_and_non_synthetic(self):
        for change in (("synthetic",False),("owner_decision","override")):
            d=decision()
            d[change[0]]=change[1]
            with self.subTest(change=change),self.assertRaises(ValueError):
                replay(request(),d,[])
        e=event("consume")
        e["network_allowed"]=True
        with self.assertRaises(ValueError):
            replay(request(),decision(),[e])
