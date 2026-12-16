"""200-row-only Linux session resource and signed overlap preflight.

The measuring parent is outside the dedicated child session. RSS is a
sequential sum (shared pages may be counted repeatedly), not attributed
physical memory or a continuous peak. File census excludes the separate
IPC directory and unlinked open files. No customer data or network access.
"""
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from scripts.private_property_synchronized_resource_sampler import (
    IncompleteSampling, TransientTreeMutation, allocated_tree, proc_rss,
    MAX_PAIR_SPAN_NS, MAX_SAMPLE_GAP_NS,
)

MAX_SECONDS = 90
MAX_DISCARDED = 128
MAX_OBSERVATIONS = 10000
ROLES = {"coordinator", "initial_builder", "resource_tracker", "manager",
         "monitor", "builder", "serving"}
OVERLAP_ROLES = ROLES - {"initial_builder"}


class ChangedMembership(IncompleteSampling):
    """The owned session changed during a candidate observation."""


def session_members(session, proc=Path("/proc")):
    members = []
    for entry in proc.iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            raw = (entry / "stat").read_text()
        except (FileNotFoundError, ProcessLookupError):
            continue
        fields = raw[raw.rfind(")") + 2:].split()
        if len(fields) < 20:
            raise IncompleteSampling("malformed process census")
        if int(fields[3]) == session and fields[0] not in ("Z", "X", "x"):
            members.append((int(entry.name), int(fields[19])))
    return tuple(sorted(members))


def sample(session, root, *, census=session_members, rss=proc_rss,
           tree=allocated_tree, clock=time.monotonic_ns, free=shutil.disk_usage):
    start = clock()
    first = census(session)
    if not first or not any(pid == session for pid, _ in first):
        raise ChangedMembership("coordinator absent")
    try:
        by_process = [rss(pid) for pid, _ in first]
    except IncompleteSampling:
        if census(session) != first:
            raise ChangedMembership("member exited during RSS read")
        raise
    disk, files = tree(root)
    free_bytes = free(root).free
    if census(session) != first:
        raise ChangedMembership("session changed during sample")
    end = clock()
    if not 0 <= end - start <= MAX_PAIR_SPAN_NS:
        raise IncompleteSampling("session measurement span exceeded")
    if any(type(n) is not int or n <= 0 for n in by_process):
        raise IncompleteSampling("invalid session RSS")
    if any(type(n) is not int or n < 0 for n in (disk, files, free_bytes)):
        raise IncompleteSampling("invalid storage measurement")
    return dict(timestamp_ns=end, span_ns=end-start, members=first,
                sum_rss_bytes=sum(by_process), allocated_file_bytes=disk,
                file_count=files, filesystem_free_bytes=free_bytes)


def validate(samples, roles, start, end, discarded):
    if (set(roles) != ROLES or not 2 <= len(samples) <= MAX_OBSERVATIONS
            or not 0 <= discarded <= MAX_DISCARDED):
        raise IncompleteSampling("incomplete session observations or roles")
    identities = {role: tuple(identity) for role, identity in roles.items()}
    if (len(set(identities.values())) != len(ROLES) or
            any(len(i) != 2 or any(type(n) is not int or n <= 0 for n in i)
                for i in identities.values())):
        raise IncompleteSampling("invalid or duplicate role identities")
    times = [start] + [s["timestamp_ns"] for s in samples] + [end]
    gaps = [b-a for a,b in zip(times,times[1:])]
    if any(g < 0 or g > MAX_SAMPLE_GAP_NS for g in gaps):
        raise IncompleteSampling("session sampling gap exceeded")
    if any(identities["coordinator"] not in s["members"] for s in samples):
        raise IncompleteSampling("coordinator identity changed")
    observed = {identity for s in samples for identity in s["members"]}
    if not set(identities.values()) <= observed:
        raise IncompleteSampling("expected process role not observed")
    if not any({identities[role] for role in OVERLAP_ROLES} <= set(s["members"])
               for s in samples):
        raise IncompleteSampling("no joint overlap-role observation")
    return dict(sample_count=len(samples), discarded_observations=discarded,
                observed_process_identities=len(observed),
                additional_observed_identities=len(observed-set(identities.values())),
                roles_observed=sorted(roles),
                max_sample_span_ns=max(s["span_ns"] for s in samples),
                max_gap_including_start_exit_ns=max(gaps),
                max_observed_session_sum_rss_bytes=max(s["sum_rss_bytes"] for s in samples),
                max_observed_allocated_file_bytes=max(s["allocated_file_bytes"] for s in samples),
                min_observed_filesystem_free_bytes=min(s["filesystem_free_bytes"] for s in samples),
                cgroup_memory_cache="not_attributed",
                verdict="bounded_session_observations_not_continuous_peak")


def workload(report):
    records = report["serving"]["overlap_requests"]
    start, end = report["builder"]["build_interval_ns"]
    if not 0 < start < end or len(records) != 32:
        raise AssertionError("incomplete overlap workload")
    expected = {(r, step) for r in range(4) for step in range(8)}
    if {(r["reader"], r["step"]) for r in records} != expected:
        raise AssertionError("missing or duplicate signed requests")
    if any(r["classification"] != "matched" or
           not 0 < r["start_ns"] <= r["end_ns"] for r in records):
        raise AssertionError("overlap reference/latency failure")
    overlapping = [r for r in records if r["start_ns"] < end and start < r["end_ns"]]
    if not overlapping:
        raise AssertionError("no observed request/build interval overlap")
    durations = sorted(r["end_ns"]-r["start_ns"] for r in records)
    return dict(scheduled=32, matched=32, unexpected_denied=0, unattempted=0,
                overlapping_interval_requests=len(overlapping),
                overlapping_readers=len({r["reader"] for r in overlapping}),
                p95_latency_ns=durations[(95*len(durations)+99)//100-1],
                max_latency_ns=durations[-1],
                staged_old_matches=4,
                post_switch_old_denials=report["serving"]["post_switch_old_denials"],
                new_reference_matches=report["serving"]["new_reference_matches"],
                writer_build_interval_ns=end-start,
                request_records=records)


def marker(output, name):
    lines = [line[len(name)+1:] for line in output.splitlines()
             if line.startswith(name+" ")]
    if len(lines) != 1:
        raise AssertionError("missing or duplicate child result")
    return json.loads(lines[0])


def run():
    if platform.system() != "Linux":
        raise RuntimeError("Linux-only session preflight")
    with tempfile.TemporaryDirectory(prefix="property-envelope-") as directory:
        root = Path(directory)
        data, ipc = root/"data", root/"ipc"
        data.mkdir()
        ipc.mkdir()
        env = os.environ.copy()
        env["TMPDIR"] = str(ipc)
        env["TEMP"] = str(ipc)
        env["TMP"] = str(ipc)
        samples = []
        discarded = 0
        # The log spool is outside the measured data directory; no pipe
        # backpressure and no child query/key content in the outer marker.
        with tempfile.TemporaryFile() as output:
            start = time.monotonic_ns()
            child = subprocess.Popen(
                [sys.executable, "-m", "scripts.private_property_isolated_generation_resource",
                 "--rows", "200", "--overlap-preflight", "--envelope-root", str(data)],
                env=env, start_new_session=True, stdout=output, stderr=output)
            try:
                while child.poll() is None:
                    if time.monotonic_ns()-start > MAX_SECONDS*10**9:
                        raise IncompleteSampling("preflight deadline exceeded")
                    if len(samples) >= MAX_OBSERVATIONS:
                        raise IncompleteSampling("session observation bound exceeded")
                    try:
                        samples.append(sample(child.pid, data))
                    except (ChangedMembership, TransientTreeMutation):
                        discarded += 1
                        if discarded > MAX_DISCARDED:
                            raise IncompleteSampling("discarded observation bound exceeded")
                    time.sleep(0.01)
                end = time.monotonic_ns()
                output.seek(0)
                log = output.read().decode("utf-8", errors="replace")
                if child.returncode != 0:
                    print(log, flush=True)
                    raise AssertionError("isolated lifecycle child failed")
                report = marker(log, "ISOLATED_GENERATION")
                complete = marker(log, "ISOLATED_GENERATION_COMPLETE")
                if (complete["rows"] != 200 or not complete["workspace_cleaned"]
                        or not complete["distinct"] or complete["old_denials"] != 4
                        or report["serving"]["new_reference_matches"] != 1
                        or not report["serving"]["old_original_retained"]
                        or list(data.iterdir())):
                    raise AssertionError("child correctness or cleanup failure")
                envelope = validate(samples, report["owned_roles"], start, end, discarded)
                result = workload(report)
                # A resource tracker may finish immediately after parent exit.
                # Require the dedicated session to empty, with a bounded wait.
                cleanup_deadline = time.monotonic()+2
                while session_members(child.pid):
                    if time.monotonic() >= cleanup_deadline:
                        raise IncompleteSampling("owned session did not empty")
                    time.sleep(0.01)
                if list(ipc.iterdir()):
                    raise AssertionError("IPC artifacts remain")
            finally:
                # The child created this private process group/session. On
                # failure terminate it while the child is still alive or its
                # session has known surviving members; never target the host.
                if child.poll() is None or session_members(child.pid):
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                child.wait(timeout=5)
    if root.exists():
        raise AssertionError("outer workspace not removed")
    summary = dict(rows=200, session=envelope, workload=result,
                   cleanup_verified=True, verdict="synthetic_preflight_only")
    print("PROPERTY_ENVELOPE_PREFLIGHT " + json.dumps(summary, sort_keys=True), flush=True)
    return summary


if __name__ == "__main__":
    run()
