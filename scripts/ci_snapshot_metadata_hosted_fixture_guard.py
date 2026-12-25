"""Offline-test-only hosted rehearsal guard; no provider execution route."""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

OWNER = "dahlinrobert-lgtm"
REPO = OWNER + "/Skog"
WORKFLOW_REF = REPO + "/.github/workflows/snapshot-metadata-synthetic-qualification.yml@refs/heads/main"
CONFIRMATION = "I_APPROVE_SYNTHETIC_QUALIFICATION_ONLY"
EXPECTED_TESTS = 71
MAX_FILE = 131072
PINS = {
    ".github/workflows/snapshot-metadata-observation.yml":"791235a2f43ccb50c21c1c5c68d792b28ce042f552f6f70afc5ac6decbe8f1c9",
    "scripts/ci_snapshot_metadata_completion_boundary.py":"255aa9ad3b4c73ee589764b7c6ae9b45402a23405fb0748a67c1056b24c48c7d",
    "scripts/ci_snapshot_metadata_continuation.py":"1bc08b43b518d1466af790cfa7dd33f05e85c9bc59a8dded2b473bbe91f7316a",
    "scripts/ci_snapshot_metadata_network_contract.py":"2beb040acd714729e7ee5daf6f6ffbb62c1bec07fbd3cb2ea455e1fa730f01ad",
    "scripts/ci_snapshot_metadata_observation.py":"693c216df421bc5643d07ad9c498e0f39e55bc4bd5c7d00427820acf0327723d",
    "scripts/ci_snapshot_metadata_sealed_worker.py":"8788a727d6f59144794078ad2402ec593d13b3add2de032ef302645bc5b67732",
    "tests/test_ci_snapshot_metadata_completion_boundary.py":"944fd03ca0fb5b47eaa773d22fbae97ab30a8015d35df54f933a8bbbbc688191",
    "tests/test_ci_snapshot_metadata_continuation.py":"7326893805234072b731e00bd41a905f6a569aebf9463afbfe69f03a86edbaa4",
    "tests/test_ci_snapshot_metadata_network_contract.py":"a5587492cf3e7802861cc0bc4a10f5dbdb9ac0e9725e36c33225acc5c981cd29",
    "tests/test_ci_snapshot_metadata_observation.py":"544c425da8299bc2e91138fa0c9d302c6e1330e4dc867e37adc6ad4aeeddba26",
    "tests/test_ci_snapshot_metadata_sealed_worker.py":"21e3f2944bf5481725696de0447978d0c6731c16fedb763a441688e0f8fc1786",
    ".github/ci/snapshot-metadata-observation-ledger.json":"d13d33ce7eaa4aa764866c6a2d147db12a560ad8c526d6168b596ecd7f8889c9",
}
TEST_MODULES=tuple(Path(p).stem for p in PINS if p.startswith("tests/"))
DENIALS={k:False for k in ("artifact_bytes_verified","dependency_graph_verified",
  "security_review_complete","installation_authorized","workflow_change_authorized",
  "external_observation_authorized","live_tls_verified","wire_bytes_verified",
  "live_io_deadline_verified","owner_authenticated","historical_custody_verified")}

def validated_context(env, checkout_sha):
    fixed={"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":REPO,
           "GITHUB_REPOSITORY_OWNER":OWNER,"GITHUB_ACTOR":OWNER,
           "GITHUB_TRIGGERING_ACTOR":OWNER,"GITHUB_REF":"refs/heads/main",
           "GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_RUN_ATTEMPT":"1",
           "GITHUB_WORKFLOW_REF":WORKFLOW_REF,"CONFIRMATION":CONFIRMATION}
    if any(env.get(k)!=v for k,v in fixed.items()):
        raise ValueError("context mismatch")
    sha=env.get("GITHUB_SHA","")
    run=env.get("GITHUB_RUN_ID","")
    if not re.fullmatch(r"[0-9a-f]{40}",sha) or not re.fullmatch(r"[1-9][0-9]{0,19}",run):
        raise ValueError("invalid run identity")
    if env.get("APPROVED_REVISION")!=sha or checkout_sha!=sha:
        raise ValueError("revision mismatch")
    # Runner claims are not independently authenticated by this Python function.
    return {"repository":REPO,"revision":sha,"run_id":run,"run_attempt":1,
            "context_matched":True}

def verify_pins(root):
    for rel,digest in PINS.items():
        path=root/rel
        if not path.is_file() or path.is_symlink():
            raise ValueError("required file missing")
        with open(path,"rb") as f:raw=f.read(MAX_FILE+1)
        if len(raw)>MAX_FILE or hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("reviewed bytes mismatch")

def run_suite(root):
    verify_pins(root)
    sys.path[:0]=[str(root),str(root/"tests")]
    try:
        # Fixed names only; never discover unrelated test files.
        suite=unittest.TestLoader().loadTestsFromNames(TEST_MODULES)
        if suite.countTestCases()!=EXPECTED_TESTS:
            raise ValueError("test cohort mismatch")
        result=unittest.TextTestRunner(stream=io.StringIO(),verbosity=0).run(suite)
        counts={"tests_run":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),
                "skipped":len(result.skipped),"expected_failures":len(result.expectedFailures),
                "unexpected_successes":len(result.unexpectedSuccesses)}
        passed=(counts["tests_run"]==EXPECTED_TESTS and all(v==0 for k,v in counts.items() if k!="tests_run"))
        return {**counts,"synthetic_tests_passed":passed}
    finally:
        del sys.path[:2]

def main(argv=None):
    if (sys.argv[1:] if argv is None else argv)!=["--execute-reviewed-synthetic"]:
        print(json.dumps({"status":"HOLD_NOT_EXECUTED",**DENIALS}));return 2
    root=Path(__file__).resolve().parents[1]
    try:
        head=subprocess.run(["git","rev-parse","HEAD"],cwd=root,check=True,
                            capture_output=True,text=True,timeout=5).stdout.strip()
        context=validated_context(os.environ,head)
        counts=run_suite(root)
        result={"status":"HOLD_SYNTHETIC_HOSTED_PASS" if counts["synthetic_tests_passed"] else "HOLD_SYNTHETIC_HOSTED_FAIL",
                **context,**counts,**DENIALS}
        print(json.dumps(result,sort_keys=True))
        return 0 if counts["synthetic_tests_passed"] else 2
    except (ValueError,TypeError,OSError,subprocess.SubprocessError):
        print(json.dumps({"status":"HOLD_SYNTHETIC_GUARD_REFUSED",**DENIALS}));return 2

if __name__=="__main__":
    raise SystemExit(main())
