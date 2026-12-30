"""S3a isolated candidate, not an installed or wired production module.

Run the paired test file with Python 3.12. No I/O, network, or dependencies.
A success means configured-scope structural completeness, not source completeness.
"""
from datetime import datetime


SOURCE = "skogsstyrelsen.samrad"
LAYERS = ("points", "lines", "areas")
COUNTS = (
    "pages", "records_fetched_in_envelope", "records_in_scope",
    "records_outside_scope", "records_missing_geometry", "records_geometry_error",
)


def _valid_time(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.tzinfo is not None and dt.utcoffset() is not None
    except (ValueError, OverflowError):
        return False


def assess(snapshot):
    """Return deterministic reason codes; never mutate the supplied snapshot."""
    if not isinstance(snapshot, dict):
        return ("snapshot_type",)
    errors = []
    if snapshot.get("source_id") != SOURCE:
        errors.append("source")
    if snapshot.get("status") != "success":
        errors.append("status")
    if not _valid_time(snapshot.get("checked_at")):
        errors.append("checked_at")
    scope = snapshot.get("scope_hash")
    if not isinstance(scope, str) or not scope.strip():
        errors.append("scope_hash")
    layers, counts = snapshot.get("layers"), snapshot.get("counts")
    if not isinstance(layers, dict) or set(layers) != set(LAYERS):
        errors.append("layers")
    if not isinstance(counts, dict) or set(counts) != set(LAYERS):
        errors.append("counts")
    if not isinstance(layers, dict) or not isinstance(counts, dict):
        return tuple(errors)
    for name in LAYERS:
        layer, count = layers.get(name), counts.get(name)
        if not isinstance(layer, dict) or not isinstance(count, dict):
            errors.append(f"{name}:shape")
            continue
        if layer.get("status") != "success":
            errors.append(f"{name}:status")
        features = layer.get("features")
        if not isinstance(features, list):
            errors.append(f"{name}:features")
        elif any(not isinstance(item, dict) for item in features):
            errors.append(f"{name}:feature_type")
        invalid = [key for key in COUNTS
                   if type(count.get(key)) is not int or count[key] < 0]
        if invalid:
            errors.extend(f"{name}:counter:{key}" for key in invalid)
            continue
        if isinstance(features, list) and count["records_in_scope"] != len(features):
            errors.append(f"{name}:feature_count")
        if count["records_fetched_in_envelope"] != (
            count["records_in_scope"] + count["records_outside_scope"]
        ):
            errors.append(f"{name}:reconciliation")
        if count["pages"] == 0 and count["records_fetched_in_envelope"] != 0:
            errors.append(f"{name}:zero_pages")
        if count["records_missing_geometry"] or count["records_geometry_error"]:
            errors.append(f"{name}:geometry")
    return tuple(errors)


def history_eligible(snapshot):
    return not assess(snapshot)


def manifest_status(snapshot):
    return "complete_for_configured_scope" if not assess(snapshot) else "partial_or_unknown"
