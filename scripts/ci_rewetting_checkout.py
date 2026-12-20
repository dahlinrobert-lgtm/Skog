"""Experimental, offline-only checkout qualification for the rewetting suite."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import subprocess
import os

from scripts import ci_customer_ui_checkout as shared

WORKFLOW = ".github/workflows/rewetting-publication-contract.yml"
WORKFLOW_SHA256 = "77ea92661d75047dab33c11778df4c6c25988aa57652b1d7f71ba840ec5e708c"
PROMOTED_WORKFLOW_SHA256 = "183ef64abe32b0d289fa06938bb82b28cae9669e844c2af8589c5245272c9cab"
FALLBACK_WORKFLOW_SHA256 = "a3c8cc3e1e9537755e10d9442afa53f4337bbccbba8c3206d89c7750b0b02e54"
COMMAND = "python -m unittest discover -s tests -p 'test_rewetting_*.py' -v"
IDENTITY_SHA256 = "59ff94a9832c90d505969a007c9bfe19acaeec34e7ec2d2b3e03472af14e769c"
COUNT = 628
MAX_LOG = 4 * 1024 * 1024
EVENT = re.compile(r"(test\w+ \(test_rewetting_\w+\.[^()\r\n]+\)) \.\.\. (.*)")
ARGPARSE_ID = ("test_input_requires_reviewer_date "
               "(test_rewetting_pilot_custody_retail_primary_candidate.PrimaryCandidateTests."
               "test_input_requires_reviewer_date)")
ARGPARSE = ("usage: primary [-h] (--plan | --input INPUT) [--reviewer REVIEWER]",
            "               [--as-of AS_OF]",
            "primary: error: --reviewer and --as-of are required with --input")
NEGATIVE_PATH = ".github/workflows/rewetting-pilot-live-once.yml"


def require(condition, error):
    if not condition:
        raise ValueError(error)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def identity_digest(ids):
    return digest(json.dumps(ids, separators=(",", ":")).encode())


def parse(log, expected=COUNT, expected_digest=IDENTITY_SHA256):
    require(isinstance(log, str) and len(log.encode()) <= MAX_LOG, "log bound")
    lines = log.splitlines()
    ids = []
    i = 0
    while i < len(lines) and lines[i] != "-" * 70:
        if not lines[i]:
            i += 1
            continue
        match = EVENT.fullmatch(lines[i])
        require(match is not None, "unexpected unittest output")
        identity, suffix = match.groups()
        if suffix != "ok":
            require(identity == ARGPARSE_ID and suffix == ARGPARSE[0] and
                    lines[i+1:i+4] == [*ARGPARSE[1:], "ok"],
                    "non-pass or malformed interleaved argparse diagnostic")
            i += 3
        ids.append(identity)
        i += 1
    require(i < len(lines) and lines[i] == "-" * 70, "missing separator")
    tail = [x for x in lines[i+1:] if x]
    require(len(tail) == 2 and
            re.fullmatch(rf"Ran {expected} tests? in [0-9.]+s", tail[0]) and
            tail[1] == "OK", "wrong terminal")
    require(len(ids) == expected and len(set(ids)) == expected, "identity count")
    require(identity_digest(ids) == expected_digest, "ordered identity digest mismatch")
    return ids


def workflow_digest(root):
    value = digest((root / WORKFLOW).read_bytes())
    require(value in (WORKFLOW_SHA256, PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256),
            "ordinary workflow changed; review and rebind")
    return value


def verify_workflow(root):
    bound = workflow_digest(root)
    commands = [x.strip()[5:] for x in (root / WORKFLOW).read_text().splitlines()
                if x.strip().startswith("run: ")]
    if bound in (PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256):
        require(commands[:1] == ["|"], "missing checkout guard")
        commands = commands[1:]
    require(commands == [COMMAND], "command mismatch")


def clean(root):
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root, check=True)


def runtime():
    require(platform.python_version().startswith("3.12.") and platform.system() == "Linux",
            "wrong platform")
    return {"python": platform.python_version(), "system": platform.system(),
            "machine": platform.machine(), "image_os": os.environ.get("ImageOS", ""),
            "image_version": os.environ.get("ImageVersion", ""),
            "git": subprocess.check_output(["git", "--version"], text=True).strip(),
            "openssl": subprocess.check_output(["openssl", "version"], text=True).strip()}


def negative_control(root):
    path = root / NEGATIVE_PATH
    raw = path.read_bytes()
    moved = path.with_suffix(".yml.ci-negative")
    require(not moved.exists(), "negative fixture collision")
    path.rename(moved)
    try:
        p = subprocess.run(["python", "-m", "unittest", "discover", "-s", "tests", "-p",
                            "test_rewetting_pilot_activation_candidate.py", "-v"],
                           cwd=root, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=60, check=False)
        require(p.returncode != 0 and "FileNotFoundError" in p.stdout and
                NEGATIVE_PATH in p.stdout, "missing actual workflow fixture not detected")
    finally:
        moved.rename(path)
    require(path.read_bytes() == raw, "fixture restore mismatch")
    return True


def worker(root, mode, trial, revision, seconds):
    shared.checkout_measurement(seconds)
    verify_workflow(root)
    clean(root)
    census = shared.verify_checkout(root, mode, revision)
    rt = runtime()
    p = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", COMMAND],
                       cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=180, check=False)
    require(len(p.stdout.encode()) <= MAX_LOG, "log bound")
    print(p.stdout, flush=True)
    require(p.returncode == 0, "ordinary command failed")
    parse(p.stdout)
    negative = negative_control(root)
    clean(root)
    require(shared.verify_checkout(root, mode, revision) == census, "checkout changed")
    return {"mode": mode, "trial": trial, "revision": revision, "workflow_sha256": workflow_digest(root),
            "command": COMMAND, "checkout_seconds": seconds, "checkout": census,
            "runtime": rt, "negative_control": negative, "log": p.stdout}


def compare(reports, root, revision):
    verify_workflow(root)
    require(set(reports) == {(t,m) for t in (1,2) for m in ("full","sparse")}, "cohort set")
    ref = reports[(1,"full")]
    for (t,m), r in reports.items():
        require(r["mode"] == m and type(r["trial"]) is int and r["trial"] == t and
                r["revision"] == revision and r["workflow_sha256"] == workflow_digest(root) and
                r["command"] == COMMAND and r["negative_control"] is True, "provenance")
        rt = r["runtime"]
        require(rt == ref["runtime"] and re.fullmatch(r"3\.12\.\d+",rt["python"]) and
                rt["system"] == "Linux" and rt["machine"] == "x86_64" and
                rt["image_os"] and rt["image_version"] and rt["git"] and rt["openssl"], "runtime")
        shared.checkout_measurement(r["checkout_seconds"])
        require(r["checkout"] == reports[(1,m)]["checkout"], "cross-trial census")
        parse(r["log"])
    pairs = []
    for t in (1,2):
        f,s = reports[(t,"full")],reports[(t,"sparse")]
        a,b = f["checkout"],s["checkout"]
        require(set(a) == set(b) == {"tracked","materialized","bytes","data_tracked","data_materialized"}
                and all(type(v) is int and v >= 0 for c in (a,b) for v in c.values())
                and a["tracked"] == b["tracked"] and a["data_tracked"] == b["data_tracked"] > 0
                and a["materialized"] == a["tracked"] and a["data_materialized"] == a["data_tracked"]
                and b["data_materialized"] == 0 and b["materialized"] == b["tracked"]-b["data_tracked"]
                and 0 < b["bytes"] < a["bytes"], "census mismatch")
        pairs.append({"trial": t, "full_checkout_seconds": f["checkout_seconds"],
                      "sparse_checkout_seconds": s["checkout_seconds"], "full": a,"sparse": b})
    return {"revision": revision, "reported_passes": COUNT,"identity_sha256": IDENTITY_SHA256,
            "ordered_parity": True, "pairs": pairs, "runtime": ref["runtime"],
            "sparse_faster_in_both": all(p["sparse_checkout_seconds"] < p["full_checkout_seconds"]
                                         for p in pairs)}


def read_reports(folder):
    expected = {f"rewetting-checkout-{m}-{t}":(t,m) for t in (1,2) for m in ("full","sparse")}
    require({p.name for p in folder.iterdir()} == set(expected), "artifact set")
    result = {}
    for name,key in expected.items():
        d = folder/name
        require(d.is_dir() and {p.name for p in d.iterdir()} == {"report.json"}, "artifact entry")
        p = d/"report.json"
        require(p.is_file() and p.stat().st_size <= 8*1024*1024, "artifact bound")
        result[key] = json.loads(p.read_text())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    sub = parser.add_subparsers(dest="action",required=True)
    w = sub.add_parser("run")
    w.add_argument("--mode",choices=("full","sparse"),required=True)
    w.add_argument("--trial",type=int,choices=(1,2),required=True)
    w.add_argument("--checkout-seconds",type=float,required=True)
    c = sub.add_parser("compare")
    c.add_argument("--reports-dir",type=Path,required=True)
    arg = parser.parse_args()
    result = (worker(arg.root,arg.mode,arg.trial,arg.revision,arg.checkout_seconds)
              if arg.action == "run" else compare(read_reports(arg.reports_dir),arg.root,arg.revision))
    arg.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    if arg.action == "compare":
        print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
