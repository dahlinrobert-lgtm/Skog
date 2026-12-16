"""Linux-only, generated-data resource checkpoints for the signed shared reader.

Build and each finite serving trial have fresh normal processes. Peaks are
cumulative process high-water marks; disk values are checkpoint observations,
not continuous peaks or Azure/container capacity estimates.
"""
import argparse
import json
import multiprocessing
import os
import platform
import shutil
import stat
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter

from scripts.private_property_shared_reader_comparison import (
    synthetic_fixture, trial, trial_plan,
)
from scripts.private_property_versioned_index import SyntheticIndexStore

SUPPORTED_ROWS = (200, 200000)
PHASES = ("start", "before_admission", "after_admission", "after_reads", "after_cleanup")


def plan(rows):
    if type(rows) is not int or rows not in SUPPORTED_ROWS:
        raise ValueError("supported resource sizes")
    return [(rep, count) for rep, count, mode in trial_plan(rows) if mode == "shared"]


def disk_tree(path):
    files = logical = allocated = 0
    known = True
    if path.is_symlink():
        raise ValueError("unexpected synthetic directory")
    if not path.exists():
        return dict(files=0, logical_bytes=0, allocated_file_bytes=0)
    if not path.is_dir():
        raise ValueError("unexpected synthetic directory")
    def raise_error(error):
        raise error
    for folder, dirs, names in os.walk(path, followlinks=False, onerror=raise_error):
        for name in dirs + names:
            info = (Path(folder) / name).lstat()
            if stat.S_ISDIR(info.st_mode):
                continue
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("unexpected synthetic artifact")
            files += 1
            logical += info.st_size
            if hasattr(info, "st_blocks"):
                allocated += info.st_blocks * 512
            else:
                known = False
    return dict(files=files, logical_bytes=logical,
                allocated_file_bytes=allocated if known else None)


def file_usage(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return dict(present=False, logical_bytes=0, allocated_file_bytes=0)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("unexpected synthetic file")
    return dict(present=True, logical_bytes=info.st_size,
                allocated_file_bytes=info.st_blocks*512 if hasattr(info, "st_blocks") else None)


def proc_memory():
    values = {}
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith(("VmRSS:", "VmHWM:")):
            key, value, unit = line.split()
            if unit != "kB":
                raise ValueError("unexpected memory units")
            values[key[:-1]] = int(value) * 1024
    if set(values) != {"VmRSS", "VmHWM"} or min(values.values()) <= 0:
        raise ValueError("missing process memory measurements")
    return values


def optional_text(path):
    try:
        return path.read_text().strip()
    except OSError:
        return None


def cgroup_scope():
    lines = optional_text(Path("/proc/self/cgroup"))
    if lines is None:
        return None
    for line in lines.splitlines():
        if line.startswith("0::"):
            relative = Path(line[3:].lstrip("/"))
            if ".." in relative.parts:
                return None
            folder = Path("/sys/fs/cgroup") / relative
            if folder.is_dir():
                return folder
    return None


def environment(root):
    cg = cgroup_scope()
    return dict(system=platform.system(), python=platform.python_version(),
                logical_cpus=os.cpu_count(),
                filesystem_device=root.stat().st_dev,
                filesystem_fragment_bytes=os.statvfs(root).f_frsize,
                affinity_cpus=len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
                cgroup_v2_memory_max=optional_text(cg/"memory.max") if cg else None,
                cgroup_v2_cpu_max=optional_text(cg/"cpu.max") if cg else None,
                cgroup_scope="not_attributed_to_trial")


def checkpoint(phase, start, root, source, custody, work):
    import resource
    mem = proc_memory()
    cpu = resource.getrusage(resource.RUSAGE_SELF)
    cg = cgroup_scope()
    return dict(phase=phase, elapsed_ms=round((perf_counter()-start)*1000, 3),
                current_rss_bytes=mem["VmRSS"], cumulative_hwm_bytes=mem["VmHWM"],
                cumulative_user_cpu_ms=round(cpu.ru_utime*1000, 3),
                cumulative_system_cpu_ms=round(cpu.ru_stime*1000, 3),
                cgroup_v2_memory_current_observed=optional_text(cg/"memory.current") if cg else None,
                free_filesystem_bytes=shutil.disk_usage(root).free,
                source=disk_tree(source), custody=disk_tree(custody),
                workspace=disk_tree(work), total=disk_tree(root))


def build(rows, root):
    root = Path(root)
    work = root / "build-temp"
    source = root / "index"
    custody = root / "unused-custody"
    work.mkdir()
    original_tmp = tempfile.tempdir
    tempfile.tempdir = str(work)
    start = perf_counter()
    observations = [checkpoint("build_start", start, root, source, custody, work)]
    try:
        with synthetic_fixture(rows) as (_, store, pin, cases, expected):
            # Move only the generated index on the same filesystem; no extra copy.
            store.root.rename(source)
            observations.append(checkpoint("build_ready", start, root, source, custody, work))
        observations.append(checkpoint("build_cleanup", start, root, source, custody, work))
        if list(work.iterdir()):
            raise AssertionError("builder artifacts remain")
        work.rmdir()
    finally:
        tempfile.tempdir = original_tmp
    projection = source / "versions" / pin[4] / "experimental-selective.sqlite3"
    return dict(pin=pin, cases=cases, expected=expected,
                projection_bytes=projection.stat().st_size,
                environment=environment(root), checkpoints=observations)


def serve(root, work, built, count):
    root, work = Path(root), Path(work)
    source = root / "index"
    custody = work / "custody"
    custody.mkdir()
    original_tmp = tempfile.tempdir
    tempfile.tempdir = str(custody)
    start = perf_counter()
    observations = []
    def observe(phase):
        # The ledger workspace includes custody; its subtotal must not be added again.
        observations.append(checkpoint(phase, start, root, source, custody, work) |
                            {"ledger": file_usage(work/"ledger.sqlite3"),
                             "ledger_journal": file_usage(work/"ledger.sqlite3-journal")})
    try:
        observe("start")
        report = trial(SyntheticIndexStore(source), built["pin"], built["cases"],
                       built["expected"], count, "shared", work/"ledger.sqlite3",
                       observe=observe)
        if tuple(r["phase"] for r in observations) != PHASES:
            raise AssertionError("resource checkpoint coverage")
        admitted = observations[2]["custody"]
        expected_bytes = built["projection_bytes"] * count
        if admitted["files"] != count or admitted["logical_bytes"] != expected_bytes:
            raise AssertionError("private snapshot resource census")
        if not report["denied"] and observations[3]["custody"] != admitted:
            raise AssertionError("unexpected custody change")
        if list(custody.iterdir()) or observations[-1]["custody"]["files"]:
            raise AssertionError("private custody cleanup")
        if any(r["source"] != observations[0]["source"] for r in observations):
            raise AssertionError("source resource census changed")
        custody.rmdir()
        return dict(**report, environment=environment(root), checkpoints=observations)
    finally:
        tempfile.tempdir = original_tmp


def fresh(function, *args):
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(function, *args).result()


def run(rows):
    schedule = plan(rows)
    if platform.system() != "Linux":
        raise RuntimeError("Linux resource diagnostic only")
    reports = []
    with tempfile.TemporaryDirectory(prefix="synthetic-shared-resource-") as directory:
        root = Path(directory)
        built = fresh(build, rows, root)
        print("SHARED_RESOURCE_BUILD " + json.dumps(
            {k:v for k,v in built.items() if k not in ("pin", "cases", "expected")} |
            {"rows": rows}, sort_keys=True), flush=True)
        for rep, count in schedule:
            with tempfile.TemporaryDirectory(dir=root, prefix="trial-") as work:
                report = fresh(serve, root, work, built, count)
            if Path(work).exists():
                raise AssertionError("trial workspace cleanup")
            report.update(rows=rows, repeat=rep, workspace_cleaned=True)
            print("SHARED_RESOURCE " + json.dumps(report, sort_keys=True), flush=True)
            reports.append(report)
    if root.exists():
        raise AssertionError("fixture cleanup")
    summary = dict(rows=rows, trials=len(reports), cleanup_verified=True,
                   projection_bytes=built["projection_bytes"],
                   **{k:sum(r[k] for r in reports) for k in
                      ("scheduled", "matched", "denied", "unattempted")},
                   verdict="inconclusive_denial" if any(r["denied"] for r in reports)
                   else "diagnostic_only")
    print("SHARED_RESOURCE_COMPLETE " + json.dumps(summary, sort_keys=True), flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", required=True, type=int, choices=SUPPORTED_ROWS)
    run(parser.parse_args().rows)
