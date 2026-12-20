"""Experimental full/sparse parity for synthetic property transport only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import time

from scripts import ci_customer_ui_checkout as shared

WORKFLOW = ".github/workflows/private-property-synthetic-transport.yml"
WORKFLOW_SHA256 = "c0c51b6df59842f616a5417f1d98e0f150784d4a7840d74f79c1cf8c092292fa"
PROMOTED_WORKFLOW_SHA256 = "854fc44367e48884529dbeb37a5f2e93df9e7fb5ec947dd15299953fcfffa87d"
FALLBACK_WORKFLOW_SHA256 = "562ceff5f148e90b1b34dd84b481f9b3bef33919f4bff866dcc87c6f817de5cd"
COMMANDS = (
    "python -m unittest discover -s tests -p 'test_private_property_synthetic_transport.py' -v",
    "python -m unittest discover -s tests -p 'test_private_property_transport_store_integration.py' -v",
)
EXPECTED_COUNTS = (18, 35)


def workflow_digest(root):
    digest = hashlib.sha256((root / WORKFLOW).read_bytes()).hexdigest()
    if digest not in (WORKFLOW_SHA256, PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256):
        raise ValueError("ordinary workflow changed; review and rebind experiment")
    return digest


def commands(root):
    workflow_digest(root)
    raw = (root / WORKFLOW).read_bytes()
    if tuple(re.findall(r"^      - run: (.+)$", raw.decode("utf-8"), re.M)) != COMMANDS:
        raise ValueError("unexpected ordinary test sequence")
    return list(COMMANDS)


def negative_control(root):
    source = root / "scripts/private_property_synthetic_transport.py"
    original = source.read_bytes()
    moved = source.with_suffix(".py.ci-negative")
    if not original or moved.exists():
        raise ValueError("invalid negative-control source")
    source.rename(moved)
    try:
        proc = subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", COMMANDS[0]],
            cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=60, check=False,
        )
        if (proc.returncode == 0 or
                "ModuleNotFoundError: No module named 'scripts.private_property_synthetic_transport'" not in proc.stdout):
            raise ValueError("missing actual transport module did not fail as expected")
    finally:
        moved.rename(source)
    if source.read_bytes() != original:
        raise ValueError("negative-control restoration mismatch")
    return True


def run(root, mode, revision, trial, checkout_seconds):
    shared.checkout_measurement(checkout_seconds)
    tracked = shared.verify_checkout(root, mode, revision)
    steps = []
    for command, count in zip(commands(root), EXPECTED_COUNTS, strict=True):
        start = time.monotonic()
        results = shared.execute(command, root)
        if len(results) != count:
            raise ValueError("unexpected reported test count; review experiment")
        steps.append({"command": command, "results": results, "seconds": time.monotonic() - start})
    proof = negative_control(root)
    if shared.verify_checkout(root, mode, revision) != tracked:
        raise ValueError("checkout changed during tests")
    return {
        "mode": mode, "revision": revision, "workflow_sha256": workflow_digest(root),
        "trial": trial, "checkout_seconds": checkout_seconds,
        "runtime": {"python": platform.python_version(), "system": platform.system(),
                    "machine": platform.machine(), "image_os": os.environ.get("ImageOS", ""),
                    "image_version": os.environ.get("ImageVersion", "")},
        "checkout": tracked, "steps": steps, "negative_control": proof,
    }


def compare(reports, root, revision):
    expected = commands(root)
    for report in reports.values():
        if tuple(len(step["results"]) for step in report["steps"]) != EXPECTED_COUNTS:
            raise ValueError("unexpected reported test count")
    return shared.compare_trials(reports, expected, revision, workflow_digest(root))


def read_reports(root):
    expected = {f"property-checkout-{mode}-{trial}": (trial, mode)
                for mode in ("full", "sparse") for trial in (1, 2)}
    entries = {p.name: p for p in root.iterdir()}
    if set(entries) != set(expected):
        raise ValueError("incorrect report artifact set")
    reports = {}
    for name, key in expected.items():
        path = entries[name]
        if not path.is_dir() or {p.name for p in path.iterdir()} != {"report.json"}:
            raise ValueError("incorrect report artifact contents")
        reports[key] = json.loads((path / "report.json").read_text())
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    worker = sub.add_parser("run")
    worker.add_argument("--mode", choices=("full", "sparse"), required=True)
    worker.add_argument("--trial", type=int, choices=(1, 2), required=True)
    worker.add_argument("--checkout-seconds", type=float, required=True)
    comp = sub.add_parser("compare")
    comp.add_argument("--reports-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    result = (run(root, args.mode, args.revision, args.trial, args.checkout_seconds)
              if args.action == "run" else compare(read_reports(args.reports_dir), root, args.revision))
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if args.action == "compare":
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
