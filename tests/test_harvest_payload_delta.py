import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from harvest_payload_delta import snapshot, create_delta, apply_delta, digest

class PayloadTests(unittest.TestCase):
    def setUp(self):
        self.schema = {"crs":3006,"encoding":"typed-v1"}
        self.a = {"geom":["blob","0102"],"attr":[["real","3ff0000000000000"]]}
        self.b = {"geom":["blob","0103"],"attr":[["real","3ff0000000000000"]]}
        self.old = [[1,10,self.a],[2,20,self.a]]
        self.new = [[3,30,self.a],[4,40,self.a],[5,50,self.b]]
        self.base,self.bo = snapshot(self.old,self.schema,complete=True)
        self.target,self.to = snapshot(self.new,self.schema,complete=True)
        self.delta = create_delta(self.base,self.target,self.bo,self.to)
    def test_restore(self):
        rows, objects = apply_delta(self.base,self.bo,self.delta,digest(self.target))
        self.assertEqual(rows,self.new)
        self.assertEqual(len(self.delta["objects"]),1)
        self.assertEqual(len(objects),2)
    def test_corruption(self):
        d=copy.deepcopy(self.delta)
        next(iter(d["objects"].values()))["geom"]=["blob","ff"]
        with self.assertRaises(ValueError):
            apply_delta(self.base,self.bo,d,digest(self.target))
    def test_missing(self):
        d=copy.deepcopy(self.delta)
        d["objects"]={}
        with self.assertRaises(ValueError):
            apply_delta(self.base,self.bo,d,digest(self.target))
    def test_wrong_target(self):
        with self.assertRaises(ValueError):
            apply_delta(self.base,self.bo,self.delta,"0"*64)
    def test_partial(self):
        with self.assertRaises(ValueError):
            snapshot(self.new,self.schema,complete=False)
    def test_schema(self):
        target,objects=snapshot(self.new,{"crs":4326},complete=True)
        with self.assertRaises(ValueError):
            create_delta(self.base,target,self.bo,objects)

if __name__=="__main__":
    unittest.main()
