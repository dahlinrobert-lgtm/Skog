"""Finite generated-data ordinary signed writer + reader resource lifecycle.

Separate synthetic fixture build and fresh normal process for each serving
trial. Observed disk census is not a continuous peak, process VmHWM is not
container memory, and cgroup observations are not attributed to this trial.
"""
import argparse
import json
import platform
import tempfile
from pathlib import Path
from time import perf_counter

from scripts.private_property_shared_reader_resource import (
    checkpoint, environment, file_usage, fresh, build,
)
from scripts.private_property_shared_reader_writer_scale import (
    plan as writer_plan, trial as writer_trial,
)
from scripts.private_property_versioned_index import SyntheticIndexStore

SUPPORTED_ROWS = (200, 200000)
PHASES = ("start", "before_admission", "after_admission",
          "after_rotation_wave", "after_old_denied", "before_replacement_admission",
          "after_next_generation", "after_cleanup")


def plan(rows):
    if type(rows) is not int or rows not in SUPPORTED_ROWS:
        raise ValueError("supported synthetic writer lifecycle sizes")
    return writer_plan(rows)


def validate_custody(observations, count, projection_bytes):
    if tuple(row["phase"] for row in observations) != PHASES:
        raise AssertionError("incomplete normal writer lifecycle checkpoints")
    # Each admitted reader holds one private projection. A normally denied
    # reader closes its copy; the next generation uses the same source fixture.
    bounds = (0, 0, count, None, 0, 0, 1, 0)
    for row, expected in zip(observations, bounds):
        usage = row["custody"]
        copies = usage["files"]
        if (not 0 <= copies <= count or
                (expected is not None and copies != expected) or
                usage["logical_bytes"] != copies * projection_bytes):
            raise AssertionError("unexpected private projection census")


def serve(root, work, built, count):
    root, work = Path(root), Path(work)
    source = root / "index"
    ledger = work / "ledger.sqlite3"
    private = work / "custody"
    private.mkdir()
    original_tmp = tempfile.tempdir
    tempfile.tempdir = str(private)
    started = perf_counter()
    observations = []

    def observe(phase):
        observations.append(checkpoint(phase, started, root, source, private, work) |
                            {"ledger": file_usage(ledger),
                             "ledger_journal": file_usage(work / "ledger.sqlite3-journal")})
    try:
        observe("start")
        report = writer_trial(SyntheticIndexStore(source), built["pin"],
                              built["cases"], built["expected"], count, ledger,
                              observe=observe)
        validate_custody(observations, count, built["projection_bytes"])
        if observations[3]["custody"]["files"] != count - report["denied"]:
            raise AssertionError("ordinary denied-reader copy accounting")
        if list(private.iterdir()):
            raise AssertionError("private custody leaked after ordinary close")
        if any(c["source"] != observations[0]["source"] for c in observations):
            raise AssertionError("source index census mutated")
        if not (report["rotation_completed"] and
                report["post_commit_old_denied"] == count and
                report["next_generation_matched"] == len(built["cases"])):
            raise AssertionError("signed writer outcome incomplete")
        if not ledger.exists() or not observations[-1]["ledger"]["present"]:
            raise AssertionError("committed ledger missing after cleanup")
        private.rmdir()
        return dict(**report, environment=environment(root), checkpoints=observations)
    finally:
        tempfile.tempdir = original_tmp


def run(rows):
    schedule = plan(rows)
    if platform.system() != "Linux":
        raise RuntimeError("Linux resource diagnostic only")
    results = []
    with tempfile.TemporaryDirectory(prefix="synthetic-writer-resource-") as dirname:
        root = Path(dirname)
        built = fresh(build, rows, root)
        print("SHARED_WRITER_RESOURCE_BUILD " + json.dumps(
            {k: v for k, v in built.items() if k not in ("pin", "cases", "expected")} |
            {"rows": rows}, sort_keys=True), flush=True)
        for repeat, count in schedule:
            with tempfile.TemporaryDirectory(dir=root, prefix="trial-") as work:
                report = fresh(serve, root, work, built, count)
            if Path(work).exists():
                raise AssertionError("writer resource trial workspace remains")
            report.update(rows=rows, repeat=repeat, workspace_cleaned=True)
            print("SHARED_WRITER_RESOURCE " + json.dumps(report, sort_keys=True), flush=True)
            results.append(report)
    if root.exists():
        raise AssertionError("generated fixture remains after cleanup")
    summary = dict(rows=rows, trials=len(results), cleanup_verified=True,
                   projection_bytes=built["projection_bytes"],
                   completed_rotations=sum(bool(r["rotation_completed"]) for r in results),
                   **{key: sum(r[key] for r in results)
                      for key in ("scheduled", "pre_wave_matched", "matched", "denied",
                                  "unattempted", "post_commit_old_denied",
                                  "next_generation_matched")})
    if (summary["scheduled"] != summary["matched"] + summary["denied"] + summary["unattempted"] or
            summary["completed_rotations"] != len(schedule)):
        raise AssertionError("writer resource summary incomplete")
    summary["verdict"] = "finite_diagnostic_only"
    print("SHARED_WRITER_RESOURCE_COMPLETE " + json.dumps(summary, sort_keys=True), flush=True)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", required=True, type=int, choices=SUPPORTED_ROWS)
    run(parser.parse_args().rows)
