import unittest
from scripts.harvest_archive_origin import inventory
from scripts.monitor_national import create_delta

def state(rows):
    return {"cutting_notifications":{"features":rows,"count":len(rows)}}

def feature(k, x, label):
    return {"id":k,"geometry":{"type":"Point","coordinates":[x,0]},"properties":{"label":label}}

class OriginTests(unittest.TestCase):
    def test_geometry_inheritance(self):
        base=state([feature("1",1,"a"),feature("2",2,"a")])
        current=state([feature("1",1,"b"),feature("3",3,"a")])
        files={"base.json.gz":base,"head.json.gz":create_delta(base,current,"base.json.gz")}
        _, report=inventory(files.__getitem__,"head.json.gz")
        self.assertEqual(report["feature_payload_origin_counts"],{"head.json.gz":2})
        self.assertEqual(report["geometry_payload_origin_counts"],{"base.json.gz":1,"head.json.gz":1})
        files["head.json.gz"]["feature_delta"]["removed"].append("missing")
        with self.assertRaises(ValueError):
            inventory(files.__getitem__,"head.json.gz")

    def test_cycle(self):
        with self.assertRaises(ValueError):
            inventory(lambda name: {"snapshot_format":"feature-delta-v1","base_snapshot":name},"head.json.gz")
