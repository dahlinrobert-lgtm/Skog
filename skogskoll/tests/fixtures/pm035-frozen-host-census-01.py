"""Bounded PM-035 frozen-ref host-inventory candidate 01; not an isolation test.

No network, subprocess, install, Docker call, browser, checkout, artifact,
credential read or environment dump. An independently approved, sealed,
manual workflow is REQUIRED before any actual collection. This file is not
that workflow. Synthetic tests inject observations, not the live host.
"""
import argparse
import json
import os
import re
import shutil
import stat
import sys

SCHEMA = "pm035-github-host-census-frozen-01"
SCOPE = "PM035-HOST-CENSUS-FROZEN-01"
REPO = "dahlinrobert-lgtm/Skog"
WORKFLOW = ".github/workflows/pm035-frozen-host-census-01.yml"
REF = "refs/heads/ci/pm035-host-census-frozen-01"
HISTORICAL_RUN_IDS = frozenset({"51807273712", "51965741410", "51966666410"})
OWNER = "dahlinrobert-lgtm"
MAX_BYTES = 8192
PLAN_SHA = "93b932023b7e65fa76e6546c432813cb12d236f3070752e439c19cc1548375d2"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha40(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{40}", value) is not None


def positive_id(value):
    return isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,15}", value) is not None


def gate(env, reviewed_revision, scope):
    require(scope == SCOPE and sha40(reviewed_revision), "scope")
    expected = {
        "GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": REPO,
        "GITHUB_REF": REF, "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_ACTOR": OWNER, "GITHUB_TRIGGERING_ACTOR": OWNER,
        "GITHUB_RUN_NUMBER": "1", "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_WORKFLOW_REF": f"{REPO}/{WORKFLOW}@{REF}",
        "GITHUB_SHA": reviewed_revision, "GITHUB_WORKFLOW_SHA": reviewed_revision,
        "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_OS": "Linux",
        "RUNNER_ARCH": "X64", "ImageOS": "ubuntu24",
    }
    for key, value in expected.items():
        require(env.get(key) == value, "wrong execution identity")
    run_id = env.get("GITHUB_RUN_ID")
    image = env.get("ImageVersion")
    require(positive_id(run_id) and run_id not in HISTORICAL_RUN_IDS, "run identity")
    require(isinstance(image, str) and re.fullmatch(r"[0-9]{8}\.[0-9]{1,6}\.[0-9]{1,6}", image), "image version")
    return {"repository": REPO, "ref": REF, "event": "workflow_dispatch",
            "actor": OWNER, "triggeringActor": OWNER, "runNumber": 1, "runAttempt": 1,
            "runId": run_id, "reviewedRevision": reviewed_revision, "workflowPath": WORKFLOW,
            "workflowCommit": reviewed_revision, "runnerEnvironment": "github-hosted",
            "runnerOS": "Linux", "runnerArch": "X64", "imageOS": "ubuntu24", "imageVersion": image}


def available(name):
    """Only existence/type/mode via fixed executable names; no binary invocation."""
    item = shutil.which(name)
    if not item:
        return False
    try:
        return stat.S_ISREG(os.stat(item).st_mode)
    except OSError:
        return False


def observe_local():
    return {"machine": os.uname().machine, "uidClass": "root" if os.geteuid() == 0 else "nonroot",
            "pythonVersion": ".".join(map(str, sys.version_info[:3])),
            "nodeExecutablePresent": available("node"), "dockerExecutablePresent": available("docker"),
            "timeoutExecutablePresent": available("timeout")}


def collect(env, reviewed_revision, scope, observe):
    identity = gate(env, reviewed_revision, scope)  # No host read ahead of identity gate.
    facts = observe()
    require(type(facts) is dict and set(facts) == {"machine", "uidClass", "pythonVersion",
            "nodeExecutablePresent", "dockerExecutablePresent", "timeoutExecutablePresent"}, "facts shape")
    require(facts["machine"] == "x86_64", "machine mismatch")
    require(facts["uidClass"] in ("root", "nonroot"), "uid class")
    require(isinstance(facts["pythonVersion"], str) and re.fullmatch(r"3\.[0-9]{1,2}\.[0-9]{1,3}", facts["pythonVersion"]), "Python version")
    require(all(type(facts[k]) is bool for k in ("nodeExecutablePresent", "dockerExecutablePresent", "timeoutExecutablePresent")), "executable shape")
    return {"schema": SCHEMA, "scope": SCOPE, "portalPlanSha256": PLAN_SHA, "identity": identity,
            "facts": dict(facts), "explicitProviderCalls": 0, "browserStarts": 0, "installations": 0,
            "containerStarts": 0, "captures": 0, "rawArtifactUploads": 0,
            "isolationVerified": False, "runtimeQualified": False, "browserAuthorized": False,
            "acquisitionAuthorized": False, "release": "HOLD"}


def encode(report):
    result = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii") + b"\n"
    require(0 < len(result) <= MAX_BYTES, "receipt ceiling")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed-revision", required=True)
    parser.add_argument("--reviewed-scope", required=True)
    args = parser.parse_args()
    try:
        report = collect(os.environ, args.reviewed_revision, args.reviewed_scope, observe_local)
        sys.stdout.buffer.write(encode(report))
    except (ValueError, OSError, TypeError) as exc:
        # Never output raw environment values, errors, paths or facts on failure.
        print('{"release":"HOLD","status":"HOST_CENSUS_REJECTED","browserAuthorized":false}')
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
