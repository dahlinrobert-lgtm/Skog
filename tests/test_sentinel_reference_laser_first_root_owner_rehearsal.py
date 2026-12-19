import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from scripts import sentinel_reference_laser_first_root_owner_rehearsal as m
from scripts import sentinel_reference_laser_first_root_owner_candidate as candidate

SOURCE = Path(m.__file__).absolute().parent
LAUNCHER_PIN = hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
DRIVER = """
import sys,json
from pathlib import Path
root=Path(sys.argv[1])
sys.path.insert(0,str(root/'launcher'))
import sentinel_reference_laser_first_root_owner_rehearsal as m
mode=sys.argv[4]
def supervisor(worker,index,seconds):
    from scripts import sentinel_reference_laser_https_transport as transport
    if mode=='cleanup':
        raise RuntimeError('private')
    if mode=='actual_timeout':
        return m._supervise(m._synthetic_stall,index,1)
    if mode=='timeout':
        return transport._result('blocked','deadline')
    if mode=='mutate':
        (root/'bundle'/'scripts'/m.CANDIDATE).write_bytes(b'tamper')
    if mode=='marker':
        (root/'synthetic-custody'/m.MARKER).write_bytes(b'tamper')
    r=m._supervise(worker,index,seconds)
    if mode=='receipt':
        r['nonce']='a'*32
    return r
if mode=='fsync':
    def fail(_): raise OSError('private')
    m.os.fsync=fail
numeric=json.loads(sys.argv[3])
result=m._rehearse(root,sys.argv[5],sys.argv[2],numeric,
    _test_supervisor=None if mode in ('normal','fsync') else supervisor)
print(json.dumps(result,sort_keys=True))
"""


class RehearsalTests(unittest.TestCase):
    def stage(self, d, **changes):
        root = Path(d).absolute()
        (root / "launcher").mkdir()
        (root / "bundle" / "scripts").mkdir(parents=True)
        (root / "synthetic-custody").mkdir()
        shutil.copyfile(SOURCE / m.NAME, root / "launcher" / m.NAME)
        for name in m.PINS:
            shutil.copyfile(SOURCE / name, root / "bundle" / "scripts" / name)
        now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        stamp = lambda value: value.strftime("%Y-%m-%dT%H:%M:%SZ")
        fixture = {"intent": candidate.PROPOSED_INTENT, "owner_confirmed": True,
                   "scope": candidate.SCOPE, "candidate_sha256": m.PIN,
                   "interpreter_sha256": candidate.PYTHON_PIN, "dependency_sha256": candidate.PINS,
                   "issued_utc": stamp(now), "expires_utc": stamp(now + dt.timedelta(minutes=5))}
        record = {"intent": m.INTENT, "synthetic_only": True, "launcher_sha256": LAUNCHER_PIN,
                  "candidate_fixture": fixture}
        record.update(changes)
        raw = json.dumps(record).encode()
        (root / "synthetic-custody" / m.APPROVAL).write_bytes(raw)
        return root, m._digest(raw)

    def run_chain(self, root, digest, numeric=403, mode="normal", pin=LAUNCHER_PIN):
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", DRIVER,
                               str(root), digest, json.dumps(numeric), mode, pin],
                              capture_output=True, timeout=25)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode(errors="replace"))
        result = json.loads(proc.stdout)
        self.assertEqual(result["network_requests"], 0)
        self.assertEqual(result["status"], "blocked")
        self.assertNotIn("private", json.dumps(result))
        for flag in m.FLAGS:
            self.assertIs(result[flag], False)
        return result

    def test_spawned_full_chain(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            result = self.run_chain(root, digest)
            self.assertEqual(result["diagnostic"]["http_status"], 403)
            self.assertEqual(result["request_attempts_upper_bound"], 1)
            self.assertEqual((root / "synthetic-custody" / m.MARKER).read_bytes(), (digest+"\n").encode())

    def test_200_unvalidated_and_no_response(self):
        for numeric, reason in ((200, "http_200_unvalidated"), (None, "transport_error")):
            with tempfile.TemporaryDirectory() as d:
                root, digest = self.stage(d)
                result = self.run_chain(root, digest, numeric)
                self.assertEqual(result["reason"], reason)
                self.assertTrue(result["synthetic_marker_consumed"])
                if numeric is None:
                    self.assertIsNone(result["diagnostic"])

    def test_replay_preserves_marker(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            self.run_chain(root, digest)
            result = self.run_chain(root, digest)
            self.assertEqual(result["reason"], "already_consumed")
            self.assertEqual(result["synthetic_workers_started"], 0)
            self.assertEqual((root / "synthetic-custody" / m.MARKER).read_bytes(), (digest+"\n").encode())

    def test_old_intent_and_unconfirmed_block(self):
        for changes in ({"intent": candidate.PROPOSED_INTENT}, {"synthetic_only": False}):
            with tempfile.TemporaryDirectory() as d:
                root, digest = self.stage(d, **changes)
                result = self.run_chain(root, digest)
                self.assertEqual(result["reason"], "synthetic_approval")
                self.assertEqual(result["synthetic_workers_started"], 0)

    def test_approval_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            result = self.run_chain(root, "a"*64)
            self.assertEqual(result["reason"], "approval_digest")
            self.assertFalse((root / "synthetic-custody" / m.MARKER).exists())

    def test_parent_tampered_bundle_and_launcher_pin(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            self.assertEqual(self.run_chain(root, digest, pin="a"*64)["reason"], "bundle_shape")
            (root / "bundle" / "scripts" / m.CANDIDATE).write_bytes(b"tamper")
            self.assertEqual(self.run_chain(root, digest)["reason"], "bundle_digest")

    def test_child_rechecks_code_and_marker(self):
        for mode in ("mutate", "marker"):
            with tempfile.TemporaryDirectory() as d:
                root, digest = self.stage(d)
                result = self.run_chain(root, digest, mode=mode)
                self.assertEqual(result["reason"], "worker_failure")
                self.assertTrue(result["synthetic_marker_consumed"])
                self.assertIsNone(result["diagnostic"])

    def test_fsync_failure_prevents_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            result = self.run_chain(root, digest, mode="fsync")
            self.assertEqual(result["reason"], "marker_write_failed")
            self.assertTrue((root / "synthetic-custody" / m.MARKER).exists())
            self.assertEqual(result["synthetic_workers_started"], 0)

    def test_timeout_cleanup_and_receipt_rejection(self):
        for mode, reason in (("timeout", "deadline"), ("cleanup", "worker_cleanup_unverified"),
                             ("receipt", "untrusted_receipt")):
            with tempfile.TemporaryDirectory() as d:
                root, digest = self.stage(d)
                result = self.run_chain(root, digest, mode=mode)
                self.assertEqual(result["reason"], reason)
                self.assertTrue(result["synthetic_marker_consumed"])
                self.assertEqual(result["synthetic_workers_started"], 1)
                self.assertIsNone(result["diagnostic"])

    def test_real_spawn_timeout_cancels_worker(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            result = self.run_chain(root, digest, mode="actual_timeout")
            self.assertEqual(result["reason"], "deadline")
            self.assertTrue(result["synthetic_marker_consumed"])
            self.assertIsNone(result["diagnostic"])

    def test_concurrent_processes_only_one_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            root, digest = self.stage(d)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: self.run_chain(root, digest), range(2)))
            self.assertEqual(sum(r["synthetic_workers_started"] for r in results), 1)
            self.assertEqual(sum(r["reason"] == "already_consumed" for r in results), 1)
            self.assertEqual(sum(r["diagnostic"] is not None for r in results), 1)

    def test_cli_always_inert(self):
        r = subprocess.run([sys.executable,"-I","-S","-B",m.__file__,"--confirm-owner-one-shot-root-metadata-only"],
                           capture_output=True, timeout=10)
        self.assertEqual(r.returncode,2)
        self.assertEqual(json.loads(r.stdout)["network_requests"],0)


if __name__ == "__main__":
    unittest.main()
