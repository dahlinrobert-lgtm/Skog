import hashlib
import json
import unittest
from shapely.geometry import box, mapping
from scripts.harvest_derived_geometry_proof import derive
from scripts.harvest_derived_test_envelope import replay_matches

class GeometryProofTests(unittest.TestCase):
    def fixture(self):
        raw = json.dumps({"cutting_notifications":{"features":[
            {"id":"a","geometry":mapping(box(15,60,15.001,60.001))},
            {"id":"b","geometry":mapping(box(1,2,3,4))}]}}).encode()
        return dict(source_bytes=raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
                    snapshot_id="20261202T180727Z")

    def test_actual_projection_and_replay(self):
        args = self.fixture()
        result = derive(**args)
        self.assertEqual(result["partition"]["projected_count"], 1)
        self.assertEqual(result["partition"]["quarantine_count"], 1)
        self.assertEqual(result["private_geometry_digests"][0][0], "a")
        self.assertRegex(result["private_geometry_digests"][0][1], r"^[0-9a-f]{64}$")
        self.assertTrue(replay_matches(result, derive(**args)))
        self.assertFalse(result["serving_approved"])

    def test_hash_mismatch(self):
        with self.assertRaisesRegex(ValueError, "source hash mismatch"):
            derive(**(self.fixture() | {"expected_sha256":"0"*64}))

    def test_unexpected_failure_closed(self):
        from unittest.mock import patch
        with patch("scripts.harvest_derived_geometry_proof.project_polygon", side_effect=RuntimeError("private")):
            with self.assertRaisesRegex(ValueError, "^experimental geometry derivation failed$"):
                derive(**self.fixture())
