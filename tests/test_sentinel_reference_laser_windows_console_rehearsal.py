import ctypes
import json
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_windows_console_rehearsal as m


class Tests(unittest.TestCase):
    def assert_report(self, r, reason, matched=False):
        self.assertEqual(r, m._report(reason, matched))

    def test_inert_cli(self):
        p = subprocess.run([sys.executable,"-I","-S","-B",m.__file__,"--activate"],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stderr,b"")
        self.assert_report(json.loads(p.stdout),"interactive_activation_not_implemented")

    def test_win32_record_layout(self):
        self.assertEqual(ctypes.sizeof(m._Key),16)
        self.assertEqual(ctypes.sizeof(m._Record),20)
        self.assertEqual(m._Record.event.offset,4)

    def test_key_normalization(self):
        r=m._Record();r.kind=1;k=r.event.key;k.down=1;k.repeat=1;k.virtual_key=65;k.code_unit=65
        self.assertEqual(m._normalize(r),("char",65,1))
        k.down=0;self.assertEqual(m._normalize(r),("ignore",0,0))
        k.down=1;k.repeat=2;self.assertEqual(m._normalize(r),("reject",0,0))
        k.repeat=1;k.code_unit=233;self.assertEqual(m._normalize(r),("reject",0,0))
        k.code_unit=65;k.control=8;self.assertEqual(m._normalize(r),("reject",0,0))
        r.kind=2;self.assertEqual(m._normalize(r),("ignore",0,0))

    def test_no_nonwindows_console(self):
        with patch.object(m.os,"name","posix"):
            with self.assertRaisesRegex(m.Stop,"console_unavailable"):
                m._WindowsConsole()

    def test_fixed_output_only(self):
        c=m._FakeConsole("match")
        self.assertTrue(m._check_fixture(c,time.monotonic()+1))
        self.assertEqual(c.writes,[m.PROMPT,m.END])
        self.assertTrue(c.closed)

    def test_local_cancel_cleanup(self):
        c=m._FakeConsole("cancel")
        with self.assertRaisesRegex(m.Stop,"input_cancelled"):
            m._check_fixture(c,time.monotonic()+1)
        self.assertEqual(c.writes,[m.PROMPT,m.END])
        self.assertTrue(c.closed)

    def test_local_event_budget(self):
        for events in ([("ignore",0,0)]*257,[("char",65,1)]*33):
            c=m._FakeConsole("match");c.events=events
            with self.assertRaisesRegex(m.Stop,"input_budget"):
                m._check_fixture(c,time.monotonic()+1)
            self.assertTrue(c.closed)

    def test_spawn_match_and_backspace(self):
        for mode in ("match","backspace"):
            self.assert_report(m.rehearse(mode),"synthetic_fixture_matched",True)

    def test_spawn_mismatch_and_cancel(self):
        self.assert_report(m.rehearse("mismatch"),"synthetic_fixture_mismatch")
        self.assert_report(m.rehearse("cancel"),"input_cancelled")

    def test_spawn_unsupported_and_forged(self):
        self.assert_report(m.rehearse("unsupported"),"input_event_blocked")
        self.assert_report(m.rehearse("forged"),"untrusted_receipt")

    def test_spawn_timeout(self):
        self.assert_report(m.rehearse("stall",1),"input_timeout")

    def test_strict_scope_and_receipt(self):
        self.assert_report(m.rehearse("actual"),"fixture_scope")
        self.assert_report(m.rehearse(seconds=True),"fixture_scope")
        for r in (dict(m._report("synthetic_fixture_matched",True),secret="fake"),
                  dict(m._report("synthetic_fixture_matched",True),network_requests=False),
                  m._report("synthetic_fixture_mismatch",True)):
            with self.assertRaisesRegex(m.Stop,"untrusted_receipt"):
                m._validated({"nonce":"n","report":r},"n")
