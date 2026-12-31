"""Exact metadata binding to a shared transport/replay candidate.

No live default transport, actual token, CLI, workflow_dispatch or authority.
Runtime/dependency qualification and immutable owner gate remain separate.
"""
from .samrad_combined_reader import exact_roster, _Reader
from .samrad_combined_transport import StagedTransport
from .samrad_combined_replay import _pipeline, _report, EXPECTED, need
from .samrad_dual_profile_audit import PINS_SHA256, COHORT_SHA256
from .samrad_history_audit import BUNDLE_PIN_SHA256
from .samrad_planned_context import CONTEXT_SHA256
from .samrad_profile_cohort import validate_cohort

DIGESTS = (PINS_SHA256, COHORT_SHA256, BUNDLE_PIN_SHA256, CONTEXT_SHA256)


def stage_exact(pins_raw, cohort_raw, bundle_raw, context_raw, *,
                synthetic_connection_factory, builder, schema_check,
                canonical_hash, usable_case_number):
    """Exact pins before factory construction; no actual-network implementation.

    Intended only for injected denial probes until separately bound execution.
    The fixed synthetic token cannot authenticate an actual GitHub request.
    """
    return _compose(pins_raw, cohort_raw, bundle_raw, context_raw,
                    transport_factory=lambda roster: StagedTransport(
                        roster, synthetic_connection_factory=synthetic_connection_factory),
                    builder=builder, schema_check=schema_check,
                    canonical_hash=canonical_hash, usable_case_number=usable_case_number)


def _compose(pins_raw, cohort_raw, bundle_raw, context_raw, *, transport_factory,
             builder, schema_check, canonical_hash, usable_case_number):
    """Shared ordered path; transport is created after exact roster validation."""
    report = _report()
    try:
        roster = exact_roster(pins_raw, cohort_raw, bundle_raw, context_raw)
        routes = validate_cohort(pins_raw, cohort_raw, approved_pins_sha256=DIGESTS[0],
                                 approved_cohort_sha256=DIGESTS[1])
        need({p: sum(row["profile"] == p for row in routes.values()) for p in EXPECTED} == EXPECTED)
        need(all(callable(f) for f in (transport_factory, builder, schema_check,
                                       canonical_hash, usable_case_number)))
        transport = transport_factory(roster)
        reader = _Reader(roster, transport.open)
        entries = [p.entry() for p in roster]
        report = _pipeline(pins_raw, cohort_raw, DIGESTS, routes, entries, entries[-3],
                           entries[-2:], roster[-3].sha256, reader.read, builder,
                           schema_check, canonical_hash, usable_case_number, synthetic=False)
        report["reader"] = reader.summary()
        report["transport_attempted"] = transport.attempted
        if report["status"] == "PASS_STAGED_EXACT_COMPOSITION_ONLY" and (
                report["reader"]["status"] != "PASS_READER_ONLY" or transport.failed):
            report["status"] = "HOLD"
            report["reason"] = "final_transport_hold"
    except Exception:
        pass
    return report
