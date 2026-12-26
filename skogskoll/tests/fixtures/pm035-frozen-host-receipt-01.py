"""Pure offline receipt check. Declared binding is not authenticated evidence.
No network, host observation, dispatch, installation, or release authority.
"""
import hashlib
import json
import re

REPO = "dahlinrobert-lgtm/Skog"
OWNER = "dahlinrobert-lgtm"
REF = "refs/heads/ci/pm035-host-census-frozen-01"
PATH = ".github/workflows/pm035-frozen-host-census-01.yml"
SCHEMA = "pm035-github-host-census-frozen-01"
SCOPE = "PM035-HOST-CENSUS-FROZEN-01"
PLAN_SHA = "93b932023b7e65fa76e6546c432813cb12d236f3070752e439c19cc1548375d2"
SOURCE_SHA = "a442833086b6a150a2f15bc9462f735d2f58ec69b2ea619de4bd4a188dc635b5"
WORKFLOW_SHA = "d82e49a7dae3d4c57f24e5ce377d104d9602a211f5aa46d677da9159dde9f44f"
OLD_RUNS = {"51807273712", "51965741410", "51966666410"}
OLD_JOBS = {"160163926944", "160668973312", "160669159928", "160671949038"}
OLD_WORKFLOWS = {"468173982", "468529558"}
BIND_KEYS = {"repository","visibility","workflowId","workflowPath","workflowSha256",
             "sourceSha256","defaultWorkflowSha256AtReview","reviewedRevision","refBefore","refAfter",
             "ref","event","actor","triggeringActor","runId","runNumber","runAttempt","runStatus",
             "runConclusion","headSha","jobId","jobRunId","jobName","jobStatus","jobConclusion",
             "runnerId","runnerLabel","zeroRunCensusBefore","runCensusComplete","ownerScope","receiptSha256"}
ZERO_KEYS = {"explicitProviderCalls","browserStarts","installations","containerStarts","captures","rawArtifactUploads"}
FALSE_KEYS = {"isolationVerified","runtimeQualified","browserAuthorized","acquisitionAuthorized"}
FACT_KEYS = {"machine","uidClass","pythonVersion","nodeExecutablePresent","dockerExecutablePresent","timeoutExecutablePresent"}


def require(ok):
    if not ok:
        raise ValueError("receipt or declaration rejected")


def exact(v, keys):
    require(type(v) is dict and set(v) == set(keys))


def hexstr(v, n):
    return isinstance(v,str) and re.fullmatch(r"[a-f0-9]{"+str(n)+r"}",v) is not None


def positive(v):
    return isinstance(v,str) and re.fullmatch(r"[1-9][0-9]{0,15}",v) is not None


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")+b"\n"


def hold(status, missing=None):
    return {"status":status,"missing":missing or [],"externalBindingAuthenticated":False,
            "hostQualified":False,"runtimeQualified":False,"osNoEgressVerified":False,
            "browserAuthorized":False,"metadataAuthorized":False,"acquisitionAuthorized":False,
            "hostingAuthorized":False,"publicationAuthorized":False,"actualBrowserRuns":0,"release":"HOLD"}


def inspect(binding=None, raw=None):
    if binding is None and raw is None:
        return hold("MISSING_CENSUS")
    exact(binding,BIND_KEYS)
    b=binding
    for k,v in {"repository":REPO,"visibility":"public","workflowPath":PATH,
                "workflowSha256":WORKFLOW_SHA,"sourceSha256":SOURCE_SHA,
                "defaultWorkflowSha256AtReview":WORKFLOW_SHA,"ref":REF,"event":"workflow_dispatch",
                "actor":OWNER,"triggeringActor":OWNER,"runStatus":"completed","runConclusion":"success",
                "jobName":"host-census","jobStatus":"completed","jobConclusion":"success",
                "runnerLabel":"ubuntu-24.04","ownerScope":SCOPE}.items():
        require(b[k]==v)
    for k in ("workflowId","runId","jobId","jobRunId","runnerId"):
        require(positive(b[k]))
    require(b["workflowId"] not in OLD_WORKFLOWS and b["runId"] not in OLD_RUNS and b["jobId"] not in OLD_JOBS
            and b["jobRunId"]==b["runId"])
    require(type(b["runNumber"]) is int and b["runNumber"]==1 and type(b["runAttempt"]) is int and b["runAttempt"]==1)
    require(b["runCensusComplete"] is True and type(b["zeroRunCensusBefore"]) is int and b["zeroRunCensusBefore"]==0)
    rev=b["reviewedRevision"]
    require(hexstr(rev,40) and b["refBefore"]==rev==b["refAfter"]==b["headSha"])
    require(type(raw) is bytes and 0<len(raw)<=8192 and hexstr(b["receiptSha256"],64))
    require(hashlib.sha256(raw).hexdigest()==b["receiptSha256"])
    try:
        r=json.loads(raw.decode("ascii"))
        require(canonical(r)==raw)
    except (UnicodeError,TypeError,ValueError,RecursionError):
        raise ValueError("receipt or declaration rejected") from None
    exact(r,{"schema","scope","portalPlanSha256","identity","facts","release"}|ZERO_KEYS|FALSE_KEYS)
    for k,v in {"schema":SCHEMA,"scope":SCOPE,"portalPlanSha256":PLAN_SHA,"release":"HOLD"}.items():
        require(r[k]==v)
    for k in ZERO_KEYS:
        require(type(r[k]) is int and r[k]==0)
    for k in FALSE_KEYS:
        require(r[k] is False)
    i=r["identity"]
    expected={"repository":REPO,"ref":REF,"event":"workflow_dispatch","actor":OWNER,
              "triggeringActor":OWNER,"runNumber":1,"runAttempt":1,"runId":b["runId"],
              "reviewedRevision":rev,"workflowPath":PATH,"workflowCommit":rev,
              "runnerEnvironment":"github-hosted","runnerOS":"Linux","runnerArch":"X64","imageOS":"ubuntu24"}
    exact(i,set(expected)|{"imageVersion"})
    for k,v in expected.items():
        require(i[k]==v and type(i[k]) is type(v))
    require(isinstance(i["imageVersion"],str) and re.fullmatch(r"[0-9]{8}\.[0-9]{1,6}\.[0-9]{1,6}",i["imageVersion"]) is not None)
    f=r["facts"]
    exact(f,FACT_KEYS)
    require(f["machine"]=="x86_64" and f["uidClass"] in ("root","nonroot") and isinstance(f["pythonVersion"],str)
            and re.fullmatch(r"3\.[0-9]{1,2}\.[0-9]{1,3}",f["pythonVersion"]) is not None)
    tools=("nodeExecutablePresent","dockerExecutablePresent","timeoutExecutablePresent")
    require(all(type(f[k]) is bool for k in tools))
    missing=[k for k in tools if not f[k]]
    if f["uidClass"]!="nonroot":
        missing.append("nonroot_host_uid")
    result=hold("HOST_REQUIREMENTS_MISSING_UNATTESTED" if missing else "CENSUS_BYTES_MATCH_UNATTESTED",missing)
    return {**result,"receiptSha256":b["receiptSha256"],"receiptBytes":len(raw),"runId":b["runId"],"jobId":b["jobId"]}
