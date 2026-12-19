import datetime as dt
import functools
import http.client
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_first_root_challenge_activation as gate
from scripts import sentinel_reference_laser_first_root_challenge_rehearsal as challenge
from scripts import sentinel_reference_laser_http_status_contract as status


def fake_worker(index, deadline):
    return {"synthetic": index == 0 and deadline > time.monotonic()}


class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.custody = Path(self.temp.name)
        self.pin = "a" * 64
        now = dt.datetime.now(dt.timezone.utc)
        self.record = {
            "intent": gate.INTENT, "owner_confirmed": True,
            "private_windows_no_employer_vpn_proxy": True, "no_retry_no_raster": True,
            "scope": dict(gate.SCOPE), "launcher_sha256": self.pin,
            "interpreter_sha256": gate.PYTHON_PIN, "dependency_sha256": gate.PINS,
            "issued_utc": (now-dt.timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_utc": (now+dt.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")}
        self.write_approval()
        self.modules = {gate.CHALLENGE: challenge, gate.STATUS: status}

    def write_approval(self):
        raw = json.dumps(self.record).encode()
        (self.custody / gate.APPROVAL).write_bytes(raw)
        self.digest = gate._digest(raw)

    def receipt(self, scheme="basic", numeric=401):
        d = status.classify_status(0, numeric)
        return gate._observation(d["reason"], 1, d, scheme)

    def envelope(self, receipt=None):
        return {"contract":gate.CONTRACT,"index":0,"nonce":"nonce",
                "approval_digest":self.digest,"receipt":receipt or self.receipt()}

    def simulate(self, supervisor):
        with patch.object(gate, "_runtime"), patch.object(gate, "_owner_paths", return_value=(self.custody,self.custody)), patch.object(gate, "_load", return_value=(self.modules,self.custody)), patch.object(gate, "_supervise", side_effect=supervisor):
            return gate._run(self.pin,self.digest)

    def test_inert_cli(self):
        p = subprocess.run([sys.executable,"-I","-S","-B",gate.__file__],capture_output=True,check=False)
        self.assertEqual(p.returncode,2)
        r=json.loads(p.stdout)
        self.assertEqual(r,gate._report("confirmation_required"))
        self.assertEqual(p.stderr,b"")

    def test_exact_pins(self):
        folder=Path(gate.__file__).parent
        for name,pin in gate.PINS.items():
            self.assertEqual(gate._digest((folder/name).read_bytes()),pin)

    def test_approval_exact(self):
        gate._approval(self.custody,self.digest,self.pin)
        for key,value in (("intent","laser-first-root-status-owner-20261219-v1"),("owner_confirmed",1),("no_retry_no_raster",False)):
            with self.subTest(key=key):
                old=self.record[key]; self.record[key]=value; self.write_approval()
                with self.assertRaises(gate.Stop): gate._approval(self.custody,self.digest,self.pin)
                self.record[key]=old

    def test_credentials_and_extra_request_rejected(self):
        for key,value in (("credentials",True),("max_attempts",2),("index",1)):
            with self.subTest(key=key):
                self.record["scope"]=dict(gate.SCOPE,**{key:value}); self.write_approval()
                with self.assertRaises(gate.Stop): gate._approval(self.custody,self.digest,self.pin)

    def test_expired_rejected(self):
        self.record["issued_utc"]="2020-01-01T00:00:00Z"; self.record["expires_utc"]="2020-01-01T00:10:00Z"
        self.write_approval()
        with self.assertRaisesRegex(gate.Stop,"approval_expiry"): gate._approval(self.custody,self.digest,self.pin)

    def test_wrong_digest(self):
        with self.assertRaisesRegex(gate.Stop,"approval_digest"): gate._approval(self.custody,"b"*64,self.pin)

    def test_marker_replay(self):
        gate._consume(self.custody,self.digest)
        self.assertEqual((self.custody/gate.MARKER).read_bytes(),(self.digest+"\n").encode())
        with self.assertRaisesRegex(gate.Stop,"already_consumed"): gate._consume(self.custody,self.digest)

    def test_marker_failure_no_worker(self):
        with patch.object(gate.os,"fsync",side_effect=OSError):
            r=self.simulate(lambda *args: self.fail("worker invoked"))
        self.assertEqual(r["reason"],"marker_write_failed")
        self.assertEqual(r["request_attempts_upper_bound"],0)
        self.assertTrue((self.custody/gate.MARKER).exists())

    def test_worker_boundary(self):
        args=dict(workspace=self.custody,launcher_pin=self.pin,digest=self.digest,nonce="nonce")
        with patch.object(gate,"_load",return_value=(self.modules,self.custody)), patch.object(challenge,"_observe",return_value=self.receipt()) as observer:
            with self.assertRaises(gate.Stop): gate._worker(1,time.monotonic()+1,**args)
            with self.assertRaises(OSError): gate._worker(0,time.monotonic()+1,**args)
            observer.assert_not_called()
            gate._consume(self.custody,self.digest)
            deadline=time.monotonic()+1
            r=gate._worker(0,deadline,**args)
            observer.assert_called_once_with(0,deadline,connection_factory=http.client.HTTPSConnection,report=gate._observation)
            self.assertEqual(r,self.envelope())

    def test_binding_and_forgery(self):
        self.assertEqual(gate._binding(self.envelope(),"nonce",self.digest,challenge),self.receipt())
        for forged in (self.envelope(self.receipt("raw secret")),self.envelope(self.receipt("basic",403)),dict(self.envelope(),nonce="wrong"),dict(self.envelope(),index=False)):
            with self.assertRaises(gate.Stop): gate._binding(forged,"nonce",self.digest,challenge)

    def test_consumed_before_supervision_and_no_retry(self):
        def supervisor(worker,index,seconds):
            self.assertEqual(index,0); self.assertEqual(seconds,15)
            self.assertIsInstance(worker,functools.partial)
            self.assertTrue((self.custody/gate.MARKER).exists())
            return dict(self.envelope(),nonce=worker.keywords["nonce"])
        r=self.simulate(supervisor)
        self.assertEqual(r["challenge_scheme_observed"],"basic")
        self.assertTrue(r["approval_consumed"])
        self.assertEqual(r["request_attempts_upper_bound"],1)
        self.assertNotIn("network_requests",r)
        r=self.simulate(lambda *args:self.fail("retry"))
        self.assertEqual(r["reason"],"already_consumed")

    def test_spawned_synthetic_worker(self):
        self.assertEqual(gate._supervise(fake_worker,0,10),{"synthetic":True})
        self.assertEqual(gate._supervise(fake_worker,1,10)["reason"],"request_outside_plan")
