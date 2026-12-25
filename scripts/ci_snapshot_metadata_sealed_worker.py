"""Sealed OFFLINE worker rehearsal. No live dispatch or CLI entry point."""
import io
import json
import math
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from email.message import Message
from pathlib import Path
from unittest.mock import patch
from urllib import request
from urllib.response import addinfourl

from scripts import ci_snapshot_metadata_completion_boundary as boundary
from scripts import ci_snapshot_metadata_continuation as cont
from scripts import ci_snapshot_metadata_network_contract as net
from scripts import ci_snapshot_metadata_observation as obs

# Fixture authorization contract, NOT authenticated GitHub context or dispatch authority.
REVISION = "e397c6601905f8337e3b75792d3741b85877943b"
OWNER = "dahlinrobert-lgtm"
LEDGER_PATH = ".github/ci/snapshot-metadata-observation-ledger.json"
PINS = {
    "scripts/ci_snapshot_metadata_completion_boundary.py": "255aa9ad3b4c73ee589764b7c6ae9b45402a23405fb0748a67c1056b24c48c7d",
    "scripts/ci_snapshot_metadata_continuation.py": "1bc08b43b518d1466af790cfa7dd33f05e85c9bc59a8dded2b473bbe91f7316a",
    "scripts/ci_snapshot_metadata_network_contract.py": "2beb040acd714729e7ee5daf6f6ffbb62c1bec07fbd3cb2ea455e1fa730f01ad",
    "scripts/ci_snapshot_metadata_observation.py": "693c216df421bc5643d07ad9c498e0f39e55bc4bd5c7d00427820acf0327723d",
    LEDGER_PATH: obs.LEDGER_SHA,
}
SELF = "scripts/ci_snapshot_metadata_sealed_worker.py"
MAX_FILE = 131072
MAX_RESULT = 8192
CASES = ("complete", "blocked", "failure")
DENIALS = {k: False for k in (*cont.DENIALS, "external_observation_authorized",
                              "live_tls_verified", "wire_bytes_verified",
                              "live_io_deadline_verified", "owner_authenticated")}

def fixture_context():
    return {"repository": OWNER+"/Skog", "owner": OWNER, "actor": OWNER,
            "triggering_actor": OWNER, "ref": "refs/heads/main", "sha": REVISION,
            "approved_revision": REVISION, "event": "workflow_dispatch", "attempt": 1,
            "confirmation": "I_APPROVE_SYNTHETIC_COMPLETION_ONLY", "mode": "fixture_only",
            "source_run": cont.RUN_ID, "source_revision": cont.RUN_REVISION,
            "archive_sha256": cont.ARCHIVE_SHA, "receipt_sha256": cont.RECEIPT_SHA,
            "ledger_sha256": obs.LEDGER_SHA}

def _validate_context(context):
    expected = fixture_context()
    if type(context) is not dict or set(context) != set(expected):
        raise ValueError("fixture context refused")
    if any(type(context[k]) is not type(v) or context[k] != v for k,v in expected.items()):
        raise ValueError("fixture context refused")

def _read(path, cap):
    with open(path, "rb") as f:
        data = f.read(cap+1)
    if len(data) > cap:
        raise ValueError("file budget refused")
    return data

def _checked_inputs(root):
    data = {}
    for rel, digest in PINS.items():
        raw = _read(root/rel, MAX_FILE)
        if obs.sha(raw) != digest:
            raise ValueError("source pin refused")
        data[rel] = raw
    return data

def _fixtures(rows):
    fixtures = {}
    for row in rows:
        md = (f"Metadata-Version: 2.4\nName: {row['distribution']}\nVersion: {row['version']}\n"
              'Requires-Python: >=3.12\nRequires-Dist: fixture-dep>=1; python_version >= "3.12"\nProvides-Extra: test\n\n').encode()
        url = "https://files.pythonhosted.org/packages/aa/bb/"+("c"*60)+"/"+row["observed_wheel_filename"]
        file = {"filename":row["observed_wheel_filename"],"url":url,
                "hashes":{"sha256":row["pypi_published_sha256"] or "a"*64},
                "core-metadata":{"sha256":obs.sha(md)},"yanked":False}
        fixtures[f"https://pypi.org/simple/{row['distribution']}/"] = json.dumps({"name":row["distribution"],"files":[file]}).encode()
        fixtures[url+".metadata"] = md
    return fixtures

def _replay(root, historic):
    ledger = root/LEDGER_PATH
    rows = obs.load_ledger(ledger)
    if historic:
        prior = cont._load_historical(root/"prior.zip", rows)
    else:
        # Pure fixture budget only: no historical custody claim in this route.
        prior = {"request_count":5, "response_bytes":68526}
    body = _fixtures(rows[1:])
    calls = []
    def mocked_https(handler, req):
        calls.append(req.full_url)
        h = Message()
        h["Content-Type"] = "application/vnd.pypi.simple.v1+json" if req.full_url.startswith("https://pypi.org/") else "application/octet-stream"
        res = addinfourl(io.BytesIO(body[req.full_url]),h,req.full_url,200)
        res.msg = "synthetic"
        return res
    # Application-level tripwires, not OS-level network isolation.
    with patch.object(socket.socket,"connect",side_effect=AssertionError("network forbidden")), \
         patch.object(socket.socket,"connect_ex",side_effect=AssertionError("network forbidden")), \
         patch.object(socket,"create_connection",side_effect=AssertionError("network forbidden")), \
         patch.object(request.HTTPSHandler,"https_open",autospec=True,side_effect=mocked_https):
        o = net._DirectHTTPSOpener(ledger)
        b = boundary._CompletionBoundary(rows[1:],prior,o,time.monotonic)
        packages = [obs.package_observation(row,b) for row in rows[1:]]
    if len(packages)!=39 or len(calls)!=78 or b.failed or b.position!=78:
        raise ValueError("incomplete replay")
    return {"status":"HOLD_SYNTHETIC_SEALED_REPLAY","synthetic_packages":len(packages),
            "simulated_gets":len(calls),"combined_attempts":b.initial_requests+b.requests,
            "synthetic_body_bytes":b.received,"budget_accounted_bytes":b.accounted,
            "historical_custody_verified":historic,"actual_http_requests":0,**DENIALS}

def _child_entry(root):
    """Fixed child function invoked only by the synthetic launcher."""
    root = Path(root)
    packet = obs.unique_json(_read(root/"packet.json",MAX_RESULT))
    if type(packet) is not dict or set(packet)!={"context","scenario","historic","self_sha256"}:
        raise ValueError("worker packet refused")
    _validate_context(packet["context"])
    if packet["scenario"] not in CASES or type(packet["historic"]) is not bool:
        raise ValueError("worker scenario refused")
    _checked_inputs(root)
    if obs.sha(_read(root/SELF,MAX_FILE)) != packet["self_sha256"]:
        raise ValueError("worker consistency mismatch")
    if packet["historic"]:
        cont._load_historical(root/"prior.zip",obs.load_ledger(root/LEDGER_PATH))
    if packet["scenario"]=="blocked":
        time.sleep(60)
    if packet["scenario"]=="failure":
        raise SystemExit(7)
    result = _replay(root,packet["historic"])
    result["packet_sha256"] = obs.sha(_read(root/"packet.json",MAX_RESULT))
    with open(root/"result.json","xb") as f:
        f.write(json.dumps(result,sort_keys=True,separators=(",",":")).encode())

# Verify staged bytes in the child before importing any staged module.
_BOOT = """import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1])
pins=json.loads(sys.argv[2])
for rel,digest in pins.items():
    with open(root/rel,'rb') as f: data=f.read(131073)
    if len(data)>131072 or hashlib.sha256(data).hexdigest()!=digest:
        raise SystemExit(9)
sys.path.insert(0,str(root))
from scripts.ci_snapshot_metadata_sealed_worker import _child_entry
_child_entry(root)
"""

def _validate_result(result, historic, packet_sha):
    expected = {"status":"HOLD_SYNTHETIC_SEALED_REPLAY","synthetic_packages":39,
                "simulated_gets":78,"combined_attempts":83,"synthetic_body_bytes":24169,
                "budget_accounted_bytes":616984,"historical_custody_verified":historic,
                "actual_http_requests":0,"packet_sha256":packet_sha,**DENIALS}
    if type(result) is not dict or set(result)!=set(expected) or any(
        type(result[k]) is not type(v) or result[k]!=v for k,v in expected.items()):
        raise ValueError("worker result refused")
    return result

def rehearse(context, scenario="complete", seconds=5, archive=None):
    """Offline only. Actual archive optional; absent means fixture budget, not custody."""
    _validate_context(context)
    if os.name!="posix" or type(scenario) is not str or scenario not in CASES:
        raise ValueError("fixture scenario refused")
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0.1<=seconds<=5:
        raise ValueError("fixture deadline refused")
    source = Path(__file__).resolve().parents[1]
    inputs = _checked_inputs(source)
    worker = _read(source/SELF,MAX_FILE)
    historic = archive is not None
    if historic:
        prior = _read(Path(archive),cont.ARCHIVE_SIZE)
        if len(prior)!=cont.ARCHIVE_SIZE or obs.sha(prior)!=cont.ARCHIVE_SHA:
            raise ValueError("historical archive refused")
    packet = json.dumps({"context":context,"scenario":scenario,"historic":historic,
                         "self_sha256":obs.sha(worker)},sort_keys=True,separators=(",",":")).encode()
    with tempfile.TemporaryDirectory(prefix="snapshot-sealed-fixture-") as tmp:
        root = Path(tmp)
        for rel,data in {**inputs,SELF:worker,"packet.json":packet}.items():
            path=root/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        if historic:
            (root/"prior.zip").write_bytes(prior)
            cont._load_historical(root/"prior.zip",obs.load_ledger(root/LEDGER_PATH))
        start=time.monotonic()
        bootstrap_pins=json.dumps({**PINS,SELF:obs.sha(worker),"packet.json":obs.sha(packet)},sort_keys=True)
        child=subprocess.Popen([sys.executable,"-I","-B","-c",_BOOT,str(root),bootstrap_pins],
                               cwd=root,env={"PATH":os.defpath},start_new_session=True,
                               stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        killed=False
        try:
            try:child.wait(timeout=max(0,seconds-(time.monotonic()-start)))
            except subprocess.TimeoutExpired:
                killed=True
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait(timeout=2)
        finally:
            if child.poll() is None:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait(timeout=2)
        elapsed=time.monotonic()-start
        if killed or elapsed>=seconds or child.returncode!=0:
            return {"status":"HOLD_SYNTHETIC_WORKER_FAILED","terminated_on_timeout":killed,
                    "child_reaped":child.poll() is not None,"returncode":child.returncode,
                    "result_accepted":False,**DENIALS}
        try:
            result=_validate_result(obs.unique_json(_read(root/"result.json",MAX_RESULT)),historic,obs.sha(packet))
        except (ValueError,TypeError,KeyError,OSError):
            return {"status":"HOLD_SYNTHETIC_RESULT_REFUSED","terminated_on_timeout":False,
                    "child_reaped":True,"returncode":0,"result_accepted":False,**DENIALS}
        return {**result,"terminated_on_timeout":False,"child_reaped":True,
                "returncode":0,"result_accepted":True}
