"""One-run synthetic artifact qualification candidate; no production tests or provider I/O."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
REPO="dahlinrobert-lgtm/Skog"
OWNER=REPO.split("/")[0]
WORKFLOW_REF=REPO+"/.github/workflows/snapshot-node24-synthetic-qualification.yml@refs/heads/main"
CONFIRMATION="I_APPROVE_NODE24_SYNTHETIC_QUALIFICATION_ONLY"
BENCHMARK_SHA="5d68e9d8fdd8fe5ced2d5b549e451fd108c89e719ccfc5881df01751b9e1faab"
MAX_PAYLOAD=16384
DENIALS={key:False for key in ("external_observation_authorized","production_rollout_authorized",
    "dependency_installation_authorized","full_suite_parity_verified","live_network_verified",
    "security_review_complete","owner_authenticated","wire_bytes_verified","os_egress_verified",
    "global_one_shot_enforced","performance_qualified","raw_zip_digest_verified")}

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()

def validated_context(env,checkout_sha,job):
    fixed={"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":REPO,"GITHUB_REPOSITORY_OWNER":OWNER,
           "GITHUB_ACTOR":OWNER,"GITHUB_TRIGGERING_ACTOR":OWNER,"GITHUB_REF":"refs/heads/main",
           "GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_RUN_ATTEMPT":"1",
           "GITHUB_WORKFLOW_REF":WORKFLOW_REF,"CONFIRMATION":CONFIRMATION,"GITHUB_JOB":job}
    if any(env.get(k)!=v for k,v in fixed.items()):
        raise ValueError("runner claim mismatch")
    sha=env.get("GITHUB_SHA","");run=env.get("GITHUB_RUN_ID","")
    if not re.fullmatch(r"[a-f0-9]{40}",sha) or not re.fullmatch(r"[1-9][0-9]{0,19}",run):
        raise ValueError("invalid run identity")
    if env.get("APPROVED_REVISION")!=sha or checkout_sha!=sha:
        raise ValueError("revision mismatch")
    return {"repository":REPO,"revision":sha,"run_id":run,"run_attempt":1}

def load_benchmark(root=ROOT):
    p=root/"scripts/ci_snapshot_benchmark.py"
    if not p.is_file() or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=BENCHMARK_SHA:
        raise ValueError("reviewed gate source mismatch")
    mod=importlib.util.module_from_spec(spec:=importlib.util.spec_from_file_location("pinned_snapshot_benchmark",p))
    spec.loader.exec_module(mod)
    return mod

def fixture(bench,context,index):
    if type(index) is not int or index not in range(4):
        raise ValueError("invalid synthetic worker index")
    revision=context["revision"]
    inventory={f"fixture_m{i}":[f"fixture_m{i}.C.test_a"] for i in range(5)}
    profile={"schema":1,"source_revision":revision,"modules":{m:[1,(5-i)*1000] for i,m in enumerate(inventory)}}
    weights,fp=bench.profile_weights(inventory,profile)
    plan=bench.partition(inventory,weights,4)
    selected=[ident for module in sorted(plan[index]) for ident in inventory[module]]
    events=[event for ident in selected for event in (["start",ident,"",1],["success",ident,"",1])]
    report={"revision":revision,"count":4,"index":index,"profile_sha256":fp,
            "inventory":inventory,"environment":{"python":"synthetic-fixture","packages_sha256":"a"*64},
            "selected":selected,"events":events,"tests_run":len(selected),"successful":True,
            "module_seconds":{m:1 for m in plan[index]},"runner_seconds":1,"elapsed_seconds":1}
    packet={"schema":"node24-synthetic-v1","context":context,"report":report}
    return profile,packet

def write_new(path,raw):
    if len(raw)>MAX_PAYLOAD:raise ValueError("oversize output")
    with path.open("xb") as f:f.write(raw)

def worker(bench,context,index,directory):
    if directory.exists():raise ValueError("workspace must be new")
    directory.mkdir(mode=0o700)
    _,packet=fixture(bench,context,index)
    write_new(directory/"shard.json",canonical(packet))

def gate(bench,context,directory):
    if not directory.is_dir() or directory.is_symlink():raise ValueError("missing artifact directory")
    expected={f"snapshot-worker-{i}" for i in range(4)}
    if {p.name for p in directory.iterdir()}!=expected:
        raise ValueError("missing or surplus artifact directory")
    reports=[];digests={}
    for i in range(4):
        d=directory/f"snapshot-worker-{i}"
        if not d.is_dir() or d.is_symlink() or {p.name for p in d.iterdir()}!={"shard.json"}:
            raise ValueError("unexpected artifact member")
        path=d/"shard.json"
        if not path.is_file() or path.is_symlink():raise ValueError("invalid artifact member")
        with path.open("rb") as f:raw=f.read(MAX_PAYLOAD+1)
        if len(raw)>MAX_PAYLOAD:raise ValueError("oversize input")
        profile,packet=fixture(bench,context,i)
        if raw!=canonical(packet):raise ValueError("synthetic report bytes or identity mismatch")
        reports.append(packet["report"]);digests[d.name]=hashlib.sha256(raw).hexdigest()
    result=bench.qualify(reports,profile,context["revision"],4)
    if result["complete"] is not True or result["tests_run"]!=5 or result["serial_parity_asserted"] is not False:
        raise ValueError("unexpected synthetic gate result")
    return {"status":"HOLD_NODE24_SYNTHETIC_ARTIFACT_PASS","context":context,
            "synthetic_artifacts":4,"payload_sha256":digests,"synthetic_test_occurrences":5,
            "actual_tests_executed":0,"complete":True,**DENIALS}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("worker");a.add_argument("--index",required=True,type=int);a.add_argument("--directory",required=True,type=Path)
    b=sub.add_parser("gate");b.add_argument("--directory",required=True,type=Path);b.add_argument("--output",required=True,type=Path)
    args=p.parse_args(argv)
    try:
        if sys.version_info[:2]!=(3,12):raise ValueError("unexpected Python runtime")
        sha=subprocess.run(["git","rev-parse","HEAD"],cwd=ROOT,check=True,capture_output=True,text=True,timeout=5).stdout.strip()
        context=validated_context(os.environ,sha,args.command)
        bench=load_benchmark()
        if args.command=="worker":worker(bench,context,args.index,args.directory)
        else:write_new(args.output,canonical(gate(bench,context,args.directory)))
        return 0
    except (ValueError,OSError,subprocess.SubprocessError,AssertionError,KeyError,TypeError):
        print("HOLD_NODE24_SYNTHETIC_REFUSED",file=sys.stderr)
        return 2

if __name__=="__main__":raise SystemExit(main())
