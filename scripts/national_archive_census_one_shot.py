"""Manual historical census candidate. No auto-dispatch, live fetch or writes to archive.

The workflow is the only intended real-data entry point. This module has no
authorization mechanism beyond the reviewed owner gate; repeat new dispatches
need a fresh owner decision. Tests use synthetic plans and temporary archives.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import multiprocessing as mp
import os
import shutil
import stat
import struct
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from scripts.audit_national_archive import sha256_file
from scripts.restore_national_archive import restore_state, write_export
from scripts.national_archive_record_resource import (
    Policy, supervise_local_export, _child_peak_rss, _reap, _silence,
)
from scripts.private_property_synchronized_resource_sampler import proc_rss, IncompleteSampling

VERSION = "national-historical-census-one-shot-v1"
ARCHIVE_REVISION = "87989c3b653ec59db8e9b67b6a8baf30b381b4cf"
CONFIRMATION = "APPROVE-20261202-CENSUS-ONLY-ONCE"
MIB = 1024*1024
GIB = 1024*MIB
CHUNK = 64*1024
# Exact compressed/expanded sizes from successful historical audit job
# 150355150593. The immutable checkout pins all Git blobs; only the head has
# a separately recorded compressed SHA-256 in the manifest.
@dataclass(frozen=True)
class ArchivePlan:
    snapshot: str
    captured: str
    records: int
    state_sha: str
    manifest_git_blob: str
    manifest_bytes: int
    head_sha: str
    members: tuple
    full_count: int
    delta_count: int


HISTORICAL = ArchivePlan(
    "20261202T180727Z","2026-12-02T18:07:27.261546Z",133809,
    "9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325",
    "ba0a90671f0ac33802a8630f54f50f04111fba2d",275682,
    "2a05ac7824b5a012d81e5e6db5b1c9bd8a9771c55ae3bc8395e2d58892dd7d02",
    (("20261024T225743Z.json.gz",99824572,304851960),
     ("20261101T120245Z.json.gz",96754321,294578750),
     ("20261128T124344Z.json.gz",104609996,318610817),
     ("20261129T001104Z.json.gz",46183,262989),
     ("20261202T180727Z.json.gz",2026984,6098096)),2,3,
)
CENSUS_POLICY = Policy(GIB,8*GIB,6*GIB,120000,133809,100000000)
RESTORE_AS = 8*GIB
RESTORE_RSS = 6*GIB
RESTORE_MS = 360000
_PACKET = struct.Struct("!8s32sQQ")
_MAGIC = b"SKOGREST"


def _regular(path, expected):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size != expected:
        raise ValueError("archive_file_scope_mismatch")


def _fingerprints(root, plan, *, expand):
    if root.is_symlink() or (root/"snapshots").is_symlink():
        raise ValueError("archive_directory_scope_mismatch")
    manifest = root/"latest-manifest.json"
    _regular(manifest,plan.manifest_bytes)
    raw = manifest.read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    if blob != plan.manifest_git_blob:
        raise ValueError("manifest_blob_mismatch")
    value=json.loads(raw)
    if (value.get("schema_version") != 2 or value.get("status") != "complete"
            or value.get("snapshot_id") != plan.snapshot or value.get("captured_at_utc") != plan.captured
            or value.get("latest_complete_state") != {"canonical_sha256":plan.state_sha,
                "head_snapshot":f"data/national/snapshots/{plan.snapshot}.json.gz",
                "records":plan.records,"storage":"reconstructed_from_archive_chain"}
            or value.get("archive_snapshot",{}).get("sha256") != plan.head_sha):
        raise ValueError("manifest_scope_mismatch")
    directory=root/"snapshots"
    if {p.name for p in directory.iterdir()} != {m[0] for m in plan.members}:
        raise ValueError("archive_member_scope_mismatch")
    hashes=[hashlib.sha256(raw).hexdigest()]
    for name,size,expanded in plan.members:
        path=directory/name
        _regular(path,size)
        digest=sha256_file(path)
        if name == plan.snapshot+".json.gz" and digest != plan.head_sha:
            raise ValueError("archive_head_digest_mismatch")
        if expand:
            count=0
            with gzip.open(path,"rb") as stream:
                while count <= expanded:
                    block=stream.read(min(CHUNK,expanded-count+1))
                    if not block:
                        break
                    count+=len(block)
                if count != expanded:
                    raise ValueError("archive_expanded_size_mismatch")
        hashes.append(digest)
    return tuple(hashes)


def _expected_report(plan):
    return {"status":"complete","source_snapshot_id":plan.snapshot,
            "source_captured_at_utc":plan.captured,
            "source_archive_path":f"data/national/snapshots/{plan.snapshot}.json.gz",
            "record_count":plan.records,"canonical_sha256":plan.state_sha,
            "archive_snapshot_count":len(plan.members),"full_snapshot_count":plan.full_count,
            "delta_snapshot_count":plan.delta_count,"read_only":True,
            "source_archive_modified":False,"azure_writes":0,"network_requests":0,
            "customer_publication":False}


def _limit(resource, key, cap):
    soft, hard=resource.getrlimit(key)
    if any(n != resource.RLIM_INFINITY and n < cap for n in (soft,hard)):
        raise ValueError("restore_limit_unavailable")
    resource.setrlimit(key,(cap,cap))
    if resource.getrlimit(key)!=(cap,cap):
        raise ValueError("restore_limit_unavailable")


def _restore_worker(root, export, plan, max_output, address_space, packet, ready):
    try:
        _silence()
        import resource
        _limit(resource,resource.RLIMIT_AS,address_space)
        _limit(resource,resource.RLIMIT_FSIZE,max_output)
        ready.value=1
        before=_fingerprints(root,plan,expand=True)
        state,report=restore_state(root)
        if report != _expected_report(plan):
            raise ValueError("restore_report_pin_mismatch")
        write_export(state,export,data_dir=root)
        size=export.stat().st_size
        if not 0 < size <= max_output:
            raise ValueError("restore_export_budget_exceeded")
        digest=sha256_file(export)
        if _fingerprints(root,plan,expand=False) != before:
            raise ValueError("archive_changed")
        peak=_child_peak_rss()
        raw=_PACKET.pack(_MAGIC,bytes.fromhex(digest),size,peak)
        packet[:]=raw+hashlib.sha256(raw).digest()
        ready.value=2
    except BaseException:
        os._exit(74)


def _bounded_restore(root, export, plan, *, max_output, address_space, rss, deadline_ms):
    started=time.monotonic_ns()
    deadline=started+deadline_ms*1000000
    ctx=mp.get_context("spawn")
    packet=ctx.RawArray("B",_PACKET.size+32)
    ready=ctx.RawValue("B",0)
    process=ctx.Process(target=_restore_worker,args=(root,export,plan,max_output,address_space,packet,ready),daemon=True)
    observed=0
    result=None
    status="restore_failed_closed"
    try:
        process.start()
        while process.exitcode is None and time.monotonic_ns()<deadline:
            if ready.value>=1:
                try:
                    observed=max(observed,proc_rss(process.pid))
                except IncompleteSampling:
                    pass
            if observed>rss:
                status="restore_rss_limit"
                break
            process.join(min(0.05,max(0,deadline-time.monotonic_ns())/1e9))
        if observed<=rss:
            if process.exitcode is None or time.monotonic_ns()>=deadline:
                status="restore_deadline"
            elif process.exitcode==0 and ready.value==2:
                raw=bytes(packet)
                if hashlib.sha256(raw[:-32]).digest()==raw[-32:]:
                    magic,digest,size,peak=_PACKET.unpack(raw[:-32])
                    if (magic==_MAGIC and 0<size<=max_output and 0<peak<=rss
                            and time.monotonic_ns()<deadline):
                        _regular(export,size)
                        result={"export_bytes":size,"export_sha256":digest.hex(),
                                "child_peak_rss_bytes":peak,"observed_child_rss_bytes":observed or None}
    except (OSError,ValueError,RuntimeError,struct.error):
        result=None
    finally:
        if process.pid is not None:
            try:
                reaped=_reap(process)
            except (OSError,ValueError):
                reaped=False
            if reaped:
                if process.exitcode!=0:
                    result=None
                process.close()
            else:
                status="restore_cleanup_unconfirmed"
                result=None
        else:
            process.close()
    if result is None or time.monotonic_ns()>=deadline:
        raise ValueError(status if result is None else "restore_deadline")
    result["elapsed_ms"]=(time.monotonic_ns()-started)//1000000
    return result


def _run_plan(root, temp, plan, *, policy, address_space, rss, deadline_ms):
    root, temp=Path(root),Path(temp)
    if root.resolve().is_relative_to(temp.resolve()) or temp.resolve().is_relative_to(root.resolve()):
        raise ValueError("temporary_directory_scope_invalid")
    if not root.is_dir() or not temp.is_dir() or temp.is_symlink():
        raise ValueError("temporary_directory_scope_invalid")
    with tempfile.TemporaryDirectory(prefix="national-census-",dir=temp) as private:
        export=Path(private)/"restored.json"
        restored=_bounded_restore(root,export,plan,max_output=policy.max_input_bytes,
                                  address_space=address_space,rss=rss,deadline_ms=deadline_ms)
        result=supervise_local_export(export,expected_bytes=restored["export_bytes"],
            expected_sha256=restored["export_sha256"],report=_expected_report(plan),
            crs_pin=None,policy=policy)
        if result.get("status")!="COMPLETE" or result.get("receipt") is None:
            raise ValueError("census_failed_closed")
        return {"version":VERSION,"status":"complete","disposition":"hold",
                "snapshot":plan.snapshot,"archive_compressed_bytes":sum(x[1] for x in plan.members),
                "archive_expanded_bytes":sum(x[2] for x in plan.members),
                "restore":restored,"assessment":result}


def _owner_gate(env):
    sha=env.get("GITHUB_SHA","")
    return (env.get("GITHUB_ACTIONS")=="true" and env.get("GITHUB_EVENT_NAME")=="workflow_dispatch"
            and env.get("GITHUB_REF")=="refs/heads/main" and env.get("GITHUB_RUN_ATTEMPT")=="1"
            and len(sha)==40 and all(c in "0123456789abcdef" for c in sha)
            and env.get("APPROVED_COMMIT")==sha and env.get("CONFIRMATION")==CONFIRMATION
            and env.get("GITHUB_ACTOR")=="dahlinrobert-lgtm"
            and env.get("GITHUB_TRIGGERING_ACTOR")=="dahlinrobert-lgtm"
            and env.get("GITHUB_REPOSITORY")=="dahlinrobert-lgtm/Skog")


def _host_preflight(temp):
    if sys.platform!="linux" or shutil.disk_usage(temp).free<2*GIB:
        raise ValueError("host_resource_preflight")
    with open("/proc/meminfo",encoding="ascii") as f:
        rows=[line.split() for line in f if line.startswith("MemAvailable:")]
    if len(rows)!=1 or len(rows[0])!=3 or rows[0][2]!="kB" or int(rows[0][1])*1024<10*GIB:
        raise ValueError("host_resource_preflight")


def main():
    # The reviewed workflow verifies both checkout revisions before invoking
    # this script. No command-line paths or arbitrary archive selectors.
    try:
        if not _owner_gate(os.environ):
            raise ValueError("owner_gate_not_satisfied")
        temp=Path(os.environ["RUNNER_TEMP"])
        root=Path(os.environ["GITHUB_WORKSPACE"])/"archive-pinned/data/national"
        _host_preflight(temp)
        result=_run_plan(root,temp,HISTORICAL,policy=CENSUS_POLICY,
                         address_space=RESTORE_AS,rss=RESTORE_RSS,deadline_ms=RESTORE_MS)
        result["archive_revision"]=ARCHIVE_REVISION
        result["analysis_revision"]=os.environ["GITHUB_SHA"]
        print(json.dumps(result,sort_keys=True,separators=(",",":")))
        return 0
    except BaseException:
        print('{"status":"failed_closed","disposition":"hold","receipt":null}')
        return 2


if __name__=="__main__":
    raise SystemExit(main())
