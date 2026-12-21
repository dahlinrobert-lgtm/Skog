"""Offline consumer of the private, already projected inventory status.

No discovery, path resolution, inventory input, authentication or data access.
The caller supplies bytes and a reference UTC time; the result is advisory.
"""
import json
import re
from datetime import datetime
import sys

ALIASES = ("boden_property", "planned_harvest", "completed_harvest")
MAX_BYTES = 8192
MAX_AGE_TICKS = 36 * 3600 * 10_000_000
TOP = {"schema_version", "report_state", "reason", "observed_at_utc",
       "max_age_hours", "datasets", "physical_residency_verified", "file_read_authorized"}
ROW = {"dataset_alias", "candidate_count", "scope_covered", "status", "reason",
       "physical_residency_verified", "file_read_authorized"}
GLOBAL = frozenset("""
invalid_report invalid_reference_time report_unavailable unsupported_report
invalid_report_time future_report stale_report incomplete_or_unsupported_inventory
inventory_count_mismatch invalid_inventory_scope invalid_binding invalid_inventory_row
duplicate_inventory_identity root_count_mismatch invalid_evidence_set projection_failed
adapter_disabled invalid_observation_batch observation_batch_time_mismatch adapter_rejected
""".split())
HINTS = {
    "local_candidate_hint": {"ordinary_fixed_volume_metadata"},
    "remote_or_virtual_hint": {"recall_on_open"},
    "not_fully_local_hint": {"recall_on_data_access", "offline"},
    "unknown": set("""
    residency_evidence_missing residency_evidence_mismatch invalid_attributes
    attribute_source_unverified fixed_local_volume_unverified not_regular_file
    normal_attribute_conflict unknown_attribute_bits pin_state_conflict special_storage_attributes
    """.split()),
}


def _ticks(value):
    """Preserve the producer's seventh fractional digit, including boundaries."""
    if type(value) is not str:
        raise ValueError()
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,7}))?Z", value, re.ASCII)
    if not m:
        raise ValueError()
    d = datetime.strptime(m[1], "%Y-%m-%dT%H:%M:%S")
    return ((d.toordinal() * 86400 + d.hour * 3600 + d.minute * 60 + d.second)
            * 10_000_000 + int((m[2] or "").ljust(7, "0")))


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError()
        result[key] = value
    return result


def _false_flags(value):
    return value["physical_residency_verified"] is False and value["file_read_authorized"] is False


def _row(alias, count, scope, status, reason):
    return dict(dataset_alias=alias, candidate_count=count, scope_covered=scope,
                status=status, reason=reason, physical_residency_verified=False,
                file_read_authorized=False)


def _view(state, reason, observed, rows):
    return dict(schema_version="inventory-handoff-candidate-1", report_state=state,
                reason=reason, observed_at_utc=observed, max_age_hours=36,
                datasets=rows, physical_residency_verified=False,
                file_read_authorized=False, pilot_authorized=False)


def _hold(reason):
    return _view("unknown", reason, None,
                 [_row(alias, None, False, "unknown", reason) for alias in ALIASES])


def consume_status(payload, now_utc):
    """Return a fresh allowlisted view, never arbitrary input or exception text."""
    try:
        now = _ticks(now_utc)
    except (ValueError, TypeError):
        return _hold("handoff_invalid_reference_time")
    if payload is None:
        return _hold("handoff_unavailable")
    if type(payload) is not bytes or not 1 <= len(payload) <= MAX_BYTES:
        return _hold("handoff_invalid_payload")
    try:
        doc = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique,
                         parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
        if type(doc) is not dict or set(doc) != TOP or not _false_flags(doc):
            raise ValueError()
        if doc["schema_version"] != "status-candidate-1" or type(doc["max_age_hours"]) is not int or doc["max_age_hours"] != 36:
            raise ValueError()
        state, reason, observed = doc["report_state"], doc["reason"], doc["observed_at_utc"]
        if state == "metadata_ready":
            if reason != "fresh_complete_declared_scope" or observed is None:
                raise ValueError()
        elif state != "unknown" or type(reason) is not str or reason not in GLOBAL:
            raise ValueError()
        at = None if observed is None else _ticks(observed)
        rows = doc["datasets"]
        if type(rows) is not list or len(rows) != len(ALIASES):
            raise ValueError()
        by_alias = {}
        for row in rows:
            if type(row) is not dict or set(row) != ROW or not _false_flags(row):
                raise ValueError()
            alias, count, scope, status, why = (row[k] for k in
                ("dataset_alias", "candidate_count", "scope_covered", "status", "reason"))
            if type(alias) is not str or alias not in ALIASES or alias in by_alias or type(scope) is not bool:
                raise ValueError()
            if type(status) is not str or type(why) is not str:
                raise ValueError()
            if count is not None and (type(count) is not int or count not in (0, 1)):
                raise ValueError()
            if state == "unknown":
                valid = count is None and not scope and status == "unknown" and why == reason
            elif count is None:
                valid = not scope and status == "unknown" and why == "scope_not_covered"
            elif count == 0:
                valid = scope and status == "unknown" and why == "candidate_not_observed"
            else:
                valid = scope and why in HINTS.get(status, ())
            if not valid:
                raise ValueError()
            by_alias[alias] = _row(alias, count, scope, status, why)
        # Re-evaluate time at the receiver, never renew the producer's observation.
        if at is not None and at > now:
            return _hold("handoff_future_report")
        if at is not None and now - at > MAX_AGE_TICKS:
            return _hold("handoff_stale_report")
        return _view(state, reason, observed, [by_alias[a] for a in ALIASES])
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, OverflowError):
        return _hold("handoff_invalid_payload")


if __name__ == "__main__":
    # Explicit stdin only, bounded read, no path argument or default clock.
    now = sys.argv[1] if len(sys.argv) == 2 else None
    data = sys.stdin.buffer.read(MAX_BYTES + 1)
    print(json.dumps(consume_status(data, now), ensure_ascii=True, separators=(",", ":")))
