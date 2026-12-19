import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_archive_capacity_owner_candidate as c
from scripts import sentinel_reference_laser_archive_capacity_readonly_rehearsal as r

PIN = "a"*64
DIGEST = "b"*64
NONCE = "c"*32


def approval():
    now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    stamp=lambda t:t.strftime("%Y-%m-%dT%H:%M:%SZ")
    return dict(intent=c.INTENT,owner_confirmed=True,private_windows=True,
        no_retry_no_credentials=True,scope=dict(c.SCOPE),launcher_sha256=PIN,
        interpreter_sha256=c.PYTHON_PIN,dependency_sha256=dict(c.PINS),
        issued_utc=stamp(now-dt.timedelta(seconds=5)),expires_utc=stamp(now+dt.timedelta(minutes=5)))


def put(directory, record):
    raw=json.dumps(record).encode()
    (directory/c.APPROVAL).write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def envelope(receipt=None):
    return dict(contract=c.CONTRACT,index=0,nonce=NONCE,approval_digest=DIGEST,
                receipt=c._observation("root_capacity_observed",12) if receipt is None else receipt)


def fake_worker(index, deadline):
    return envelope()


def failing_worker(index, deadline):
    raise ValueError("synthetic")


def slow_worker(index, deadline):
    time.sleep(5)
    return envelope()


class Candidate(unittest.TestCase):
    def test_dependency_pins(self):
        for name,pin in c.PINS.items():
            raw=Path(c.__file__).with_name(name).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)

    def test_cli_inert(self):
        for args in ([],["--live"],[c.CONFIRM,PIN,"bad"]):
            p=subprocess.run([sys.executable,"-I","-S","-B",c.__file__,*args],
                             capture_output=True,text=True,timeout=5)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stderr,"")
            self.assertEqual(json.loads(p.stdout),c._report("confirmation_required"))

    def test_approval_shape(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); digest=put(p,approval())
            c._approval(p,digest,PIN)
            self.assertFalse((p/c.MARKER).exists())

    def test_approval_old_intent(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); a=approval(); a["intent"]="laser-local-console-metadata-owner-20261219-v1"
            with self.assertRaisesRegex(c.Stop,"approval_record"):
                c._approval(p,put(p,a),PIN)

    def test_approval_scope(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for key,value in (("max_drive_type_queries",3),("max_disk_capacity_queries",True),
                              ("cloud",True),("network",True),("hydration",True)):
                a=approval();a["scope"][key]=value
                with self.assertRaisesRegex(c.Stop,"approval_record"):
                    c._approval(p,put(p,a),PIN)

    def test_approval_expiry(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); a=approval();a["issued_utc"]="2020-01-01T00:00:00Z";a["expires_utc"]="2020-01-01T00:01:00Z"
            with self.assertRaisesRegex(c.Stop,"approval_expiry"):
                c._approval(p,put(p,a),PIN)

    def test_approval_digest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);put(p,approval())
            with self.assertRaisesRegex(c.Stop,"approval_digest"):
                c._approval(p,DIGEST,PIN)

    def test_approval_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);raw=b'{"intent":"x","intent":"y"}';(p/c.APPROVAL).write_bytes(raw)
            with self.assertRaisesRegex(c.Stop,"approval_record"):
                c._approval(p,hashlib.sha256(raw).hexdigest(),PIN)

    def test_marker_create_once(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);c._consume(p,DIGEST)
            self.assertEqual((p/c.MARKER).read_bytes(),(DIGEST+"\n").encode())
            with self.assertRaisesRegex(c.Stop,"already_consumed"):
                c._consume(p,DIGEST)

    def test_guard_invalid_scope(self):
        with patch.object(c,"_load") as load:
            with self.assertRaisesRegex(c.Stop,"outside_scope"):
                c._worker(1,time.monotonic()+3,workspace=None,launcher_pin=PIN,digest=DIGEST,nonce=NONCE)
            load.assert_not_called()

    def test_worker_marker_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/c.MARKER).write_text("wrong")
            with patch.object(c,"_load",return_value=({},p)),patch.object(c,"_approval"),patch.object(c,"_observe_metadata") as observe:
                with self.assertRaisesRegex(c.Stop,"marker_mismatch"):
                    c._worker(0,time.monotonic()+3,workspace=p,launcher_pin=PIN,digest=DIGEST,nonce=NONCE)
                observe.assert_not_called()

    def test_worker_deadline(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/c.MARKER).write_bytes((DIGEST+"\n").encode())
            with patch.object(c,"_load",return_value=({},p)),patch.object(c,"_approval"),patch.object(c,"_observe_metadata") as observe:
                out=c._worker(0,time.monotonic()-1,workspace=p,launcher_pin=PIN,digest=DIGEST,nonce=NONCE)
                self.assertEqual(out["receipt"],c._observation("deadline"))
                observe.assert_not_called()

    def test_worker_success_injected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/c.MARKER).write_bytes((DIGEST+"\n").encode())
            with patch.object(c,"_load",return_value=({c.ROOT:r},p)),patch.object(c,"_approval"),patch.object(c,"_observe_metadata",return_value=c._observation("root_capacity_observed",12)) as observe:
                out=c._worker(0,time.monotonic()+3,workspace=p,launcher_pin=PIN,digest=DIGEST,nonce=NONCE)
                self.assertEqual(out,envelope())
                observe.assert_called_once_with(r)

    def test_synthetic_receipt_mapping(self):
        self.assertEqual(c._metadata_reason(r._report("synthetic_root_capacity_complete",local_floor=12),r),
                         c._observation("root_capacity_observed",12))

    def test_synthetic_receipt_failure(self):
        self.assertEqual(c._metadata_reason(r._report("root_not_fixed"),r),c._observation("root_not_fixed"))

    def test_invalid_floors(self):
        for floor in (True,-1,c.MAX_GIB+1,None,1.0):
            with self.assertRaisesRegex(c.Stop,"untrusted_receipt"):
                c._metadata_reason(r._report("synthetic_root_capacity_complete",local_floor=floor),r)

    def test_no_forged_authority(self):
        raw=r._report("synthetic_root_capacity_complete",local_floor=12)
        raw["download_authorized"]=True
        with self.assertRaisesRegex(c.Stop,"untrusted_receipt"):
            c._metadata_reason(raw,r)

    def test_fake_system32_binding(self):
        import ctypes
        fake=object()
        with patch.object(ctypes,"WinDLL",return_value=fake,create=True) as dll,patch.object(r,"rehearse_local_root",return_value=r._report("synthetic_root_capacity_complete",local_floor=12)) as rehearse:
            self.assertEqual(c._observe_metadata(r),c._observation("root_capacity_observed",12))
            dll.assert_called_once_with("kernel32",use_last_error=True,winmode=0x800)
            rehearse.assert_called_once_with(fake)

    def test_bound_receipt(self):
        self.assertEqual(c._binding(envelope(),NONCE,DIGEST),c._observation("root_capacity_observed",12))

    def test_nonce_binding(self):
        with self.assertRaisesRegex(c.Stop,"untrusted_receipt"):
            c._binding(envelope(),"e"*32,DIGEST)

    def test_approval_binding(self):
        with self.assertRaisesRegex(c.Stop,"untrusted_receipt"):
            c._binding(envelope(),NONCE,PIN)

    def test_failure_cannot_emit_floor(self):
        with self.assertRaisesRegex(c.Stop,"untrusted_receipt"):
            c._binding(envelope(c._observation("root_not_fixed",12)),NONCE,DIGEST)

    def test_inert_flags(self):
        out=c._report("root_capacity_observed",True,1,12)
        self.assertEqual(out["available_floor_gib"],12)
        self.assertEqual(out["drive_type_queries_upper_bound"],2)
        self.assertEqual(out["disk_capacity_queries_upper_bound"],2)
        for k in c.FLAGS+("retry_authorized","capacity_plan_authorized"):
            self.assertIs(out[k],False)

    def test_parent_no_dispatch_before_approval(self):
        with patch.object(c,"_runtime"),patch.object(c,"_owner_paths",return_value=(None,None)),patch.object(c,"_load",return_value=({},None)),patch.object(c,"_approval",side_effect=c.Stop("approval_digest")),patch.object(c,"_supervise") as dispatch:
            out=c._run(PIN,DIGEST)
            self.assertEqual(out,c._report("approval_digest"))
            dispatch.assert_not_called()

    def test_parent_consumed_once_and_bounded_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            def dispatch(worker,index,seconds):
                self.assertEqual((index,seconds),(0,20))
                self.assertTrue((p/c.MARKER).exists())
                result=envelope()
                result["nonce"]=worker.keywords["nonce"]
                return result
            with patch.object(c,"_runtime"),patch.object(c,"_owner_paths",return_value=(p,p)),patch.object(c,"_load",return_value=({},p)),patch.object(c,"_approval"),patch.object(c,"_supervise",side_effect=dispatch) as run:
                self.assertEqual(c._run(PIN,DIGEST),c._report("root_capacity_observed",True,1,12))
                self.assertEqual(c._run(PIN,DIGEST),c._report("already_consumed",True,0))
                run.assert_called_once()

    def test_parent_cleanup_failure_suppresses_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with patch.object(c,"_runtime"),patch.object(c,"_owner_paths",return_value=(p,p)),patch.object(c,"_load",return_value=({},p)),patch.object(c,"_approval"),patch.object(c,"_supervise",side_effect=RuntimeError("worker_cleanup_unverified")):
                self.assertEqual(c._run(PIN,DIGEST),c._report("worker_cleanup_unverified",True,1))

    def test_supervisor_scope(self):
        self.assertEqual(c._supervise(fake_worker,1,20)["reason"],"request_outside_plan")
        self.assertEqual(c._supervise(fake_worker,0,21)["reason"],"request_outside_plan")

    def test_spawned_synthetic_worker(self):
        self.assertEqual(c._supervise(fake_worker,0,10),envelope())

    def test_failed_spawned_worker(self):
        self.assertEqual(c._supervise(failing_worker,0,10)["reason"],"worker_failure")

    def test_supervisor_deadline(self):
        self.assertEqual(c._supervise(slow_worker,0,1)["reason"],"deadline")
