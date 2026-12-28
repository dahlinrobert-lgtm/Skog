"""Offline GitHub and normalized STAC metadata mapping to one policy.

Only invented .invalid endpoints and supplied resident response frames.
No network, credential, CLI, automatic fallback, retry or persistent pin.
A metadata timestamp is an observed stamp, not an immutable version token.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import re

from scripts import source_acquisition_policy_rehearsal as core
from scripts.lantmateriet_bounded_readonly_download import build_download_plan

PER_RESPONSE = 256 * 1024
TOTAL_BYTES = 1024 * 1024
MAX_MS = 60_000
GH = "https://github-api.invalid/repos/fixture/pm/actions"
STAC = "https://stac-api.invalid/fixture"
GH_WORKFLOW = ".github/workflows/project-manager-inventory.yml"


@dataclass(frozen=True)
class Frame:
    url: str
    method: str
    status: int
    headers: tuple
    chunks: tuple
    eof: bool
    elapsed_ms: int


@dataclass(frozen=True)
class GitHubPlan:
    repo_id: int
    workflow_id: int
    run_id: int
    run_number: int
    artifact_id: int
    head_sha: str
    started: str
    updated: str
    byte_limit: int
    observed_at: int


@dataclass(frozen=True)
class StacPlan:
    collection: str
    codes: tuple
    selected: str
    inventory_sha256: str  # independently supplied canonical fixture pin
    href: str
    observed_at: int
    lease_expires_at: int  # external fixture lease, NOT STAC retention
    byte_limit: int


class _Reject(ValueError):
    pass


def _need(ok, reason):
    if not ok:
        raise _Reject(reason)


def _int(x, lo=1, hi=2**63 - 1):
    return type(x) is int and lo <= x <= hi


def _hex(x, n):
    return type(x) is str and re.fullmatch(r"[0-9a-f]{%d}" % n, x) is not None


def _utc(x):
    _need(type(x) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", x)
          is not None, "timestamp")
    return int(datetime.strptime(x, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        _need(key not in out, "duplicate_json_key")
        out[key] = value
    return out


def _constant(_):
    raise _Reject("nonfinite")


def _float(x):
    value = float(x)
    _need(math.isfinite(value), "nonfinite")
    return value


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def _metadata_length(pairs):
    # Reuse the common bounded header validator; no second header grammar.
    headers = core._headers(pairs)
    _need(not ({"location", "transfer-encoding", "set-cookie"} & headers.keys())
          and headers.get("content-type") == "application/json"
          and headers.get("content-encoding", "identity") == "identity", "metadata_headers")
    size = headers.get("content-length")
    _need(type(size) is str and re.fullmatch(r"[1-9][0-9]{0,8}", size) is not None,
          "metadata_length")
    count = int(size)
    _need(count <= PER_RESPONSE, "metadata_budget")
    return count


def _frames(frames, urls):
    """Model bounded framed reads; inputs are already resident, not wire proof."""
    _need(type(frames) is tuple and len(frames) == len(urls) <= 4, "request_count")
    total = elapsed = 0
    results = []
    for frame, expected_url in zip(frames, urls):
        _need(type(frame) is Frame and frame.url == expected_url and frame.method == "GET"
              and type(frame.status) is int and frame.status == 200 and frame.eof is True,
              "request_or_status")
        _need(_int(frame.elapsed_ms, 0, MAX_MS), "deadline")
        elapsed += frame.elapsed_ms
        _need(elapsed <= MAX_MS, "deadline")
        count = _metadata_length(frame.headers)
        _need(count <= PER_RESPONSE and total + count <= TOTAL_BYTES
              and type(frame.chunks) is tuple and 0 < len(frame.chunks) <= core.MAX_CHUNKS,
              "metadata_budget")
        body = bytearray()
        for chunk in frame.chunks:
            _need(type(chunk) is bytes and 0 < len(chunk) <= count - len(body), "metadata_body")
            body.extend(chunk)
        _need(len(body) == count, "metadata_body")
        total += len(body)
        value = json.loads(body.decode("utf-8"), object_pairs_hook=_pairs,
                           parse_constant=_constant, parse_float=_float)
        _need(type(value) is dict and "error" not in value, "metadata_json")
        results.append(value)
    return results


def github_routes(p):
    _need(type(p) is GitHubPlan and all(_int(x) for x in
          (p.repo_id, p.workflow_id, p.run_id, p.run_number, p.artifact_id, p.observed_at))
          and _int(p.byte_limit, 1, core.MAX_BYTES) and _hex(p.head_sha, 40)
          and 0 < _utc(p.started) <= _utc(p.updated) <= p.observed_at,
          "github_plan")
    run = f"{GH}/runs/{p.run_id}"
    name = f"project-manager-inventory-{p.run_id}"
    return (run, f"{run}/artifacts?name={name}&per_page=100&page=1",
            f"{GH}/artifacts/{p.artifact_id}", run)


def _github_scope(run, p):
    def repo(value):
        return (type(value) is dict and _int(value.get("id")) and value["id"] == p.repo_id
                and value.get("full_name") == "fixture/pm")
    _need(all(_int(run.get(k)) and run[k] == v for k, v in
          (("id", p.run_id), ("run_number", p.run_number),
           ("workflow_id", p.workflow_id), ("run_attempt", 1)))
          and repo(run.get("repository")) and repo(run.get("head_repository"))
          and run.get("name") == "Project manager read-only inventory"
          and run.get("path") == GH_WORKFLOW and run.get("head_branch") == "main"
          and run.get("event") == "schedule" and run.get("status") == "completed"
          and run.get("conclusion") == "success" and run.get("head_sha") == p.head_sha
          and run.get("run_started_at") == p.started and run.get("updated_at") == p.updated,
          "github_run_identity")
    return core.Scope("github", f"{p.repo_id}/{p.workflow_id}/{p.run_id}/1",
                      f"{p.head_sha}:{p.updated}")


def _github_record(value, scope, p):
    _need(type(value) is dict and _int(value.get("id")) and value["id"] == p.artifact_id
          and value.get("name") == f"project-manager-inventory-{p.run_id}"
          and value.get("expired") is False and _int(value.get("size_in_bytes"), 1, p.byte_limit),
          "github_artifact")
    wr = value.get("workflow_run")
    _need(type(wr) is dict and all(_int(wr.get(k)) and wr[k] == v for k, v in
          (("id", p.run_id), ("repository_id", p.repo_id), ("head_repository_id", p.repo_id)))
          and wr.get("head_sha") == p.head_sha and wr.get("head_branch") == "main",
          "github_artifact_scope")
    # If a redundant artifact attempt happens to be supplied it must agree;
    # absence is not evidence that upload-to-attempt is authenticated.
    for obj in (value, wr):
        if "run_attempt" in obj:
            _need(type(obj["run_attempt"]) is int and obj["run_attempt"] == 1, "github_attempt")
    digest = value.get("digest")
    _need(type(digest) is str and digest.startswith("sha256:") and _hex(digest[7:], 64),
          "github_digest")
    created, updated, expires = (_utc(value.get(k)) for k in ("created_at", "updated_at", "expires_at"))
    _need(_utc(p.started) <= created <= updated <= p.observed_at < expires,
          "github_artifact_time")
    # Both creation and update stamp participate, never relabelled as immutable ETag.
    stamp = value["created_at"] + ":" + value["updated_at"]
    return core.Record(scope, str(p.artifact_id), stamp, value["size_in_bytes"], digest[7:], expires)


def _github_evidence(p, frames):
    before, listed, exact, after = _frames(frames, github_routes(p))
    scope, final = _github_scope(before, p), _github_scope(after, p)
    _need(type(listed.get("total_count")) is int and listed["total_count"] == 1
          and type(listed.get("artifacts")) is list and len(listed["artifacts"]) == 1,
          "github_selection")
    policy = core.Policy(scope, str(p.artifact_id),
                         f"{GH}/artifacts/{p.artifact_id}/zip", "github-objects.invalid",
                         "application/zip", p.byte_limit, MAX_MS)
    obs = core.Observation(scope, final, (_github_record(listed["artifacts"][0], scope, p),),
                           1, _github_record(exact, scope, p), p.observed_at)
    return policy, obs


def review_github(p, frames):
    try:
        return core.review_pin(*_github_evidence(p, frames))
    except _Reject as e:
        return core.Result("unverified", str(e))
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return core.Result("unverified", "metadata_invalid")


def stac_routes(p):
    _need(type(p) is StacPlan and type(p.collection) is str
          and re.fullmatch(r"[a-z0-9-]{1,64}", p.collection) is not None
          and type(p.codes) is tuple and 0 < len(p.codes) <= 64
          and all(type(x) is str and re.fullmatch(r"[0-9]{4}", x) for x in p.codes)
          and len(set(p.codes)) == len(p.codes) and p.selected in p.codes
          and _hex(p.inventory_sha256, 64) and _int(p.observed_at)
          and _int(p.lease_expires_at, p.observed_at + 1)
          and _int(p.byte_limit, 1, core.MAX_BYTES)
          and p.href == f"https://stac-assets.invalid/{p.collection}/{p.selected}.zip",
          "stac_plan")
    root = f"{STAC}/collections/{p.collection}/items"
    return root, f"{root}/{p.selected}", root


def _stac_inventory(value, p):
    _need(type(value.get("item_count")) is int and type(value.get("items")) is list
          and value["item_count"] == len(value["items"]) == len(p.codes)
          and all(type(item) is dict and item.get("collection_id") == p.collection
                  for item in value["items"]), "stac_inventory")
    _need(hashlib.sha256(_canonical(value)).hexdigest() == p.inventory_sha256,
          "stac_inventory_pin")
    # Use existing source-specific planning/coverage and checksum semantics.
    entry, = build_download_plan(value, expected_codes=list(p.codes),
                                 selected_codes=[p.selected], allowed_hosts={"stac-assets.invalid"},
                                 max_package_bytes=p.byte_limit, max_total_bytes=p.byte_limit)
    selected, = (item for item in value["items"] if item.get("item_id") == p.selected)
    return entry, selected


def _stac_record(entry, p, scope):
    _need(entry["collection_id"] == p.collection and entry["item_id"] == p.selected
          and entry["asset_key"] == "data" and entry["asset_href"] == p.href
          and _int(entry["expected_bytes"], 1, p.byte_limit)
          and _hex(entry["expected_sha256"], 64)
          and 0 < _utc(entry["updated"]) <= p.observed_at, "stac_asset_pin")
    return core.Record(scope, p.selected, entry["updated"], entry["expected_bytes"],
                       entry["expected_sha256"], p.lease_expires_at)


def _stac_evidence(p, frames):
    before, exact, after = _frames(frames, stac_routes(p))
    first, item = _stac_inventory(before, p)
    final, last_item = _stac_inventory(after, p)
    _need(_canonical(item) == _canonical(exact) == _canonical(last_item),
          "stac_exact_item")
    # A normalized single-item readback is run through the same existing plan.
    exact_entry, = build_download_plan({"status": "complete", "item_count": 1, "items": [exact]},
                                       expected_codes=[p.selected], selected_codes=[p.selected],
                                       allowed_hosts={"stac-assets.invalid"},
                                       max_package_bytes=p.byte_limit, max_total_bytes=p.byte_limit)
    scope = core.Scope("stac", p.collection, p.inventory_sha256)
    policy = core.Policy(scope, p.selected, p.href, None, "application/zip", p.byte_limit, MAX_MS)
    rec, end = _stac_record(first, p, scope), _stac_record(final, p, scope)
    _need(rec == end, "stac_final")
    obs = core.Observation(scope, scope, (rec,), 1, _stac_record(exact_entry, p, scope),
                           p.observed_at)
    return policy, obs


def review_stac(p, frames):
    """STAC-shaped *normalized inventory* not a parser for raw STAC Features."""
    try:
        return core.review_pin(*_stac_evidence(p, frames))
    except _Reject as e:
        return core.Result("unverified", str(e))
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return core.Result("unverified", "metadata_invalid")
