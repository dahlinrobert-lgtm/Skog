import hashlib
import json
import unittest
from shapely.geometry import box, mapping
from scripts.harvest_frozen_manifest_replay import replay, verify_binding

class ManifestReplayTests(unittest.TestCase):
    def fixture(self):
        raw = json.dumps({"cutting_notifications":{"features":[
            {"id":"private-a","geometry":mapping(box(15,60,15.001,60.001))}]}}).encode()
        expected = dict(source_snapshot_id="20261202T180727Z", record_count=1,
                        canonical_sha256="a"*64, export_bytes=len(raw),
                        export_sha256=hashlib.sha256(raw).hexdigest())
        restore = dict(expected, status="complete", read_only=True, source_archive_modified=False)
        return raw, dict(expected), restore, expected

    def test_replay(self):
        raw, manifest, restore, expected = self.fixture()
        result = replay(raw, manifest, restore, expected=expected)
        self.assertTrue(result["same_process_geometry_replay_verified"])
        self.assertTrue(result["manifest_binding_verified"])
        self.assertFalse(result["serving_approved"])
        self.assertNotIn("private-a", str(result))

    def test_binding_failures(self):
        for target, key, value in [
            ("manifest","source_snapshot_id","wrong"),
            ("restore","canonical_sha256","wrong"),
            ("restore","source_archive_modified",True),
            ("restore","status","partial")]:
            raw, manifest, restore, expected = self.fixture()
            (manifest if target == "manifest" else restore)[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_binding(raw, manifest, restore, expected)
        raw, manifest, restore, expected = self.fixture()
        with self.assertRaises(ValueError):
            verify_binding(raw+b" ", manifest, restore, expected)
