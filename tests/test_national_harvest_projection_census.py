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

    def test_projected_postchecks(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from scripts.harvest_projection_study import validate_projected, ProjectionRejected
        cases = [("projected_empty", {"is_empty": True}),
                 ("projected_invalid_topology", {"is_valid": False}),
                 ("projected_nonfinite_bounds", {"bounds": (0, 0, float("inf"), 1)}),
                 ("projected_nonpositive_area", {"area": 0})]
        rows = [{"id":"secret-id","geometry":mapping(box(15,60,15.001,60.001))}]
        for code, overrides in cases:
            with self.subTest(code=code):
                values = dict(is_empty=False, is_valid=True, bounds=(0,0,1,1), area=1)
                values.update(overrides)
                with self.assertRaisesRegex(ProjectionRejected, "^"+code+"$"):
                    validate_projected(SimpleNamespace(**values))
                with patch.object(census, "project_polygon", side_effect=ProjectionRejected(code)):
                    result = census.study(rows)
                self.assertEqual(result["other_rejection_reason_counts"], {"invalid_projected_geometry":1})
                self.assertEqual(result["projected_rejection_subtype_counts"], {code:1})
                self.assertNotIn("secret", str(result))
                self.assertFalse(result["serving_approved"])
        validate_projected(SimpleNamespace(is_empty=False, is_valid=True, bounds=(0,0,1,1), area=1))

    def test_partition_integration(self):
        from unittest.mock import patch
        rows = [{"id":"private-a","geometry":mapping(box(15,60,15.001,60.001))},
                {"id":"private-b","geometry":mapping(box(1,2,3,4))}]
        result = census.study(rows)
        partition = result["identity_partition"]
        self.assertEqual(partition["source_count"], 2)
        self.assertEqual(partition["projected_count"], 1)
        self.assertEqual(partition["quarantine_reasons"], {"geographic_envelope":1})
        self.assertNotIn("private", str(result))
        self.assertFalse(partition["source_removal_inference_allowed"])
        with patch.object(census, "validate_partition", side_effect=ValueError("identity partition mismatch")):
            with self.assertRaisesRegex(ValueError, "identity partition mismatch"):
                census.study(rows)
