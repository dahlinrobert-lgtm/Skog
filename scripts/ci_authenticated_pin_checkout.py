"""Experimental checkout parity for the frozen authenticated-pin workflow only."""
import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import time

from scripts import ci_authenticated_pin_evidence as identity
from scripts import ci_customer_ui_checkout as shared

WORKFLOW = ".github/workflows/private-property-authenticated-pin.yml"
WORKFLOW_SHA256 = "73f237e43286d2c16c3bb3fb8e5ab99c5ce344f3ef2126b5e48762a244b274ca"
PROMOTED_WORKFLOW_SHA256 = "db7799f5cf79a314e083e61d4b707c1bc50ffe29baaff35cb18d6c320bb69e05"
FALLBACK_WORKFLOW_SHA256 = "8556516ace8f49c619f415fa873907101a8dd573bcd00bcb804ef75511d9c9cb"
LOCK = "requirements/private-property-crypto-linux-py312.txt"
VERSIONS = {"cryptography": "51.0.1", "cffi": "2.1.1", "pycparser": "3.12"}
LEVELS = (1, 2, 4, 8)
MAX_LOG = 8 * 1024 * 1024


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def workflow_digest(root):
    value = digest(root / WORKFLOW)
    if value not in (WORKFLOW_SHA256, PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256):
        raise ValueError("ordinary workflow changed; review and rebind")
    return value


def commands(root):
    path = root / WORKFLOW
    bound = workflow_digest(root)
    lines = path.read_text().splitlines()
    result = []
    for i, line in enumerate(lines):
        match = re.fullmatch(r"      (?:- run: |  run: )(.+)", line)
        if not match:
            continue
        command = match[1]
        if command == "|":
            block = []
            for item in lines[i+1:]:
                if not item.startswith("          "):
                    break
                block.append(item[10:])
            command = "\n".join(block)
        result.append(command)
    if bound in (PROMOTED_WORKFLOW_SHA256, FALLBACK_WORKFLOW_SHA256):
        require(result and result[0] == 'git diff --quiet HEAD --\npython -m scripts.ci_customer_ui_checkout --revision "$GITHUB_SHA" --output "$RUNNER_TEMP/pin-checkout-guard.json" verify-checkout --mode "$PIN_CHECKOUT_MODE"', "unexpected guard")
        result = result[1:]
    if len(result) != 13:
        raise ValueError("unexpected ordinary command sequence")
    return result


def require(value, message):
    if not value:
        raise ValueError(message)


def number(d, key):
    value = d[key]
    require(type(value) is int and value >= 0, "invalid count: " + key)
    return value


def int_list(d, key, size):
    values = d[key]
    require(isinstance(values, list) and len(values) == size and
            all(type(x) is int and x >= 0 for x in values), "invalid reader counts")
    return values


def records(log):
    require(isinstance(log, str) and len(log.encode()) <= MAX_LOG, "log too large")
    def invalid(_):
        raise ValueError("nonfinite JSON")
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate JSON field")
            result[k] = v
        return result
    for line in log.splitlines():
        p, sep, body = line.partition(" ")
        require(sep and body, "unexpected diagnostic line")
        d = json.loads(body, parse_constant=invalid, object_pairs_hook=pairs)
        require(isinstance(d, dict), "diagnostic not object")
        yield p, d


def finite(log, extended):
    prefix = "SHARED_EXTENDED" if extended else "SHARED_COMPARISON"
    modes = ("shared",) if extended else ("shared", "serialized")
    lookups = 32 if extended else 8
    plan = {(n, m) for n in LEVELS for m in modes}
    rows, terminal = {}, None
    for p, d in records(log):
        require(terminal is None, "content after terminal")
        if p == prefix + "_COMPLETE":
            terminal = d
            continue
        require(p == prefix and number(d, "rows") == 200 and
                number(d, "repeat") == 1, "wrong finite profile")
        n, m = number(d, "readers"), d["mode"]
        require((n, m) in plan and (n, m) not in rows, "wrong/duplicate trial")
        matched, denied, unattempted = (number(d, x) for x in ("matched", "denied", "unattempted"))
        require(number(d, "scheduled") == n*lookups == matched+denied+unattempted,
                "finite accounting")
        require((denied > 0 or unattempted == 0) and
                d["verdict"] == ("incomplete_denial" if denied else "all_reads_matched"),
                "finite verdict")
        readers = d["per_reader"]
        require(isinstance(readers, list) and len(readers) == n, "reader census")
        seen, totals = set(), [0, 0, 0]
        for reader in readers:
            idx = number(reader, "reader")
            require(idx < n and idx not in seen, "reader identity")
            seen.add(idx)
            counts = [number(reader, x) for x in ("matched", "denied", "unattempted")]
            require(sum(counts) == lookups and counts[1] <= 1 and
                    (counts[1] > 0 or counts[2] == 0), "per-reader accounting")
            if extended:
                ms = reader["completion_ms_every_8"]
                elapsed = reader["elapsed_ms"]
                require(type(elapsed) in (int,float) and math.isfinite(elapsed) and elapsed >= 0
                        and isinstance(ms,list) and len(ms)==counts[0]//8
                        and all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=elapsed for v in ms)
                        and ms==sorted(ms), "extended progress accounting")
            totals = [a+b for a,b in zip(totals, counts, strict=True)]
        require(totals == [matched, denied, unattempted], "reader total")
        rows[(n,m)] = [n,m,matched,denied,unattempted]
    require(set(rows) == plan and terminal is not None, "incomplete finite matrix")
    total = [sum(x[i] for x in rows.values()) for i in (2,3,4)]
    require(number(terminal,"rows") == 200 and number(terminal,"trials") == len(plan)
            and number(terminal,"scheduled") == sum(total)
            and [number(terminal,k) for k in ("matched","denied","unattempted")] == total
            and terminal["verdict"] == ("inconclusive_denial" if total[1] else "diagnostic_only"),
            "finite terminal mismatch")
    return {"profile": prefix, "trials": [rows[k] for k in sorted(rows)],
            "eligible": total[1] == total[2] == 0}


def managed(log, size, levels, serial):
    rows, terminal, warmups = {}, None, 0
    for prefix, d in records(log):
        require(terminal is None, "content after terminal")
        if prefix == "MANAGED_WARMUP":
            require(d["outcome"] == "success" and number(d,"begin_immediate_lock_errors") == 0,
                    "warmup failed")
            warmups += 1
        elif prefix == "MANAGED_STEADY_COMPLETE":
            terminal = d
        else:
            require(prefix == "MANAGED_STEADY" and number(d,"rows") == size and
                    number(d,"repeat") == 1 and d["serial_warmup"] is serial,
                    "unexpected managed profile")
            n = number(d,"readers")
            require(n in levels and n not in rows and warmups == n, "managed trial/warmup census")
            warmups = 0
            denied = int_list(d,"per_reader_denied",n)
            success = int_list(d,"per_reader_successful",n)
            require(all(x <= 1 for x in denied) and sum(denied) == number(d,"denied_during_load")
                    and sum(success) == number(d,"successful"), "managed accounting")
            blocked = number(d,"post_commit_blocked")
            live = number(d,"post_commit_live_reader_proof")
            require(blocked == 5*n and live == 5*(n-sum(denied)), "post-commit evidence")
            require(d["capacity_observation"] ==
                    ("inconclusive_fail_closed_denial" if sum(denied) else "all_reads_matched"),
                    "managed verdict")
            errors = number(d,"begin_immediate_lock_errors")
            rows[n] = {"readers":n,"blocked":blocked,"live":live,"denied":sum(denied),
                       "lock_errors":errors,"successful":sum(success)}
    require(warmups == 0 and set(rows) == set(levels) and terminal is not None,
            "incomplete managed matrix")
    denied_trials = sum(x["denied"] > 0 for x in rows.values())
    require(number(terminal,"rows") == size and number(terminal,"trials") == len(levels)
            and number(terminal,"trials_with_fail_closed_denials") == denied_trials
            and terminal["capacity_verdict"] == ("inconclusive" if denied_trials else "diagnostic_only"),
            "managed terminal mismatch")
    return {"rows":size,"serial":serial,"trials":[rows[k] for k in sorted(rows)],
            "eligible": not denied_trials and all(x["lock_errors"] == 0 and x["successful"] > 0
                                                for x in rows.values())}


def evidence(logs):
    require(isinstance(logs,list) and len(logs) == 9 and all(isinstance(s,str) and
            len(s.encode()) <= MAX_LOG for s in logs), "missing command evidence")
    ids = identity.summarize(logs[:3])
    diagnostics = [finite(logs[3], False), finite(logs[4], True),
                   managed(logs[5],200,LEVELS,False), managed(logs[6],20000,(2,),False),
                   managed(logs[7],200,(8,),True), managed(logs[8],200,(1,),True)]
    return ids, diagnostics


def execute(command, root, *, expected_failure=False):
    proc = subprocess.run(["bash","--noprofile","--norc","-eo","pipefail","-c",command],
                          cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, timeout=180, check=False)
    require(len(proc.stdout.encode()) <= MAX_LOG, "command log exceeds bound")
    if expected_failure:
        require(proc.returncode != 0 and "ModuleNotFoundError: No module named 'scripts.private_property_authenticated_pin'"
                in proc.stdout, "negative control did not fail as expected")
    else:
        print(proc.stdout, flush=True)
        require(proc.returncode == 0, "ordinary command failed: " + command)
    return proc.stdout


def negative_control(root):
    p = root/"scripts/private_property_authenticated_pin.py"
    before = digest(p)
    moved = p.with_suffix(".py.ci-negative")
    require(not moved.exists(), "negative control collision")
    p.rename(moved)
    try:
        execute("python -m unittest -v tests.test_private_property_authenticated_pin",
                root, expected_failure=True)
    finally:
        moved.rename(p)
    require(digest(p) == before, "negative control restore mismatch")
    return True


def lock_hashes(root):
    pattern = re.compile(r"([a-z]+)==([0-9.]+) --hash=sha256:([a-f0-9]{64})")
    result = {}
    for line in (root/LOCK).read_text().splitlines():
        if line.startswith("#") or not line:
            continue
        m = pattern.fullmatch(line)
        require(m is not None and m[1] not in result and VERSIONS.get(m[1]) == m[2],
                "unexpected lock")
        result[m[1]] = m[3]
    require(set(result) == set(VERSIONS), "incomplete lock")
    return result


def runtime():
    require(platform.python_version().startswith("3.12.") and platform.system()=="Linux"
            and platform.machine()=="x86_64", "wrong platform")
    versions = {k:importlib.metadata.version(k) for k in VERSIONS}
    require(versions == VERSIONS, "frozen versions mismatch")
    return {"python":platform.python_version(),"system":platform.system(),
            "machine":platform.machine(),"image_os":os.environ.get("ImageOS",""),
            "image_version":os.environ.get("ImageVersion",""),"versions":versions}


def clean(root):
    subprocess.run(["git","diff","--quiet","HEAD","--"],cwd=root,check=True)


def worker(root, mode, trial, revision, seconds):
    shared.checkout_measurement(seconds)
    expected = commands(root)
    require(platform.python_version().startswith("3.12.") and platform.system()=="Linux"
            and platform.machine()=="x86_64", "wrong platform")
    clean(root)
    census = shared.verify_checkout(root,mode,revision)
    require(not (root/"wheels").exists(), "unexpected wheels directory")
    locks = lock_hashes(root)
    for command in expected[:4]:
        execute(command,root)
    rt = runtime()
    wheels = sorted(digest(p) for p in (root/"wheels").iterdir() if p.is_file() and p.suffix==".whl")
    require(len(list((root/"wheels").iterdir())) == 3 and wheels == sorted(locks.values()),
            "downloaded wheel digest mismatch")
    logs = [execute(c,root) for c in expected[4:]]
    evidence(logs)
    negative = negative_control(root)
    clean(root)
    require(shared.verify_checkout(root,mode,revision)==census, "checkout changed")
    return {"mode":mode,"trial":trial,"revision":revision,"workflow_sha256":workflow_digest(root),
            "checkout_seconds":seconds,"checkout":census,"runtime":rt,"lock":locks,
            "commands":expected,"negative_control":negative,"logs":logs}


def compare(reports, root, revision):
    expected = commands(root)
    locks = lock_hashes(root)
    require(set(reports)=={(t,m) for t in (1,2) for m in ("full","sparse")}, "missing cohort")
    reference = reports[(1,"full")]
    reference_ids = None
    summaries, pairs = [], []
    for key in sorted(reports):
        t,m = key
        r = reports[key]
        require(r["mode"]==m and type(r["trial"]) is int and r["trial"]==t
                and r["revision"]==revision and r["workflow_sha256"]==workflow_digest(root)
                and r["commands"]==expected and r["lock"]==locks and r["negative_control"] is True,
                "cohort provenance mismatch")
        rt = r["runtime"]
        require(rt==reference["runtime"] and rt["versions"]==VERSIONS
                and re.fullmatch(r"3\.12\.\d+",rt["python"]) is not None
                and rt["system"]=="Linux" and rt["machine"]=="x86_64"
                and rt["image_os"] and rt["image_version"], "runtime mismatch")
        shared.checkout_measurement(r["checkout_seconds"])
        require(r["checkout"]==reports[(1,m)]["checkout"], "cross-trial census mismatch")
        ids, diags = evidence(r["logs"])
        if reference_ids is None:
            reference_ids = ids
        require(ids==reference_ids,"ordered unittest parity failure")
        summaries.append({"trial":t,"mode":m,"diagnostics":diags,
                          "eligible":all(d["eligible"] for d in diags)})
    for t in (1,2):
        f,s = reports[(t,"full")],reports[(t,"sparse")]
        a,b = f["checkout"],s["checkout"]
        require(all(type(v) is int and v >= 0 for c in (a,b) for v in c.values())
                and a["tracked"]==b["tracked"] and a["data_tracked"]==b["data_tracked"]>0
                and a["materialized"]==a["tracked"] and a["data_materialized"]==a["data_tracked"]
                and b["data_materialized"]==0 and b["materialized"]==b["tracked"]-b["data_tracked"]
                and 0<b["bytes"]<a["bytes"], "checkout census mismatch")
        pairs.append({"trial":t,"full_checkout_seconds":f["checkout_seconds"],
                      "sparse_checkout_seconds":s["checkout_seconds"],"full":a,"sparse":b})
    eligible = all(s["eligible"] for s in summaries)
    return {"revision":revision,"reported_unittest_parity":True,
            "pass_occurrences":reference_ids["pass_occurrences"],"pairs":pairs,
            "cohorts":summaries,"diagnostic_qualification":"eligible" if eligible else "HOLD",
            "sparse_faster_in_both":all(p["sparse_checkout_seconds"]<p["full_checkout_seconds"] for p in pairs)}


def read_reports(root):
    expected = {f"authenticated-pin-checkout-{m}-{t}":(t,m) for t in (1,2) for m in ("full","sparse")}
    require({p.name for p in root.iterdir()}==set(expected), "artifact set mismatch")
    result = {}
    for name,key in expected.items():
        folder=root/name
        require(folder.is_dir() and {p.name for p in folder.iterdir()}=={"report.json"}, "artifact content mismatch")
        p=folder/"report.json"
        require(p.is_file() and p.stat().st_size<=32*1024*1024, "report size")
        result[key]=json.loads(p.read_text())
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path.cwd())
    parser.add_argument("--revision",required=True)
    parser.add_argument("--output",type=Path,required=True)
    sub=parser.add_subparsers(dest="action",required=True)
    w=sub.add_parser("run")
    w.add_argument("--mode",choices=("full","sparse"),required=True)
    w.add_argument("--trial",type=int,choices=(1,2),required=True)
    w.add_argument("--checkout-seconds",type=float,required=True)
    c=sub.add_parser("compare")
    c.add_argument("--reports-dir",type=Path,required=True)
    args=parser.parse_args()
    root=args.root.resolve()
    result=(worker(root,args.mode,args.trial,args.revision,args.checkout_seconds) if args.action=="run"
            else compare(read_reports(args.reports_dir),root,args.revision))
    args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    if args.action=="compare":
        print(json.dumps(result,indent=2))
        if result["diagnostic_qualification"]!="eligible":
            raise SystemExit("HOLD: valid but incomplete diagnostic evidence")


if __name__=="__main__":
    main()
