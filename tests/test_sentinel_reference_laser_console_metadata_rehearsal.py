import ctypes as C
import pathlib
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_console_metadata_rehearsal as m
from scripts import sentinel_reference_laser_console_preflight_contract as contract


class Call:
    def __init__(self, func):
        self.func = func

    def __call__(self, *args):
        return self.func(*args)


class Fake:
    """No OS backing; records only synthetic call order and arguments."""
    def __init__(self, *, opens=(11, 12), modes=(1, 1), flags=(0, 0),
                 count_ok=1, pending=0, closes=(1, 1), explode=None):
        self.calls = []
        self.opens = iter(opens)
        self.modes = iter(zip(modes, flags))
        self.closes = iter(closes)
        self.explode = explode
        self.count_ok, self.pending = count_ok, pending
        self.CreateFileW = Call(self.open)
        self.GetConsoleMode = Call(self.mode)
        self.GetNumberOfConsoleInputEvents = Call(self.count)
        self.CloseHandle = Call(self.close)

    def record(self, name, *args):
        self.calls.append((name, *args))
        if self.explode == (name, args[0]):
            raise RuntimeError("PRIVATE detail")

    def open(self, *args):
        self.record("open", *args)
        return next(self.opens)

    def mode(self, h, out):
        self.record("mode", h)
        ok, flag = next(self.modes)
        C.cast(out, C.POINTER(m.DWORD))[0] = flag
        return ok

    def count(self, h, out):
        self.record("count", h)
        C.cast(out, C.POINTER(m.DWORD))[0] = self.pending
        return self.count_ok

    def close(self, h):
        self.record("close", h)
        return next(self.closes)


class Metadata(unittest.TestCase):
    def result(self, f, reason):
        r = m.rehearse_fixture(f)
        self.assertEqual(r["status"], "blocked")
        self.assertEqual(r["reason"], reason)
        self.assertEqual(r, contract._report(reason, r["legacy_reason"]))
        self.assertNotIn("PRIVATE", str(r))
        self.assertTrue(all(call[0] in ("open", "mode", "count", "close")
                            for call in f.calls))
        return r

    def test_empty_fixed_access_and_order(self):
        f = Fake()
        self.result(f, "synthetic_queue_empty")
        self.assertEqual(f.calls, [
            ("open", "CONIN$", 0x80000000, 3, None, 3, 0, None),
            ("open", "CONOUT$", 0x80000000, 3, None, 3, 0, None),
            ("mode", 11), ("mode", 12), ("count", 11),
            ("close", 12), ("close", 11)])

    def test_abi(self):
        f = Fake()
        m._MetadataBinding(f)
        self.assertEqual(C.sizeof(m.DWORD), 4)
        self.assertEqual(C.sizeof(m.BOOL), 4)
        self.assertEqual(f.CreateFileW.restype, C.c_void_p)
        self.assertEqual(f.GetConsoleMode.argtypes, [m.HANDLE, C.POINTER(m.DWORD)])
        self.assertEqual(f.GetNumberOfConsoleInputEvents.restype, m.BOOL)
        self.assertEqual(f.CloseHandle.argtypes, [m.HANDLE])

    def test_vt_short_circuit(self):
        f = Fake(flags=(0x0200, 0))
        self.result(f, "vt_input_enabled")
        self.assertNotIn(("count", 11), f.calls)

    def test_output_vt_not_input(self):
        self.result(Fake(flags=(0, 0x0200)), "synthetic_queue_empty")

    def test_pending_not_disclosed(self):
        for count in (1, 123456, 0xffffffff):
            f = Fake(pending=count)
            r = self.result(f, "queue_has_pending_events")
            self.assertNotIn("pending_count", r)

    def test_count_failure(self):
        self.result(Fake(count_ok=0, pending=99), "queue_count_unavailable")

    def test_input_mode_failure(self):
        f = Fake(modes=(0, 1))
        self.result(f, "console_modes_unavailable")
        self.assertNotIn(("mode", 12), f.calls)
        self.assertNotIn(("count", 11), f.calls)

    def test_output_mode_failure(self):
        f = Fake(modes=(1, 0))
        self.result(f, "console_modes_unavailable")
        self.assertNotIn(("count", 11), f.calls)

    def test_first_handle_failure(self):
        for invalid in (None, 0, -1, m.INVALID_HANDLE, True):
            f = Fake(opens=(invalid, 12))
            self.result(f, "console_handle_unavailable")
            self.assertEqual(len(f.calls), 1)

    def test_second_handle_failure(self):
        f = Fake(opens=(11, m.INVALID_HANDLE))
        self.result(f, "console_handle_unavailable")
        self.assertEqual(f.calls[-1], ("close", 11))

    def test_duplicate_handle(self):
        f = Fake(opens=(11, 11))
        self.result(f, "console_handle_unavailable")
        self.assertEqual(f.calls[-1], ("close", 11))
        self.assertEqual(f.calls.count(("close", 11)), 1)

    def test_exception_cleanup(self):
        f = Fake(explode=("count", 11))
        self.result(f, "console_metadata_failure")
        self.assertEqual(f.calls[-2:], [("close", 12), ("close", 11)])

    def test_cleanup_failure_overrides(self):
        f = Fake(closes=(0, 1))
        self.result(f, "console_metadata_cleanup_unverified")
        self.assertEqual(f.calls[-2:], [("close", 12), ("close", 11)])

    def test_cleanup_exception_overrides(self):
        f = Fake(explode=("close", 12))
        self.result(f, "console_metadata_cleanup_unverified")
        self.assertEqual(f.calls[-2:], [("close", 12), ("close", 11)])

    def test_malformed_bool(self):
        f = Fake(count_ok=True)
        self.result(f, "console_metadata_failure")

    def test_missing_binding(self):
        f = Fake()
        del f.GetConsoleMode
        self.result(f, "console_metadata_binding_unavailable")
        self.assertEqual(f.calls, [])

    def test_second_open_exception(self):
        f = Fake(explode=("open", "CONOUT$"))
        self.result(f, "console_metadata_failure")
        self.assertEqual(f.calls[-1], ("close", 11))

    def test_early_failure_cleanup_overrides(self):
        f = Fake(opens=(11, None), closes=(0,))
        self.result(f, "console_metadata_cleanup_unverified")

    def test_unknown_api_never_looked_up(self):
        f = Fake()
        # Only the four explicitly supplied API functions exist.
        self.assertFalse(hasattr(f, "ReadConsoleInputW"))
        self.assertFalse(hasattr(f, "FlushConsoleInputBuffer"))
        self.assertFalse(hasattr(f, "SetConsoleMode"))
        self.result(f, "synthetic_queue_empty")

    def test_cli_inert_even_with_arguments(self):
        script = pathlib.Path(m.__file__)
        for args in ([], ["--live", "dummy"]):
            p = subprocess.run([sys.executable, "-I", "-S", "-B", str(script), *args],
                               capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stderr, "")
            self.assertIn('"reason":"synthetic_only"', p.stdout)
            self.assertIn('"network_requests":0', p.stdout)
