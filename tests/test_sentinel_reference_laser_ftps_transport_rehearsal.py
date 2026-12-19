import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_ftps_transport_rehearsal as t
from scripts import sentinel_reference_laser_ftps_inventory_contract as inventory


def fixture(entries=None):
    if entries is None:
        entries = [{"name": "artificial.zip", "facts": {"type": "file", "size": "123"}},
                   {"name": "artificial-dir", "facts": {"type": "dir"}}]
    return json.dumps({"fixture_complete": True, "entries": entries}).encode()


def transcript(data=None):
    if data is None:
        data = [fixture()]
    values = (220, 234, True, 230, 200, 200, 150, True, data, 226, 221)
    return [{"phase": phase, "value": v, "elapsed_ms": i*100}
            for i, ((phase, _), v) in enumerate(zip(t.PHASES, values))]


class Transport(unittest.TestCase):
    def assert_blocked(self, r, reason, census=None):
        self.assertEqual(r, t._report(reason, census))
        for flag in (*inventory.FLAGS, "actual_tls_verified", "actual_listing_complete",
                     "retry_authorized"):
            self.assertIs(r[flag], False)
        for key in ("network_requests", "source_files_opened", "source_bytes_downloaded",
                    "storage_writes"):
            self.assertEqual(r[key], 0)
        self.assertNotIn("artificial.zip", str(r))

    def test_complete_ordered_fixture(self):
        r=t.rehearse_transcript(transcript())
        self.assertEqual(r["synthetic_census"]["declared_file_bytes"],123)
        self.assert_blocked(r,"synthetic_inventory_transport_complete",
                            inventory.review_synthetic(fixture())["synthetic_census"])

    def test_chunks(self):
        raw=fixture()
        r=t.rehearse_transcript(transcript([raw[:7],raw[7:]]))
        self.assert_blocked(r,"synthetic_inventory_transport_complete",
                            inventory.review_synthetic(raw)["synthetic_census"])

    def test_empty_inventory(self):
        r=t.rehearse_transcript(transcript([fixture([])]))
        self.assert_blocked(r,"synthetic_inventory_transport_complete",
                            inventory.review_synthetic(fixture([]))["synthetic_census"])

    def test_greeting_failure(self):
        a=transcript();a[0]["value"]=421
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_greeting_failed")

    def test_tls_failure(self):
        a=transcript();a[1]["value"]=500
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_tls_failed")

    def test_peer_verdict_strict(self):
        for v in (False,1,"true",None):
            a=transcript();a[2]["value"]=v
            self.assert_blocked(t.rehearse_transcript(a),"synthetic_peer_unverified")

    def test_auth_failure(self):
        a=transcript();a[3]["value"]=530
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_auth_failed")

    def test_pbsz_failure(self):
        a=transcript();a[4]["value"]=503
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_pbsz_failed")

    def test_protection_failure(self):
        a=transcript();a[5]["value"]=534
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_data_protection_failed")

    def test_listing_start_failure(self):
        a=transcript();a[6]["value"]=550
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_inventory_start_failed")

    def test_alternate_preliminary_code(self):
        a=transcript();a[6]["value"]=125
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_inventory_transport_complete",
                            inventory.review_synthetic(fixture())["synthetic_census"])

    def test_data_peer_verdict_strict(self):
        for v in (False,1,"true",None):
            a=transcript();a[7]["value"]=v
            self.assert_blocked(t.rehearse_transcript(a),"synthetic_data_peer_unverified")

    def test_completion_failure_suppresses_census(self):
        a=transcript();a[9]["value"]=426
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_inventory_incomplete")

    def test_cleanup_failure_suppresses_census(self):
        a=transcript();a[10]["value"]=421
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_cleanup_unverified")

    def test_missing_or_extra_step(self):
        for a in (transcript()[:-1],transcript()+[transcript()[6]],None):
            self.assert_blocked(t.rehearse_transcript(a),"synthetic_transcript_shape")

    def test_reorder_or_extra_fields(self):
        a=transcript();a[2],a[3]=a[3],a[2]
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_transcript_order")
        a=transcript();a[0]["host"]="private"
        self.assert_blocked(t.rehearse_transcript(a),"synthetic_transcript_order")

    def test_invalid_budget(self):
        for v in (True,-1,10001,1.0,0):
            a=transcript();a[10]["elapsed_ms"]=v
            self.assert_blocked(t.rehearse_transcript(a),"synthetic_deadline")

    def test_chunk_count_and_type(self):
        for v in ([],[b""] , [b"a"]*17,[bytearray(b"a")],b"a"):
            self.assert_blocked(t.rehearse_transcript(transcript(v)),"synthetic_data_invalid")

    def test_chunk_byte_budget(self):
        self.assert_blocked(t.rehearse_transcript(transcript([b"a"*65536,b"b"])),
                            "synthetic_data_invalid")

    def test_invalid_inventory_suppresses_all(self):
        self.assert_blocked(t.rehearse_transcript(transcript([fixture([
            {"name":"../bad","facts":{"type":"file","size":"1"}}])])),
                            "unsafe_name")

    def test_cli_inert(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",t.__file__,"--live"],
                         capture_output=True,text=True,timeout=5)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stderr,"")
        self.assertEqual(json.loads(p.stdout),{"status":"blocked",
            "reason":"ftps_activation_not_implemented","network_requests":0})
