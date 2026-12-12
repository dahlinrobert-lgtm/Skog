"""Validate expected runner context; not independent attestation or live authorization."""
import re

REPOSITORY = "dahlinrobert-lgtm/Skog"
WORKFLOW_REF = REPOSITORY + "/.github/workflows/sentinel-v2-capture.yml@refs/heads/main"

def context(env, checkout_sha):
    expected = {"GITHUB_ACTIONS":"true", "GITHUB_REPOSITORY":REPOSITORY,
                "GITHUB_REF":"refs/heads/main", "GITHUB_EVENT_NAME":"workflow_dispatch",
                "GITHUB_WORKFLOW_REF":WORKFLOW_REF}
    if any(env.get(k) != v for k,v in expected.items()):
        raise ValueError("unexpected workflow context")
    sha = env.get("GITHUB_SHA","")
    if not re.fullmatch(r"[0-9a-f]{40}",sha) or sha != checkout_sha or env.get("GITHUB_WORKFLOW_SHA") != sha:
        raise ValueError("checkout or workflow revision mismatch")
    values = {}
    for key in ("GITHUB_RUN_ID","GITHUB_RUN_ATTEMPT"):
        value = env.get(key,"")
        if not re.fullmatch(r"[1-9][0-9]{0,19}",value):
            raise ValueError("invalid run context")
        values[key] = int(value)
    return {"repository":REPOSITORY,"workflow_ref":WORKFLOW_REF,
            "commit_sha":sha,"run_id":values["GITHUB_RUN_ID"],
            "run_attempt":values["GITHUB_RUN_ATTEMPT"]}
