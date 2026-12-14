import unittest
from scripts.satmosaik_anomaly_qa import detail, REFERENCE
from scripts.satmosaik_corner_qa import ORDERS

def row(points):
    result = {"Mosaic_index":"1","Mission":"synthetic","Instrument":"test","WKID":""}
    result.update({f"Scene_{c}_{a}":str(v) for c,p in zip(ORDERS[0],points) for a,v in zip(("N","E"),p)})
    return result

class AnomalyTests(unittest.TestCase):
    def test_reference_only(self):
        self.assertIsNone(detail(2016,row([(0,0),(2,0),(0,2),(2,2)])))

    def test_alternative(self):
        item = detail(2016,row([(0,0),(2,0),(2,2),(0,2)]))
        self.assertEqual(item["reasons"],["reference_order_not_valid"])
        self.assertEqual(item["valid_order_area_native_units_squared"],{"Ulc_Urc_Lrc_Llc":4.0})
        self.assertEqual(item["wkid"],"")

    def test_ambiguous(self):
        item = detail(2016,row([(0,0),(4,0),(0,4),(1,1)]))
        self.assertIn("nonunique_valid_order",item["reasons"])
        self.assertEqual(len(item["valid_order_area_native_units_squared"]),3)

    def test_invalid(self):
        item = detail(2016,row([(0,0)]*4))
        self.assertEqual(item["valid_order_area_native_units_squared"],{})
        self.assertEqual(item["diagnostic"]["input_status"],"repeated_corner")
