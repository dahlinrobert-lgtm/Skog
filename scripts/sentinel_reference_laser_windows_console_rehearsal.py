"""Offline Windows console feasibility candidate. No credential or live CLI.

Only a known artificial demonstration phrase may be checked. The Win32
adapter is staged, unreachable from either CLI or the synthetic supervisor.
"""
import ctypes
import hmac
import json
import multiprocessing as mp
import os
import secrets
import sys
import time

PHRASE = b"SKOG-TEST-42"
PROMPT = "Synthetic console test only. Type SKOG-TEST-42 (not your account or password), then Enter; Esc cancels: "
END = "\r\n"
MAX_EVENTS = 256
MAX_INPUT = 32
FLAGS = ("actual_console_verified", "actual_credential_input_verified",
         "actual_reference_verified", "actual_historical_coverage_verified",
         "model_evaluation_authorized", "live_execution_authorized")
MODES = ("match", "mismatch", "cancel", "backspace", "unsupported", "stall", "forged")


class Stop(ValueError):
    pass


# Exact Win32 ABI, including 16-byte KEY_EVENT_RECORD and alignment of union.
class _Key(ctypes.Structure):
    _fields_ = [("down", ctypes.c_int32), ("repeat", ctypes.c_uint16),
                ("virtual_key", ctypes.c_uint16), ("scan", ctypes.c_uint16),
                ("code_unit", ctypes.c_uint16), ("control", ctypes.c_uint32)]


class _Event(ctypes.Union):
    _fields_ = [("key", _Key), ("storage", ctypes.c_uint32 * 4)]


class _Record(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_uint16), ("event", _Event)]


def _normalize(record):
    if record.kind != 1:  # KEY_EVENT
        return ("ignore", 0, 0)
    k = record.event.key
    if not k.down:
        return ("ignore", 0, 0)
    if k.repeat != 1:
        return ("reject", 0, 0)
    if k.virtual_key == 27 or k.code_unit == 3:
        return ("cancel", 0, 0)
    if k.virtual_key == 13 and k.code_unit == 13:
        return ("enter", 0, 0)
    if k.virtual_key == 8 and k.code_unit == 8:
        return ("backspace", 0, 0)
    # Modifier-only events permitted; no Alt/Ctrl combos or extended keys.
    if k.code_unit == 0 and k.virtual_key in (16, 17, 18, 160, 161, 162, 163, 164, 165):
        return ("ignore", 0, 0)
    if (k.control & 0x000F) or not 32 <= k.code_unit <= 126:
        return ("reject", 0, 0)
    return ("char", int(k.code_unit), 1)


class _WindowsConsole:
    """Explicit console devices, never stdin, getpass, ReadConsole or fallback.

    Low-level ReadConsoleInputW does not use ReadConsole echo/line modes.
    Never change console modes (including on timeout/termination). No real
    interactive use authorized or verified yet.
    """
    def __init__(self):
        if os.name != "nt" or ctypes.sizeof(_Key) != 16 or ctypes.sizeof(_Record) != 20:
            raise Stop("console_unavailable")
        from ctypes import wintypes as w
        self._api = ctypes.WinDLL("kernel32", use_last_error=True)
        a = self._api
        a.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,ctypes.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
        a.CreateFileW.restype = w.HANDLE
        a.GetConsoleMode.argtypes = [w.HANDLE,ctypes.POINTER(w.DWORD)]
        a.GetConsoleMode.restype = w.BOOL
        a.GetNumberOfConsoleInputEvents.argtypes = [w.HANDLE,ctypes.POINTER(w.DWORD)]
        a.GetNumberOfConsoleInputEvents.restype = w.BOOL
        a.WaitForSingleObject.argtypes = [w.HANDLE,w.DWORD]
        a.WaitForSingleObject.restype = w.DWORD
        a.ReadConsoleInputW.argtypes = [w.HANDLE,ctypes.POINTER(_Record),w.DWORD,ctypes.POINTER(w.DWORD)]
        a.ReadConsoleInputW.restype = w.BOOL
        a.WriteConsoleW.argtypes = [w.HANDLE,w.LPCWSTR,w.DWORD,ctypes.POINTER(w.DWORD),ctypes.c_void_p]
        a.WriteConsoleW.restype = w.BOOL
        a.CloseHandle.argtypes = [w.HANDLE]
        a.CloseHandle.restype = w.BOOL
        self._DWORD = w.DWORD
        self._in = self._out = None
        try:
            self._in = self._open("CONIN$", 0x80000000)
            self._out = self._open("CONOUT$", 0xC0000000)
            im, om = self._DWORD(), self._DWORD()
            if not a.GetConsoleMode(self._in, ctypes.byref(im)) or not a.GetConsoleMode(self._out, ctypes.byref(om)):
                raise Stop("console_unavailable")
            # Refuse VT input and already pending input; no flush or mode change.
            count = self._DWORD()
            if im.value & 0x0200 or not a.GetNumberOfConsoleInputEvents(self._in, ctypes.byref(count)) or count.value:
                raise Stop("console_input_not_clean")
        except Exception:
            self.close()
            raise

    def _open(self, name, access):
        h = self._api.CreateFileW(name, access, 3, None, 3, 0, None)
        if h is None or h == ctypes.c_void_p(-1).value:
            raise Stop("console_unavailable")
        return h

    def fixed_write(self, text):
        if text not in (PROMPT, END):
            raise Stop("console_output_blocked")
        count = self._DWORD()
        if not self._api.WriteConsoleW(self._out, text, len(text), ctypes.byref(count), None) or count.value != len(text):
            raise Stop("console_output_blocked")

    def next_event(self, deadline):
        remaining = deadline - time.monotonic()
        if not 0 < remaining <= 120:
            raise Stop("input_timeout")
        wait_ms = max(1, int(remaining * 1000))
        result = self._api.WaitForSingleObject(self._in, wait_ms)
        if result == 258:
            raise Stop("input_timeout")
        if result != 0:
            raise Stop("console_read_blocked")
        event, count = _Record(), self._DWORD()
        try:
            if not self._api.ReadConsoleInputW(self._in, ctypes.byref(event), 1, ctypes.byref(count)) or count.value != 1:
                raise Stop("console_read_blocked")
            return _normalize(event)
        finally:
            ctypes.memset(ctypes.byref(event), 0, ctypes.sizeof(event))

    def close(self):
        failed = False
        for name in ("_out", "_in"):
            h = getattr(self, name)
            if h is not None:
                setattr(self, name, None)
                if not self._api.CloseHandle(h):
                    failed = True
        if failed:
            raise Stop("console_cleanup_unverified")


def _check_fixture(console, deadline):
    """Fixed demonstration phrase only; no input ever returned or echoed."""
    buf = bytearray()
    prompted = False
    try:
        if not 0 < deadline-time.monotonic() <= 120:
            raise Stop("input_timeout")
        console.fixed_write(PROMPT)
        prompted = True
        for _ in range(MAX_EVENTS):
            if time.monotonic() >= deadline:
                raise Stop("input_timeout")
            event = console.next_event(deadline)
            if time.monotonic() >= deadline:
                raise Stop("input_timeout")
            if type(event) is not tuple or len(event) != 3:
                raise Stop("input_event_blocked")
            kind, value, repeat = event
            if type(kind) is not str or type(value) is not int or type(repeat) is not int:
                raise Stop("input_event_blocked")
            if kind == "char" and 32 <= value <= 126 and repeat == 1:
                if len(buf) >= MAX_INPUT:
                    raise Stop("input_budget")
                buf.append(value)
            elif (value, repeat) == (0, 0):
                if kind == "ignore":
                    continue
                if kind == "backspace":
                    if buf:
                        buf[-1] = 0
                        del buf[-1:]
                elif kind == "cancel":
                    raise Stop("input_cancelled")
                elif kind == "enter":
                    return hmac.compare_digest(buf, PHRASE)
                else:
                    raise Stop("input_event_blocked")
            else:
                raise Stop("input_event_blocked")
        raise Stop("input_budget")
    finally:
        for i in range(len(buf)):
            buf[i] = 0
        try:
            if prompted:
                console.fixed_write(END)
        finally:
            console.close()


class _FakeConsole:
    """Test fixture only; no keyboard, console or user value."""
    def __init__(self, mode):
        text = PHRASE if mode != "mismatch" else b"DUMMY"
        self.events = [("char", n, 1) for n in text]
        if mode == "cancel":
            self.events = [("cancel", 0, 0)]
        elif mode == "backspace":
            self.events.insert(0, ("char", ord("X"), 1))
            self.events.insert(1, ("backspace", 0, 0))
        elif mode == "unsupported":
            self.events = [("char", 233, 1)]
        self.events.append(("enter", 0, 0))
        self.writes = []
        self.closed = False

    def fixed_write(self, text):
        if text not in (PROMPT, END):
            raise Stop("console_output_blocked")
        self.writes.append(text)

    def next_event(self, deadline):
        return self.events.pop(0)

    def close(self):
        self.closed = True


def _report(reason, matched=False):
    return {"status": "blocked", "reason": reason, "synthetic_fixture_matched": matched,
            "network_requests": 0, "source_files_opened": 0, **dict.fromkeys(FLAGS, False)}


def _worker(pipe, nonce, mode):
    reason, matched = "synthetic_input_blocked", False
    try:
        if mode == "stall":
            time.sleep(20)
        console = _FakeConsole(mode)
        matched = _check_fixture(console, time.monotonic()+10)
        if console.writes != [PROMPT, END] or not console.closed:
            raise Stop("console_cleanup_unverified")
        reason = "synthetic_fixture_matched" if matched else "synthetic_fixture_mismatch"
    except Stop as exc:
        if exc.args[0] in ("input_cancelled", "input_event_blocked", "input_timeout", "input_budget"):
            reason = exc.args[0]
    except Exception:
        pass
    try:
        envelope = {"nonce": nonce, "report": _report(reason, matched)}
        if mode == "forged":
            envelope["nonce"] = "wrong"
        pipe.send_bytes(json.dumps(envelope, sort_keys=True).encode("ascii"))
    finally:
        pipe.close()


def _validated(value, nonce):
    if (type(value) is not dict or set(value) != {"nonce", "report"} or
            type(value["nonce"]) is not str or value["nonce"] != nonce):
        raise Stop("untrusted_receipt")
    r = value["report"]
    if type(r) is not dict or set(r) != set(_report("x")):
        raise Stop("untrusted_receipt")
    reason, matched = r["reason"], r["synthetic_fixture_matched"]
    if (type(reason) is not str or reason not in ("synthetic_fixture_matched", "synthetic_fixture_mismatch",
            "synthetic_input_blocked", "input_cancelled", "input_event_blocked", "input_timeout", "input_budget")
            or type(matched) is not bool or matched != (reason == "synthetic_fixture_matched")
            or any(r[k] is not False for k in FLAGS)
            or any(type(r[k]) is not int or r[k] != 0 for k in ("network_requests", "source_files_opened"))
            or r["status"] != "blocked"):
        raise Stop("untrusted_receipt")
    return _report(reason, matched)


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise Stop("untrusted_receipt")
        out[key] = value
    return out


def rehearse(mode="match", seconds=5):
    """Actual spawned worker, fake console only. No external path/input."""
    if type(mode) is not str or mode not in MODES or type(seconds) is not int or not 1 <= seconds <= 10:
        return _report("fixture_scope")
    ctx = mp.get_context("spawn")
    recv, send = ctx.Pipe(duplex=False)
    nonce = secrets.token_hex(16)
    worker = ctx.Process(target=_worker, args=(send, nonce, mode))
    started = False
    try:
        deadline = time.monotonic()+seconds
        worker.start()
        started = True
        send.close()
        if not recv.poll(max(0, deadline-time.monotonic())):
            return _report("input_timeout")
        raw = recv.recv_bytes(2048)
        worker.join(max(0, deadline-time.monotonic()))
        if worker.is_alive() or worker.exitcode != 0 or time.monotonic() >= deadline:
            return _report("input_timeout")
        return _validated(json.loads(raw, object_pairs_hook=_unique), nonce)
    except Stop:
        return _report("untrusted_receipt")
    except (OSError, EOFError, ValueError, TypeError):
        return _report("synthetic_input_blocked")
    finally:
        recv.close()
        send.close()
        if started:
            if worker.is_alive():
                worker.kill()
                worker.join(2)
            if worker.is_alive():
                raise RuntimeError("synthetic_worker_cleanup_unverified")
            worker.close()


def main():
    print(json.dumps(_report("interactive_activation_not_implemented"), sort_keys=True))
    return 2


if __name__ == "__main__":
    sys.exit(main())
