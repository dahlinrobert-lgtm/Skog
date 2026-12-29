"""Fixed offline host candidate, public review source only; never authorizes runtime."""
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys

REPO = "dahlinrobert-lgtm/skogssikt-beta-qualification"
OWNER = "dahlinrobert-lgtm"
WORKFLOW = ".github/workflows/pm035-offline-supervisor-host-01.yml"
FILE = "pm035-offline-supervisor-host-01.json"
WORKER_PIN = "b31184b72a15704d6339ae8d754c9d4453d48f027d0c88849b3efdef89e59564"
SUPERVISOR_PIN = "d319ca0cdd94c1c099464b992395c2e1260a6a28e6b25fffa181373c15e93da5"
MODES = ("OK", "HANG", "CPU", "OUTPUT_OVERFLOW", "STDERR", "FILE_OVERFLOW",
         "BAD_RECEIPT", "WRONG_ARTIFACT", "NO_RECEIPT")
GUARD = {"PM_REPO": REPO, "PM_REF": "refs/heads/main", "PM_PRIVATE": "true",
         "PM_ACTOR": OWNER, "PM_TRIGGER": OWNER, "PM_EVENT": "workflow_dispatch",
         "PM_RUN": "1", "PM_ATTEMPT": "1",
         "PM_WORKFLOW_REF": REPO + "/" + WORKFLOW + "@refs/heads/main"}
FALSE_FIELDS = ("real_host_qualified", "real_transport_qualified", "execution_authorized",
                "acquisition_authorized", "runtime_qualified", "browser_authorized")
MAX_RECEIPT = 8192


def guard(env):
    head = env.get("PM_HEAD", "")
    return (all(env.get(k) == v for k, v in GUARD.items())
            and isinstance(head, str) and re.fullmatch(r"[a-f0-9]{40}", head) is not None
            and env.get("PM_WORKFLOW_SHA") == head
            and env.get("PM_CONFIRM") == "RUN-OFFLINE-SUPERVISOR:" + head)


def pin(raw, expected):
    return type(raw) is bytes and hashlib.sha256(raw).hexdigest() == expected


def bounded_read(path, limit=16384):
    try:
        # Fixed procfs/sysfs paths only. No raw text or local paths in receipt.
        with open(path, "rb") as file:
            data = file.read(limit + 1)
        return data.decode("ascii") if len(data) <= limit else None
    except (OSError, UnicodeError):
        return None


def membership(raw):
    if not isinstance(raw, str):
        return None
    rows = [line[3:] for line in raw.splitlines() if line.startswith("0::")]
    if len(rows) != 1:
        return None
    value = rows[0]
    if value == "/":
        return value
    if not value.startswith("/") or len(value) > 1024:
        return None
    pieces = value[1:].split("/")
    if any(x in (".", "..") or not re.fullmatch(r"[A-Za-z0-9_.@:-]{1,255}", x)
           for x in pieces):
        return None
    return value


def scalar(raw):
    if not isinstance(raw, str):
        return None
    value = raw.rstrip("\n")
    if value == "max":
        return "max"
    if re.fullmatch(r"0|[1-9][0-9]{0,18}", value) and int(value) <= 2**63 - 1:
        return int(value)
    return None


def census(read=bounded_read):
    cg = membership(read("/proc/self/cgroup"))
    mounts = read("/proc/self/mountinfo")
    # Require exact cgroup2 mount root /; alternate mapped roots fail unknown.
    mounted = False
    if isinstance(mounts, str):
        matches = []
        for line in mounts.splitlines():
            left, sep, right = line.partition(" - ")
            fields = left.split()
            if sep and len(fields) >= 6 and fields[4] == "/sys/fs/cgroup":
                matches.append(fields[3] == "/" and right.split()[:1] == ["cgroup2"])
        mounted = matches == [True]
    observed = {"cgroup2_membership_parsed": cg is not None,
                "cgroup2_root_mount_observed": mounted,
                "memory_max_observed": None, "memory_swap_max_observed": None,
                "pids_max_observed": None,
                "dedicated_workload_enforced": False, "disk_quota_verified": False}
    if cg is not None and mounted:
        root = "/sys/fs/cgroup" + ("" if cg == "/" else cg)
        for key, file in (("memory_max_observed", "memory.max"),
                          ("memory_swap_max_observed", "memory.swap.max"),
                          ("pids_max_observed", "pids.max")):
            observed[key] = scalar(read(root + "/" + file, 128))
    return observed


def host_identity(env):
    # Image labels are runner-provided observations, not attested image pins.
    image = env.get("ImageVersion", "")
    return {"python_version": ".".join(str(v) for v in sys.version_info[:3]),
            "image_os_observed": "ubuntu24" if env.get("ImageOS") == "ubuntu24" else None,
            "image_version_observed": image if isinstance(image, str) and
                re.fullmatch(r"[0-9]{8}\.[0-9]{1,3}\.[0-9]{1,3}", image) else None}


def actual_host():
    return sys.platform == "linux" and os.uname().machine == "x86_64" and sys.version_info[:2] == (3, 12)


def check_case(mode, r):
    # Receipt is evidence of fixed local test behavior, never a release gate.
    if not isinstance(r, dict) or r.get("decision") != "HOLD":
        return False
    if not all(r.get(k) is False for k in FALSE_FIELDS):
        return False
    if type(r.get("actual_provider_requests")) is not int or r["actual_provider_requests"] != 0:
        return False
    if "actual_wire_bytes" not in r or r["actual_wire_bytes"] is not None:
        return False
    if not all(r.get(k) is True for k in ("child_started", "child_reaped", "artifact_cleaned")):
        return False
    for key, limit in (("child_maxrss_kib", 96*1024), ("cleanup_elapsed_ms", 1500),
                       ("stdout_bytes", 4097), ("stderr_bytes", 1025),
                       ("total_elapsed_ms", 4500)):
        v = r.get(key)
        if type(v) is not int or not 0 <= v <= limit:
            return False
    if not r["child_maxrss_kib"]:
        return False
    if mode == "OK":
        return (r.get("reason") == "synthetic_complete" and r.get("exit_code") == 0
                and all(r.get(k) is True for k in ("rehearsal_pass", "receipt_match",
                        "artifact_match", "observed_worker_policy_receipt"))
                and r.get("artifact_bytes") == 32 and r["stdout_bytes"] == 226
                and r["stderr_bytes"] == 0 and r.get("kill_sent") is False
                and r.get("deadline_hit") is False)
    if r.get("rehearsal_pass") is not False:
        return False
    if mode == "HANG":
        return (r.get("reason") == "wall_deadline" and r.get("exit_code") == -signal.SIGKILL
                and all(r.get(k) is True for k in ("deadline_hit", "kill_sent", "test_ready_observed"))
                and type(r.get("elapsed_to_stop_ms")) is int
                and 250 <= r["elapsed_to_stop_ms"] <= 750
                and r["total_elapsed_ms"] <= 2250)
    if r.get("deadline_hit") is not False:
        return False
    if mode == "CPU":
        return (r.get("reason") == "worker_exit" and r.get("exit_code") in (-signal.SIGXCPU,-signal.SIGKILL)
                and r.get("test_ready_observed") is True and r.get("kill_sent") is False)
    if mode == "OUTPUT_OVERFLOW":
        return r.get("reason") == "stdout_cap" and r["stdout_bytes"] == 4097 and r.get("receipt_match") is False
    if mode == "STDERR":
        return r.get("reason") == "worker_stderr" and r["stderr_bytes"] > 0
    if mode == "FILE_OVERFLOW":
        return r.get("reason") == "worker_exit" and r.get("exit_code") == 23 and r.get("artifact_bytes") == 4096
    if mode == "BAD_RECEIPT":
        return (r.get("reason") == "receipt_mismatch" and r.get("exit_code") == 0
                and r.get("artifact_match") is True and r.get("receipt_match") is False)
    if mode == "WRONG_ARTIFACT":
        return (r.get("reason") == "artifact_mismatch" and r.get("exit_code") == 0
                and r.get("receipt_match") is True and r.get("artifact_match") is False)
    if mode == "NO_RECEIPT":
        return (r.get("reason") == "receipt_mismatch" and r.get("exit_code") == 0
                and r["stdout_bytes"] == 0 and r.get("receipt_match") is False)
    return False


def observe(worker, supervisor):
    if not pin(worker, WORKER_PIN) or not pin(supervisor, SUPERVISOR_PIN):
        raise ValueError("source_pin")
    report = {"schema": "pm035-offline-supervisor-host-01", "decision": "HOLD",
              "actual_provider_requests": 0, "actual_wire_bytes": None,
              "transport_outcome": "HOST_OBSERVATION_HOLD", "host_shape_supported": actual_host(),
              "host": census(), "host_identity": host_identity(os.environ), "modes": [], "system_trust_verified": False,
              "network_egress_verified": False, "whole_workload_enforced": False}
    report.update({k: False for k in FALSE_FIELDS})
    if not report["host_shape_supported"]:
        return report
    ns = {"__name__": "pm035_pinned_supervisor"}
    exec(compile(supervisor, "pinned-supervisor", "exec"), ns)
    for mode in MODES:
        try:
            r = ns["rehearse"](worker, mode)
            good = check_case(mode, r) is True
        except Exception:
            good = False
            r = {}
        # A partial/invalid observation cannot contribute metrics or raw content.
        row = {"mode": mode, "matched": good}
        if good:
            for field in ("child_maxrss_kib", "stdout_bytes", "stderr_bytes",
                          "elapsed_to_stop_ms", "cleanup_elapsed_ms", "total_elapsed_ms",
                          "artifact_bytes", "exit_code"):
                v = r.get(field)
                if type(v) is int and -256 <= v <= 1024*1024:
                    row[field] = v
        report["modes"].append(row)
        if not good:
            return report
    report["transport_outcome"] = "OFFLINE_SUPERVISOR_OBSERVED_NO_RELEASE"
    return report


def receipt_bytes(report):
    data = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii") + b"\n"
    if len(data) > MAX_RECEIPT:
        raise ValueError("receipt_cap")
    return data


def write_receipt(data, runner_temp):
    if type(data) is not bytes or not 0 < len(data) <= MAX_RECEIPT:
        raise ValueError("receipt_cap")
    root = Path(runner_temp)
    if not root.is_absolute() or not root.is_dir() or root.is_symlink() or any(c in str(root) for c in "\r\n"):
        raise ValueError("scratch")
    path = root / FILE
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_RDWR, 0o600)
    try:
        with os.fdopen(fd, "w+b", closefd=False) as file:
            file.write(data)
            file.flush()
            file.seek(0)
            if file.read(MAX_RECEIPT + 1) != data:
                raise ValueError("receipt_readback")
        st = os.fstat(fd)
        named = path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size != len(data) or (st.st_dev,st.st_ino)!=(named.st_dev,named.st_ino):
            raise ValueError("receipt_identity")
    finally:
        os.close(fd)
    return path


def candidate(worker, supervisor):
    # Only the sealed workflow invokes this function. Never a claim of an
    # authenticated event from arbitrary env, nor a globally enforced one-shot.
    if not guard(os.environ):
        print("PM035_OFFLINE_HOST_GUARD_HOLD")
        return 2
    try:
        report = observe(worker, supervisor)
        path = write_receipt(receipt_bytes(report), os.environ["RUNNER_TEMP"])
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as file:
            file.write("packaged=true\npath="+str(path)+"\noutcome="+report["transport_outcome"]+"\n")
    except Exception:
        print("PM035_OFFLINE_HOST_RECEIPT_HOLD")
        return 2
    print("PM035_OFFLINE_HOST_RECEIPT_READY_NO_RELEASE")
    return 0
