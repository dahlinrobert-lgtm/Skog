"""D2.2f.2: internal synthetic presentation contract, not a live UI.
Only exact current replay can validate a cached projection; never publish a map.
"""
from scripts import diary_incremental_cursor_rehearsal as d
from scripts import diary_multiscope_freshness_rehearsal as m

SCHEMA = "synthetic-diary-consumer-v1"
MAX_OUTPUT = 16384
SCOPE_LABELS = {
    "MISSING_SCOPE": "SOURCE_STREAM_UNAVAILABLE",
    "NO_BASELINE": "NO_VERIFIED_BASELINE",
    "RECENT_SCOPE_ONLY": "RECENT_OBSERVATION_FOR_THIS_SCOPE_ONLY",
    "INCOMPLETE": "INCOMPLETE_OBSERVATION",
    "STALE": "LAST_COMPLETE_OBSERVATION_OLD",
    "PAUSED": "COLLECTION_PAUSED_IN_FIXTURE",
    "RECOVERY_PENDING": "GAP_RECOVERY_NOT_COMPLETE",
}
COVERAGE_LABELS = {
    "ALL_PLANNED_RECENT_ONLY": "ALL_DECLARED_SCOPES_RECENT_ONLY",
    "MIXED_COVERAGE": "SOME_DECLARED_SCOPES_NOT_RECENT",
    "NO_RECENT_SCOPE": "NO_DECLARED_SCOPE_RECENT",
}
MAP_LABELS = {
    "NOT_PROVIDED": "NO_MAP_RECEIPT",
    "QUARANTINE": "MAP_RECEIPT_QUARANTINED",
    "SYNTHETIC_BOUND_ONLY": "SYNTHETIC_LINEAGE_ONLY_NOT_PUBLISHABLE",
}


def _project(summary):
    """Private projection of the freshly replayed trusted-in-process result."""
    rows = []
    for scope in summary.scopes:
        p = scope.projection
        rows.append({
            "scope": scope.scope_sha256, "county": scope.county,
            "query": scope.query, "mode": scope.mode,
            "status": scope.status, "label": SCOPE_LABELS[scope.status],
            "stream_available": p is not None,
            "gap_unresolved": None if p is None else p.gap_unresolved,
            "paused": None if p is None else p.paused,
            "last_complete_tick": None if p is None else p.last_complete_tick,
            "last_complete_receipt": None if p is None else p.last_complete_receipt,
            "age_ticks": None if p is None else p.age_ticks,
            "last_attempt_tick": None if p is None else p.last_attempt_tick,
            "last_attempt_code": None if p is None else p.last_attempt_code,
            "last_reconcile_tick": None if p is None else p.last_reconcile_tick,
            "last_derived_tick": None if p is None else p.last_derived_tick,
        })
    geo = summary.derived_map
    return {
        "schema": SCHEMA, "audience": "INTERNAL_SYNTHETIC_ONLY",
        "clock": "SYNTHETIC_FIXTURE_TICKS_NOT_REAL_TIME",
        "roster": summary.roster_sha256, "evidence": summary.evidence_sha256,
        "as_of_tick": summary.as_of_tick,
        "coverage": {"status": summary.coverage, "label": COVERAGE_LABELS[summary.coverage],
                     "denominator": "DECLARED_SCOPES_ONLY", "planned": summary.planned_count,
                     "recent": summary.recent_count, "unavailable": summary.missing_count,
                     "not_recent": summary.planned_count - summary.recent_count},
        "scopes": rows,
        "map": {"status": geo.status, "label": MAP_LABELS[geo.status],
                "reasons": list(geo.reasons), "built_tick": geo.built_tick,
                "geography_tick": geo.geography_tick, "geography_age_ticks": geo.geography_age_ticks,
                "declared_bindings": None if geo.status == "NOT_PROVIDED" else geo.declared_bindings,
                "verified_bindings": None if geo.status == "NOT_PROVIDED" else geo.verified_bindings,
                "receipt": geo.receipt_sha256, "geography_receipt": geo.geography_receipt_sha256,
                "render_allowed": False, "payload_verified": False},
        "authority": {"acquisition": False, "notification": False,
                      "deletion": False, "customer_release": False},
    }


def build(roster_raw, roster_pin, evidence_raw, evidence_pin, streams, as_of, map_packet=None):
    """Return canonical bytes; callers cannot supply a precomputed summary.

    No case/result count or global age exists. No actual map bytes are admitted.
    Invalid observations raise HOLD; consumers must not fall back to a cache.
    """
    summary = m.evaluate(roster_raw, roster_pin, evidence_raw, evidence_pin,
                         streams, as_of, map_packet)
    raw = d.raw(_project(summary))
    d.require(len(raw) <= MAX_OUTPUT, "consumer projection bound")
    return raw


def accept(candidate, candidate_pin, roster_raw, roster_pin, evidence_raw,
           evidence_pin, streams, as_of, map_packet=None):
    """Exact canonical byte parity with freshly replayed current inputs.

    A caller pin checks identity, not authentication. Rehashing an edited or
    old view cannot grant acceptance. On HOLD return no view, no fallback.
    The caller must independently obtain current roster/evidence/time/map pins.
    """
    d.require(type(candidate) is bytes and 0 < len(candidate) <= MAX_OUTPUT
              and d.token(candidate_pin, d.HEX) and d.sha(candidate) == candidate_pin,
              "consumer packet identity/bound")
    expected = build(roster_raw, roster_pin, evidence_raw, evidence_pin,
                     streams, as_of, map_packet)
    d.require(candidate == expected, "consumer stale or altered view")
    return expected
