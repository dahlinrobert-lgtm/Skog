import unittest
from shapely.geometry import box, mapping
from scripts.harvest_projection_study import project_polygon

class ProjectionStudyTests(unittest.TestCase):
    def test_central_meridian(self):
        raw = mapping(box(15, 60, 15.001, 60.001))
        result = project_polygon(raw, source_crs="EPSG:4326")
        self.assertAlmostEqual(result.bounds[0], 500000, delta=0.1)
        self.assertAlmostEqual(result.bounds[1], 6651411.19, delta=1)
        self.assertTrue(50 < result.bounds[2]-result.bounds[0] < 60)
        self.assertTrue(105 < result.bounds[3]-result.bounds[1] < 115)
        self.assertEqual(raw, mapping(box(15, 60, 15.001, 60.001)))

    def test_wrong_axis_and_crs(self):
        for raw, crs in [(mapping(box(60,15,61,16)), "EPSG:4326"),
                         (mapping(box(15,60,16,61)), "EPSG:3006")]:
            with self.assertRaises(ValueError):
                project_polygon(raw, source_crs=crs)

    def test_invalid_not_repaired(self):
        raw = {"type":"Polygon","coordinates":[[(15,60),(16,61),(16,60),(15,61),(15,60)]]}
        with self.assertRaises(ValueError):
            project_polygon(raw, source_crs="EPSG:4326")
