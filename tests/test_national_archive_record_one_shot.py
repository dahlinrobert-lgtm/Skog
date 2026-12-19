import gzip
import hashlib
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from scripts.monitor_national import canonical_hash
from scripts.national_archive_census_one_shot import (
    ArchivePlan,HISTORICAL,CONFIRMATION,_owner_gate,_fingerprints,_run_plan,
)
from scripts.national_archive_record_resource import Policy
from test_national_archive_record_normalizer import feature, fixture


class OwnerGateTests(unittest.TestCase):
    def test_exact_owner_gate_and_attempt(self):
        env={"GITHUB_ACTIONS":"true","GITHUB_EVENT_NAME":"workflow_dispatch",
             "GITHUB_REF":"refs/heads/main","GITHUB_RUN_ATTEMPT":"1",
             "GITHUB_SHA":"1"*40,"APPROVED_COMMIT":"1"*40,"CONFIRMATION":CONFIRMATION,
             "GITHUB_ACTOR":"dahlinrobert-lgtm","GITHUB_TRIGGERING_ACTOR":"dahlinrobert-lgtm",
             "GITHUB_REPOSITORY":"dahlinrobert-lgtm/Skog"}
        self.assertTrue(_owner_gate(env))
        for key in env:
            with self.subTest(key=key):
                self.assertFalse(_owner_gate(dict(env,**{key:"invalid"})))
        self.assertFalse(_owner_gate(dict(env,GITHUB_RUN_ATTEMPT="2")))

    def test_historical_exact_budget_metadata(self):
        self.assertEqual(len(HISTORICAL.members),5)
        self.assertEqual(sum(m[1] for m in HISTORICAL.members),303262056)
        self.assertEqual(sum(m[2] for m in HISTORICAL.members),924402612)
        self.assertEqual(HISTORICAL.records,133809)


@unittest.skipUnless(sys.platform=="linux","Linux offline worker only")
class OneShotSyntheticTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name)
        self.root=base/"checkout/data/national"
        self.temp=base/"private"
        self.temp.mkdir()
        (self.root/"snapshots").mkdir(parents=True)
        f=feature(123987)
        f["properties"]["Beteckn"]="PRIVATE-SYNTHETIC"
        state,report=fixture(f,feature(2))
        snapshot=report["source_snapshot_id"]
        self.path=self.root/"snapshots"/(snapshot+".json.gz")
        data=json.dumps(state,separators=(",",":")).encode()
        compressed=gzip.compress(data,mtime=0)
        self.path.write_bytes(compressed)
        digest=hashlib.sha256(compressed).hexdigest()
        manifest={"schema_version":2,"status":"complete","scope":{"type":"national"},
                  "snapshot_id":snapshot,"captured_at_utc":report["source_captured_at_utc"],
                  "archive_snapshot":{"path":report["source_archive_path"],"bytes":len(compressed),"sha256":digest},
                  "latest_complete_state":{"storage":"reconstructed_from_archive_chain",
                  "head_snapshot":report["source_archive_path"],"records":2,"canonical_sha256":canonical_hash(state)}}
        raw=json.dumps(manifest).encode()
        (self.root/"latest-manifest.json").write_bytes(raw)
        blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
        self.plan=ArchivePlan(snapshot,report["source_captured_at_utc"],2,canonical_hash(state),blob,
                              len(raw),digest,((self.path.name,len(compressed),len(data)),),1,0)
        self.policy=Policy(1024*1024,256*1024*1024,128*1024*1024,5000,2,8)

    def run_plan(self,plan=None,policy=None,deadline=5000):
        return _run_plan(self.root,self.temp,plan or self.plan,policy=policy or self.policy,
                         address_space=256*1024*1024,rss=128*1024*1024,deadline_ms=deadline)

    def test_exact_restore_then_bounded_census_without_raw_report(self):
        before=self.path.read_bytes()
        result=self.run_plan()
        self.assertEqual(result["status"],"complete")
        self.assertEqual(result["disposition"],"hold")
        receipt=result["assessment"]["receipt"]
        self.assertEqual(receipt["record_count"],2)
        self.assertIsNone(receipt["topology"])
        self.assertEqual(receipt["state_sha256"],self.plan.state_sha)
        self.assertEqual(receipt["input_sha256"],result["restore"]["export_sha256"])
        self.assertEqual(self.path.read_bytes(),before)
        self.assertFalse(list(self.temp.iterdir()))
        for value in ("PRIVATE-SYNTHETIC","123987","coordinates",str(self.temp)):
            self.assertNotIn(value,json.dumps(result))

    def test_extra_member_wrong_expanded_and_head_fail_closed(self):
        member=self.plan.members[0]
        for plan in (replace(self.plan,members=((member[0],member[1],member[2]-1),)),
                     replace(self.plan,head_sha="0"*64),
                     replace(self.plan,manifest_git_blob="1"*40)):
            with self.subTest(plan=plan),self.assertRaises(ValueError):
                self.run_plan(plan)
            self.assertFalse(list(self.temp.iterdir()))
        extra=self.root/"snapshots"/"extra"
        extra.write_bytes(b"synthetic")
        with self.assertRaises(ValueError):
            self.run_plan()
        self.assertFalse(list(self.temp.iterdir()))

    def test_source_symlink_and_temporary_scope_rejected(self):
        copy=self.root/"copy.gz"
        self.path.rename(copy)
        self.path.symlink_to(copy)
        with self.assertRaises(ValueError):
            self.run_plan()
        with self.assertRaises(ValueError):
            _run_plan(self.root,self.root,self.plan,policy=self.policy,
                      address_space=256*1024*1024,rss=128*1024*1024,deadline_ms=5000)

    def test_output_budget_and_deadline_no_report(self):
        for policy,deadline in ((replace(self.policy,max_input_bytes=1),5000),(self.policy,1)):
            with self.subTest(deadline=deadline),self.assertRaises(ValueError):
                self.run_plan(policy=policy,deadline=deadline)
            self.assertFalse(list(self.temp.iterdir()))

    def test_census_failure_does_not_publish_restore_only(self):
        with self.assertRaisesRegex(ValueError,"census_failed_closed"):
            self.run_plan(policy=replace(self.policy,max_positions=7))
        self.assertFalse(list(self.temp.iterdir()))


if __name__=="__main__":
    unittest.main()
