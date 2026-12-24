"""Offline documentary census intake, never a permission or readiness verifier.

Only fixed sanitized status codes are accepted. Owner and connector channels
are separated by the caller, not authenticated by this module. The context pins
and clock are caller supplied. No raw screenshots, credentials, URLs, network,
storage, provider calls, or claims of effective denial are handled here.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import re

SCHEMA = "pm036-scope-census-v1"
WORKSPACE = "Skogssikt AI"
REPOSITORY_ID = 1503434851  # public review repo, not a credential
MAX_BYTES = 16384
MAX_AGE_SECONDS = 86400  # proposed documentary rehearsal window, not a grant TTL
UNKNOWN = "unknown"
_SHA = re.compile(r"[0-9a-f]{40}")
_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")

# Fixed field ID, associated readiness gate, accepted non-unknown codes,
# expected documentary profile (not operational requirements), channel scope.
# A shared native app may differ. Never change it automatically or treat
# a reported expected value as proof of the required isolated future route.
@dataclass(frozen=True)
class Field:
    name: str
    gate: str
    values: tuple[str, ...]
    expected: tuple[str, ...]
    owner: bool = True
    connector: bool = False


FIELDS = (
    Field("workspace_selected", "RG02", ("skogssikt_ai", "other"), ("skogssikt_ai",)),
    Field("workspace_github_mode", "RG02", ("restricted", "allowed", "blocked"), ("restricted",)),
    Field("workspace_allowlist", "RG02", ("three_expected_only", "different", "partial"), ("three_expected_only",)),
    Field("workspace_catalog", "RG02", ("historical_19_28", "different", "partial"), ("historical_19_28",)),
    Field("default_workspace_github", "RG02", ("allowed", "restricted", "blocked"), ("allowed",)),
    Field("connection_status", "RG02", ("valid", "invalid", "not_connected"), ("valid",)),
    Field("connection_scope", "RG02", ("workspace", "organization", "unclear"), ("workspace",)),
    Field("model_selection", "RG02", ("visible", "not_visible"), ("visible",)),
    Field("read_resource_policy", "RG02", ("explicitly_blocked", "allowed", "not_listed"), ("explicitly_blocked",)),
    Field("app_identity", "RG04", ("mistral_identified", "other_or_ambiguous"), ("mistral_identified",)),
    Field("app_repo_scope", "RG04", ("review_only", "selected_review_public_read", "includes_other", "review_missing"), ("review_only",)),
    Field("app_permissions", "RG04", ("read_only", "write_or_admin", "mixed_or_unclear"), ("read_only",)),
    Field("alternate_routes", "RG04", ("none_reported", "present"), ("none_reported",)),
    Field("ruleset_default_active", "RG05", ("yes", "no"), ("yes",), connector=True),
    Field("ruleset_update_delete_nonff", "RG05", ("all_present", "not_all_present"), ("all_present",), connector=True),
    Field("ruleset_bypass_actors", "RG05", ("none_reported", "present"), ("none_reported",), connector=True),
    Field("branch_protected", "RG05", ("yes", "no"), ("yes",), connector=True),
    Field("main_tree_workflows", "RG06", ("none_in_tree", "present"), ("none_in_tree",), owner=False, connector=True),
    Field("actions_setting", "RG06", ("disabled", "enabled", "restricted"), ("disabled",)),
    Field("workflow_permissions", "RG06", ("read_only", "write", "not_applicable"), ("read_only", "not_applicable")),
    Field("webhooks", "RG06", ("none_reported", "present"), ("none_reported",)),
    Field("integrations", "RG06", ("none_reported", "present"), ("none_reported",)),
    Field("event_deployment_links", "RG06", ("none_reported", "present"), ("none_reported",)),
)
_BY_NAME = {f.name: f for f in FIELDS}
_GATES = tuple(f"RG{i:02}" for i in range(1, 13))


@dataclass(frozen=True)
class Context:
    project_main: str
    review_main: str
    now_utc: str


@dataclass(frozen=True)
class Row:
    field: str
    gate: str
    owner: str = UNKNOWN
    connector_input: str = UNKNOWN
    owner_state: str = "absent"
    connector_state: str = "absent"
    comparison: str = "unknown"
    assessment: str = "unknown"
    owner_undated_value: str = UNKNOWN


@dataclass(frozen=True)
class Census:
    reason: str
    rows: tuple[Row, ...]
    gate_states: tuple[tuple[str, str], ...] = tuple((g, "HOLD") for g in _GATES)
    status: str = "HOLD"
    execution_allowed: bool = False
    identity_verified: bool = False
    provenance_verified: bool = False
    effective_denial_verified: bool = False
    mutation_authorized: bool = False
    actual_github_calls: int = 0


class _Invalid(ValueError):
    pass


def _require(ok):
    if not ok:
        raise _Invalid()


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        _require(key not in out)
        out[key] = value
    return out


def _timestamp(value):
    _require(type(value) is str and _TIME.fullmatch(value) is not None)
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _context(ctx):
    _require(type(ctx) is Context)
    for pin in (ctx.project_main, ctx.review_main):
        _require(type(pin) is str and _SHA.fullmatch(pin) is not None)
    return _timestamp(ctx.now_utc)


def _packet(raw, kind, ctx, now):
    if raw is None:
        return {}
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES and b"\x00" not in raw)
    # Strict UTF-8, no BOM, no non-standard JSON constants, no duplicate keys.
    def invalid_constant(_):
        raise _Invalid()
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=invalid_constant)
    _require(type(data) is dict and set(data) == {
        "schema", "kind", "workspace", "repository_id", "project_main", "review_main", "rows"
    })
    _require(data["schema"] == SCHEMA and data["kind"] == kind and data["workspace"] == WORKSPACE)
    _require(type(data["repository_id"]) is int and data["repository_id"] == REPOSITORY_ID)
    _require(data["project_main"] == ctx.project_main and data["review_main"] == ctx.review_main)
    rows = data["rows"]
    _require(type(rows) is list and len(rows) <= len(FIELDS))
    result = {}
    for row in rows:
        _require(type(row) is dict and set(row) == {"field", "value", "observed_at"})
        name = row["field"]
        _require(type(name) is str and name in _BY_NAME and name not in result)
        field = _BY_NAME[name]
        _require(field.owner if kind == "owner_report" else field.connector)
        value = row["value"]
        _require(type(value) is str and (value == UNKNOWN or value in field.values))
        # Receipt/view time is not the capture time of a supplied screenshot.
        # An undated owner report can be retained as a documentary code but
        # must not participate in a freshness-dependent comparison.
        if row["observed_at"] is None and kind == "owner_report":
            result[name] = (value, "time_unknown")
            continue
        at = _timestamp(row["observed_at"])
        age = (now - at).total_seconds()
        if age < 0:
            result[name] = (UNKNOWN, "future")
        elif age > MAX_AGE_SECONDS:
            result[name] = (UNKNOWN, "stale")
        elif value == UNKNOWN:
            result[name] = (UNKNOWN, "reported_unknown")
        else:
            result[name] = (value, "fresh")
    return result


def _row(f, own, direct):
    o, os = own.get(f.name, (UNKNOWN, "absent"))
    d, ds = direct.get(f.name, (UNKNOWN, "absent"))
    undated = o if os == "time_unknown" else UNKNOWN
    if os == "time_unknown":
        o = UNKNOWN
    if o == d == UNKNOWN:
        comparison = assessment = "unknown"
    elif o != UNKNOWN and d != UNKNOWN and o != d:
        comparison = assessment = "conflict"
    else:
        comparison = "consistent" if o == d else "owner_only" if d == UNKNOWN else "connector_only"
        value = d if d != UNKNOWN else o
        assessment = "expected_documentary" if value in f.expected else "needs_review"
    return Row(f.name, f.gate, o, d, os, ds, comparison, assessment, undated)


def classify(owner_bytes, connector_bytes, context):
    """Pure fail-closed classification; never store or echo rejected input.

    The caller must independently obtain connector bytes and keep source
    evidence privately. A forged 'connector_observation' packet can never
    elevate any authority flag. All operational gates remain HOLD even when
    every documentary value agrees. The fixed profile merely aids review.
    """
    try:
        now = _context(context)
        own = _packet(owner_bytes, "owner_report", context, now)
        direct = _packet(connector_bytes, "connector_observation", context, now)
    except (ValueError, TypeError, RecursionError, OverflowError):
        return Census("invalid_packet_or_context", tuple(Row(f.name, f.gate) for f in FIELDS))
    rows = tuple(_row(f, own, direct) for f in FIELDS)
    return Census("documentary_only", rows)
