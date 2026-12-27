"""Synthetic ONLY: cross-observation binding of a fictional metadata artifact.

Normalized declarations, not GitHub API objects or authenticated evidence.
No network, CLI, real IDs, filesystem discovery or actual receipt processing.
The pinned existing readback performs synthetic semantic replay in private temp.
"""
import hashlib
import json
import types

SCHEMA = "pm035-metadata-1661-02-binding-synthetic-v1"
WORKFLOW = ".github/workflows/pm035-consolidated-metadata-1661-02.yml"
ARCHIVE = "pm035-private-metadata-1661-02.zip"
VERSION = "1.66.1"
PINS = {
    "readback": "1ab966276029e7ae997af408219ea6d4480c505629194adca3f8f3b52a37aa9a",
    "workflow": "ffb007fb3811f7ca0bf07d7f574a989a5cf19d8f071af7ee409c1063b89799c8",
}
MAX_ZIP = 5 * 2097152 + 4 * 4096 + 65536
MAX_DECLARATION = 16384
# All identifiers/time values here are deliberately fictional.
IDENTITY = {
    "repo": "SYNTHETIC-PRIVATE-REPO-1661", "repo_id": "SYNTHETIC-REPO-ID",
    "workflow_id": "SYNTHETIC-WORKFLOW-1661-02", "workflow_path": WORKFLOW,
    "workflow_sha256": PINS["workflow"], "head_sha": "3" * 40,
    "ref": "refs/heads/main", "owner": "SYNTHETIC-OWNER",
}
RUN_ID = "SYNTHETIC-RUN-1661-02"
JOB_ID = "SYNTHETIC-JOB-1661-02"
ARTIFACT_ID = "SYNTHETIC-ARTIFACT-1661-02"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def require(ok):
    if not ok:
        raise ValueError("declaration mismatch")


def exact(actual, expected):
    require(canonical(actual) == canonical(expected))


def keys(value, fields):
    require(type(value) is dict and set(value) == set(fields))


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def decode(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_DECLARATION)
    obj = json.loads(raw.decode("ascii"), object_pairs_hook=pairs)
    require(canonical(obj) == raw)
    return obj


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def integer(value, low, high):
    require(type(value) is int and low <= value <= high)
    return value


def hold(state="SYNTHETIC_BINDING_REJECTED", declared_match=False, replay=False):
    return {"decision": "HOLD", "state": state,
            "synthetic_binding_match": declared_match,
            "synthetic_semantic_replay_consistent": replay,
            "actual_artifact_readback_verified": False, "external_binding_authenticated": False,
            "source_authenticity_verified": False, "actual_provenance_verified": False,
            "support_status_verified": False, "actual_runtime_qualified": False,
            "metadata_authorized": False, "acquisition_authorized": False,
            "browser_authorized": False, "dispatch_authorized": False,
            "hosting_authorized": False, "publication_authorized": False}


def review_fixture(raw, declaration, readback_bytes, workflow_bytes, gate_bytes, runner_bytes):
    try:
        # All checks before invoking the pinned semantic reviewer.
        require(type(raw) is bytes and 22 <= len(raw) <= MAX_ZIP)
        for value, name, size in ((readback_bytes, "readback", 10689),
                                  (workflow_bytes, "workflow", 70592)):
            require(type(value) is bytes and len(value) == size and sha(value) == PINS[name])
        r = decode(declaration)
        keys(r, ("schema", "kind", "review", "run", "job", "before", "after", "delivery"))
        exact(r["schema"], SCHEMA)
        exact(r["kind"], "SYNTHETIC_ONLY")
        review = r["review"]
        keys(review, ("identity", "version", "private", "pre_run_count",
                      "census_complete", "confirmation", "reviewed_at", "decision"))
        exact(review, {"identity": IDENTITY, "version": VERSION, "private": True,
                       "pre_run_count": 0, "census_complete": True,
                       "confirmation": "RUN-METADATA-ONLY:" + IDENTITY["head_sha"],
                       "reviewed_at": integer(review["reviewed_at"], 1, 1000000),
                       "decision": "SYNTHETIC_REVIEW_ONLY"})
        run = r["run"]
        keys(run, ("identity", "private", "id", "event", "actor", "triggering_actor",
                   "number", "attempt", "status", "conclusion", "started_at", "completed_at"))
        start = integer(run["started_at"], review["reviewed_at"], review["reviewed_at"] + 300)
        end = integer(run["completed_at"], start, start + 300)
        conclusion = run["conclusion"]
        require(conclusion in ("success", "failure"))
        exact(run, {"identity": IDENTITY, "private": True, "id": RUN_ID,
                    "event": "workflow_dispatch", "actor": IDENTITY["owner"],
                    "triggering_actor": IDENTITY["owner"], "number": 1, "attempt": 1,
                    "status": "completed", "conclusion": conclusion,
                    "started_at": start, "completed_at": end})
        job = r["job"]
        keys(job, ("run_id", "attempt", "id", "name", "status", "conclusion",
                   "job_census_complete", "job_count", "runner", "started_at", "completed_at", "steps"))
        job_start = integer(job["started_at"], start, end)
        job_end = integer(job["completed_at"], job_start, end)
        exact(job, {"run_id": RUN_ID, "attempt": 1, "id": JOB_ID, "name": "metadata",
                    "status": "completed", "conclusion": conclusion, "job_census_complete": True,
                    "job_count": 1, "runner": "ubuntu-24.04", "started_at": job_start,
                    "completed_at": job_end,
                    "steps": [
                        {"name": "Validate scope and stage private metadata receipt", "conclusion": "success"},
                        {"name": "Upload single private original ZIP without re-archiving", "conclusion": "success"},
                        {"name": "Distinguish metadata consistency from HOLD", "conclusion": conclusion}]})
        digest = "sha256:" + sha(raw)
        before, after = r["before"], r["after"]
        def artifact(observation, earliest, latest):
            keys(observation, ("identity", "run_id", "attempt", "artifact_id", "name", "size",
                               "digest", "expired", "private", "artifact_count", "census_complete",
                               "created_at", "expires_at", "observed_at"))
            created = integer(observation["created_at"], job_start, job_end)
            expires = integer(observation["expires_at"], created + 1, created + 3 * 86400)
            observed = integer(observation["observed_at"], earliest, min(latest, expires - 1))
            exact(observation, {"identity": IDENTITY, "run_id": RUN_ID, "attempt": 1,
                "artifact_id": ARTIFACT_ID, "name": ARCHIVE, "size": len(raw), "digest": digest,
                "expired": False, "private": True, "artifact_count": 1, "census_complete": True,
                "created_at": created, "expires_at": expires, "observed_at": observed})
            return observed
        t1 = artifact(before, end, end + 3 * 86400)
        delivery = r["delivery"]
        keys(delivery, ("repo_id", "run_id", "attempt", "artifact_id", "size", "digest",
                        "received_at", "mode", "rearchived", "private_custody", "receipt_complete"))
        t2 = integer(delivery["received_at"], t1, min(t1 + 120, before["expires_at"] - 1))
        exact(delivery, {"repo_id": IDENTITY["repo_id"], "run_id": RUN_ID, "attempt": 1,
                         "artifact_id": ARTIFACT_ID, "size": len(raw), "digest": digest,
                         "received_at": t2, "mode": "SYNTHETIC_ORIGINAL_BYTES",
                         "rearchived": False, "private_custody": "SYNTHETIC_DECLARED",
                         "receipt_complete": True})
        t3 = artifact(after, t2, t2 + 120)
        exact(after, {**before, "observed_at": t3})
        # The existing exact readback is the only semantic gate. This adapter
        # binds observations; it never parses provider records or ZIP itself.
        mod = types.ModuleType("pm035_synthetic_bound_readback_02")
        exec(compile(readback_bytes, "pinned-readback.py", "exec"), mod.__dict__)
        require(mod.VERSION == VERSION and mod.WORKFLOW == WORKFLOW and mod.ARCHIVE == ARCHIVE
                and mod.MAX_ZIP == MAX_ZIP)
        envelope = {"schema": mod.ENVELOPE, "kind": "SYNTHETIC_ONLY",
                    "visibility": "PRIVATE_DECLARED", "version": VERSION,
                    "workflow_path": WORKFLOW, "artifact_name": ARCHIVE,
                    "run_id": RUN_ID, "artifact_id": ARTIFACT_ID,
                    "archive_bytes": len(raw), "archive_sha256": digest}
        result = mod.review_fixture(raw, envelope, gate_bytes, runner_bytes)
        if conclusion == "success" and result["state"] == "SYNTHETIC_COMPLETE_CONSISTENT":
            return hold("SYNTHETIC_BOUND_COMPLETE_CONSISTENT", True, True)
        if conclusion == "failure" and result["state"] == "SYNTHETIC_PARTIAL_OR_FAILED":
            return hold("SYNTHETIC_BOUND_PARTIAL_OR_FAILED", True)
        return hold()
    except Exception:
        # No raw names, identifiers, digests or exceptions are returned.
        return hold()
