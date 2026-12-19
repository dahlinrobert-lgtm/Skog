import hashlib
import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_private_archive_contract as a


def sample():
    raw=b"synthetic"
    return dict(scope="fixture-small-sample", generation="fixture-v2", synthetic_only=True, prior_complete=True,
        entries=[dict(name="sample.zip", declared_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                      retrieved_utc="2026-12-19T12:00:00Z", remote_modified_utc="2026-11-19T12:00:00Z",
                      scan_date=None, scan_date_source="unverified")],
        prior=[dict(generation="fixture-v1",name="sample.zip")],
        capacity=dict(local_free_bytes=100,cloud_free_bytes=100,local_reserve_bytes=10,
                      cloud_reserve_bytes=10,transfer_budget_bytes=50))


def observations():
    raw=b"synthetic"
    return [dict(name="sample.zip",staged=raw,archive=raw,working=raw,
                 archive_local_available=True,working_local_available=True,sync_complete=True)]


class Archive(unittest.TestCase):
    def assert_hold(self, r, reason):
        self.assertEqual(r["status"],"blocked")
        self.assertEqual(r["reason"],reason)
        self.assertEqual(r["network_requests"],0)
        self.assertEqual(r["storage_writes"],0)
        for k in ("actual_capacity_verified","actual_copy_verified","actual_archive_verified",
                  "hydration_authorized","overwrite_authorized","extraction_authorized",
                  "download_authorized","storage_write_authorized","actual_historical_coverage_verified"):
            self.assertIs(r[k],False)
        self.assertNotIn("sample.zip",str(r))
        if reason not in ("synthetic_capacity_plan_complete","synthetic_manifest_verified"):
            self.assertIsNone(r["synthetic_capacity_plan"])
            self.assertIsNone(r["synthetic_manifest_sha256"])

    def test_capacity_plan(self):
        r=a.plan_synthetic(sample())
        self.assert_hold(r,"synthetic_capacity_plan_complete")
        self.assertEqual(r["synthetic_capacity_plan"]["local_original_copy_bytes"],27)
        self.assertEqual(r["synthetic_capacity_plan"]["cloud_original_bytes"],9)

    def test_exact_capacity_boundary(self):
        f=sample();f["capacity"].update(local_free_bytes=37,cloud_free_bytes=19,transfer_budget_bytes=9)
        self.assert_hold(a.plan_synthetic(f),"synthetic_capacity_plan_complete")

    def test_local_capacity(self):
        f=sample();f["capacity"]["local_free_bytes"]=36
        self.assert_hold(a.plan_synthetic(f),"local_capacity")

    def test_cloud_capacity(self):
        f=sample();f["capacity"]["cloud_free_bytes"]=18
        self.assert_hold(a.plan_synthetic(f),"cloud_capacity")

    def test_transfer_budget(self):
        f=sample();f["capacity"]["transfer_budget_bytes"]=8
        self.assert_hold(a.plan_synthetic(f),"transfer_budget")

    def test_capacity_types(self):
        for v in (True,-1,1.0,a.MAX_CAPACITY+1):
            f=sample();f["capacity"]["local_free_bytes"]=v
            self.assert_hold(a.plan_synthetic(f),"capacity_value")

    def test_no_live_or_national_scope(self):
        for k,v in (("scope","country"),("synthetic_only",False)):
            f=sample();f[k]=v
            self.assert_hold(a.plan_synthetic(f),"sample_scope")

    def test_incomplete_prior_held(self):
        for v in (False, None, 1):
            f=sample();f["prior_complete"]=v
            self.assert_hold(a.plan_synthetic(f),"prior_incomplete")

    def test_existing_generation_create_only(self):
        f=sample();f["prior"][0].update(generation="fixture-v2",name="other.zip")
        self.assert_hold(a.plan_synthetic(f),"existing_generation")

    def test_prior_duplicate(self):
        f=sample();f["prior"].append(dict(generation="fixture-v1",name="SAMPLE.ZIP"))
        self.assert_hold(a.plan_synthetic(f),"prior_duplicate")

    def test_duplicate_names(self):
        f=sample();f["entries"].append(dict(f["entries"][0],name="SAMPLE.ZIP"))
        self.assert_hold(a.plan_synthetic(f),"duplicate_name")

    def test_unsafe_names(self):
        for name in ("../sample.zip","CON.zip","a/b"):
            f=sample();f["entries"][0]["name"]=name
            self.assert_hold(a.plan_synthetic(f),"unsafe_name")

    def test_generation_invalid(self):
        f=sample();f["generation"]="../fixture-v2"
        self.assert_hold(a.plan_synthetic(f),"generation_invalid")

    def test_declared_sizes(self):
        for v in (0,-1,True,1.0,2**40+1):
            f=sample();f["entries"][0]["declared_bytes"]=v
            self.assert_hold(a.plan_synthetic(f),"declared_size")

    def test_file_budget(self):
        f=sample();f["entries"]*=33
        self.assert_hold(a.plan_synthetic(f),"sample_file_budget")

    def test_digest_invalid(self):
        f=sample();f["entries"][0]["sha256"]="A"*64
        self.assert_hold(a.plan_synthetic(f),"digest_invalid")

    def test_date_separation(self):
        f=sample();f["entries"][0]["scan_date"]="2026-11-19"
        self.assert_hold(a.plan_synthetic(f),"scan_date_unverified")

    def test_bad_timestamp(self):
        f=sample();f["entries"][0]["remote_modified_utc"]="2026-02-30T00:00:00Z"
        self.assert_hold(a.plan_synthetic(f),"timestamp_invalid")

    def test_missing_field(self):
        f=sample();del f["entries"][0]["scan_date"]
        self.assert_hold(a.plan_synthetic(f),"entry_shape")

    def test_verified_manifest(self):
        f=sample();r=a.verify_synthetic_copies(f,observations())
        self.assert_hold(r,"synthetic_manifest_verified")
        self.assertEqual(len(r["synthetic_manifest_sha256"]),64)
        f["capacity"]["local_free_bytes"]=101
        self.assertEqual(a.verify_synthetic_copies(f,observations())["synthetic_manifest_sha256"],r["synthetic_manifest_sha256"])

    def test_version_binds_manifest(self):
        f=sample();r=a.verify_synthetic_copies(f,observations())
        f["generation"]="fixture-v3"
        self.assertNotEqual(a.verify_synthetic_copies(f,observations())["synthetic_manifest_sha256"],r["synthetic_manifest_sha256"])

    def test_copy_unavailable_no_hydrate(self):
        for field in ("archive_local_available","working_local_available"):
            o=observations();o[0][field]=False
            self.assert_hold(a.verify_synthetic_copies(sample(),o),"copy_not_local")

    def test_sync_incomplete(self):
        o=observations();o[0]["sync_complete"]=False
        self.assert_hold(a.verify_synthetic_copies(sample(),o),"sync_unverified")

    def test_copy_size_mismatch(self):
        o=observations();o[0]["working"]=b"short"
        self.assert_hold(a.verify_synthetic_copies(sample(),o),"copy_size_mismatch")

    def test_copy_digest_mismatch(self):
        for field in ("staged","archive","working"):
            o=observations();o[0][field]=b"corrupted"
            self.assert_hold(a.verify_synthetic_copies(sample(),o),"copy_digest_mismatch")

    def test_copy_identity(self):
        o=observations();o[0]["name"]="SAMPLE.ZIP"
        self.assert_hold(a.verify_synthetic_copies(sample(),o),"copy_identity")

    def test_no_partial_manifest_on_late_copy_failure(self):
        f=sample();f["entries"].append(dict(f["entries"][0],name="second.zip"))
        o=observations();o.append(dict(o[0],name="second.zip",working=b"corrupted"))
        self.assert_hold(a.verify_synthetic_copies(f,o),"copy_digest_mismatch")

    def test_manifest_order_stable(self):
        f=sample();f["entries"].append(dict(f["entries"][0],name="second.zip"))
        o=observations();o.append(dict(o[0],name="second.zip"))
        r=a.verify_synthetic_copies(f,o)
        self.assert_hold(r,"synthetic_manifest_verified")
        f["entries"].reverse();o.reverse()
        self.assertEqual(a.verify_synthetic_copies(f,o),r)

    def test_copy_fixture_budget(self):
        f=sample();f["entries"][0]["declared_bytes"]=65536
        f["capacity"].update(local_free_bytes=300000,cloud_free_bytes=100000,transfer_budget_bytes=70000)
        self.assert_hold(a.verify_synthetic_copies(f,observations()),"copy_fixture_byte_budget")

    def test_cli_inert(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",a.__file__,"--live"],capture_output=True,text=True,timeout=5)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stderr,"")
        self.assertEqual(json.loads(p.stdout),{"status":"blocked","reason":"archive_activation_not_implemented","network_requests":0})
