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

    def test_sanitized_rejections(self):
        from unittest.mock import patch
        from shapely.geometry import Point
        rows = [{"id":"secret-a","geometry":mapping(box(1,2,3,4))},
                {"id":"secret-b","geometry":mapping(Point(15,60))},
                {"id":"secret-c","geometry":mapping(box(15,60,15.001,60.001))}]
        result = census.study(rows)
        self.assertEqual(result["other_rejection_reason_counts"],
                         {"geographic_envelope":1,"geometry_type_dimension":1})
        self.assertEqual(result["counts"], {"other_rejected":2,"projected":1})
        with patch.object(census, "project_polygon", side_effect=RuntimeError("secret-coordinates")):
            result = census.study(rows[2:])
        self.assertEqual(result["other_rejection_reason_counts"], {"unexpected_projection_error":1})
        self.assertNotIn("secret", str(result))
        self.assertFalse(result["serving_approved"])
