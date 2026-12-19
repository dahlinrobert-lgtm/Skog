import datetime as dt
import http.client
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_first_root_owner_activation as m
from scripts import sentinel_reference_laser_first_root_owner_candidate as candidate
from scripts import sentinel_reference_laser_http_status_contract as status
from scripts import sentinel_reference_laser_http_status_probe_candidate as probe

SELF = m._digest(Path(m.__file__).read_bytes())
MODULES = {m.CANDIDATE: candidate, "sentinel_reference_laser_http_status_contract.py": status,
           "sentinel_reference_laser_http_status_probe_candidate.py": probe}


def fixture(**updates):
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    stamp = lambda value: value.strftime("%Y-%m-%dT%H:%M:%SZ")
    record = {"intent": candidate.PROPOSED_INTENT, "owner_confirmed": True,
              "scope": candidate.SCOPE, "candidate_sha256": m.PIN,
              "interpreter_sha256": candidate.PYTHON_PIN, "dependency_sha256": candidate.PINS,
              "issued_utc": stamp(now), "expires_utc": stamp(now + dt.timedelta(minutes=5))}
    outer = {"intent": m.INTENT, "owner_confirmed": True, "launcher_sha256": SELF,
             "private_windows_no_employer_vpn_proxy": True, "no_retry_no_raster": True,
             "candidate_record": record}
    outer.update(updates)
    return json.dumps(outer).encode()


def fake_receipt(worker, index, seconds):
    r = probe._report("http_status", 1, status.classify_status(0, 403))
    return {"contract": "laser-first-root-owner-receipt-v1", "index": index,
            "nonce": worker.keywords["nonce"], "approval_digest": worker.keywords["digest"],
            "receipt": r}


def spawned_fixture(index, deadline):
    return {"fixture": index}


class ActivationTests(unittest.TestCase):
    def stage(self, d, raw=None):
        root = Path(d).absolute()
        if raw is None:
            raw = fixture()
        (root / m.APPROVAL).write_bytes(raw)
        return root, m._digest(raw)

    def simulate(self, root, digest, supervisor=fake_receipt):
        # The real worker is never dispatched by these tests.
        with patch.object(m, "_runtime"), patch.object(m, "_owner_paths", return_value=(root, root)), \
                patch.object(m, "_load", return_value=(MODULES, root)), \
                patch.object(m, "_supervise", side_effect=supervisor):
            return m._run(SELF, digest)

    def test_pins_match_previous_candidate(self):
        for name, pin in m.PINS.items():
            self.assertEqual(m._digest((Path(m.__file__).parent / name).read_bytes()), pin)
        self.assertEqual(m.PYTHON_PIN, candidate.PYTHON_PIN)
        self.assertEqual(m.INTENT, candidate.PROPOSED_INTENT)
        self.assertNotEqual(m.INTENT, "laser-two-root-metadata-20261219-v1")

    def test_default_and_old_cli_inert(self):
        for args in ([], ["--confirm-owner-one-shot-root-metadata-only", "a"*64],
                     [m.CONFIRM, "invalid", "a"*64]):
            r = subprocess.run([sys.executable,"-I","-S","-B",m.__file__,*args],
                               capture_output=True, timeout=10)
            self.assertEqual(r.returncode, 2)
            result = json.loads(r.stdout)
            self.assertEqual(result["reason"], "confirmation_required")
            self.assertEqual(result["request_attempts_upper_bound"], 0)

    def test_runtime_proxy_and_non_windows_stop(self):
        with patch.dict(m.os.environ, {"HTTPS_PROXY": "fixture"}), patch.object(m, "_owner_paths") as paths:
            result = m._run(SELF, "a"*64)
            self.assertEqual(result["reason"], "owner_runtime_required")
            self.assertEqual(result["request_attempts_upper_bound"], 0)
            paths.assert_not_called()

    def test_approval_scope_and_old_records(self):
        for changes in ({"intent": "laser-two-root-metadata-20261219-v1"},
                        {"intent": "synthetic-first-root-full-chain-v1"},
                        {"owner_confirmed": 1}, {"private_windows_no_employer_vpn_proxy": False},
                        {"no_retry_no_raster": False}, {"launcher_sha256": "a"*64},
                        {"extra": "private"}):
            with tempfile.TemporaryDirectory() as d:
                root, digest = self.stage(d, fixture(**changes))
                self.assertEqual(self.simulate(root, digest)["reason"], "approval_record")
                self.assertFalse((root / m.MARKER).exists())

    def test_approval_digest_and_nested_expiry(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            self.assertEqual(self.simulate(root, "a"*64)["reason"], "approval_digest")
            record = json.loads(fixture())
            record["candidate_record"]["expires_utc"] = "2000-01-01T00:00:00Z"
            raw = json.dumps(record).encode()
            (root / m.APPROVAL).write_bytes(raw)
            self.assertEqual(self.simulate(root, m._digest(raw))["reason"], "approval_record")
            self.assertFalse((root / m.MARKER).exists())

    def test_marker_before_dispatch_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            def supervisor(worker, index, seconds):
                self.assertEqual((root / m.MARKER).read_bytes(), (digest+"\n").encode())
                self.assertEqual(index, 0)
                self.assertEqual(seconds, 15)
                return fake_receipt(worker, index, seconds)
            result = self.simulate(root, digest, supervisor)
            self.assertEqual(result["diagnostic"]["http_status"], 403)
            self.assertTrue(result["approval_consumed"])
            for flag in m.FLAGS:
                self.assertIs(result[flag], False)
            replay = self.simulate(root, digest, lambda *args: self.fail("replayed"))
            self.assertEqual(replay["reason"], "already_consumed")
            self.assertEqual(replay["request_attempts_upper_bound"], 0)

    def test_marker_write_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            with patch.object(m.os, "fsync", side_effect=OSError("private")):
                result = self.simulate(root, digest, lambda *args: self.fail("dispatched"))
            self.assertEqual(result["reason"], "marker_write_failed")
            self.assertTrue((root / m.MARKER).exists())
            self.assertEqual(result["request_attempts_upper_bound"], 0)

    def test_worker_fixed_factory_and_rechecks(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            (root/m.MARKER).write_bytes((digest+"\n").encode())
            with patch.object(m, "_load", return_value=(MODULES,root)), \
                    patch.object(probe, "_capture", return_value=probe._report("http_200_unvalidated",1,status.classify_status(0,200))) as capture:
                result = m._worker(0,time.monotonic()+5,workspace=root,launcher_pin=SELF,digest=digest,nonce="a"*32)
                self.assertEqual(result["receipt"]["diagnostic"]["http_status"],200)
                self.assertIs(capture.call_args.kwargs["connection_factory"],http.client.HTTPSConnection)
                self.assertEqual(capture.call_args.args[0],0)
                (root/m.MARKER).write_bytes(b"tamper")
                with self.assertRaisesRegex(m.Stop,"^marker_mismatch$"):
                    m._worker(0,time.monotonic()+5,workspace=root,launcher_pin=SELF,digest=digest,nonce="a"*32)
                with self.assertRaisesRegex(m.Stop,"^outside_scope$"):
                    m._worker(1,time.monotonic()+5,workspace=root,launcher_pin=SELF,digest=digest,nonce="a"*32)
                self.assertEqual(capture.call_count,1)

    def test_worker_rechecks_approval(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            (root/m.MARKER).write_bytes((digest+"\n").encode())
            (root/m.APPROVAL).write_bytes(b"changed")
            with patch.object(m,"_load",return_value=(MODULES,root)), patch.object(probe,"_capture") as capture:
                with self.assertRaisesRegex(m.Stop,"^approval_digest$"):
                    m._worker(0,time.monotonic()+5,workspace=root,launcher_pin=SELF,digest=digest,nonce="a"*32)
                capture.assert_not_called()

    def test_bad_receipt_cleanup_and_200(self):
        for mode, reason in (("bad","untrusted_receipt"),("cleanup","worker_cleanup_unverified"),
                             ("200","http_200_unvalidated")):
            with tempfile.TemporaryDirectory() as d:
                root,digest=self.stage(d)
                def supervisor(worker,index,seconds):
                    if mode=="cleanup":
                        raise RuntimeError("private")
                    result=fake_receipt(worker,index,seconds)
                    if mode=="bad":
                        result["nonce"]="b"*32
                    else:
                        result["receipt"]=probe._report("http_200_unvalidated",1,status.classify_status(0,200))
                    return result
                result=self.simulate(root,digest,supervisor)
                self.assertEqual(result["reason"],reason)
                self.assertTrue(result["approval_consumed"])
                self.assertEqual(result["request_attempts_upper_bound"],1)
                self.assertFalse(result["root_schema_observed"])

    def test_exact_activation_layout_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).absolute()
            workspace=root/("LaserFirstRoot-code-"+"a"*32)
            launcher=workspace/"launcher"
            directory=workspace/"bundle"/"scripts"
            custody=root/"LaserMetadataFirstRootStatus"
            launcher.mkdir(parents=True)
            directory.mkdir(parents=True)
            custody.mkdir()
            staged=launcher/m.NAME
            shutil.copyfile(m.__file__,staged)
            for name in m.PINS:
                shutil.copyfile(Path(m.__file__).parent/name,directory/name)
            with patch.object(m,"__file__",str(staged)), patch.object(m,"_runtime"), \
                    patch.object(m,"_owner_paths",return_value=(workspace,custody)), \
                    patch.object(m,"_fixed_windows",side_effect=m._chain):
                self.assertEqual(m._layout(workspace,SELF),(workspace/"bundle",directory,custody))
                with self.assertRaisesRegex(m.Stop,"^owner_staging_required$"):
                    m._layout(root,SELF)
                (directory/m.CANDIDATE).write_bytes(b"tamper")
                with self.assertRaisesRegex(m.Stop,"^bundle_digest$"):
                    m._layout(workspace,SELF)

    def test_spawn_supervisor_fake_only(self):
        self.assertEqual(m._supervise(spawned_fixture,0,5),{"fixture":0})
        self.assertEqual(m._supervise(spawned_fixture,1,5)["reason"],"request_outside_plan")


if __name__=="__main__":
    unittest.main()
