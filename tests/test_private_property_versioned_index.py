import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.lantmateriet_inventory_envelope import build_inventory_envelope
from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
from scripts.lantmateriet_national_release import NationalReleaseStore
from scripts.private_property_versioned_index import SyntheticIndexStore
from tests.test_private_property_reference_catalog import row, package, query


class VersionedIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.root = root / "index"
        self.store = SyntheticIndexStore(self.root)
        municipal = MunicipalPublicationStore(root / "municipal")
        national = NationalReleaseStore(root / "national",municipal)
        codes = ("2580","2582")
        self.packages = {"2580":package([row()]),
                         "2582":package([row(code="2582")],"2582")}
        for code in codes:
            municipal.publish(municipality_code=code,version_id="v1",
                run_id="run-"+code,source_sha256=self.packages[code]["archive_sha256"],
                schema_version=1,layer_count=7,total_layer_rows=1,validation_status="complete")
        self.envelope=build_inventory_envelope(
            source_id="lantmateriet.fastighetsindelning",
            collection_id="fastighetsindelning-nedladdning-vektor",
            inventory_run_id="synthetic-index-run-1",
            created_at="2026-12-13T00:00:00Z",
            items=[{"municipality_code":code,"asset_key":"synthetic-"+code,"bytes":100}
                   for code in codes])
        self.release=national.publish(release_id="synthetic-release-1",
                                      inventory_envelope=self.envelope)

    def publish(self,version="v1",packages=None,release=None,envelope=None):
        return self.store.publish(version_id=version,
            packages=self.packages if packages is None else packages,
            release=self.release if release is None else release,
            inventory_envelope=self.envelope if envelope is None else envelope)

    def test_create_and_readback_binds_full_provenance(self):
        self.publish()
        hit=self.store.search_current(query())
        self.assertEqual(hit["status"],"ambiguous")
        self.assertEqual(hit["active_version_id"],"v1")
        self.assertEqual(len(hit["candidates"][0]["representations"]),2)
        self.assertEqual({r["source"]["archive_sha256"] for r in hit["candidates"][0]["representations"]},
                         {"a"*64,"b"*64})
        self.assertFalse(hit["customer_publication"])

    def test_missing_active_version_blocks(self):
        self.assertEqual(self.store.search_current(query())["status"],"blocked")

    def test_incomplete_package_blocks_and_preserves_old(self):
        self.publish()
        partial=copy.deepcopy(self.packages)
        partial["2580"]["status"]="partial"
        with self.assertRaises(ValueError):self.publish("v2",packages=partial)
        self.assertEqual(self.store.current()["manifest"]["version_id"],"v1")

    def test_missing_package_blocks_and_preserves_old(self):
        self.publish()
        incomplete={"2580":self.packages["2580"]}
        with self.assertRaisesRegex(ValueError,"package scope"):self.publish("v2",packages=incomplete)
        self.assertEqual(self.store.current()["manifest"]["version_id"],"v1")

    def test_source_hash_mismatch_blocks(self):
        bad=copy.deepcopy(self.packages)
        bad["2582"]["archive_sha256"]="f"*64
        bad["2582"]["rows"][0]["source"]["archive_sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"source hash mismatch"):self.publish(packages=bad)

    def test_census_mismatch_on_readback_fails_closed(self):
        self.publish()
        path=self.root/"versions"/"v1"/"catalog.json"
        catalog=json.loads(path.read_text())
        catalog["source_row_count"]+=1
        path.write_text(json.dumps(catalog))
        with self.assertRaisesRegex(ValueError,"checksum mismatch"):self.store.current()

    def test_tampered_manifest_rejected(self):
        self.publish()
        path=self.root/"versions"/"v1"/"manifest.json"
        path.write_text("{}")
        with self.assertRaisesRegex(ValueError,"checksum mismatch"):self.store.current()

    def test_conflicting_reuse_version_rejected(self):
        self.publish()
        with self.assertRaisesRegex(ValueError,"different content"):
            self.publish(packages={"2580":package([row(),row(fid=2)]),
                                   "2582":self.packages["2582"]})

    def test_idempotent_publish(self):
        a=self.publish();b=self.publish()
        self.assertEqual(a,b)

    def test_activation_failure_keeps_previous(self):
        self.publish()
        with patch("scripts.private_property_versioned_index._activate",
                   side_effect=OSError("synthetic activation fault")):
            with self.assertRaises(OSError):self.publish("v2")
        self.assertEqual(self.store.current()["manifest"]["version_id"],"v1")

    def test_unresolved_source_row_is_counted(self):
        packages=copy.deepcopy(self.packages)
        packages["2580"]["rows"]=[row(ref=None)]
        self.publish(packages=packages)
        active=self.store.current()["catalog"]
        self.assertEqual(len(active["unresolved"]),1)
        self.assertEqual(active["source_row_count"],2)
        self.assertEqual(self.store.search_current(query())["status"],"missing_reference")

    def test_reject_invalid_inventory(self):
        altered={**self.envelope,"inventory_sha256":"0"*64}
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
            self.publish(envelope=altered)
