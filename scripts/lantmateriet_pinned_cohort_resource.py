"""Linux-only synthetic parallel read rehearsal, not a production scheduler.

Reuse the trusted response/read gates, fixed receipt and direct-child cleanup
from the prior supervisor, plus the existing /proc RSS identity readers.
RSS sums count shared pages more than once and samples miss transient peaks.
Observe only the synchronized all-ready to release window, not startup/exit.
"""
from __future__ import annotations

import hashlib
import multiprocessing as mp
import os
import sys
import time
from dataclasses import dataclass

from scripts.lantmateriet_pinned_read_budget import (
    Chunk, Head, MAX_CHUNK, Policy, ReadBudget, VerificationReceipt, verify_package,
)
from scripts.lantmateriet_pinned_response_guard import EnvelopePolicy, ResponseGuard
from scripts.lantmateriet_pinned_worker_supervisor import Phase, _Body, _PACKET, _pack, _reap
from scripts.private_property_synchronized_resource_sampler import (
    IncompleteSampling, MAX_PAIR_SPAN_NS, MAX_SAMPLE_GAP_NS, proc_identity, proc_rss,
)

SIZE = 74_293_248
RANGES = (SIZE + MAX_CHUNK - 1) // MAX_CHUNK
READY = 6
MAX_SAMPLES = 512
INTERVAL = 0.02


@dataclass(frozen=True)
class Sample:
    identities: tuple
    begin_ns: int
    end_ns: int
    rss: tuple
    active: bool


@dataclass(frozen=True)
class ResourceResult:
    workers: int
    samples: int
    observed_combined_rss_bytes: int
    observed_parent_rss_bytes: int
    observed_worker_rss_bytes: tuple
    max_span_ns: int
    max_gap_ns: int


@dataclass(frozen=True)
class CohortResult:
    status: str
    measurements: ResourceResult | None
    outcomes: tuple
    exit_codes: tuple
    receipts: tuple


def _identities_valid(ids):
    return (len(ids) in (2, 3, 5) and
            all(type(i) is tuple and len(i) == 2 and
                all(type(v) is int and v > 0 for v in i) for i in ids) and
            len({i[0] for i in ids}) == len(ids))


def sample_cohort(ids, *, active, clock=time.monotonic_ns,
                  identity_reader=proc_identity, rss_reader=proc_rss):
    if not _identities_valid(ids) or type(active) is not bool:
        raise IncompleteSampling("invalid cohort")
    begin = clock()
    for pid, ticks in ids:
        if identity_reader(pid) != (pid, ticks):
            raise IncompleteSampling("process exit or PID reuse")
    rss = tuple(rss_reader(pid) for pid, _ in ids)
    for pid, ticks in ids:
        if identity_reader(pid) != (pid, ticks):
            raise IncompleteSampling("process exit or PID reuse")
    end = clock()
    if (type(begin) is not int or type(end) is not int or begin < 0
            or not 0 <= end - begin <= MAX_PAIR_SPAN_NS
            or any(type(v) is not int or v <= 0 for v in rss)):
        raise IncompleteSampling("invalid cohort observation")
    return Sample(ids, begin, end, rss, active)


def summarize(samples, ids):
    if not _identities_valid(ids) or not 3 <= len(samples) <= MAX_SAMPLES:
        raise IncompleteSampling("insufficient cohort observations")
    previous = None
    gaps = []
    for s in samples:
        if (type(s) is not Sample or s.identities != ids or len(s.rss) != len(ids)
                or any(type(v) is not int or v <= 0 for v in s.rss)
                or type(s.begin_ns) is not int or type(s.end_ns) is not int
                or s.begin_ns < 0 or not 0 <= s.end_ns-s.begin_ns <= MAX_PAIR_SPAN_NS
                or type(s.active) is not bool):
            raise IncompleteSampling("invalid cohort observation")
        if previous is not None:
            gap = s.end_ns-previous.end_ns
            if s.begin_ns < previous.end_ns or not 0 < gap <= MAX_SAMPLE_GAP_NS:
                raise IncompleteSampling("missing, reordered or delayed measurement")
            gaps.append(gap)
        previous = s
    if not any(s.active for s in samples):
        raise IncompleteSampling("no observed active worker")
    return ResourceResult(len(ids)-1, len(samples), max(sum(s.rss) for s in samples),
                          max(s.rss[0] for s in samples),
                          tuple(max(s.rss[i] for s in samples) for i in range(1,len(ids))),
                          max(s.end_ns-s.begin_ns for s in samples), max(gaps))


def _payload(slot, offset, length):
    return bytes([(slot*37 + offset//MAX_CHUNK) % 251]) * length


def _expected(slot):
    digest = hashlib.sha256()
    for offset in range(0, SIZE, MAX_CHUNK):
        digest.update(_payload(slot, offset, min(MAX_CHUNK, SIZE-offset)))
    return VerificationReceipt(digest.hexdigest(), SIZE, f'"cohort-{slot}"',
                               1+RANGES, SIZE, MAX_CHUNK)


class _Source:
    def __init__(self, budget, guard, slot, block, phase):
        self.b, self.g, self.slot, self.block, self.phase = budget, guard, slot, block, phase

    def head(self, name):
        self.g.before_dispatch("HEAD")
        self.b.reserve("HEAD", name)
        self.g.accept(200, [("ETag", self.b.expected_etag), ("Content-Length", str(SIZE))],
                      _Body(b"", "ok", self.phase))
        return Head(SIZE, self.b.expected_etag)

    def read_at(self, name, etag, offset, length):
        self.g.before_dispatch("GET", offset=offset, length=length)
        self.b.reserve("GET", name, etag=etag, offset=offset, length=length)
        data = _payload(self.slot, offset, length)
        # Controlled fixture pacing makes the workload observable, not a
        # throughput or real Azure latency benchmark.
        time.sleep(0.003)
        headers = [("ETag", etag), ("Content-Length", str(length)),
                   ("Content-Range", f"bytes {offset}-{offset+length-1}/{SIZE}")]
        return Chunk(self.g.accept(206, headers, _Body(data,
                     "block-read" if self.block else "ok", self.phase)), etag)


def _worker(slot, block, expected, phase, packet, start, release):
    try:
        budget = ReadBudget(name=f"deliveries/cohort-fixture/packages/{9760+slot}.zip",
                            expected_bytes=SIZE, expected_etag=expected.etag,
                            policy=Policy(RANGES+1, SIZE, MAX_CHUNK, 1))
        phase.value = READY
        while not start.value:
            time.sleep(0.005)
        phase.value = Phase.VERIFYING
        guard = ResponseGuard(budget, EnvelopePolicy(30_000_000_000, 8, 1024, SIZE))
        result = verify_package(_Source(budget, guard, slot, block, phase), budget,
                                expected_sha256=expected.sha256)
        packet[:] = _pack(result)
        phase.value = Phase.RESULT
        while not release.value:
            time.sleep(0.005)
    except Exception:
        os._exit(74)


def rehearse_cohort(workers, *, blocked=False, deadline_ms=8000):
    """Fixed 1/2/4 worker trial; blocked case uses slot zero, only with peers.

    Parent deadline includes spawn and startup; cleanup is separately bounded.
    Measurement ends before releasing successful children; no sample claims
    coverage of their exit, unmeasured helper processes or full lifecycle.
    """
    if (sys.platform != "linux" or type(workers) is not int or workers not in (1,2,4)
            or type(blocked) is not bool or blocked and workers == 1
            or type(deadline_ms) is not int or not 2000 <= deadline_ms <= 10000):
        raise ValueError("invalid cohort fixture")
    # Independent parent pins, precomputed outside the measurement window.
    expected = tuple(_expected(i) for i in range(workers))
    return _run_cohort(expected, blocked, deadline_ms, _worker)


def _run_cohort(expected, blocked, deadline_ms, worker, *, rss_limit=None):
    """Internal runner for fixed trusted fixture entry points only."""
    workers = len(expected)
    ctx = mp.get_context("spawn")
    start, release = ctx.RawValue("B", 0), ctx.RawValue("B", 0)
    phases = [ctx.RawValue("B", Phase.STARTING) for _ in expected]
    packets = [ctx.RawArray("B", _PACKET.size) for _ in expected]
    processes = [ctx.Process(target=worker, args=(i, blocked and i == 0,
                 expected[i], phases[i], packets[i], start, release), daemon=True)
                 for i in range(workers)]
    deadline = time.monotonic_ns() + deadline_ms * 1_000_000
    samples, measurement = [], None
    outcomes = ["REJECTED"]*workers
    codes, receipts = [None]*workers, [None]*workers
    status = "REJECTED"
    try:
        for p in processes:
            if time.monotonic_ns() >= deadline:
                raise IncompleteSampling("startup deadline")
            p.start()
        while any(p.value != READY for p in phases):
            if time.monotonic_ns() >= deadline or any(p.exitcode is not None for p in processes):
                raise IncompleteSampling("incomplete startup")
            time.sleep(0.005)
        ids = tuple(proc_identity(pid) for pid in (os.getpid(), *(p.pid for p in processes)))
        samples.append(sample_cohort(ids, active=False))
        if rss_limit is not None and sum(samples[-1].rss) > rss_limit:
            raise IncompleteSampling("sampled RSS budget exceeded")
        start.value = 1
        wanted = tuple(Phase.BLOCKED_READ if blocked and i == 0 else Phase.RESULT
                       for i in range(workers))
        while True:
            if time.monotonic_ns() >= deadline or len(samples) >= MAX_SAMPLES:
                raise IncompleteSampling("cohort deadline or sample cap")
            before = tuple(p.value for p in phases)
            point = sample_cohort(ids, active=False)
            after = tuple(p.value for p in phases)
            # At least one real observed active/read-blocked worker persisted
            # in that phase across the observation. No inferred interpolation.
            active = any(a == b and a in (Phase.VERIFYING, Phase.BLOCKED_READ)
                         for a,b in zip(before,after))
            samples.append(Sample(point.identities, point.begin_ns, point.end_ns, point.rss, active))
            if rss_limit is not None and sum(point.rss) > rss_limit:
                raise IncompleteSampling("sampled RSS budget exceeded")
            if after == wanted and len(samples) >= 3:
                break
            time.sleep(INTERVAL)
        if rss_limit is not None:
            # In full-byte mode, require a distinct sample with the successful
            # immutable results still retained in the waiting children.
            if time.monotonic_ns() >= deadline or len(samples) >= MAX_SAMPLES:
                raise IncompleteSampling("full-byte retention sample deadline")
            point = sample_cohort(ids, active=False)
            if tuple(p.value for p in phases) != wanted or sum(point.rss) > rss_limit:
                raise IncompleteSampling("retained result sample invalid or over budget")
            samples.append(point)
        measurement = summarize(samples, ids)
        release.value = 1
        pending = set(range(workers))
        while pending and time.monotonic_ns() < deadline:
            for i in tuple(pending):
                p = processes[i]
                if p.exitcode is None:
                    continue
                p.join(0)
                pending.remove(i)
                if (time.monotonic_ns() < deadline and p.exitcode == 0
                        and phases[i].value == Phase.RESULT
                        and bytes(packets[i]) == _pack(expected[i])):
                    outcomes[i], receipts[i] = "VERIFIED", expected[i]
            if pending:
                time.sleep(0.005)
        for i in pending:
            outcomes[i] = "DEADLINE"
        status = "OBSERVED" if all(o == ("DEADLINE" if blocked and i == 0 else "VERIFIED")
                                   for i,o in enumerate(outcomes)) else "REJECTED"
    except (IncompleteSampling, OSError, RuntimeError):
        measurement = None
    finally:
        for i,p in enumerate(processes):
            if p.pid is not None:
                try:
                    reaped = _reap(p)
                except (OSError, ValueError):
                    reaped = False
                if not reaped:
                    status = "CLEANUP_UNCONFIRMED"
                    continue
                codes[i] = p.exitcode
            p.close()
    if status == "OBSERVED" and blocked and codes[0] not in (-15, -9):
        status = "REJECTED"
    if status != "OBSERVED":
        measurement, receipts = None, [None]*workers
    return CohortResult(status, measurement, tuple(outcomes), tuple(codes), tuple(receipts))
