import unittest
from scripts import national_harvest_projection_census as census
from shapely.geometry import mapping, box

class CensusTests(unittest.TestCase):
    def test_accounting(self):
        rows = [{"id":"a","geometry":mapping(box(15,60,15.001,60.001))},
                {"id":"b","geometry":{"type":"Polygon","coordinates":[[(15,60),(16,61),(16,60),(15,61),(15,60)]]}}]
        result = census.study(rows)
        self.assertEqual(result["counts"], {"projected":1,"invalid_source":1})
        self.assertEqual(result["unique_source_id_count"],2)
        self.assertFalse(result["serving_approved"])
        with self.assertRaises(ValueError):
            census.study(rows+rows)
