"""Offline-only frozen-ref candidate. Never dispatch or call a real host observer."""
import base64
import hashlib
import importlib.util
import pathlib
import re
import subprocess
import textwrap
import unittest

HERE = pathlib.Path(__file__).parent
SOURCE = HERE / "pm035-frozen-host-census-01.py"
FIXTURE = HERE / "pm035-frozen-host-census-01.yml"
SOURCE_SHA = "a442833086b6a150a2f15bc9462f735d2f58ec69b2ea619de4bd4a188dc635b5"
spec = importlib.util.spec_from_file_location("census", SOURCE)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
CONFIRM = "RUN-FROZEN-HOST-CENSUS-01"
OLD_WORKFLOWS = {468173982, 468529558}
CONDS = {
    "github.event_name": "workflow_dispatch",
    "github.repository": M.REPO,
    "github.ref": M.REF,
    "github.actor": M.OWNER,
    "github.triggering_actor": M.OWNER,
    "github.run_number": "1",
    "github.run_attempt": "1",
    "inputs.confirmation": CONFIRM,
}
EXPR = " && ".join(f"{key} == '{value}'" for key, value in CONDS.items())
EXPR += " && github.sha == inputs.reviewed_revision && github.workflow_sha == inputs.reviewed_revision"
HEADER = """# INERT FIXTURE: not an activated workflow. Separate owner merge and frozen-ref review required.
name: PM035 frozen host census 01 (one-shot)
"on":
  workflow_dispatch:
    inputs:
      confirmation:
        description: Explicit frozen host census only; no browser, provider or installation
        type: choice
        required: true
        options:
          - DO-NOT-RUN
          - RUN-FROZEN-HOST-CENSUS-01
        default: DO-NOT-RUN
      reviewed_revision:
        description: Exact SHA of the fixed test branch, NOT main
        type: string
        required: true
        default: ''
permissions: {}
concurrency:
  group: pm035-frozen-host-census-01
  cancel-in-progress: false
jobs:
  host-census:
    if: ${{ false && """ + EXPR + """ }}
    runs-on: ubuntu-24.04
    timeout-minutes: 3
    steps:
      - name: Sealed sanitized census only
        shell: bash
        env:
          PM035_REVIEWED_REVISION: ${{ inputs.reviewed_revision }}
          PM035_CONFIRMATION: ${{ inputs.confirmation }}
        run: |
"""
SCRIPT_HEAD = """set -euo pipefail
umask 077
exec 2>/dev/null
[[ "${PM035_CONFIRMATION:-}" == RUN-FROZEN-HOST-CENSUS-01 ]]
[[ "${PM035_REVIEWED_REVISION:-}" =~ ^[a-f0-9]{40}$ ]]
[[ "${GITHUB_SHA:-}" == "$PM035_REVIEWED_REVISION" ]]
[[ "${GITHUB_WORKFLOW_SHA:-}" == "$PM035_REVIEWED_REVISION" ]]
[[ "${GITHUB_REF:-}" == refs/heads/ci/pm035-host-census-frozen-01 ]]
test -x /usr/bin/python3.12
stage="$(/usr/bin/mktemp -d "${RUNNER_TEMP:?}/pm035-frozen-host.XXXXXXXX")"
trap '/usr/bin/rm -rf -- "$stage"' EXIT
cd -- "$stage"
/usr/bin/base64 --decode > census.py <<'SEALED_CENSUS'
"""
SCRIPT_TAIL = """SEALED_CENSUS
printf '%s  census.py\\n' '""" + SOURCE_SHA + """' | /usr/bin/sha256sum --check --status
/usr/bin/python3.12 -I -S -B census.py --reviewed-revision "$PM035_REVIEWED_REVISION" --reviewed-scope PM035-HOST-CENSUS-FROZEN-01
"""


def expected_fixture(source):
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("source drift")
    encoded = "\n".join(textwrap.wrap(base64.b64encode(source).decode("ascii"), 76)) + "\n"
    return (HEADER + textwrap.indent(SCRIPT_HEAD + encoded + SCRIPT_TAIL, " " * 10)).encode("ascii")


def proposed_projection(source):
    """Pure bytes only. No path, workflow, branch or dispatch mutation."""
    inert = expected_fixture(source)
    seam = b"    if: ${{ false && github.event_name"
    if inert.count(seam) != 1:
        raise ValueError("seam drift")
    header = b"# INERT FIXTURE: not an activated workflow. Separate owner merge and frozen-ref review required."
    active_header = b"# OWNER-APPROVED ONE-SHOT ONLY: separate frozen-ref review required before dispatch."
    if inert.count(header) != 1:
        raise ValueError("header drift")
    return inert.replace(header, active_header, 1).replace(seam, b"    if: ${{ github.event_name", 1)


def model_eligible(v):
    sha = v.get("inputs.reviewed_revision")
    return (all(v.get(k) == val for k, val in CONDS.items()) and M.sha40(sha)
            and v.get("github.sha") == sha and v.get("github.workflow_sha") == sha)


def review_model(v, now):
    """Synthetic external evidence model, never a dispatch authorizer.
    Future operator review must authenticate the actual evidence independently.
    """
    exact = {"repository", "visibility", "workflowId", "workflowPath", "registeredState",
             "ref", "reviewedRevision", "refBefore", "refAfter", "currentMain",
             "defaultWorkflowSha256", "branchWorkflowSha256", "sourceSha256",
             "runnerLabel", "runCount", "runCensusComplete", "observedAt", "ownerScope"}
    if type(v) is not dict or set(v) != exact:
        return "HOLD"
    if not (type(now) is int and type(v["observedAt"]) is int and 0 <= now-v["observedAt"] <= 300):
        return "HOLD"
    sha = v["reviewedRevision"]
    expected = hashlib.sha256(proposed_projection(SOURCE.read_bytes())).hexdigest()
    if not (M.sha40(sha) and M.sha40(v["currentMain"]) and v["refBefore"] == sha == v["refAfter"]
            and v["repository"] == M.REPO and v["visibility"] == "public"
            and type(v["workflowId"]) is int and v["workflowId"] > 0 and v["workflowId"] not in OLD_WORKFLOWS
            and v["workflowPath"] == M.WORKFLOW and v["registeredState"] == "active"
            and v["ref"] == M.REF and v["defaultWorkflowSha256"] == expected == v["branchWorkflowSha256"]
            and v["sourceSha256"] == SOURCE_SHA and v["runnerLabel"] == "ubuntu-24.04"
            and type(v["runCount"]) is int and v["runCount"] == 0 and v["runCensusComplete"] is True
            and v["ownerScope"] == M.SCOPE):
        return "HOLD"
    return "FROZEN_REVIEW_MATCH_UNATTESTED"


def env():
    return {"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":M.REPO,"GITHUB_REF":M.REF,
            "GITHUB_EVENT_NAME":"workflow_dispatch","GITHUB_ACTOR":M.OWNER,
            "GITHUB_TRIGGERING_ACTOR":M.OWNER,"GITHUB_RUN_NUMBER":"1","GITHUB_RUN_ATTEMPT":"1",
            "GITHUB_WORKFLOW_REF":f"{M.REPO}/{M.WORKFLOW}@{M.REF}",
            "GITHUB_SHA":"a"*40,"GITHUB_WORKFLOW_SHA":"a"*40,
            "RUNNER_ENVIRONMENT":"github-hosted","RUNNER_OS":"Linux","RUNNER_ARCH":"X64",
            "ImageOS":"ubuntu24","ImageVersion":"20261226.1.1","GITHUB_RUN_ID":"999999999",
            "SYNTHETIC_UNRELATED":"NOT-A-REAL-SECRET"}


def facts():
    return {"machine":"x86_64","uidClass":"nonroot","pythonVersion":"3.12.16",
            "nodeExecutablePresent":True,"dockerExecutablePresent":True,"timeoutExecutablePresent":True}


def review():
    h=hashlib.sha256(proposed_projection(SOURCE.read_bytes())).hexdigest()
    return {"repository":M.REPO,"visibility":"public","workflowId":777777,
            "workflowPath":M.WORKFLOW,"registeredState":"active","ref":M.REF,
            "reviewedRevision":"a"*40,"refBefore":"a"*40,"refAfter":"a"*40,"currentMain":"b"*40,
            "defaultWorkflowSha256":h,"branchWorkflowSha256":h,"sourceSha256":SOURCE_SHA,
            "runnerLabel":"ubuntu-24.04","runCount":0,"runCensusComplete":True,
            "observedAt":1000,"ownerScope":M.SCOPE}


class Tests(unittest.TestCase):
    def test_exact_inert_fixture_and_activation_seam(self):
        actual=FIXTURE.read_bytes()
        self.assertEqual(actual, expected_fixture(SOURCE.read_bytes()))
        self.assertEqual(actual.count(b"    if: ${{ false && github.event_name"),1)
        active = proposed_projection(SOURCE.read_bytes())
        self.assertEqual(active.replace(
            b"# OWNER-APPROVED ONE-SHOT ONLY: separate frozen-ref review required before dispatch.",
            b"# INERT FIXTURE: not an activated workflow. Separate owner merge and frozen-ref review required.", 1
        ).replace(b"    if: ${{ github.event_name",b"    if: ${{ false && github.event_name",1),actual)
        self.assertEqual(active.split(b"        run: |\n",1)[1],actual.split(b"        run: |\n",1)[1])

    def test_exact_seal_and_shell_syntax(self):
        script=textwrap.dedent(FIXTURE.read_text().split("        run: |\n",1)[1])
        enc=script.split("<<'SEALED_CENSUS'\n",1)[1].split("\nSEALED_CENSUS\n",1)[0]
        self.assertEqual(base64.b64decode(enc.replace("\n",""),validate=True),SOURCE.read_bytes())
        self.assertLess(script.index("sha256sum --check --status"),script.index("python3.12 -I -S -B"))
        self.assertEqual(subprocess.run(["bash","-n"],input=script,text=True,capture_output=True).returncode,0)
        with self.assertRaises(ValueError):
            expected_fixture(SOURCE.read_bytes()+b"x")

    def test_modeled_guard_rejects_main_and_wrong_revision(self):
        v={**CONDS,"inputs.reviewed_revision":"a"*40,"github.sha":"a"*40,"github.workflow_sha":"a"*40}
        self.assertTrue(model_eligible(v))
        for k in v:
            self.assertFalse(model_eligible({**v,k:"unexpected"}))
            self.assertFalse(model_eligible({key:val for key,val in v.items() if key != k}))
        self.assertFalse(model_eligible({**v,"github.ref":"refs/heads/main"}))

    def test_review_main_motion_not_a_failure(self):
        v=review()
        self.assertEqual(review_model(v,1000),"FROZEN_REVIEW_MATCH_UNATTESTED")
        self.assertEqual(review_model({**v,"currentMain":"c"*40},1200),"FROZEN_REVIEW_MATCH_UNATTESTED")
        self.assertEqual(review_model({**v,"refAfter":"c"*40},1200),"HOLD")

    def test_review_mutations_hold(self):
        v=review()
        for k in v:
            self.assertEqual(review_model({key:val for key,val in v.items() if key != k},1000),"HOLD",k)
            if k != "currentMain":
                self.assertEqual(review_model({**v,k:"unexpected"},1000),"HOLD",k)
        for k,val in (("workflowId",468529558),("workflowId",468173982),("runCount",1),
                      ("runCount",False),("runCensusComplete",False),("ref","refs/heads/main"),
                      ("visibility","private"),("ownerScope","RUN-BROWSER"),("observedAt",1001)):
            self.assertEqual(review_model({**v,k:val},1000),"HOLD")
        self.assertEqual(review_model(v,1301),"HOLD")
        self.assertEqual(review_model({**v,"raw":"extra"},1000),"HOLD")

    def test_gate_mutations_denied_before_observation(self):
        for k in env():
            if k=="SYNTHETIC_UNRELATED":
                continue
            with self.subTest(key=k):
                with self.assertRaises(ValueError):
                    M.collect({**env(),k:"invalid"},"a"*40,M.SCOPE,lambda:self.fail("host observed"))
                with self.assertRaises(ValueError):
                    M.collect({key:val for key,val in env().items() if key!=k},"a"*40,M.SCOPE,lambda:self.fail("host observed"))

    def test_retired_run_main_retry_and_scope_denials(self):
        for k,val in (("GITHUB_REF","refs/heads/main"),("GITHUB_RUN_ATTEMPT","2"),
                      ("GITHUB_RUN_NUMBER","2"),("GITHUB_WORKFLOW_REF",f"{M.REPO}/.github/workflows/pm035-v3-host-census.yml@refs/heads/main"),
                      *[("GITHUB_RUN_ID",r) for r in M.HISTORICAL_RUN_IDS]):
            with self.assertRaises(ValueError):
                M.collect({**env(),k:val},"a"*40,M.SCOPE,lambda:self.fail("host observed"))
        for revision,scope in (("b"*40,M.SCOPE),("a"*40,"PM035-HOST-CENSUS-ONLY-V3")):
            with self.assertRaises(ValueError):
                M.collect(env(),revision,scope,lambda:self.fail("host observed"))

    def test_sanitized_receipt_is_not_authority(self):
        r=M.collect(env(),"a"*40,M.SCOPE,facts)
        self.assertEqual(r["identity"]["ref"],M.REF)
        self.assertEqual(r["identity"]["reviewedRevision"],"a"*40)
        self.assertEqual(r["release"],"HOLD")
        self.assertNotIn(b"NOT-A-REAL-SECRET",M.encode(r))
        self.assertLessEqual(len(M.encode(r)),8192)
        for k in ("explicitProviderCalls","browserStarts","installations","containerStarts","captures","rawArtifactUploads"):
            self.assertEqual(r[k],0)
        for k in ("isolationVerified","runtimeQualified","browserAuthorized","acquisitionAuthorized"):
            self.assertIs(r[k],False)

    def test_invalid_facts_and_size(self):
        for altered in ({**facts(),"machine":"arm64"},{**facts(),"extra":"denied"},
                        {**facts(),"dockerExecutablePresent":1}):
            with self.assertRaises(ValueError):
                M.collect(env(),"a"*40,M.SCOPE,lambda:altered)
        with self.assertRaises(ValueError):
            M.encode({"extra":"x"*8192})


if __name__=="__main__":
    unittest.main(verbosity=2)
