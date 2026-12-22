"""Fixed disposable Linux namespace rehearsal; never authorizes owner/provider work.

Only a harmless two-process sleep fixture is launched. No socket, DNS, interface
configuration, mount, credential, provider, or private-data operations.
"""
import os
import pathlib
import re
import select
import subprocess
import sys
import time

UNSHARE = "/usr/bin/unshare"
ARGS = ("--user", "--map-root-user", "--net", "--pid", "--fork", "--kill-child=SIGKILL", "--")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
MAX_READY = 64
# Both processes stall permanently unless terminated by the outer supervisor.
# Check PID-namespace entry before forking. No arbitrary command/arguments.
CHILD = """
import os, time
if os.getpid() != 1:
    raise SystemExit(2)
init = os.readlink('/proc/self')
if os.fork() == 0:
    descendant = os.readlink('/proc/self')
    os.write(1, ('fixture_ready ' + init + ' ' + descendant + '\\n').encode('ascii'))
    while True:
        time.sleep(60)
while True:
    time.sleep(60)
"""


def _receipt(reason, observed=False):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_linux_namespace_observed": observed,
            "synthetic_two_process_deadline_cleanup_observed": observed,
            "actual_network_isolation_verified": False,
            "hard_os_deadline_verified": False,
            "actual_runtime_provenance_verified": False,
            "native_binding_authorized": False, "census_authorized": False,
            "listing_authorized": False, "download_authorized": False}


def _bounded(path, cap=16384):
    with open(path, "rb") as stream:
        data = stream.read(cap + 1)
    if len(data) > cap:
        raise AssertionError("proc fixture observation overflow")
    return data


def _ancestry(pid, parent, namespace_pid):
    lines = _bounded(f"/proc/{pid}/status").splitlines()
    fields = {line.split(b":", 1)[0]: line.split(b":", 1)[1].split()
              for line in lines if line.startswith((b"Pid:", b"PPid:", b"NSpid:"))}
    return fields == {b"Pid": [str(pid).encode()], b"PPid": [str(parent).encode()],
                      b"NSpid": [str(pid).encode(), str(namespace_pid).encode()]}


def _interfaces(data):
    lines = data.splitlines()
    if len(lines) < 3 or b"Receive" not in lines[0] or b"face" not in lines[1]:
        raise AssertionError("unexpected interface table")
    return tuple(line.split(b":", 1)[0].strip() for line in lines[2:])


def _ns(pid, name):
    st = os.stat(f"/proc/{pid}/ns/{name}")
    return st.st_dev, st.st_ino


def _poll_ready(fds, timeout_ms):
    poller = select.poll()
    for fd in fds:
        poller.register(fd, select.POLLIN)
    deadline = time.monotonic() + timeout_ms / 1000
    remaining = set(fds)
    while remaining:
        ms = max(0, int((deadline - time.monotonic()) * 1000))
        for fd, mask in poller.poll(ms):
            if mask & select.POLLIN:
                remaining.discard(fd)
                poller.unregister(fd)
            else:
                raise AssertionError("unexpected pidfd event")
        if time.monotonic() >= deadline:
            break
    return not remaining


def rehearse():
    """Observe distinct kernel namespaces and exit of both fixture processes.

    Capability absence is an explicit HOLD, not a synthetic pass. The deadline
    is an outer monotonic observation, not a kernel-enforced time guarantee.
    """
    if sys.platform != "linux" or not hasattr(os, "pidfd_open") or not pathlib.Path(UNSHARE).is_file():
        return _receipt("namespace_facility_unavailable")
    # Nonpersistent, unprivileged probe. No retries, sudo or host-policy changes.
    probe = subprocess.run([UNSHARE, *ARGS, "/bin/true"], stdin=subprocess.DEVNULL,
                           capture_output=True, env=ENV, timeout=5)
    if probe.returncode:
        # A failed optional capability probe is not a successful namespace
        # witness. Do not infer the cause from a version-specific diagnostic.
        # The fixed /bin/true command has no output; only a bounded, ordinary
        # launcher failure may be recorded as unconfirmed without retry.
        if probe.returncode == 1 and not probe.stdout and len(probe.stderr) <= 4096:
            if probe.stderr in (
                    b"unshare: unshare failed: Operation not permitted\n",
                    b"unshare: unshare failed: Invalid argument\n",
                    b"unshare: unshare failed: Function not implemented\n"):
                return _receipt("namespace_facility_denied")
            return _receipt("namespace_facility_probe_unconfirmed")
        raise AssertionError("unexpected namespace capability probe result")
    if probe.stdout or probe.stderr:
        raise AssertionError("unexpected namespace capability probe output")
    parent_net, parent_pid = _ns("self", "net"), _ns("self", "pid")
    start = time.monotonic()
    process = subprocess.Popen([UNSHARE, *ARGS, sys.executable, "-I", "-S", "-c", CHILD],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, close_fds=True, env=ENV,
                               start_new_session=True)
    handles = []
    observed = False
    try:
        # Fixed token, bounded read, absolute launch-to-read deadline.
        data = bytearray()
        while b"\n" not in data and len(data) <= MAX_READY:
            remaining = start + 5 - time.monotonic()
            if remaining <= 0 or not select.select([process.stdout], [], [], remaining)[0]:
                raise AssertionError("namespace fixture readiness deadline")
            chunk = os.read(process.stdout.fileno(), MAX_READY + 1 - len(data))
            if not chunk:
                raise AssertionError("namespace fixture exited before readiness")
            data.extend(chunk)
        match = re.fullmatch(rb"fixture_ready ([1-9][0-9]{0,9}) ([1-9][0-9]{0,9})\n", data)
        if not match or process.poll() is not None:
            raise AssertionError("invalid namespace fixture readiness")
        init, descendant = map(int, match.groups())
        if not 1 < init < 2**31 or not 1 < descendant < 2**31 or init == descendant:
            raise AssertionError("invalid namespace fixture process identifiers")
        if not _ancestry(init, process.pid, 1) or not _ancestry(descendant, init, 2):
            raise AssertionError("namespace fixture ancestry not confirmed")
        for pid in (init, descendant):
            handles.append(os.pidfd_open(pid))
        net, pid_ns = _ns(init, "net"), _ns(init, "pid")
        if net == parent_net or pid_ns == parent_pid:
            raise AssertionError("namespace identity not distinct")
        if (_ns(descendant, "net"), _ns(descendant, "pid")) != (net, pid_ns):
            raise AssertionError("descendant namespace differs")
        for pid in (init, descendant):
            if _interfaces(_bounded(f"/proc/{pid}/net/dev")) != (b"lo",):
                raise AssertionError("unexpected namespace network interfaces")
        # No packet generation: inspect only the kernel view of IPv4 routes.
        routes = _bounded(f"/proc/{init}/net/route").splitlines()
        # Some kernel views are empty rather than header-only. Neither is
        # treated as proof of route/firewall policy completeness.
        if routes and (len(routes) != 1 or not routes[0].startswith(b"Iface")):
            raise AssertionError("unexpected namespace IPv4 route row")
        if any(_poll_ready([fd], 0) for fd in handles) or process.poll() is not None:
            raise AssertionError("fixture not live before deadline")
        # Independent parent observes both stalling processes until fixed expiry.
        deadline = time.monotonic() + 0.1
        while time.monotonic() < deadline:
            time.sleep(min(0.01, max(0, deadline - time.monotonic())))
        if any(_poll_ready([fd], 0) for fd in handles) or process.poll() is not None:
            raise AssertionError("fixture exited before deadline")
        observed = True
    finally:
        try:
            if process.poll() is None:
                # The util-linux launcher was created with --kill-child; kernel
                # PID-namespace init exit should terminate its descendant.
                process.kill()
            process.wait(timeout=3)
            if handles and not _poll_ready(handles, 3000):
                raise AssertionError("namespace fixture process exit not confirmed")
            if observed:
                if process.returncode != -9 or len(handles) != 2:
                    raise AssertionError("unexpected supervisor termination")
                # Both writers have exited; bounded independent pipe check.
                for stream in (process.stdout, process.stderr):
                    if (not select.select([stream], [], [], 1)[0] or
                            os.read(stream.fileno(), 1) != b""):
                        raise AssertionError("unexpected namespace fixture output or open pipe")
                if (_ns("self", "net"), _ns("self", "pid")) != (parent_net, parent_pid):
                    raise AssertionError("parent namespace changed")
        finally:
            for fd in handles:
                os.close(fd)
            process.stdout.close()
            process.stderr.close()
    return _receipt("namespace_deadline_cleanup_observed", observed)


if __name__ == "__main__":
    # No execution entrypoint, no owner path.
    raise SystemExit(2)
