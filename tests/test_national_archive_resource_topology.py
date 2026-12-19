"""Pinned Shapely integration runs in existing geometry QA CI, no skip on Linux."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.national_archive_record_resource import Policy, supervise_local_export
from test_national_archive_record_normalizer import feature,fixture
from test_national_archive_topology import geometry_cases,pin


class ResourceTopologyTests(unittest.TestCase):
    def test_spawn_complete_gated_census_and_planar_topology(self):
        fs=[]
        for i,(_,geometry,_) in enumerate(geometry_cases(),1):
            f=feature(i)
            f["geometry"]=geometry
            fs.append(f)
        state,report=fixture(*fs)
        data=json.dumps(state).encode()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"synthetic.json"
            path.write_bytes(data)
            policy=Policy(len(data),2048*1024*1024,512*1024*1024,15000,9,1000)
            r=supervise_local_export(path,expected_bytes=len(data),
                    expected_sha256=hashlib.sha256(data).hexdigest(),report=report,
                    crs_pin=pin(report),policy=policy)
            self.assertEqual(r["status"],"COMPLETE")
            self.assertEqual(r["receipt"]["topology"]["counts"]["valid_planar"],3)
            self.assertEqual(r["receipt"]["topology"]["counts"]["invalid_planar"],6)
            self.assertEqual(r["receipt"]["topology"]["engine"]["shapely_version"],"2.2.0")
            self.assertEqual(r["receipt"]["disposition"],"hold")
            self.assertEqual(path.read_bytes(),data)
            self.assertNotIn("coordinates",json.dumps(r))


if __name__ == "__main__":
    unittest.main()
