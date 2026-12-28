"""Fixed GitHub/STAC fixture over the existing supervised local pipe.

No HTTP, network, real repository/source, credentials, or raw persistence.
All output is HOLD, including a complete synthetic metadata consistency proof.
"""
import base64
import copy
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from scripts import diary_aiv_metadata_transport_rehearsal as pipe
from scripts import source_acquisition_metadata_mappers as m

_WORKER = r"""
import base64, json, os, sys, time
url, scenario, encoded = sys.argv[1:]
body = base64.b64decode(encoded, validate=True)
if scenario == "wrong_schema":
    body = b"{}"
""" + pipe._PIPE_EMITTER

SCENARIOS = pipe.SCENARIOS | {"extra_body", "max_extra"}


@dataclass(frozen=True)
class Result:
    decision: str
    classification: str
    reason: str
    attempts: int
    header_bytes: int
    body_bytes: int
    reaped_workers: int
    elapsed_ms: int
    live_acquisition_allowed: bool = False
    custody_verified: bool = False
    publication_allowed: bool = False


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def timestamp(day):
    return int(datetime(2026, 12, day, tzinfo=timezone.utc).timestamp())


def github():
    p = m.GitHubPlan(11, 12, 13, 14, 15, "a"*40, "2026-12-01T00:00:00Z",
                     "2026-12-02T00:00:00Z", 4096, timestamp(3))
    run = dict(id=13, run_number=14, workflow_id=12, run_attempt=1,
               repository={"id":11,"full_name":"fixture/pm"},
               head_repository={"id":11,"full_name":"fixture/pm"},
               name="Project manager read-only inventory", path=m.GH_WORKFLOW,
               head_branch="main", event="schedule", status="completed",
               conclusion="success", head_sha=p.head_sha, run_started_at=p.started,
               updated_at=p.updated)
    wr = dict(id=13,repository_id=11,head_repository_id=11,head_sha=p.head_sha,head_branch="main")
    obj = dict(id=15,name="project-manager-inventory-13",expired=False,size_in_bytes=128,
               workflow_run=wr,digest="sha256:"+"b"*64,created_at=p.started,
               updated_at=p.updated,expires_at="2026-12-04T00:00:00Z")
    return p, [run, {"total_count":1,"artifacts":[obj]},copy.deepcopy(obj),copy.deepcopy(run)]


def stac():
    collection="fixture-2026"
    data=dict(status="complete",item_count=2,items=[
        dict(item_id=code,collection_id=collection,updated="2026-12-02T00:00:00Z",
             assets=[dict(key="data",href=f"https://stac-assets.invalid/{collection}/{code}.zip",
                          type="application/zip",roles=["data"],file_size=128,
                          checksum="1220"+"c"*64)]) for code in ("0001","0002")])
    p=m.StacPlan(collection,("0001","0002"),"0001",hashlib.sha256(encode(data)).hexdigest(),
                 data["items"][0]["assets"][0]["href"],timestamp(3),timestamp(4),4096)
    return p,[data,copy.deepcopy(data["items"][0]),copy.deepcopy(data)]



def _header(raw, expected):
    frame = json.loads(raw.decode("ascii"), object_pairs_hook=m._pairs,
                       parse_constant=m._constant)
    m._need(type(frame) is dict and set(frame) == {"url", "status", "headers"}
            and frame["url"] == expected and type(frame["status"]) is int
            and frame["status"] == 200, "request_or_status")
    pairs = frame["headers"]
    m._need(type(pairs) is list and all(type(pair) is list and len(pair) == 2
            for pair in pairs), "metadata_headers")
    headers = tuple(tuple(pair) for pair in pairs)
    return headers, m._metadata_length(headers)


def _stage(profile, p, prior, value):
    """Validate each stage before even opening the next fixture worker."""
    i = len(prior)
    if profile == "github":
        if i == 0:
            m._github_scope(value, p)
        elif i == 1:
            m._need(type(value.get("total_count")) is int and value["total_count"] == 1
                    and type(value.get("artifacts")) is list
                    and len(value["artifacts"]) == 1, "github_selection")
            m._github_record(value["artifacts"][0], m._github_scope(prior[0], p), p)
        elif i == 2:
            scope = m._github_scope(prior[0], p)
            m._need(m._github_record(value, scope, p) ==
                    m._github_record(prior[1]["artifacts"][0], scope, p), "github_exact")
        else:
            m._github_scope(value, p)
    else:
        if i == 1:
            _, selected = m._stac_inventory(prior[0], p)
            m._need(m._canonical(selected) == m._canonical(value), "stac_exact_item")
        else:
            entry, _ = m._stac_inventory(value, p)
            scope = m.core.Scope("stac", p.collection, p.inventory_sha256)
            m._stac_record(entry, p, scope)


def run(root, grant, profile, scenarios, *, session_seconds=60):
    """Trusted disposable POSIX directory and fixed fixture selector only.

    Actual pipe reads/time monitored; spawn, marker fsync, parsing and bounded
    cleanup are not preempted. No network or original-object authorization.
    """
    started = time.monotonic()
    counts = [0, 0, 0, 0]
    def result(reason, consistent=False):
        return Result("HOLD", "synthetic_pin_consistent" if consistent else "unverified",
                      reason, *counts, int((time.monotonic()-started)*1000))
    if os.name != "posix":
        return result("unsupported_platform")
    if (not isinstance(root, Path) or type(grant) is not str
            or re.fullmatch(r"[a-z0-9_-]{1,39}", grant) is None
            or type(profile) is not str or profile not in ("github", "stac")
            or type(scenarios) is not tuple
            or len(scenarios) != (4 if profile == "github" else 3)
            or any(type(s) is not str or s not in SCENARIOS for s in scenarios)
            or type(session_seconds) not in (int, float)
            or not 0 < session_seconds <= m.MAX_MS / 1000):
        return result("invalid_envelope")
    deadline = started + session_seconds
    lease = None
    try:
        lease = pipe._lease(root, "shared-" + grant)
        p, docs = github() if profile == "github" else stac()
        routes = m.github_routes(p) if profile == "github" else m.stac_routes(p)
        frames, prior = [], []
        for url, doc, scenario in zip(routes, docs, scenarios):
            headers = ()
            phase = time.monotonic()
            def parse(raw):
                nonlocal headers
                headers, declared = _header(raw, url)
                return declared
            encoded = base64.b64encode(encode(doc)).decode("ascii")
            m._need(len(encoded) <= 16384, "fixture_size")
            raw = pipe._exchange_frame(root, [sys.executable, "-I", "-S", "-c",
                       _WORKER, url, scenario, encoded], parse, lambda body: body,
                       deadline, counts)
            frame = m.Frame(url, "GET", 200, headers, (raw,), True,
                            int((time.monotonic()-phase)*1000))
            value, = m._frames((frame,), (url,))
            _stage(profile, p, prior, value)
            pipe._deadline(deadline)
            prior.append(value)
            frames.append(frame)
        review = (m.review_github if profile == "github" else m.review_stac)(p, tuple(frames))
        pipe._deadline(deadline)
        return result(review.reason, review.classification == "synthetic_pin_consistent")
    except (pipe.Hold, m._Reject) as exc:
        return result(str(exc))
    except (OSError, ValueError, TypeError, AttributeError, KeyError, OverflowError,
            RecursionError, subprocess.SubprocessError):
        return result("local_or_malformed")
    finally:
        if lease is not None:
            os.close(lease)
