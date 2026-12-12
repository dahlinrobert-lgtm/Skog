"""Offline identity partition contract; no serving or CRS approval."""
from collections import Counter

VERSION = "harvest-quarantine/v1"
REASONS = frozenset({"invalid_source", "projected_invalid_topology",
    "projected_empty", "projected_nonfinite_bounds", "projected_nonpositive_area",
    "geometry_type_dimension", "geographic_envelope", "transformation_error",
    "nonpositive_reference_area", "source_geometry_error",
    "unexpected_projection_error", "reference_area_error"})

def _identities(values):
    result = set()
    for value in values:
        if not isinstance(value, str) or not value.strip() or value in result:
            raise ValueError("invalid or duplicate identity")
        result.add(value)
    return result

def validate_partition(source_ids, projected_ids, quarantined):
    """Validate exact disjoint identity coverage, not just equal counts."""
    source = _identities(source_ids)
    projected = _identities(projected_ids)
    rejected = set()
    reasons = Counter()
    for ident, reason in quarantined:
        if not isinstance(ident, str) or not ident.strip() or ident in rejected:
            raise ValueError("invalid or duplicate quarantine identity")
        if not isinstance(reason, str) or reason not in REASONS:
            raise ValueError("unknown quarantine reason")
        rejected.add(ident)
        reasons[reason] += 1
    if not source or projected & rejected or projected | rejected != source:
        raise ValueError("identity partition mismatch")
    return {"version": VERSION, "source_count": len(source),
            "projected_count": len(projected), "quarantine_count": len(rejected),
            "quarantine_reasons": dict(sorted(reasons.items())),
            "identity_partition_verified": True,
            "historical_crs_verified": False, "serving_approved": False,
            "source_removal_inference_allowed": False}
