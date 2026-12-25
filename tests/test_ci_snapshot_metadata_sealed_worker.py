import copy
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import ci_snapshot_metadata_sealed_worker as w
from scripts import ci_snapshot_metadata_observation as obs

@unittest.skipUnless(os.name=="posix","POSIX synthetic worker only")
class SealedWorkerTests(unittest.TestCase):
    def test_denies_wrong_owner_ref_revision_attempt_and_mode(self):
        for key,value in (("actor","other"),("triggering_actor","other"),("owner","other"),
                          ("repository","other/Skog"),("ref","refs/heads/feature"),
                          ("sha","0"*40),("approved_revision","0"*40),("attempt",2),
                          ("attempt",True),("event","push"),("mode","live"),("confirmation","I_APPROVE_METADATA_ONLY"),
                          ("source_run",0),("source_revision","0"*40),("archive_sha256","0"*64),
                          ("receipt_sha256","0"*64),("ledger_sha256","0"*64)):
            with self.subTest(key=key,value=value):
                context=w.fixture_context();context[key]=value
                with patch.object(w.subprocess,"Popen") as start:
                    with self.assertRaises(ValueError):w.rehearse(context)
                    start.assert_not_called()
    def test_missing_and_extra_context_refused(self):
        for context in ({},w.fixture_context()|{"live":True}):
            with patch.object(w.subprocess,"Popen") as start:
                with self.assertRaises(ValueError):w.rehearse(context)
                start.assert_not_called()
    def test_wrong_archive_denied_before_launch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"prior.zip";p.write_bytes(b"synthetic wrong archive")
            with patch.object(w.subprocess,"Popen") as start:
                with self.assertRaises(ValueError):w.rehearse(w.fixture_context(),archive=p)
                start.assert_not_called()
    def test_source_pins_fail_closed(self):
        root=Path(w.__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)
            for rel in w.PINS:
                p=target/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((root/rel).read_bytes())
            self.assertEqual(len(w._checked_inputs(target)),len(w.PINS))
            p=target/w.LEDGER_PATH;p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaises(ValueError):w._checked_inputs(target)
    def test_complete_real_child_fixture_not_custody(self):
        r=w.rehearse(w.fixture_context(),seconds=5)
        self.assertEqual(r["status"],"HOLD_SYNTHETIC_SEALED_REPLAY")
        self.assertEqual((r["synthetic_packages"],r["simulated_gets"],r["combined_attempts"]),(39,78,83))
        self.assertEqual(r["synthetic_body_bytes"],24169)
        self.assertEqual(r["budget_accounted_bytes"],616984)
        self.assertFalse(r["historical_custody_verified"])
        self.assertTrue(r["result_accepted"])
        self.assertTrue(r["child_reaped"])
        for k in w.DENIALS:self.assertIs(r[k],False)
    def test_actual_blocked_child_killed_no_result_accepted(self):
        r=w.rehearse(w.fixture_context(),scenario="blocked",seconds=.5)
        self.assertTrue(r["terminated_on_timeout"])
        self.assertTrue(r["child_reaped"])
        self.assertFalse(r["result_accepted"])
        self.assertLess(r["returncode"],0)
    def test_nonzero_child_no_result_accepted(self):
        r=w.rehearse(w.fixture_context(),scenario="failure",seconds=5)
        self.assertEqual(r["returncode"],7)
        self.assertFalse(r["result_accepted"])
        self.assertTrue(r["child_reaped"])
    def test_bad_scenario_timeout_before_start(self):
        for scenario,seconds in (("live",1),("complete",0),("complete",6),("complete",True)):
            with patch.object(w.subprocess,"Popen") as start:
                with self.assertRaises(ValueError):w.rehearse(w.fixture_context(),scenario,seconds)
                start.assert_not_called()
    def test_result_validation_no_authority_promotion(self):
        r=w.rehearse(w.fixture_context())
        result={k:v for k,v in r.items() if k not in ("terminated_on_timeout","child_reaped","returncode","result_accepted")}
        self.assertEqual(w._validate_result(result,False,r["packet_sha256"]),result)
        for key,val in (("owner_authenticated",True),("historical_custody_verified",True),("actual_http_requests",1),
                        ("packet_sha256","0"*64),("synthetic_packages",40),("security_review_complete",True),
                        ("simulated_gets",True),("status","PASS")):
            with self.subTest(key=key):
                changed=copy.deepcopy(result);changed[key]=val
                with self.assertRaises(ValueError):w._validate_result(changed,False,r["packet_sha256"])
    def test_bootstrap_refuses_changed_file_before_import(self):
        # No worker import should be attempted when staged file identity fails.
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sentinel.py";p.write_text("raise RuntimeError('not executed')")
            r=subprocess.run([w.sys.executable,"-I","-B","-c",w._BOOT,d,
                              json.dumps({"sentinel.py":obs.sha(b"other")})],
                             capture_output=True,timeout=5)
            self.assertEqual(r.returncode,9)
            self.assertEqual(r.stdout,b"")
            self.assertEqual(r.stderr,b"")
