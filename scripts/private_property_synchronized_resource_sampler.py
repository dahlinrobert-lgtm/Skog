"""Bounded Linux-only cross-process RSS and allocated-file sampler.

Every accepted sample contains both live PIDs, recorded sequentially within a
bounded clock window. Missing/invalid samples are never silently interpolated.
The sampled maximum is a lower bound, never a guaranteed continuous peak.
"""
import os
import stat
import time
from pathlib import Path

INTERVAL_SECONDS = 0.05
MAX_PAIR_SPAN_NS = 250_000_000
MAX_SAMPLE_GAP_NS = 500_000_000
MAX_SAMPLES = 36000
MAX_TREE_RESTARTS = 4
TREE_RESTART_PAUSE_SECONDS = 0.002


class IncompleteSampling(RuntimeError):
    """No defensible synchronized resource result."""


class TransientTreeMutation(IncompleteSampling):
    """A synthetic file disappeared while the whole-root walk was active."""


# Only fixed internal messages may cross the monitor boundary.
_FAILURE_REASONS = frozenset({
    "invalid process identifier", "missing or exited process identity",
    "unavailable process RSS", "missing or invalid RSS",
    "invalid synthetic root", "unsupported synthetic artifact",
    "incomplete filesystem walk", "filesystem entry vanished during walk",
    "distinct builder and serving identities required",
    "process exit or PID reuse", "process changed within sample",
    "non-atomic sample exceeds pair span", "invalid disk census",
    "invalid paired measurement", "insufficient sampling coverage",
    "malformed sample", "missing, reordered or delayed measurement",
    "missing or duplicate worker role", "shared or reused process identity",
    "sample bound exhausted",
})


def failure_reason(error):
    if isinstance(error, IncompleteSampling) and len(error.args) == 1:
        reason = error.args[0]
        if isinstance(reason, str) and reason in _FAILURE_REASONS:
            return reason
    return "unclassified monitor failure"


def proc_identity(pid):
    if type(pid) is not int or pid <= 1:
        raise IncompleteSampling("invalid process identifier")
    try:
        # /proc/PID/stat: comm is parenthesized and can contain whitespace.
        raw = Path(f"/proc/{pid}/stat").read_text()
        fields = raw[raw.rfind(")") + 2:].split()
        if len(fields) < 20:
            raise ValueError("short stat")
        start_ticks = int(fields[19])  # /proc/PID/stat field 22
        if start_ticks <= 0 or fields[0] in ("Z", "X", "x"):
            raise ValueError("exited process")
        return (pid, start_ticks)
    except (OSError, ValueError, IndexError) as error:
        raise IncompleteSampling("missing or exited process identity") from error


def proc_rss(pid):
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                pieces = line.split()
                if len(pieces) != 3 or pieces[2] != "kB":
                    break
                kib = int(pieces[1])
                if kib > 0:
                    return kib * 1024
                break
    except (OSError, ValueError) as error:
        raise IncompleteSampling("unavailable process RSS") from error
    raise IncompleteSampling("missing or invalid RSS")


def allocated_tree(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise IncompleteSampling("invalid synthetic root")
    allocated = 0
    count = 0
    def fail(error):
        raise error
    try:
        for folder, dirs, names in os.walk(root, followlinks=False, onerror=fail):
            for name in dirs + names:
                info = (Path(folder) / name).lstat()
                if stat.S_ISDIR(info.st_mode):
                    continue
                if not stat.S_ISREG(info.st_mode) or not hasattr(info, "st_blocks"):
                    raise IncompleteSampling("unsupported synthetic artifact")
                allocated += info.st_blocks * 512
                count += 1
        return allocated, count
    except FileNotFoundError as error:
        raise TransientTreeMutation("filesystem entry vanished during walk") from error
    except OSError as error:
        raise IncompleteSampling("incomplete filesystem walk") from error


def paired_sample(root, identities, *, clock=time.monotonic_ns,
                  identity_reader=proc_identity, rss_reader=proc_rss,
                  tree_reader=allocated_tree, pause=time.sleep):
    if len(identities) != 2 or identities[0] == identities[1]:
        raise IncompleteSampling("distinct builder and serving identities required")
    start = clock()
    for identity in identities:
        if identity_reader(identity[0]) != identity:
            raise IncompleteSampling("process exit or PID reuse")
    builder_rss = rss_reader(identities[0][0])
    serving_rss = rss_reader(identities[1][0])
    if any(type(n) is not int or n <= 0 for n in (builder_rss, serving_rss)):
        raise IncompleteSampling("invalid paired measurement")
    # Discard every incomplete census. A very short bounded pause lets
    # a concurrent rename/removal finish before a fresh whole-root walk.
    # Never extend the original pair deadline or accept partial data.
    tree_restarts = 0
    while True:
        try:
            disk, files = tree_reader(root)
            break
        except TransientTreeMutation:
            if tree_restarts >= MAX_TREE_RESTARTS:
                raise
            if clock() - start > MAX_PAIR_SPAN_NS:
                raise IncompleteSampling("non-atomic sample exceeds pair span")
            tree_restarts += 1
            pause(TREE_RESTART_PAUSE_SECONDS)
            if clock() - start > MAX_PAIR_SPAN_NS:
                raise IncompleteSampling("non-atomic sample exceeds pair span")
    for identity in identities:
        if identity_reader(identity[0]) != identity:
            raise IncompleteSampling("process changed within sample")
    end = clock()
    if (type(start) is not int or type(end) is not int or
            end < start or end - start > MAX_PAIR_SPAN_NS):
        raise IncompleteSampling("non-atomic sample exceeds pair span")
    if any(type(n) is not int or n < 0 for n in (disk, files)):
        raise IncompleteSampling("invalid disk census")
    return dict(timestamp_ns=end, pair_span_ns=end-start,
                builder_rss_bytes=builder_rss,
                serving_rss_bytes=serving_rss,
                combined_rss_bytes=builder_rss+serving_rss,
                allocated_file_bytes=disk, file_count=files, tree_restarts=tree_restarts)


def validate_samples(samples, *, expected_identities, min_samples=2):
    if (len(samples) < min_samples or len(samples) > MAX_SAMPLES or
            len(expected_identities) != 2 or
            expected_identities[0] == expected_identities[1]):
        raise IncompleteSampling("insufficient sampling coverage")
    previous = None
    for sample in samples:
        required = ("timestamp_ns", "pair_span_ns", "builder_rss_bytes",
                    "serving_rss_bytes", "combined_rss_bytes",
                    "allocated_file_bytes", "file_count", "tree_restarts")
        if not isinstance(sample, dict) or any(
                type(sample.get(k)) is not int or sample[k] < 0 for k in required):
            raise IncompleteSampling("malformed sample")
        if (sample["builder_rss_bytes"] <= 0 or sample["serving_rss_bytes"] <= 0
                or sample["combined_rss_bytes"] !=
                sample["builder_rss_bytes"] + sample["serving_rss_bytes"]
                or sample["pair_span_ns"] > MAX_PAIR_SPAN_NS
                or sample["tree_restarts"] > MAX_TREE_RESTARTS):
            raise IncompleteSampling("invalid paired measurement")
        if previous is not None and not 0 < sample["timestamp_ns"]-previous <= MAX_SAMPLE_GAP_NS:
            raise IncompleteSampling("missing, reordered or delayed measurement")
        previous = sample["timestamp_ns"]
    return dict(verdict="bounded_sampled_lower_bound_only",
                process_identities=[list(v) for v in expected_identities],
                sample_count=len(samples),
                whole_tree_restarts=sum(s["tree_restarts"] for s in samples),
                max_observed_combined_rss_bytes=max(s["combined_rss_bytes"] for s in samples),
                max_observed_allocated_file_bytes=max(s["allocated_file_bytes"] for s in samples),
                max_pair_span_ns=max(s["pair_span_ns"] for s in samples),
                max_inter_sample_gap_ns=max(
                    (b["timestamp_ns"]-a["timestamp_ns"]
                     for a,b in zip(samples,samples[1:])), default=0),
                coverage="strictly_bounded_valid_samples_not_continuous_peak",
                cgroup_scope="not_attributed_to_trial")


def monitor(root, pid_queue, stop_event, output, startup, *, interval=INTERVAL_SECONDS):
    """Runs in its own process. Invalid observations produce no resource verdict."""
    samples = []
    announced = False
    try:
        registrations = (pid_queue.get(timeout=900), pid_queue.get(timeout=900))
        if {registration[0] for registration in registrations} != {"builder", "serving"}:
            raise IncompleteSampling("missing or duplicate worker role")
        identity_by_role = {role: tuple(identity) for role, identity in registrations}
        identities = (identity_by_role["builder"], identity_by_role["serving"])
        if identities[0] == identities[1]:
            raise IncompleteSampling("shared or reused process identity")
        # Waiting for distinct process announcements is not coverage of their
        # entire startup; explicitly retain this limitation in the report.
        # Builder awaits the first valid measurement before mutating files.
        # The coordinator stops us only after both task reports; the pool
        # keeps the two worker processes alive until the final observation.
        samples.append(paired_sample(root, identities))
        startup.put(dict(ok=True))
        announced = True
        while True:
            stopping = stop_event.wait(interval)
            if len(samples) >= MAX_SAMPLES:
                raise IncompleteSampling("sample bound exhausted")
            samples.append(paired_sample(root, identities))
            if stopping:
                break
        output.put(dict(ok=True, result=validate_samples(
            samples, expected_identities=identities)))
    except BaseException as error:
        reason = failure_reason(error)
        if not announced:
            startup.put(dict(ok=False, reason=reason))
        output.put(dict(ok=False, reason=reason))

