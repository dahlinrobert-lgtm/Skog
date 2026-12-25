import copy
import gzip
import json
from pathlib import Path
import tempfile
import unittest
import completed_snapshot_store as reader
from qualify_completed_replay import verify, blob_sha, FMT

SCOPE = "a"*64
NAMES = ["completed_20261024T220425Z.geojson.gz",
         "completed_20261024T222145Z.geojson.gz", "completed_20261024T222906Z.geojson.gz"]

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        base = {"type":"FeatureCollection", "query_scope_sha256":SCOPE, "query_scope":{"a":1},
                "checked_at":"2026-10-24T22:04:25Z",
                "features":[{"type":"Feature","id":1,"properties":{},"geometry":None}]}
        self.rows = [base]
        for i in (1, 2):
            self.rows.append({"type":"FeatureCollection", "snapshot_format":FMT,
                              "query_scope_sha256":SCOPE, "query_scope":{"a":1},
                              "checked_at":("2026-10-24T22:21:45Z", "2026-10-24T22:29:06Z")[i-1], "base_snapshot":NAMES[i-1],
                              "feature_count":1,"feature_delta":{"added":[],"updated":[],"removed":[],
                              "geometry_unchanged":[],"features":{},"feature_hashes":{},
                              "feature_count_before":1,"feature_count_after":1}})
    def write(self):
        pins = []
        for name, row in zip(NAMES,self.rows):
            data = gzip.compress(json.dumps(row).encode(),mtime=0)
            (self.root/name).write_bytes(data)
            pins.append((name,len(data),blob_sha(data)))
        return pins
    def check(self, pins):
        return verify(self.root,reader,pins,SCOPE,1)
    def test_exact_parity(self):
        self.assertTrue(self.check(self.write())["latest_reader_parity"])
    def test_wrong_blob_and_extra_path(self):
        pins = self.write()
        bad = list(pins)
        bad[0] = (pins[0][0],pins[0][1],"0"*40)
        with self.assertRaises(ValueError): self.check(bad)
        (self.root/"extra").touch()
        with self.assertRaises(ValueError): self.check(pins)
    def test_wrong_link(self):
        self.rows[2]["base_snapshot"] = NAMES[0]
        with self.assertRaises(ValueError): self.check(self.write())
    def test_nonempty_delta(self):
        self.rows[1]["feature_delta"]["removed"] = ["1"]
        with self.assertRaises(ValueError): self.check(self.write())
    def test_scope_and_duplicates(self):
        self.rows[1]["query_scope"] = {"b":2}
        with self.assertRaises(ValueError): self.check(self.write())
        self.rows[1]["query_scope"] = {"a":1}
        self.rows[0]["features"].append(copy.deepcopy(self.rows[0]["features"][0]))
        with self.assertRaises(ValueError): verify(self.root,reader,self.write(),SCOPE,2)

if __name__ == "__main__":
    unittest.main()
