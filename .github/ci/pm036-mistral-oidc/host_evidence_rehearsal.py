"""Fixed synthetic C2b evidence packet. No authority, I/O or credential input."""
from dataclasses import dataclass
from hashlib import sha256
import json

# Each scope is a fixture, deliberately not an actual issuer/account or host.
PROFILES = {
    "identity_repo": ("mock-host-gh", "mock-owner-repo", "mock-caller-revision",
                      "mock-job-revision", "mock-protected-context"),
    "owner_local": ("mock-host-local", "mock-local-principal", "mock-local-code",
                    "mock-no-reusable-job", "mock-local-protected-context"),
}
COMMON = ("mock-issuer", "mock-jwks", "mock-exact-subject",
          "mock-enrollment-audience", "mock-runtime-audience",
          "mock-workspace-principal", "mock-model-census-only")
# Evidence source roles distinct from provider-facing execution.
GATES = (
    ("host_context", "independent_host_review"),
    ("principal_binding", "independent_identity_review"),
    ("issuer_subject_denial", "independent_identity_review"),
    ("confidential_handoff", "independent_identity_review"),
    ("revocation_denial", "independent_identity_review"),
    ("independent_witness", "independent_custody_review"),
    ("egress_denial", "independent_host_review"),
    ("region_terms", "independent_policy_review"),
    ("budget_enforcement", "independent_policy_review"),
    ("no_api_key_fallback", "independent_host_review"),
)
NAMES = tuple(name for name, _ in GATES)
WINDOW = 30  # fixture seconds, not a production TTL
FIELDS = {"scope", "observations", "witness", "revocation", "stop"}


def _digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return sha256(("pm036-c2b-fixture-v1:" + raw).encode("ascii")).hexdigest()


def scope(profile):
    if type(profile) is not str or profile not in PROFILES:
        raise ValueError("fixture profile")
    return _digest([profile, *PROFILES[profile], *COMMON])


@dataclass(frozen=True)
class Floor:
    scope: str
    generation: int
    head: str


@dataclass(frozen=True)
class Result:
    reason: str
    missing: tuple = ()
    synthetic_evidence_consistent: bool = False
    status: str = "HOLD"
    provider_verified: bool = False
    host_verified: bool = False
    independent_witness_verified: bool = False
    enrollment_authorized: bool = False
    token_authorized: bool = False
    metadata_authorized: bool = False
    completion_authorized: bool = False
    spend_authorized: bool = False
    retry_authorized: bool = False


def fixture_floor(profile, generation=3):
    """Only deterministic fixture values; NOT an externally authenticated floor."""
    s = scope(profile)
    if type(generation) is not int or not 1 <= generation <= 12:
        raise ValueError("fixture generation")
    return Floor(s, generation, _digest([s, "mock-independent-floor", generation]))


def _fresh(value, now):
    return type(value) is int and 1000 <= value <= now and now - value <= WINDOW


def assess(packet, *, profile, retained_floor, now):
    """Evaluate closed synthetic evidence; success still HOLD, no live operations."""
    if type(profile) is not str or profile not in PROFILES:
        return Result("invalid_profile")
    s = scope(profile)
    if type(now) is not int or not 1000 <= now <= 1200:
        return Result("invalid_clock")
    if type(packet) is not dict or set(packet) != FIELDS:
        return Result("invalid_schema")
    if packet["stop"] is not False:
        return Result("stop_or_unknown")
    if type(packet["scope"]) is not str or packet["scope"] != s:
        return Result("scope_mismatch")
    if (type(retained_floor) is not Floor or type(retained_floor.scope) is not str
            or retained_floor.scope != s or type(retained_floor.generation) is not int
            or not 1 <= retained_floor.generation <= 12
            or type(retained_floor.head) is not str
            or retained_floor != fixture_floor(profile, retained_floor.generation)):
        return Result("retained_floor_unknown")
    w = packet["witness"]
    if type(w) is not dict or set(w) != {"scope", "generation", "head", "observed", "source", "state"}:
        return Result("witness_invalid")
    if (type(w["scope"]) is not str or w["scope"] != s
            or type(w["generation"]) is not int or w["generation"] != retained_floor.generation
            or type(w["head"]) is not str or w["head"] != retained_floor.head
            or type(w["source"]) is not str or type(w["state"]) is not str
            or w["source"] != "mock-separate-custody-domain" or w["state"] != "unused"
            or not _fresh(w["observed"], now)):
        return Result("witness_stale_spent_or_mismatch")
    rev = packet["revocation"]
    if type(rev) is not dict or set(rev) != {"scope", "generation", "observed", "state", "source"}:
        return Result("revocation_invalid")
    if (type(rev["scope"]) is not str or rev["scope"] != s
            or type(rev["generation"]) is not int or rev["generation"] != retained_floor.generation
            or type(rev["source"]) is not str or type(rev["state"]) is not str
            or rev["source"] != "mock-separate-identity-domain"
            or rev["state"] != "not_revoked" or not _fresh(rev["observed"], now)
            or rev["observed"] < w["observed"]):
        return Result("revocation_stale_unknown_or_effective")
    obs = packet["observations"]
    if type(obs) is not dict or set(obs) != set(NAMES):
        return Result("observations_invalid")
    missing = []
    for name, source in GATES:
        row = obs[name]
        if type(row) is not dict or set(row) != {"scope", "generation", "observed", "source", "status"}:
            return Result("observation_invalid")
        if (type(row["scope"]) is not str or row["scope"] != s
                or type(row["generation"]) is not int or row["generation"] != retained_floor.generation
                or type(row["source"]) is not str or type(row["status"]) is not str
                or row["status"] not in ("match", "unknown", "mismatch")
                or row["source"] not in (source, "none", "owner_ui", "vendor_docs", "runner_self_report")
                or (row["status"] == "unknown") != (row["source"] == "none")
                or not _fresh(row["observed"], now)):
            return Result("observation_binding_or_freshness")
        if row["source"] != source or row["status"] != "match":
            missing.append(name)
    if missing:
        return Result("evidence_incomplete", tuple(missing))
    return Result("synthetic_consistency_only", synthetic_evidence_consistent=True)
