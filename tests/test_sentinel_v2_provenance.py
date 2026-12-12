import tempfile
import unittest
from pathlib import Path
from scripts.sentinel_v2_provenance import build, verify, write_create_only

def fixture(**overrides):
    item = {"id":"synthetic","collection":"sentinel-2-l2a","properties":{"datetime":"2024-01-01T00:00:00Z"},
            "geometry":{"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}}
    page = {"type":"FeatureCollection","features":[item],"links":[]}
    args = dict(known_id="synthetic",known_acquired_at="2024-01-01T00:00:00Z",
                run_id=1,run_attempt=1,commit_sha="a"*40,polygon_index=1,
                frozen_report_sha256="4c3e8b158491dfbbd0fe7c7a56ebfa022eb4b70b8b3d5285c83605d561178e96",
                captured_at="2026-12-12T00:00:00Z")
    args.update(overrides)
    return build([page],[page],**args)

class TestProvenance(unittest.TestCase):
    def test_digest(self):
        e=fixture()
        self.assertEqual(verify(e,e["payload_sha256"]),e["payload_sha256"])
    def test_tamper(self):
        e=fixture()
        e["payload"]["provenance"]["run_id"]=2
        with self.assertRaises(ValueError):
            verify(e,e["payload_sha256"])
    def test_external_digest(self):
        e=fixture()
        with self.assertRaises(ValueError):
            verify(e,"0"*64)
    def test_invalid_source(self):
        with self.assertRaises(ValueError):
            fixture(frozen_report_sha256="0"*64)
    def test_invalid_run(self):
        with self.assertRaises(ValueError):
            fixture(run_attempt=0)
    def test_create_only(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"baseline.json"
            e=fixture()
            write_create_only(path,e)
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):
                write_create_only(path,e)
            self.assertEqual(path.read_bytes(),before)
