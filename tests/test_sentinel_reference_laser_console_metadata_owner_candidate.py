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

from scripts import sentinel_reference_laser_console_metadata_owner_candidate as g
from scripts import sentinel_reference_laser_console_metadata_rehearsal as console
from scripts import sentinel_reference_laser_console_preflight_contract as contract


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
        self.modules={g.CONSOLE:console,g.PREFLIGHT:contract}

    def write_approval(self):
        raw=json.dumps(self.record).encode()
        (self.root/g.APPROVAL).write_bytes(raw)
        self.digest=g._digest(raw)

    def simulate(self,supervisor):
        with patch.object(g,"_runtime"),patch.object(g,"_owner_paths",return_value=(self.root,self.root)),patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_supervise",side_effect=supervisor):
            return g._run(self.pin,self.digest)

    def envelope(self,reason="queue_empty_observed",shared=True,nonce="n"):
        return {"contract":g.CONTRACT,"index":0,"nonce":nonce,"approval_digest":self.digest,
                "receipt":g._observation(reason,shared)}

    def test_inert_cli(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",g.__file__],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(json.loads(p.stdout),g._report("confirmation_required"))
        self.assertEqual(p.stderr,b"")

    def test_exact_pins(self):
        self.assertEqual(g._digest(Path(console.__file__).read_bytes()),g.PINS[g.CONSOLE])
        self.assertEqual(g._digest(Path(contract.__file__).read_bytes()),g.PINS[g.PREFLIGHT])

    def test_approval_scope(self):
        g._approval(self.root,self.digest,self.pin)
        for key,value in (("credentials",True),("network",True),("max_workers",2),("deadline_seconds",21),("prompt",True),("queue_records",True),("mode_changes",True)):
            self.record["scope"]=dict(g.SCOPE,**{key:value});self.write_approval()
            with self.assertRaisesRegex(g.Stop,"approval_record"):g._approval(self.root,self.digest,self.pin)

    def test_old_intent_and_expired(self):
        original=self.record["intent"]
        self.record["intent"]="laser-local-console-dummy-owner-20261219-v1";self.write_approval()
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
        with patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_same_console",return_value=False),patch.object(g,"_observe_metadata") as backend:
            with self.assertRaises(OSError):g._worker(0,time.monotonic()+1,**args)
            g._consume(self.root,self.digest)
            self.assertEqual(g._worker(0,time.monotonic()+1,**args),self.envelope("console_not_shared",False))
            backend.assert_not_called()

    def test_worker_metadata_only(self):
        g._consume(self.root,self.digest)
        args=dict(workspace=self.root,launcher_pin=self.pin,digest=self.digest,nonce="n",parent_pid=123)
        for reason in g.OBSERVATIONS[:len(g.REASONS)]:
            with patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_same_console",return_value=True),patch.object(g,"_observe_metadata",return_value=reason) as observe:
                self.assertEqual(g._worker(0,time.monotonic()+1,**args),self.envelope(reason,True))
                observe.assert_called_once_with(console,contract)

    def test_metadata_result_exact(self):
        for reason,legacy in g.REASONS.items():
            raw=contract._report(reason,legacy)
            expected="queue_empty_observed" if reason=="synthetic_queue_empty" else reason
            self.assertEqual(g._metadata_reason(raw,contract),expected)
            for key,value in (("prompt_authorized",True),("network_requests",False),("retry_authorized",True),("queue_records_read",1)):
                with self.assertRaisesRegex(g.Stop,"untrusted_receipt"):
                    g._metadata_reason(dict(raw,**{key:value}),contract)

    def test_metadata_loader_system32_only_mock(self):
        import ctypes
        fake=object()
        with patch.object(ctypes,"WinDLL",return_value=fake,create=True) as dll,patch.object(console,"rehearse_fixture",return_value=contract._report("synthetic_queue_empty")) as observe:
            self.assertEqual(g._observe_metadata(console,contract),"queue_empty_observed")
            dll.assert_called_once_with("kernel32",use_last_error=True,winmode=0x800)
            observe.assert_called_once_with(fake)

    def test_invalid_approval_never_consumes(self):
        self.record["scope"]["prompt"]=True
        self.write_approval()
        result=self.simulate(lambda *args:self.fail("worker invoked"))
        self.assertEqual(result,g._report("approval_record"))
        self.assertFalse((self.root/g.MARKER).exists())

    def test_marker_mismatch_blocks_metadata(self):
        g._consume(self.root,self.digest)
        (self.root/g.MARKER).write_bytes(("0"*64+"\n").encode("ascii"))
        args=dict(workspace=self.root,launcher_pin=self.pin,digest=self.digest,nonce="n",parent_pid=123)
        with patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_observe_metadata") as observe:
            with self.assertRaisesRegex(g.Stop,"marker_mismatch"):
                g._worker(0,time.monotonic()+1,**args)
            observe.assert_not_called()

    def test_binding_forgery(self):
        self.assertEqual(g._binding(self.envelope(),"n",self.digest),g._observation("queue_empty_observed",True))
        for r in (self.envelope(shared=False),self.envelope("console_not_shared",True),dict(self.envelope(),index=False),dict(self.envelope(),nonce="wrong"),dict(self.envelope(),secret="not output")):
            with self.assertRaisesRegex(g.Stop,"untrusted_receipt"):g._binding(r,"n",self.digest)

    def test_deadline_no_observation(self):
        g._consume(self.root,self.digest)
        args=dict(workspace=self.root,launcher_pin=self.pin,digest=self.digest,nonce="n",parent_pid=123)
        with patch.object(g,"_load",return_value=(self.modules,self.root)),patch.object(g,"_same_console") as shared,patch.object(g,"_observe_metadata") as observe:
            self.assertEqual(g._worker(0,time.monotonic()-1,**args),self.envelope("deadline",False))
            shared.assert_not_called();observe.assert_not_called()

    def test_failed_or_forged_receipt_no_retry(self):
        r=self.simulate(lambda *args:{"unexpected":"private"})
        self.assertEqual(r,g._report("untrusted_receipt",True,1))
        self.assertEqual(self.simulate(lambda *args:self.fail("retry"))["reason"],"already_consumed")

    def test_no_live_cli_without_exact_confirmation(self):
        for args in (["--live"],[g.CONFIRM,self.pin],["--confirm-owner-one-shot-console-dummy-only",self.pin,self.digest]):
            p=subprocess.run([sys.executable,"-I","-S","-B",g.__file__,*args],capture_output=True,timeout=5)
            self.assertEqual(p.returncode,2)
            self.assertEqual(json.loads(p.stdout),g._report("confirmation_required"))
            self.assertEqual(p.stderr,b"")

    def test_one_worker_no_network(self):
        def supervisor(worker,index,seconds):
            self.assertEqual((index,seconds),(0,20))
            self.assertIsInstance(worker,functools.partial)
            self.assertTrue((self.root/g.MARKER).exists())
            return self.envelope(nonce=worker.keywords["nonce"])
        r=self.simulate(supervisor)
        self.assertEqual(r,g._report("queue_empty_observed",True,1,True))
        self.assertFalse(r["visual_no_echo_verified"])
        self.assertEqual(r["network_requests"],0)
        self.assertEqual(self.simulate(lambda *args:self.fail("retry"))["reason"],"already_consumed")

    def test_spawned_synthetic_worker(self):
        self.assertEqual(g._supervise(fake_worker,0,10),{"synthetic":True})
        self.assertEqual(g._supervise(fake_worker,1,10)["reason"],"request_outside_plan")

    def test_no_absolute_deadline_overrun(self):
        self.assertEqual(g._supervise(fake_worker,0,21)["reason"],"request_outside_plan")

    def test_no_nonwindows_console(self):
        with patch.object(g.os,"name","posix"):
            self.assertFalse(g._same_console(123))
