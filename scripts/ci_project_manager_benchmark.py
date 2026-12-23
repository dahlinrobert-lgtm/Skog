"""Experimental offline Project Manager checkout qualification; no inventory calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess

from scripts import ci_customer_ui_checkout as shared
from scripts import ci_project_manager_checkout as baseline

WORKFLOW = ".github/workflows/project-manager.yml"
WORKFLOW_SHA256 = "84cbe75a0f2f278e1a37c5975b0a8eff473632332360368740a9f343d35b7e66"
PROMOTED_WORKFLOW_SHA256 = "0256bbc35f15c42680942996edd788177c41fc9c3b501d17b14dc77fc7280802"
FALLBACK_WORKFLOW_SHA256 = "27e7386e30fadf5652f7fcd4020d281703126010ea0aaf8510f93020a8bc9d11"
PINNED_WORKFLOW_SHA256 = "7957f2cedce4221bf636e0ff1058e85ff579405e84affa17ee5c294084301678"
PINNED_FALLBACK_WORKFLOW_SHA256 = "61718e89d2d7a12c8f454841499e302091408f310e36dbb1b5ab258dc7507301"
INVENTORY_PINNED_WORKFLOW_SHA256 = "cf26054913aa3e464535bc598a049600aff0df79f09963ae26b1549a29300a67"
INVENTORY_PINNED_FALLBACK_WORKFLOW_SHA256 = "09bedf88a1aed9dbfce892545b5cda052d1a06500c556a278e081ee659738993"
JS = ("node --check docs/project-manager/auth-config.js",
      "node --check docs/project-manager/app.js")
COMMANDS = JS + baseline.COMMANDS
NEGATIVE = "scripts/project_manager_ai_consultant.py"
MAX_LOG = 1024 * 1024
KEYS = {(t, m) for t in (1, 2) for m in ("full", "sparse")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_workflow(root):
    raw = (root / WORKFLOW).read_bytes()
    bound = hashlib.sha256(raw).hexdigest()
    require(bound in (WORKFLOW_SHA256, PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256,
                      PINNED_WORKFLOW_SHA256, PINNED_FALLBACK_WORKFLOW_SHA256,
                      INVENTORY_PINNED_WORKFLOW_SHA256, INVENTORY_PINNED_FALLBACK_WORKFLOW_SHA256),
            "ordinary workflow changed; review and rebind")
    tests = raw.decode().split("  inventory:", 1)[0]
    actual = tuple(line.strip() for line in tests.splitlines()
                   if line.strip().startswith(("node --check ", "python -m unittest ")))
    require(actual == COMMANDS, "original command mismatch")
    return bound


def clean(root):
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root, check=True)


def runtime():
    require(platform.system() == "Linux" and platform.python_version().startswith("3.12."),
            "wrong platform")
    return dict(python=platform.python_version(), system=platform.system(),
                machine=platform.machine(), image_os=os.environ.get("ImageOS", ""),
                image_version=os.environ.get("ImageVersion", ""),
                git=subprocess.check_output(["git", "--version"], text=True).strip(),
                node=subprocess.check_output(["node", "--version"], text=True).strip(),
                sqlite=__import__("sqlite3").sqlite_version)


def execute(root, command):
    p = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", command],
                       cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=90, check=False)
    require(len(p.stdout.encode()) <= MAX_LOG, "log bound")
    print(p.stdout, end="", flush=True)
    require(p.returncode == 0, "ordinary command failed: " + command)
    return dict(command=command, exit_code=p.returncode, log=p.stdout)


def verify_steps(steps):
    require(type(steps) is list and len(steps) == len(COMMANDS), "step count")
    for step, cmd in zip(steps, COMMANDS):
        require(type(step) is dict and set(step) == {"command", "exit_code", "log"}
                and step["command"] == cmd and type(step["exit_code"]) is int
                and step["exit_code"] == 0 and isinstance(step["log"], str)
                and len(step["log"].encode()) <= MAX_LOG, "step evidence")
    require(all(s["log"] == "" for s in steps[:len(JS)]), "unexpected JS syntax output")
    suites = []
    for step, count in zip(steps[len(JS):], baseline.COUNTS):
        suites.extend(baseline.parse_transcript(step["log"], (count,)))
    require(baseline.identity_digest(tuple(suites)) == baseline.BASELINE_SHA256,
            "exact ordered identities differ")
    return baseline.BASELINE_SHA256


def negative_control(root):
    path = root / NEGATIVE
    raw = path.read_bytes()
    moved = path.with_suffix(".py.ci-negative")
    require(not moved.exists(), "negative fixture collision")
    path.rename(moved)
    try:
        p = subprocess.run(["python", "-m", "unittest", "discover", "-s", "tests", "-p",
                            "test_project_manager_ai_consultant.py", "-v"],
                           cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=60, check=False)
        require(p.returncode != 0 and
                "ModuleNotFoundError: No module named 'project_manager_ai_consultant'" in p.stdout,
                "missing actual consultant script not detected")
    finally:
        moved.rename(path)
    require(path.read_bytes() == raw, "fixture restore mismatch")
    return True


def worker(root, mode, trial, revision, seconds):
    shared.checkout_measurement(seconds)
    bound = verify_workflow(root)
    clean(root)
    census = shared.verify_checkout(root, mode, revision)
    rt = runtime()
    steps = [execute(root, command) for command in COMMANDS]
    verify_steps(steps)
    negative = negative_control(root)
    clean(root)
    require(shared.verify_checkout(root, mode, revision) == census, "checkout changed")
    return dict(mode=mode, trial=trial, revision=revision, workflow_sha256=bound,
                checkout_seconds=seconds, checkout=census, runtime=rt,
                negative_control=negative, steps=steps)


def compare(reports, root, revision):
    bound = verify_workflow(root)
    require(set(reports) == KEYS, "cohort set")
    ref = reports[(1, "full")]
    for (t, m), r in reports.items():
        require(set(r) == {"mode", "trial", "revision", "workflow_sha256", "checkout_seconds",
                           "checkout", "runtime", "negative_control", "steps"}
                and r["mode"] == m and type(r["trial"]) is int and r["trial"] == t
                and r["revision"] == revision and r["workflow_sha256"] == bound
                and r["negative_control"] is True, "provenance")
        rt = r["runtime"]
        require(set(rt) == {"python", "system", "machine", "image_os", "image_version",
                            "git", "node", "sqlite"}
                and all(isinstance(v, str) and v for v in rt.values())
                and rt == ref["runtime"] and re.fullmatch(r"3\.12\.\d+", rt["python"])
                and rt["system"] == "Linux" and rt["machine"] == "x86_64"
                and re.fullmatch(r"v\d+\.\d+\.\d+", rt["node"]), "runtime")
        shared.checkout_measurement(r["checkout_seconds"])
        require(r["checkout"] == reports[(1, m)]["checkout"], "cross-trial census")
        verify_steps(r["steps"])
    pairs = []
    for t in (1, 2):
        f, s = reports[(t, "full")], reports[(t, "sparse")]
        a, b = f["checkout"], s["checkout"]
        require(set(a) == set(b) == {"tracked", "materialized", "bytes", "data_tracked", "data_materialized"}
                and all(type(v) is int and v >= 0 for c in (a, b) for v in c.values())
                and a["tracked"] == b["tracked"] and a["data_tracked"] == b["data_tracked"] > 0
                and a["materialized"] == a["tracked"] and a["data_materialized"] == a["data_tracked"]
                and b["data_materialized"] == 0 and b["materialized"] == b["tracked"]-b["data_tracked"]
                and 0 < b["bytes"] < a["bytes"], "census mismatch")
        pairs.append(dict(trial=t, full_checkout_seconds=f["checkout_seconds"],
                          sparse_checkout_seconds=s["checkout_seconds"], full=a, sparse=b))
    return dict(revision=revision, reported_passes=sum(baseline.COUNTS),
                identity_sha256=baseline.BASELINE_SHA256, ordered_parity=True,
                syntax_commands=list(JS), pairs=pairs, runtime=ref["runtime"],
                sparse_faster_in_both=all(p["sparse_checkout_seconds"] < p["full_checkout_seconds"]
                                          for p in pairs))


def read_reports(folder):
    expected = {f"project-manager-checkout-{m}-{t}": (t, m) for t, m in KEYS}
    require({p.name for p in folder.iterdir()} == set(expected), "artifact set")
    result = {}
    for name, key in expected.items():
        d = folder / name
        require(d.is_dir() and not d.is_symlink() and {p.name for p in d.iterdir()} == {"report.json"},
                "artifact entry")
        p = d / "report.json"
        require(p.is_file() and not p.is_symlink() and p.stat().st_size <= 8*MAX_LOG, "artifact bound")
        result[key] = json.loads(p.read_text())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action", required=True)
    w = sub.add_parser("run")
    w.add_argument("--mode", choices=("full", "sparse"), required=True)
    w.add_argument("--trial", type=int, choices=(1, 2), required=True)
    w.add_argument("--checkout-seconds", type=float, required=True)
    c = sub.add_parser("compare")
    c.add_argument("--reports-dir", type=Path, required=True)
    arg = parser.parse_args()
    result = (worker(arg.root, arg.mode, arg.trial, arg.revision, arg.checkout_seconds)
              if arg.action == "run" else compare(read_reports(arg.reports_dir), arg.root, arg.revision))
    arg.output.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    if arg.action == "compare":
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
