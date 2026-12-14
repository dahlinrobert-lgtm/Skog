import unittest
from scripts.satmosaik_corner_qa import diagnose, ORDERS

def row(points):
    return {f"Scene_{c}_{a}": str(v) for c,p in zip(ORDERS[0],points) for a,v in zip(("N","E"),p)}

class CornerTests(unittest.TestCase):
    def test_conventional(self):
        result = diagnose(row([(0,0),(2,0),(2,2),(0,2)]))
        self.assertEqual(result["orders"]["Ulc_Urc_Lrc_Llc"], "valid")
        self.assertEqual(sum(v == "valid" for v in result["orders"].values()), 1)

    def test_swapped_lower_labels(self):
        result = diagnose(row([(0,0),(2,0),(0,2),(2,2)]))
        self.assertEqual(result["orders"]["Ulc_Urc_Llc_Lrc"], "valid")
        self.assertNotEqual(result["orders"]["Ulc_Urc_Lrc_Llc"], "valid")

    def test_collinear(self):
        result = diagnose(row([(0,0),(1,1),(2,2),(3,3)]))
        self.assertNotIn("valid", result["orders"].values())

    def test_repeated(self):
        self.assertEqual(diagnose(row([(0,0)]*4))["input_status"], "repeated_corner")

    def test_nonfinite(self):
        self.assertEqual(diagnose(row([(float("inf"),0),(2,0),(2,2),(0,2)]))["input_status"], "missing_or_invalid_coordinate")

    def test_missing(self):
        self.assertEqual(diagnose({})["input_status"], "missing_or_invalid_coordinate")

    def test_axis_swap(self):
        points = [(0,0),(2,0),(0,2),(2,2)]
        self.assertEqual(diagnose(row(points)), diagnose(row([(y,x) for x,y in points])))
