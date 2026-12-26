"""Bounded offline intake of read-only workflow metadata (no API calls).

Reported per-workflow state is distinct from repository enablement, effective
permissions, dependency closure and run-list completeness. No decision here
provides operational authority or attests that caller evidence is authentic.
"""
from pm033_pause_drain_fixture import ROSTER, LIVE_STATES
from pm033_workflow_candidate_fixture import REVIEWED
from pm033_activation_fixture import git_blob

# Workflow IDs observed by GET on 2026-12-26. These are identity pins,
# not secret credentials or an assumption of continuing workflow state.
WORKFLOW_IDS = {
    "national-monitor": 395483096,
    "collect-samrad": 405044649,
    "monitor": 394661472,
    "skogsstyrelsen-monthly-source-audit": 426853244,
    "skogskoll-source-probe": 395541894,
    "national-harvest-worm-auto-lock": 434026017,
    "national-harvest-event-pilot": 444689086,
    "national-archive-readonly-audit": 433834631,
}
STATE_VALUES = {"active", "disabled_manually", "disabled_inactivity",
                "disabled_fork", "deleted"}
MAX_AGE = 120
MAX_PAGES = 10
MAX_PER_PAGE = 10
MAX_RUNS = MAX_PAGES * MAX_PER_PAGE


def _exact(value, keys):
    return type(value) is dict and set(value) == set(keys)


def _nat(x):
    return type(x) is int and x >= 0


def _positive(x):
    return _nat(x) and x > 0


def _sha(x):
    return type(x) is str and len(x) == 40 and all(c in "0123456789abcdef" for c in x)


def _fresh(t, now):
    return _nat(t) and _nat(now) and 0 <= now-t <= MAX_AGE


def _path(name):
    return ".github/workflows/"+name+".yml"


def _metadata(name, row, now):
    if not _exact(row, ("id", "path", "state", "observed_at")):
        return "UNKNOWN"
    if (not _positive(row["id"]) or row["id"] != WORKFLOW_IDS[name]
            or row["path"] != _path(name) or not _fresh(row["observed_at"], now)
            or type(row["state"]) is not str or row["state"] not in STATE_VALUES):
        return "UNKNOWN"
    return row["state"]


def _run(row, status):
    if not _exact(row, ("id", "attempt", "workflow_id", "path", "status", "head_sha",
                         "conclusion")):
        return False
    if (not all(_positive(row[k]) for k in ("id", "attempt", "workflow_id"))
            or not _sha(row["head_sha"]) or row["status"] != status
            or row["conclusion"] is not None or not type(row["path"]) is str
            or not 0 < len(row["path"]) <= 256):
        return False
    for name in ROSTER:
        # Either identity implies the other; do not silently drop collisions.
        if (row["workflow_id"] == WORKFLOW_IDS[name]) != (row["path"] == _path(name)):
            return False
    return True


def _pages(pages, status, now):
    """Return consistency of supplied page set only, never actual global proof."""
    if type(pages) is not list or not 0 < len(pages) <= MAX_PAGES:
        return "MISSING_OR_BOUNDED", []
    observed = {}
    total = per = None
    for expected, p in enumerate(pages, 1):
        if not _exact(p, ("status", "page", "per_page", "total_count", "runs", "observed_at")):
            return "MALFORMED_PAGE", []
        if (p["status"] != status or not _positive(p["page"]) or p["page"] != expected
                or not _positive(p["per_page"]) or p["per_page"] > MAX_PER_PAGE
                or not _nat(p["total_count"]) or not _fresh(p["observed_at"], now)
                or type(p["runs"]) is not list or len(p["runs"]) > p["per_page"]):
            return "MALFORMED_PAGE", []
        if total is None:
            total, per = p["total_count"], p["per_page"]
        elif total != p["total_count"] or per != p["per_page"]:
            return "COUNT_OR_PAGE_DRIFT", []
        expected_count = max(0, min(per, total-(expected-1)*per))
        if (len(p["runs"]) != expected_count or
                expected > max(1, (total+per-1)//per)):
            return "COUNT_ROW_MISMATCH", []
        for row in p["runs"]:
            if not _run(row, status):
                return "MALFORMED_RUN", []
            # Current attempt listing: same run ID may not occur twice.
            if row["id"] in observed:
                return "DUPLICATE_RUN", []
            observed[row["id"]] = row
    if total > MAX_RUNS or len(observed) != total:
        return "INCOMPLETE_PAGINATION", []
    return "CONSISTENT_SUPPLIED_PAGES", list(observed.values())


def reconcile(*, revision, now, metadata_rows, pages_by_status, workflow_bytes):
    """Pure bounded reconciliation. Do not construct a pause/drain authorization."""
    source_pin_match = False
    if _sha(revision) and type(workflow_bytes) is dict and set(workflow_bytes)==set(REVIEWED):
        try:
            source_pin_match = all(git_blob(workflow_bytes[p]) == sha for p, sha in REVIEWED.items())
        except (ValueError, TypeError):
            pass
    meta = metadata_rows if type(metadata_rows) is dict else {}
    states = {name: _metadata(name, meta.get(name), now) for name in ROSTER}
    page_map = pages_by_status if type(pages_by_status) is dict else {}
    coverage = {}
    all_runs = {}
    duplicate = False
    for status in sorted(LIVE_STATES):
        coverage[status], rows = _pages(page_map.get(status), status, now)
        for row in rows:
            if row["id"] in all_runs:
                duplicate = True
            all_runs[row["id"]] = row
    complete_shape = (set(meta)==set(ROSTER) and set(page_map)==LIVE_STATES)
    consistent = (source_pin_match and complete_shape and not duplicate
                  and all(s != "UNKNOWN" for s in states.values())
                  and all(s == "CONSISTENT_SUPPLIED_PAGES" for s in coverage.values()))
    counts = {name: sum(r["workflow_id"]==WORKFLOW_IDS[name] for r in all_runs.values())
              for name in ROSTER}
    return {"status": "HOLD", "reported_workflow_states": states,
            "source_definition_pins_match": source_pin_match,
            "page_consistency": coverage, "cross_status_duplicate": duplicate,
            "supplied_pages_consistent": consistent,
            # A count from inconsistent pages must never be treated as zero.
            "listed_nonterminal_counts": counts if consistent else None,
            "queue_empty_verified": False, "actual_permissions_verified": False,
            "dependency_closure_verified": False, "actual_state_verified": False,
            "pause_allowed": False, "restore_allowed": False, "dispatch_allowed": False,
            "archive_changed": False, "source_requests": 0}
