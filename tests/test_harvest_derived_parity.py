import hashlib
import json
import unittest
from unittest.mock import patch
from shapely.geometry import box, mapping
from scripts.harvest_derived_parity import compare
from scripts.harvest_derived_geometry_proof import derive

class ParityTests(unittest.TestCase):
    def fixture(self):
        raw = json.dumps({"cutting_notifications":{"features":[
            {"id":"private-a","geometry":mapping(box(15,60,15.001,60.001))},
            {"id":"private-b","geometry":mapping(box(1,2,3,4))}]}}).encode()
        return dict(source_bytes=raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
                    snapshot_id="20261202T180727Z")

    def test_exact_parity(self):
        report = compare(**self.fixture())
        self.assertTrue(report["exact_disposition_parity"])
        self.assertEqual(report["geometry_digest_coverage"], 1)
        self.assertNotIn("private-", str(report))
        self.assertFalse(report["serving_approved"])

    def test_equal_counts_wrong_identity_fails(self):
        args = self.fixture()
        envelope = derive(**args)
        envelope["private_dispositions"] = [
            ("private-a","quarantined","geographic_envelope"),
            ("private-b","projected",None)]
        with patch("scripts.harvest_derived_parity.derive", return_value=envelope):
            with self.assertRaisesRegex(ValueError, "exact disposition parity mismatch"):
                compare(**args)

    def test_missing_digest_fails(self):
        args = self.fixture()
        envelope = derive(**args)
        envelope["private_geometry_digests"] = []
        with patch("scripts.harvest_derived_parity.derive", return_value=envelope):
            with self.assertRaisesRegex(ValueError, "geometry digest coverage mismatch"):
                compare(**args)
