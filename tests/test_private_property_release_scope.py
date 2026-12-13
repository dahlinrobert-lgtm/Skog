"""Offline synthetic release scope tests, using existing production-shaped manifest rules."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from scripts.lantmateriet_inventory_envelope import build_inventory_envelope
from scripts.lantmateriet_municipal_publication import MunicipalPublicationStore
from scripts.lantmateriet_national_release import NationalReleaseStore
from scripts.private_property_search_index import build_index
from scripts.private_property_release_scope import evaluate_search_release

def row(code="2580",fid=1):
    return {"synthetic":True,"kommunkod":code,"trakt":"TEST","block":"3","enhet":22,
            "registerenhetsreferens":"SYNTHETIC-A","source":{
                "package_municipality_code":code,"archive_sha256":"0"*64,
                "layer":"registerenhetsomradesyta","fid":fid}}

def query(tract="TEST",code="2580"):
    return {"kommunkod":code,"trakt":tract,"block":"3","enhet":22}

class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name)
        municipal=MunicipalPublicationStore(root/"municipal")
        national=NationalReleaseStore(root/"national",municipal)
        self.hashes={}
        for code in ("2580","2582"):
            h=hashlib.sha256(("synthetic-source-"+code).encode()).hexdigest()
            self.hashes[code]=h
            municipal.publish(municipality_code=code,version_id="v1",run_id="run-"+code,
                source_sha256=h,schema_version=1,layer_count=7,total_layer_rows=1,
                validation_status="complete")
        self.envelope=build_inventory_envelope(
            source_id="lantmateriet.fastighetsindelning",
            collection_id="fastighetsindelning-nedladdning-vektor",
            inventory_run_id="synthetic-run-001",created_at="2026-12-13T00:00:00Z",
            items=[{"municipality_code":code,"asset_key":"synthetic-"+code,"bytes":10}
                   for code in ("2580","2582")])
        self.release=national.publish(release_id="synthetic-release-1",
                                       inventory_envelope=self.envelope)
        self.index=build_index([row()])
        self.addCleanup(self.index.close)
    def assess(self,designation=None,release=None,envelope=None,hashes=None):
        return evaluate_search_release(self.index,query() if designation is None else designation,
            self.release if release is None else release,
            self.envelope if envelope is None else envelope,
            self.hashes if hashes is None else hashes)
    def test_complete_fixture_candidate_remains_private(self):
        v=self.assess()
        self.assertEqual(v["status"],"candidate")
        self.assertFalse(v["customer_publication"])
        self.assertFalse(v["national_coverage_verified"])
        self.assertTrue(v["scope_complete_within_fixture"])
    def test_negative_is_scoped_not_national_absence(self):
        v=self.assess(query(tract="OTHER"))
        self.assertEqual(v["status"],"no_match_in_complete_synthetic_scope")
        self.assertFalse(v["national_coverage_verified"])
    def test_missing_indexed_municipality_blocked(self):
        v=self.assess(hashes={"2580":self.hashes["2580"]})
        self.assertEqual(v["status"],"blocked")
        self.assertEqual(v["reason"],"index_scope_incomplete")
    def test_stale_index_source_hash_blocked(self):
        v=self.assess(hashes={**self.hashes,"2582":"f"*64})
        self.assertEqual(v["reason"],"source_hash_mismatch")
    def test_partial_release_blocked(self):
        v=self.assess(release={**self.release,"status":"partial"})
        self.assertEqual(v["status"],"blocked")
    def test_missing_release_member_blocked(self):
        v=self.assess(release={**self.release,"members":self.release["members"][:1]})
        self.assertEqual(v["reason"],"release_members_incomplete")
    def test_modified_envelope_digest_blocked(self):
        modified={**self.envelope,"inventory_sha256":"f"*64}
        v=self.assess(envelope=modified)
        self.assertEqual(v["status"],"blocked")
        self.assertIn("SHA-256",v["reason"])
    def test_cross_inventory_release_mismatch_blocked(self):
        altered=build_inventory_envelope(
            source_id="lantmateriet.fastighetsindelning",
            collection_id="fastighetsindelning-nedladdning-vektor",
            inventory_run_id="synthetic-run-002",created_at="2026-12-13T00:00:00Z",
            items=[{"municipality_code":code,"asset_key":"synthetic-"+code,"bytes":10}
                   for code in ("2580","2582")])
        v=self.assess(envelope=altered)
        self.assertEqual(v["reason"],"inventory_mismatch")
