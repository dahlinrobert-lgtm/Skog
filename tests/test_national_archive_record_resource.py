import hashlib
import json
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from scripts.monitor_national import canonical_hash
from scripts.national_archive_record_resource import Policy, supervise_local_export, _supervise
from test_national_archive_record_normalizer import feature, fixture


@unittest.skipUnless(sys.platform == "linux", "Linux resource fixture only")
class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"synthetic.json"
        self.state,self.report=fixture(feature(987654321),feature(2))
        self.state["cutting_notifications"]["features"][0]["properties"]["Beteckn"]="PRIVATE-SYNTHETIC"
        self.report["canonical_sha256"]=canonical_hash(self.state)
        self.write(json.dumps(self.state).encode())
        self.policy=Policy(self.size, 256*1024*1024, 128*1024*1024, 5000,2,8)

    def write(self, data):
        self.path.write_bytes(data)
        self.size=len(data)
        self.digest=hashlib.sha256(data).hexdigest()

    def args(self, **overrides):
        return dict(expected_bytes=self.size,expected_sha256=self.digest,
                    report=self.report,crs_pin=None,policy=self.policy)|overrides

    def run_case(self, case="ok", **overrides):
        return _supervise(self.path,case=case,**self.args(**overrides))

    def test_exact_input_aggregate_and_no_write(self):
        original=self.path.read_bytes()
        r=supervise_local_export(self.path,**self.args())
        self.assertEqual(r["status"],"COMPLETE")
        self.assertEqual(r["exit_code"],0)
        self.assertEqual(r["worker_phase"],"result_written")
        self.assertEqual(r["receipt"]["input_sha256"],self.digest)
        self.assertEqual(r["receipt"]["state_sha256"],self.report["canonical_sha256"])
        self.assertEqual(r["receipt"]["record_count"],2)
        self.assertEqual(r["receipt"]["identity"]["both_agree"],2)
        self.assertEqual(r["receipt"]["census_positions"],8)
        self.assertGreater(r["receipt"]["child_peak_rss_bytes"],0)
        self.assertLessEqual(r["receipt"]["child_peak_rss_bytes"],self.policy.max_rss_bytes)
        self.assertIsNone(r["receipt"]["topology"])
        self.assertIsNone(r["receipt"]["rights_evidence_ref"])
        self.assertEqual(r["receipt"]["disposition"],"hold")
        self.assertEqual(self.path.read_bytes(),original)
        serialized=json.dumps(r)
        for token in ("PRIVATE-SYNTHETIC","987654321",str(self.path),"coordinates"):
            self.assertNotIn(token,serialized)

    def test_parent_rss_not_attributed_to_spawned_worker(self):
        # Reproduce a large unittest-discovery parent without increasing the
        # child's original RSS ceiling. Keep pages resident across spawn.
        from scripts.private_property_synchronized_resource_sampler import proc_rss
        resident=bytearray(160*1024*1024)
        for offset in range(0,len(resident),4096):
            resident[offset]=1
        self.assertGreater(proc_rss(os.getpid()),self.policy.max_rss_bytes)
        r=self.run_case()
        self.assertEqual(r["status"],"COMPLETE")
        self.assertEqual(r["receipt"]["child_peak_rss_basis"],"linux_proc_self_VmHWM_since_exec")
        self.assertLessEqual(r["receipt"]["child_peak_rss_bytes"],self.policy.max_rss_bytes)
        self.assertEqual(resident[-4096],1)

    def test_file_digest_and_size_mismatch(self):
        for args in ({"expected_sha256":"0"*64},{"expected_bytes":self.size-1}):
            with self.subTest(args=args):
                r=self.run_case(**args)
                self.assertEqual(r["status"],"REJECTED")
                self.assertIsNone(r["receipt"])

    def test_last_component_symlink_and_fifo_rejected(self):
        for path in (Path(self.tmp.name)/"link",Path(self.tmp.name)/"pipe"):
            if path.name=="link":
                path.symlink_to(self.path)
            else:
                os.mkfifo(path)
            r=supervise_local_export(path,**self.args())
            self.assertEqual(r["status"],"REJECTED")
            self.assertIsNone(r["receipt"])

    def test_byte_budget_preflight_and_report_pin_reject(self):
        for args in ({"policy":replace(self.policy,max_input_bytes=self.size-1)},
                     {"policy":replace(self.policy,max_records=1)},
                     {"report":dict(self.report,status="partial")},
                     {"report":dict(self.report,record_count=True)},
                     {"expected_bytes":True},{"expected_sha256":"invalid"}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.run_case(**args)

    def test_same_file_content_wrong_restore_hash(self):
        r=self.run_case(report=dict(self.report,canonical_sha256="0"*64))
        self.assertEqual(r["status"],"REJECTED")
        self.assertIsNone(r["receipt"])

    def test_duplicate_json_key_and_nonfinite_rejected(self):
        # Even if the caller pins exact file bytes, duplicate keys and NaN
        # are not permitted to become a canonical decoded state.
        source=self.path.read_bytes()
        for data in (source[:-1]+b',"checked_at":"2026-12-02T18:07:27.261546Z"}',
                     source[:-1]+b',"extra":NaN}'):
            self.write(data)
            r=self.run_case(policy=replace(self.policy,max_input_bytes=self.size))
            self.assertEqual(r["status"],"REJECTED")
            self.assertIsNone(r["receipt"])

    def test_position_budget_after_decode(self):
        r=self.run_case(policy=replace(self.policy,max_positions=7))
        self.assertEqual(r["status"],"REJECTED")
        self.assertIsNone(r["receipt"])

    def test_actual_child_address_space_ceiling(self):
        policy=replace(self.policy,max_address_space_bytes=64*1024*1024,max_rss_bytes=64*1024*1024)
        r=self.run_case("alloc_over_limit",policy=policy)
        self.assertEqual(r["exit_code"],76)  # real MemoryError under RLIMIT_AS
        self.assertEqual(r["status"],"REJECTED")
        self.assertIsNone(r["receipt"])

    def test_rss_threshold_and_peak_receipt_rejection(self):
        r=self.run_case(policy=replace(self.policy,max_rss_bytes=1*1024*1024))
        self.assertIn(r["status"],("RSS_LIMIT","REJECTED"))
        self.assertIsNone(r["receipt"])
        r=self.run_case("oversize_rss")
        self.assertEqual(r["status"],"REJECTED")
        self.assertIsNone(r["receipt"])

    def test_packet_corruption_and_process_crash(self):
        for case in ("partial","wrong","crash","crash_after"):
            with self.subTest(case=case):
                r=self.run_case(case)
                self.assertEqual(r["status"],"REJECTED")
                self.assertIsNone(r["receipt"])
                if case=="crash_after":
                    self.assertEqual(r["worker_phase"],"result_written")
                    self.assertEqual(r["exit_code"],75)

    def test_deadline_including_result_then_hang(self):
        for case in ("hang","hang_after","ignore_term"):
            with self.subTest(case=case):
                r=self.run_case(case,policy=replace(self.policy,deadline_ms=1800))
                self.assertEqual(r["status"],"DEADLINE")
                self.assertIn(r["exit_code"],(-15,-9))
                self.assertIsNone(r["receipt"])
                self.assertLess(r["elapsed_ms"],5000)
                if case=="hang_after":
                    self.assertEqual(r["worker_phase"],"result_written")
                if case=="ignore_term":
                    self.assertEqual(r["exit_code"],-9)

    def test_synthetic_national_record_count_rehearsal(self):
        # Same count as prior historical metadata, deliberately tiny triangles
        # and repeated synthetic attributes; no claim of production capacity.
        n=133809
        state,report=fixture(*(feature(i) for i in range(1,n+1)))
        data=json.dumps(state,separators=(",",":")).encode()
        self.write(data)
        policy=Policy(self.size,2048*1024*1024,768*1024*1024,30000,n,n*4)
        r=self.run_case(report=report,policy=policy)
        self.assertEqual(r["status"],"COMPLETE")
        self.assertEqual(r["receipt"]["record_count"],n)
        self.assertEqual(r["receipt"]["census_positions"],n*4)
        self.assertEqual(r["receipt"]["duplicate_extra_records"],0)
        self.assertIsNone(r["receipt"]["topology"])
        self.assertEqual(r["receipt"]["disposition"],"hold")

    def test_missing_topology_pin_not_zero_and_bad_pin_fails_before_spawn(self):
        with self.assertRaises(ValueError):
            self.run_case(crs_pin={})


if __name__ == "__main__":
    unittest.main()
