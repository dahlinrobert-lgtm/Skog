"""Actual local SQLite process-exit tests; only fabricated observations."""
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from national_partial_observation_fixture import SCOPE
from national_partial_custody_fixture import (
    RIGHTS, PRODUCT, LAYER, baseline_pin, digest, make_packet, MAX_CAPTURES,
)
from national_partial_storage_fixture import Receipt, Hold, checkpoint, PREFIX
import national_partial_restart_fixture as fixture


CHILD = """
import os, socket, sqlite3, sys
import national_partial_restart_fixture as f
def deny(*a, **k):
    raise AssertionError('network denied')
socket.socket = socket.getaddrinfo = socket.create_connection = deny
p, a, pin, head, raw_hex, wanted = sys.argv[1:]
def stage(name):
    if name == wanted:
        os._exit(73)
f._stage = stage
raw = bytes.fromhex(raw_hex)
w, r, h = sqlite3.connect(p), sqlite3.connect(p), sqlite3.connect(a)
f.append(w,r,h,pin=pin,expected_head=head,raw=raw,expected_packet_sha=f.digest(raw))
raise AssertionError('crash stage not reached')
"""


class RestartTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket", "socket.getaddrinfo", "socket.create_connection"):
            p = patch(name, side_effect=AssertionError("network denied"))
            p.start()
            self.addCleanup(p.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.objects = Path(self.temp.name)/"fixture-objects.sqlite"
        self.anchor = Path(self.temp.name)/"fixture-anchor.sqlite"
        self.baseline = {"scope": SCOPE, "observed_at": "2026-01-01T00:00:00Z",
                         "ids": ["FX0001", "FX0002"]}
        self.pin = baseline_pin(self.baseline)
        self.open()
        self.addCleanup(self.close)
        self.head = fixture.initialize(*self.conns, self.pin)

    def open(self):
        self.conns = (sqlite3.connect(self.objects), sqlite3.connect(self.objects),
                      sqlite3.connect(self.anchor))

    def close(self):
        for c in self.conns:
            c.close()

    def reopen(self):
        self.close()
        self.open()

    def raw(self, n=1, hour=None, value="fixture-a"):
        day, h = divmod(n if hour is None else hour, 24)
        return make_packet(run_id=f"FXRUN{n:04d}", rights=RIGHTS,
                           product=PRODUCT, layer=LAYER,
                           decision_inputs=dict(scope=SCOPE,
                               observed_at=f"2026-01-{day+2:02d}T{h:02d}:00:00Z",
                               initial_ids=["FX0001", "FX0002"], observed_ids=["FX0001"],
                               integrity_verified=True, final_status="observed",
                               final_ids=["FX0001", "FX0002"], baseline=self.baseline),
                           records=[{"id": "FX0001", "value": value}])

    def add(self, raw=None, **kw):
        raw = self.raw() if raw is None else raw
        args = dict(pin=self.pin, expected_head=self.head, raw=raw,
                    expected_packet_sha=digest(raw))
        args.update(kw)
        return fixture.append(*self.conns, **args)

    def view(self):
        return fixture.audit(*self.conns, pin=self.pin, expected_head=self.head)

    def crash(self, stage, raw=None):
        raw = self.raw() if raw is None else raw
        self.close()
        env = dict(os.environ, PYTHONPATH=str(Path(fixture.__file__).resolve().parent))
        result = subprocess.run([sys.executable,"-B","-c",CHILD,
                                 str(self.objects),str(self.anchor),self.pin,
                                 self.head,raw.hex(),stage], env=env,
                                capture_output=True, timeout=10)
        self.open()
        self.assertEqual(result.returncode, 73, result.stderr.decode(errors="replace"))

    def receipt(self, n=1, raw=None):
        raw = self.raw(n) if raw is None else raw
        return Receipt(PREFIX+f"FXRUN{n:04d}.json",f"FXV{n:04d}",len(raw),digest(raw))

    def test_persistent_reopen_exact_replay(self):
        self.head = self.add()
        self.reopen()
        self.assertEqual(self.add(), self.head)
        self.assertEqual(len(self.view()["packets"]),1)
        self.assertFalse(self.view()["baseline_replaced"])

    def test_before_object_commit_process_exit(self):
        self.crash("before_object_commit")
        self.assertEqual(self.view()["quarantined_keys"],())
        self.assertEqual(self.view()["packets"],[])
        # Explicit new test invocation after rollback and audit, not automatic retry.
        self.head = self.add()
        self.assertEqual(len(self.view()["packets"]),1)

    def test_after_object_commit_process_exit(self):
        self.crash("after_object_commit")
        self.assertEqual(self.view()["quarantined_keys"],(self.receipt().key,))
        self.assertEqual(self.view()["packets"],[])
        with self.assertRaises(Hold):
            self.add()
        with self.assertRaises(Hold):
            self.add(self.raw(2))

    def test_before_anchor_commit_process_exit(self):
        self.crash("before_anchor_commit")
        self.assertEqual(self.view()["quarantined_keys"],(self.receipt().key,))
        self.assertEqual(self.view()["packets"],[])

    def test_after_anchor_commit_process_exit(self):
        self.crash("after_anchor_commit")
        with self.assertRaises(Hold):
            self.view()
        # Independent expected candidate computed from known fixture input, not
        # read from the database under audit. This is not a real signed witness.
        self.head = checkpoint(self.pin,(self.receipt(),))
        self.assertEqual(len(self.view()["packets"]),1)
        self.assertEqual(self.add(),self.head)

    def test_crash_second_packet_preserves_first(self):
        self.head = self.add()
        self.crash("after_object_commit", self.raw(2))
        v = self.view()
        self.assertEqual(len(v["packets"]),1)
        self.assertEqual(v["quarantined_keys"],(self.receipt(2).key,))
        self.assertEqual(v["entries"],(self.receipt(),))

    def test_readonly_exact_orphan_assessment(self):
        self.crash("after_object_commit")
        before = (self.objects.read_bytes(), self.anchor.read_bytes())
        out = fixture.inspect_orphan(*self.conns, pin=self.pin,
                    expected_head=self.head, expected_receipt=self.receipt())
        self.assertTrue(out["verified_fixture_bytes"])
        self.assertFalse(out["adopted"])
        self.assertFalse(out["deleted"])
        self.assertEqual(before,(self.objects.read_bytes(), self.anchor.read_bytes()))

    def test_orphan_wrong_digest(self):
        self.crash("after_object_commit")
        with self.assertRaises(Hold):
            fixture.inspect_orphan(*self.conns,pin=self.pin,expected_head=self.head,
                expected_receipt=Receipt(self.receipt().key,"FXV0001",
                                         len(self.raw()),"0"*64))

    def test_corrupt_orphan_cannot_be_assessed(self):
        self.crash("after_object_commit")
        w = self.conns[0]
        w.execute("UPDATE packets SET raw=?", (b"x"+self.raw()[1:],))
        w.commit()
        self.assertEqual(len(self.view()["quarantined_keys"]),1)
        with self.assertRaises(ValueError):
            fixture.inspect_orphan(*self.conns,pin=self.pin,expected_head=self.head,
                                   expected_receipt=self.receipt())

    def test_committed_key_not_orphan(self):
        self.head = self.add()
        with self.assertRaises(Hold):
            fixture.inspect_orphan(*self.conns,pin=self.pin,expected_head=self.head,
                                   expected_receipt=self.receipt())

    def test_anchor_rollback_detected(self):
        old = self.anchor.read_bytes()
        self.head = self.add()
        self.close()
        self.anchor.write_bytes(old)
        self.open()
        with self.assertRaises(Hold):
            self.view()

    def test_object_rollback_detected(self):
        old = self.objects.read_bytes()
        self.head = self.add()
        self.close()
        self.objects.write_bytes(old)
        self.open()
        with self.assertRaises(Hold):
            self.view()

    def test_coordinated_rollback_external_pin_detected(self):
        old = (self.objects.read_bytes(),self.anchor.read_bytes())
        self.head = self.add()
        self.close()
        self.objects.write_bytes(old[0])
        self.anchor.write_bytes(old[1])
        self.open()
        with self.assertRaises(Hold):
            self.view()

    def test_changed_committed_bytes_detected(self):
        self.head = self.add()
        w=self.conns[0]
        w.execute("UPDATE packets SET raw=?", (b"x"+self.raw()[1:],))
        w.commit()
        with self.assertRaises(ValueError):
            self.view()

    def test_stale_second_writer(self):
        old = self.head
        self.head = self.add()
        extra = (sqlite3.connect(self.objects),sqlite3.connect(self.objects),
                 sqlite3.connect(self.anchor))
        try:
            raw = self.raw(2)
            with self.assertRaises(Hold):
                fixture.append(*extra,pin=self.pin,expected_head=old,raw=raw,
                               expected_packet_sha=digest(raw))
        finally:
            for c in extra:
                c.close()
        self.assertEqual(len(self.view()["packets"]),1)

    def test_conflicting_replay(self):
        self.head = self.add()
        with self.assertRaises(Hold):
            self.add(self.raw(value="fixture-b"))

    def test_nonmonotonic(self):
        self.head = self.add(self.raw(1,2))
        with self.assertRaises(Hold):
            self.add(self.raw(2,1))

    def test_capacity_no_eviction(self):
        for n in range(1,MAX_CAPTURES+1):
            self.head = self.add(self.raw(n))
        with self.assertRaises(Hold):
            self.add(self.raw(MAX_CAPTURES+1))
        self.assertEqual(len(self.view()["packets"]),MAX_CAPTURES)

    def test_no_reinitialize(self):
        self.head = self.add()
        with self.assertRaises(Hold):
            fixture.initialize(*self.conns,self.pin)
        self.assertEqual(len(self.view()["packets"]),1)

    def test_distinct_file_pairing(self):
        with sqlite3.connect(self.objects) as wrong:
            with self.assertRaises(Hold):
                fixture.audit(self.conns[0],self.conns[1],wrong,
                              pin=self.pin,expected_head=self.head)
        wrong.close()

    def test_wrong_reader_path(self):
        with sqlite3.connect(Path(self.temp.name)/"other.sqlite") as other:
            with self.assertRaises(Hold):
                fixture.audit(self.conns[0],other,self.conns[2],
                              pin=self.pin,expected_head=self.head)
        other.close()

    def test_bad_checkpoint_prewrite(self):
        with self.assertRaises(Hold):
            self.add(expected_head="0"*64)
        self.assertEqual(self.view()["packets"],[])
