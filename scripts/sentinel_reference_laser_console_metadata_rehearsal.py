"""Offline rehearsal of a future read-only Win32 console metadata adapter.

No DLL loading, stdin, queue record access, mode mutation, prompt, credentials,
or live activation. The only API object used by the tests is a fabricated
kernel interface. An actual adapter binding requires a separate reviewed gate.
"""
if __name__ == "__main__":
    # Direct isolated CLI is inert even without a package import path.
    print('{"status":"blocked","reason":"synthetic_only","network_requests":0,'
          '"prompt_authorized":false,"retry_authorized":false}')
    raise SystemExit(2)

import ctypes as C
from . import sentinel_reference_laser_console_preflight_contract as contract

READ = 0x80000000
SHARE_READ_WRITE = 3
OPEN_EXISTING = 3
VT_INPUT = 0x0200
INVALID_HANDLE = C.c_void_p(-1).value
DWORD = C.c_uint32
BOOL = C.c_int32
HANDLE = C.c_void_p


def _report(reason):
    # Keep counters about prohibited operations zero, even on cleanup failure.
    return contract._report(reason)


class _MetadataBinding:
    """Bind precisely four methods on an injected synthetic interface."""
    def __init__(self, library):
        self.open = library.CreateFileW
        self.open.argtypes = [C.c_wchar_p, DWORD, DWORD, C.c_void_p,
                              DWORD, DWORD, HANDLE]
        self.open.restype = HANDLE
        self.mode = library.GetConsoleMode
        self.mode.argtypes = [HANDLE, C.POINTER(DWORD)]
        self.mode.restype = BOOL
        self.count = library.GetNumberOfConsoleInputEvents
        self.count.argtypes = [HANDLE, C.POINTER(DWORD)]
        self.count.restype = BOOL
        self.close = library.CloseHandle
        self.close.argtypes = [HANDLE]
        self.close.restype = BOOL


def _valid_handle(handle):
    return type(handle) is int and 0 < handle < INVALID_HANDLE


def _success(value):
    # Win32 BOOL is a signed integer, not a Python bool or arbitrary object.
    if type(value) is not int or not -(2**31) <= value < 2**31:
        raise ValueError("invalid synthetic BOOL")
    return value != 0


def _classify(binding, handles):
    # Fixed names only; read access only even for the output device.
    for device in ("CONIN$", "CONOUT$"):
        h = binding.open(device, READ, SHARE_READ_WRITE, None,
                         OPEN_EXISTING, 0, None)
        if not _valid_handle(h) or h in handles:
            return _report("console_handle_unavailable")
        handles.append(h)
    im, om = DWORD(), DWORD()
    if not (_success(binding.mode(handles[0], C.byref(im))) and
            _success(binding.mode(handles[1], C.byref(om)))):
        return contract.classify_fixture(console_modes_available=False,
            vt_input=None, count_query_ok=None, pending_count=None)
    if im.value & VT_INPUT:
        return contract.classify_fixture(console_modes_available=True,
            vt_input=True, count_query_ok=None, pending_count=None)
    pending = DWORD()
    ok = _success(binding.count(handles[0], C.byref(pending)))
    return contract.classify_fixture(console_modes_available=True,
        vt_input=False, count_query_ok=ok,
        pending_count=pending.value if ok else None)


def _observe_fixture(binding):
    handles = []
    cleanup_ok = True
    try:
        result = _classify(binding, handles)
    except Exception:
        result = _report("console_metadata_failure")
    finally:
        # Close only handles acquired by this invocation, in reverse order.
        # Fail closed, even if a reason was already classified.
        for handle in reversed(handles):
            try:
                if not _success(binding.close(handle)):
                    cleanup_ok = False
            except Exception:
                cleanup_ok = False
    return result if cleanup_ok else _report("console_metadata_cleanup_unverified")


def rehearse_fixture(library):
    """Test-only entry accepting a fabricated interface; not an owner receipt."""
    try:
        binding = _MetadataBinding(library)
    except Exception:
        return _report("console_metadata_binding_unavailable")
    return _observe_fixture(binding)

