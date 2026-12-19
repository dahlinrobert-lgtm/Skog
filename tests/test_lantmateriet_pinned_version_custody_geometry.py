"""Actual synthetic schema/GEOS QA in the version-addressed fake chain."""
import tempfile
import unittest
from pathlib import Path

from scripts.audit_lantmateriet_fastighetsindelning_geometry import audit_archive
from scripts.lantmateriet_pinned_activation import Predecessor
from scripts.lantmateriet_pinned_version_custody import activate_version_pinned
from tests.test_lantmateriet_qa_publication_chain import _fixture
from tests.test_lantmateriet_pinned_version_custody import VersionStore, prepare


class ActualGeometryCustodyTests(unittest.TestCase):
    def test_real_geometry_qa_version_bound_create_and_update(self):
        store = VersionStore()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            one = prepare(store, "v1", raw=_fixture(root), auditor=audit_archive)
            first = activate_version_pinned(store, one)
            (root / "synthetic.gpkg").unlink()
            predecessor = Predecessor("v1",first["pointer_sha256"],first["committed_etag"])
            two = prepare(store, "v2", predecessor, raw=_fixture(root, offset=10), auditor=audit_archive)
            second = activate_version_pinned(store, two)
        self.assertNotEqual(one.package.sha256,two.package.sha256)
        self.assertEqual(second["pointer"]["package_version_id"],two.package.version_id)
        self.assertEqual(second["pointer"]["qa_candidate_sha256"],two.activation.qa_candidate_sha256)
        self.assertIn((one.package.scope,one.package.name,one.package.version_id),store.versions)
        self.assertEqual(len(store.writes),2)

    def test_actual_geometry_qa_active_reader_returns_exact_zip(self):
        from scripts.lantmateriet_active_version_reader import read_active_version
        from tests.test_lantmateriet_active_version_reader import active
        store = VersionStore()
        with tempfile.TemporaryDirectory() as directory:
            raw = _fixture(Path(directory))
            a = prepare(store,raw=raw,auditor=audit_archive)
            pin = active(store,a)
            store.put_version(a.package.name,b"not the approved ZIP")
            verified = read_active_version(store,pin)
        self.assertEqual(verified.package,raw)
        self.assertEqual(len(store.writes),1)

    def test_actual_invalid_geometry_never_produces_activation_candidate(self):
        store = VersionStore()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError,"geometry failure"):
                prepare(store, raw=_fixture(root,invalid_polygon=True), auditor=audit_archive)
        self.assertEqual(len(store.writes),0)
        self.assertEqual(len(store.versions),1)  # source candidate retained, no manifest


if __name__ == "__main__":
    unittest.main()
