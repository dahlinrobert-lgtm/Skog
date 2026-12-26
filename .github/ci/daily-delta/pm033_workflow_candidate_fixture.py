"""Validate inert PM-033 workflow-shaped JSON, never execute a workflow.

Strict allowlist tied to current reviewed Git blobs. Not an Actions parser,
hosted execution proof, provider isolation or real activation approval.
"""
import json
from copy import deepcopy

from pm033_activation_fixture import SOURCES, MAIN, git_blob
from national_partial_custody_fixture import canonical

SCHEMA = "pm033-inert-workflow-candidates-v1"
MAX_BYTES = 32768
TEST_IF = "github.event_name == 'pull_request' || github.event_name == 'push' || github.event_name == 'workflow_dispatch'"
BASE_STEPS = [
    {"uses": "actions/checkout@v4", "with": {"persist-credentials": False}},
    {"uses": "actions/setup-python@v5", "with": {"python-version": "3.12"}},
]
REVIEWED = {
    ".github/workflows/national-monitor.yml": "ac5845c2bbe1d1882eba04421ea3db1c79fbbe9b",
    ".github/workflows/collect-samrad.yml": "13153bcc98b8f5176d89de0695ef7219b3335d99",
    ".github/workflows/monitor.yml": "020525ec982ce1f23aa5dde7add7a4dc9f617971",
    ".github/workflows/skogsstyrelsen-monthly-source-audit.yml": "1f85b3e00765fb181ae4dd18e99a2c06aedfc50b",
    ".github/workflows/national-harvest-worm-auto-lock.yml": "ff436d8b0d8f91e51481d57e3c26d7c978b018dc",
    ".github/workflows/skogskoll-source-probe.yml": "3725fcb3df6dc25c9775ae25df663359741a1b43",
    ".github/workflows/national-harvest-event-pilot.yml": "4a3cafe84f03f5c35d3623b534e58a335e15d9f9",
    ".github/workflows/national-archive-readonly-audit.yml": "377764325cf763330b5c214dc23e659d4d731890",
    ".github/workflows/national-harvest-event-pilot-tests.yml": "0d51b3e6300020822999a6aed997873d5014b91e",
    ".github/workflows/skogskoll-customer-ui-tests.yml": "64884c0b40cf1ff0a2b74ce1e63ac8dd44afae70",
    ".github/workflows/lantmateriet-gpkg-tests.yml": "b49a2eef346ac8c2e5f758ddc8db563e3d2fd1df",
    ".github/workflows/completed-snapshot-store-tests.yml": "6655f81ce4fd79231fc93500f093c5f042007027",
    ".github/workflows/test-completed-evidence-transitions.yml": "a7a526483daa2e0f45b32db2e9301abc72572730",
}
DIAGNOSTIC_PATHS = [
    ".github/ci/daily-delta/national_partial_diagnostic_fixture.py",
    ".github/ci/daily-delta/test_national_partial_diagnostic_fixture.py",
    ".github/ci/daily-delta/pm033_workflow_candidates.json",
    ".github/ci/daily-delta/pm033_workflow_candidate_fixture.py",
    ".github/ci/daily-delta/test_pm033_workflow_candidate_fixture.py",
]
COMMON_ARCHIVE = ["authorized_run","qualified_private_custody","independent_checkpoint",
                  "separate_archive_write_authority"]


def _unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate candidate key")
        out[k]=v
    return out


def _reject_constant(_):
    raise ValueError("nonfinite JSON")


def _decode(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("candidate byte envelope")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                      parse_constant=_reject_constant)


def _same(got, expected, reason):
    if canonical(got) != canonical(expected):
        raise ValueError(reason)


def expected_candidate(kind):
    if kind == "planned":
        source="fixture-planned"
        scope="national-planned-notifications"
        live=".github/workflows/national-monitor.yml"
        group="national-planned-harvest-archive"
        commands=["python -m pip install -r requirements.txt",
                  "python -m unittest discover -s tests -p 'test_monitor_national.py' -v"]
        future={"collector":"scripts/monitor_national.py",
                "failure_artifact":{"name":"national-scan-failure-diagnostics",
                                    "path":"national-scan-diagnostics.json","retention_days":30},
                "archive_paths":["data/national/latest-manifest.json","data/national/snapshots"],
                "activation":"HOLD",
                "archive_requires":[COMMON_ARCHIVE[0],"complete_stable_inventory",*COMMON_ARCHIVE[1:]]}
    elif kind == "samrad":
        source="fixture-samrad"
        scope="regional-samrad-pilot"
        live=".github/workflows/collect-samrad.yml"
        group="samrad-pilot-archive"
        commands=["python -m pip install -r requirements.txt",
                  "python -m unittest discover -s tests -p 'test_collect_samrad.py' -v\n"
                  "python -m unittest discover -s tests -p 'test_harvest_event_bundle.py' -v"]
        future={"collector":"scripts/collect_samrad.py","failure_artifact":None,
                "archive_paths":["data/samrad_latest.json","data/samrad_latest_manifest.json",
                                 "data/harvest_event_bundle.json","docs/data/harvest_event_bundle.json",
                                 "data/samrad_snapshots"],"activation":"HOLD",
                "archive_requires":[COMMON_ARCHIVE[0],"complete_configured_scope",
                                    *COMMON_ARCHIVE[1:3],"separate_event_bundle_review",
                                    COMMON_ARCHIVE[3]]}
    elif kind == "diagnostic":
        source=live=None
        scope="national-planned-final-id-diagnostic"
        group="pm033-final-inventory-diagnostic-test-only"
        commands=["python -B -m unittest discover -s .github/ci/daily-delta -p 'test_national_partial_diagnostic_fixture.py' -v"]
        future={"collector":None,"failure_artifact":None,"archive_paths":[],
                "activation":"HOLD","archive_requires":[]}
    else:
        raise ValueError("unknown candidate")
    sha=REVIEWED[live] if live else None
    paths=list(SOURCES[source][2]) if source else DIAGNOSTIC_PATHS.copy()
    # Independent reviewed scope and exact allowed command/trigger shape.
    return {"source_scope":scope,"source_fixture":source,"reviewed_live_path":live,
            "reviewed_live_blob":sha,"future_collection":future,
            "workflow_shape":{"name":f"PM033 {kind} test-only candidate",
                "on":{"pull_request":{"paths":paths},"push":{"branches":["main"],"paths":paths},
                      "workflow_dispatch":{}},
                "permissions":{"contents":"read"},
                "concurrency":{"group":group,"cancel-in-progress":False},
                "jobs":{"test":{"if":TEST_IF,"runs-on":"ubuntu-latest","timeout-minutes":30,
                                "steps":deepcopy(BASE_STEPS)+[{"run":c} for c in commands]}}}}


def validate(raw, reviewed_workflows):
    if type(reviewed_workflows) is not dict or set(reviewed_workflows) != set(REVIEWED):
        raise ValueError("reviewed workflow roster mismatch")
    for path,sha in REVIEWED.items():
        if git_blob(reviewed_workflows[path]) != sha:
            raise ValueError("reviewed workflow drift: "+path)
    bundle=_decode(raw)
    expected={"schema":SCHEMA,"deployable":False,"dispatch_allowed":False,"phase":"test_only_candidate",
              "candidates":{kind:expected_candidate(kind) for kind in ("planned","samrad","diagnostic")}}
    _same(bundle,expected,"candidate shape/permissions/trigger or gate mismatch")
    return {"status":"VERIFIED_INERT_FIXTURE","candidate_count":3,
            "reviewed_workflow_count":len(REVIEWED),"deployable":False,
            "dispatch_allowed":False,"actual_source_requests":0,
            "archive_changed":False,"production_authority":False}


def candidate_route(raw, reviewed_workflows, *, kind, event, ref, changed_paths):
    """Only model admitted test jobs; no collecting job exists in these shapes."""
    validate(raw,reviewed_workflows)
    model=expected_candidate(kind)["workflow_shape"]
    if (type(changed_paths) is not list or any(type(p) is not str for p in changed_paths)
            or type(event) is not str or type(ref) is not str):
        raise ValueError("invalid modeled event facts")
    paths=set(model["on"]["pull_request"]["paths"])
    if event=="pull_request":
        status="TEST_ONLY" if paths & set(changed_paths) else "NOT_TRIGGERED"
    elif event=="push":
        status="TEST_ONLY" if ref==MAIN and paths & set(changed_paths) else "NOT_TRIGGERED"
    elif event=="workflow_dispatch":
        status="TEST_ONLY"
    elif event=="schedule":
        status="NOT_TRIGGERED"
    else:
        status="HOLD_UNKNOWN_EVENT"
    return {"status":status,"collection_job_exists":False,"dispatch_allowed":False,
            "production_authority":False,"actual_source_requests":0}
