"""Fixed inert Linux x86_64 child for the PM035 offline supervisor rehearsal.

Never invoke with a real plan, provider, executable or data. It receives only a
test mode and a preopened synthetic receipt descriptor. No live transport.
"""
import ctypes
import errno
import json
import os
import resource
import signal
import socket
import stat
import sys
import time

AS_CAP = 128 * 1024 * 1024
FILE_CAP = 4096
ARTIFACT = b"PM035-SYNTHETIC-SUPERVISOR-ONLY\n"
LIMITS = (
    (resource.RLIMIT_AS, AS_CAP, AS_CAP),
    (resource.RLIMIT_FSIZE, FILE_CAP, FILE_CAP),
    (resource.RLIMIT_CPU, 1, 2),
    (resource.RLIMIT_NOFILE, 32, 32),
    (resource.RLIMIT_CORE, 0, 0),
)
MODES = ("OK", "HANG", "CPU", "OUTPUT_OVERFLOW", "STDERR", "FILE_OVERFLOW",
         "BAD_RECEIPT", "WRONG_ARTIFACT", "NO_RECEIPT")
# No opens, sockets, connect, network I/O, process/thread creation, exec,
# namespace operations, io_uring, descriptor passing or filesystem mutation
# after filter installation. Already-open file and pipes have write authority.
ALLOW = (
    "read", "write", "close", "brk", "mmap", "munmap", "mremap", "mprotect",
    "madvise", "rt_sigaction", "rt_sigprocmask", "rt_sigreturn", "sigaltstack",
    "futex", "clock_gettime", "clock_nanosleep", "nanosleep", "getpid", "gettid",
    "exit", "exit_group", "sched_yield", "restart_syscall",
)


def require(ok):
    if not ok:
        raise ValueError("synthetic worker HOLD")


def cap_resources():
    for key, soft, hard in LIMITS:
        resource.setrlimit(key, (soft, hard))
        require(resource.getrlimit(key) == (soft, hard))
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)


def install_filter():
    # Fixed local libseccomp SONAME; no install or feature fallback.
    lib = ctypes.CDLL("libseccomp.so.2", use_errno=True)
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32,
                                    ctypes.c_int, ctypes.c_uint]
    lib.seccomp_rule_add.restype = ctypes.c_int
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_load.restype = ctypes.c_int
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong,
                           ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(38, 1, 0, 0, 0) == 0)  # PR_SET_NO_NEW_PRIVS
    require(libc.prctl(39, 0, 0, 0, 0) == 1)  # PR_GET_NO_NEW_PRIVS
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)  # default ERRNO(EPERM)
    require(bool(ctx))
    for name in ALLOW:
        nr = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
        require(nr >= 0 and lib.seccomp_rule_add(ctx, 0x7fff0000, nr, 0) == 0)
    require(lib.seccomp_load(ctx) == 0)
    # No release syscall dependency at this point; process exits shortly.
    return lib, libc, ctx


def denied(fn):
    try:
        value = fn()
    except OSError as exc:
        require(exc.errno == errno.EPERM)
        return True
    # If a negative test ever unexpectedly succeeds, close its resource.
    if isinstance(value, tuple):
        for item in value:
            item.close()
    elif isinstance(value, int):
        os.close(value)
    else:
        value.close()
    raise ValueError("unexpected permitted syscall")


def receipt():
    # No address or network exchange; ask only for a new local socket object.
    socket_denied = denied(lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM))
    pair_denied = denied(lambda: socket.socketpair())
    open_denied = denied(lambda: os.open("unexpected", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    try:
        bytearray(AS_CAP + 4096)
    except MemoryError:
        allocation_denied = True
    else:
        raise ValueError("oversized allocation unexpectedly succeeded")
    return {"schema": "pm035-supervisor-worker-v1", "synthetic_only": True,
            "socket_creation_denied": socket_denied, "socketpair_denied": pair_denied,
            "new_file_open_denied": open_denied, "oversized_allocation_denied": allocation_denied,
            "rlimits_readback": True, "seccomp_loaded": True}


def main():
    require(sys.platform == "linux" and os.uname().machine == "x86_64")
    require(len(sys.argv) == 3 and sys.argv[1] in MODES
            and sys.argv[2].isascii() and sys.argv[2].isdecimal())
    mode, fd = sys.argv[1], int(sys.argv[2])
    require(3 <= fd < 32)
    info = os.fstat(fd)
    require(stat.S_ISREG(info.st_mode) and info.st_size == 0 and info.st_nlink == 1)
    cap_resources()
    filter_refs = install_filter()
    # The filter applies before any test-mode behavior.
    if mode == "HANG":
        os.write(1, b"PM035-SYNTHETIC-HANG-READY\n")
        time.sleep(60)
        return 2
    if mode == "CPU":
        os.write(1, b"PM035-SYNTHETIC-CPU-READY\n")
        while True:
            pass
    if mode == "OUTPUT_OVERFLOW":
        os.write(1, b"x" * 8192)
        return 2
    if mode == "STDERR":
        os.write(2, b"synthetic error\n")
        return 2
    if mode == "FILE_OVERFLOW":
        require(os.write(fd, b"x" * FILE_CAP) == FILE_CAP)
        try:
            os.write(fd, b"x")
        except OSError as exc:
            require(exc.errno == errno.EFBIG)
            return 23  # actual single-file hard cap denial
        raise ValueError("file cap was not enforced")
    if mode == "NO_RECEIPT":
        return 0
    state = receipt()
    if mode == "BAD_RECEIPT":
        state["synthetic_only"] = False
    data = ARTIFACT if mode != "WRONG_ARTIFACT" else b"wrong synthetic artifact\n"
    require(os.write(fd, data) == len(data))
    raw = json.dumps(state, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"
    require(os.write(1, raw) == len(raw))
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except BaseException:
        # Never publish exception detail, local paths or partial inputs.
        code = 70
    os._exit(code)
