import datetime as dt
import functools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_windows_console_owner_candidate as g
from scripts import sentinel_reference_laser_windows_console_rehearsal as console


def fake_worker(index, deadline):
    return {"synthetic": index == 0 and deadline > time.monotonic()}


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.pin="a"*64
        now=dt.datetime.now(dt.timezone.utc)
        self.record={"intent":g.INTENT,"owner_confirmed":True,"private_windows":True,
            "no_retry_no_credentials":True,"scope":dict(g.SCOPE),"launcher_sha256":self.pin,
            "interpreter_sha256":g.PYTHON_PIN,"dependency_sha256":g.PINS,
            "issued_utc":(now-dt.timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "expires_utc":(now+dt.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")}
        self.write_approval()
        self.modules={g.CONSOLE:console}

    def write_approval(self):
        raw=json.dumps(self.record).encode()
        (self.root/g.APPROVAL).write_bytes(raw)
        self.digest=g._digest(raw)

    def simulate(self,supervisor):
        with patch.object(g,"_runtime"),patch.object(g,"_owner_paths",return_value=(self.root,self.root)),patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_supervise",side_effect=supervisor):
            return g._run(self.pin,self.digest)

    def envelope(self,reason="dummy_phrase_matched",shared=True,matched=True,nonce="n"):
        return {"contract":g.CONTRACT,"index":0,"nonce":nonce,"approval_digest":self.digest,
                "receipt":g._observation(reason,shared,matched)}

    def test_inert_cli(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",g.__file__],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(json.loads(p.stdout),g._report("confirmation_required"))
        self.assertEqual(p.stderr,b"")

    def test_exact_pins(self):
        self.assertEqual(g._digest(Path(console.__file__).read_bytes()),g.PINS[g.CONSOLE])

    def test_approval_scope(self):
        g._approval(self.root,self.digest,self.pin)
        for key,value in (("credentials",True),("network",True),("max_workers",2),("deadline_seconds",61)):
            self.record["scope"]=dict(g.SCOPE,**{key:value});self.write_approval()
            with self.assertRaisesRegex(g.Stop,"approval_record"):g._approval(self.root,self.digest,self.pin)

    def test_old_intent_and_expired(self):
        original=self.record["intent"]
        self.record["intent"]="laser-first-root-auth-challenge-owner-20261219-v1";self.write_approval()
        with self.assertRaisesRegex(g.Stop,"approval_record"):g._approval(self.root,self.digest,self.pin)
        self.record["intent"]=original;self.record["issued_utc"]="2020-01-01T00:00:00Z";self.record["expires_utc"]="2020-01-01T00:10:00Z";self.write_approval()
        with self.assertRaisesRegex(g.Stop,"approval_expiry"):g._approval(self.root,self.digest,self.pin)

    def test_marker_replay(self):
        g._consume(self.root,self.digest)
        self.assertEqual((self.root/g.MARKER).read_bytes(),(self.digest+"\n").encode())
        with self.assertRaisesRegex(g.Stop,"already_consumed"):g._consume(self.root,self.digest)

    def test_marker_failure_no_worker(self):
        with patch.object(g.os,"fsync",side_effect=OSError):
            r=self.simulate(lambda *args:self.fail("worker invoked"))
        self.assertEqual(r,g._report("marker_write_failed",True,0))

    def test_worker_requires_marker_and_shared_console(self):
        args=dict(workspace=self.root,launcher_pin=self.pin,digest=self.digest,nonce="n",parent_pid=123)
        with patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_same_console",return_value=False),patch.object(console,"_WindowsConsole") as backend:
            with self.assertRaises(OSError):g._worker(0,time.monotonic()+1,**args)
            g._consume(self.root,self.digest)
            self.assertEqual(g._worker(0,time.monotonic()+1,**args),self.envelope("console_not_shared",False,False))
            backend.assert_not_called()

    def test_worker_dummy_only(self):
        g._consume(self.root,self.digest)
        args=dict(workspace=self.root,launcher_pin=self.pin,digest=self.digest,nonce="n",parent_pid=123)
        for mode,reason,matched in (("match","dummy_phrase_matched",True),("cancel","input_cancelled",False),("mismatch","dummy_phrase_mismatch",False)):
            fake=console._FakeConsole(mode)
            with patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_same_console",return_value=True),patch.object(console,"_WindowsConsole",return_value=fake):
                self.assertEqual(g._worker(0,time.monotonic()+1,**args),self.envelope(reason,True,matched))
            self.assertEqual(fake.writes,[console.PROMPT,console.END]);self.assertTrue(fake.closed)

    def test_binding_forgery(self):
        self.assertEqual(g._binding(self.envelope(),"n",self.digest),g._observation("dummy_phrase_matched",True,True))
        for r in (self.envelope(shared=False),self.envelope(matched=False),dict(self.envelope(),index=False),dict(self.envelope(),nonce="wrong"),dict(self.envelope(),secret="not output")):
            with self.assertRaisesRegex(g.Stop,"untrusted_receipt"):g._binding(r,"n",self.digest)

    def test_one_worker_no_network(self):
        def supervisor(worker,index,seconds):
            self.assertEqual((index,seconds),(0,60))
            self.assertIsInstance(worker,functools.partial)
            self.assertTrue((self.root/g.MARKER).exists())
            return self.envelope(nonce=worker.keywords["nonce"])
        r=self.simulate(supervisor)
        self.assertEqual(r,g._report("dummy_phrase_matched",True,1,True,True))
        self.assertFalse(r["visual_no_echo_verified"])
        self.assertEqual(r["network_requests"],0)
        self.assertEqual(self.simulate(lambda *args:self.fail("retry"))["reason"],"already_consumed")

    def test_spawned_synthetic_worker(self):
        self.assertEqual(g._supervise(fake_worker,0,10),{"synthetic":True})
        self.assertEqual(g._supervise(fake_worker,1,10)["reason"],"request_outside_plan")

    def test_no_nonwindows_console(self):
        with patch.object(g.os,"name","posix"):
            self.assertFalse(g._same_console(123))
