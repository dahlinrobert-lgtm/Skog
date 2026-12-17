"""Offline publication-contract candidate for the rewetting agreement archive.

No network, Git operations, writes or authority access. The caller must supply
the observed features and the exact matching pre/post-fetch ID inventories
from a successful unfiltered layer query, plus isolated previous/candidate archive files. The resulting
report is a local producer assertion, not an independent PM payload audit.
This module is deliberately not wired into the live collector yet.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from datetime import datetime
from pathlib import Path

SOURCE_ID = "skogsstyrelsen.rewetting_agreements"
LAYER_URL = (
    "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/"
    "Geodataportal/GeodataportalVisaAtervatningavtal/MapServer/0"
)
QUERY_URL = LAYER_URL + "/query"
LEGACY_QUERY_URL = LAYER_URL.rsplit("/0", 1)[0] + "/query"
SNAPSHOT = "current.json.gz"
HISTORY = "history/events.jsonl"
REPORT = "latest-report.json"
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_SNAPSHOT_JSON_BYTES = 128 * 1024 * 1024


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _time(value):
    _require(isinstance(value, str), "Timestamp must be a string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    _require(parsed.utcoffset() is not None, "Timestamp must include a timezone")
    return parsed


def _read(path, *, optional=False, limit=MAX_FILE_BYTES):
    _require(not path.is_symlink(), "Invalid archive file")
    if not path.exists() and optional:
        return None
    _require(path.is_file(), "Invalid archive file")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    _require(0 < len(raw) <= limit, "Empty or oversized archive file")
    return raw


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError("Non-finite JSON value")


def _json(raw):
    return json.loads(raw, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant)


def _features(items):
    _require(isinstance(items, list) and bool(items), "Empty or invalid feature list")
    by_uuid, ids = {}, set()
    for feature in items:
        _require(isinstance(feature, dict), "Invalid feature")
        attrs = feature.get("attributes")
        _require(isinstance(attrs, dict) and isinstance(feature.get("geometry"), dict),
                 "Missing attributes or polygon geometry")
        oid, uuid = attrs.get("OBJECTID"), attrs.get("Uuid")
        _require(type(oid) is int and oid > 0 and oid not in ids, "Invalid or duplicate OBJECTID")
        _require(isinstance(uuid, str), "Invalid stable UUID")
        uuid = uuid.strip().strip("{}").lower()
        _require(bool(uuid) and uuid not in by_uuid, "Missing or duplicate normalized UUID")
        ids.add(oid)
        by_uuid[uuid] = feature
    return by_uuid, ids


def _snapshot(path, *, optional=False):
    raw = _read(path, optional=optional)
    if raw is None:
        return None, None, {}
    # Decode exactly the bytes that will be hashed, not a second file read.
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        decoded = stream.read(MAX_SNAPSHOT_JSON_BYTES + 1)
    _require(0 < len(decoded) <= MAX_SNAPSHOT_JSON_BYTES, "Invalid snapshot JSON size")
    value = _json(decoded)
    _require(isinstance(value, dict) and type(value.get("schema_version")) is int
             and value["schema_version"] == 1 and value.get("source") == LAYER_URL
             and value.get("query_endpoint") in (QUERY_URL, LEGACY_QUERY_URL)
             and type(value.get("spatial_reference")) is int and value["spatial_reference"] == 3006
             and isinstance(value.get("layer_name"), str) and bool(value["layer_name"]),
             "Snapshot layer identity or schema mismatch")
    _time(value.get("observed_at"))
    features, _ = _features(value.get("features"))
    _require(type(value.get("feature_count")) is int and value["feature_count"] == len(features),
             "Snapshot count mismatch")
    return raw, value, features


def _file_metadata(path, raw):
    if raw is None:
        return None
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def build_report(*, previous_dir: Path, candidate_dir: Path, observed_features: list,
                 expected_object_ids: list, final_object_ids: list, observed_at: str,
                 query_endpoint: str, layer_name: str, query_where: str, spatial_filter: bool) -> dict:
    """Validate a staged archive/history transition and return metadata only.

    The legacy collector's service-level fallback is not accepted as a fresh
    layer observation in this candidate. Historical archive bytes may retain
    that endpoint; the new observation must come from the exact layer query.
    """
    _require(previous_dir.resolve() != candidate_dir.resolve(), "Independent directories required")
    _require(query_endpoint == QUERY_URL, "Exact layer query endpoint required")
    _require(query_where == "1=1" and spatial_filter is False, "Unfiltered layer query required")
    _require(isinstance(layer_name, str) and bool(layer_name.strip()), "Layer name required")
    timestamp = _time(observed_at)
    _require(isinstance(expected_object_ids, list) and bool(expected_object_ids)
             and all(type(x) is int and x > 0 for x in expected_object_ids),
             "Invalid expected ID inventory")
    expected = set(expected_object_ids)
    _require(len(expected) == len(expected_object_ids), "Duplicate expected ID")
    _require(isinstance(final_object_ids, list) and bool(final_object_ids)
             and all(type(x) is int and x > 0 for x in final_object_ids)
             and len(set(final_object_ids)) == len(final_object_ids)
             and set(final_object_ids) == expected, "Final ID inventory differs or is invalid")
    observed, returned = _features(observed_features)
    _require(expected == returned, "Incomplete or unexpected ID inventory")
    old_raw, old_snap, old = _snapshot(previous_dir / SNAPSHOT, optional=True)
    new_raw, new_snap, new = _snapshot(candidate_dir / SNAPSHOT)
    _require(_canonical(new) == _canonical(observed), "Candidate does not match observation")
    _require(new_snap["layer_name"] == layer_name, "Candidate layer name mismatch")
    if old_snap is not None:
        _require(_time(old_snap["observed_at"]) < timestamp, "Observation is not newer")
        _require(old_snap["layer_name"] == layer_name, "Previous layer name mismatch")
    baseline = old_snap is None
    old_history = _read(previous_dir / HISTORY, optional=True)
    new_history = _read(candidate_dir / HISTORY, optional=True)
    _require(not (baseline and old_history is not None), "History exists without previous snapshot")
    previous_report_raw = _read(previous_dir / REPORT, optional=True, limit=1024 * 1024)
    if previous_report_raw is not None:
        previous_report = _json(previous_report_raw)
        _require(old_snap is not None and isinstance(previous_report, dict)
                 and type(previous_report.get("schema_version")) is int
                 and previous_report["schema_version"] == 1
                 and previous_report.get("source_id") == SOURCE_ID
                 and previous_report.get("source") == LAYER_URL
                 and previous_report.get("status") == "complete"
                 and previous_report.get("archive") == _file_metadata(SNAPSHOT, old_raw)
                 and previous_report.get("history") == _file_metadata(HISTORY, old_history)
                 and previous_report.get("archive_observed_at_utc") == old_snap["observed_at"],
                 "Previous report does not bind to previous archive/history")
        prior_observation = _time(previous_report.get("observed_at_utc"))
        _require(_time(old_snap["observed_at"]) <= prior_observation < timestamp,
                 "New report observation must be newer than previous report")

    events = []
    if not baseline:
        for uuid, feature in observed.items():
            oid = feature["attributes"]["OBJECTID"]
            if uuid not in old:
                change = "added"
            elif _canonical(feature) != _canonical(old[uuid]):
                change = "updated"
            else:
                continue
            events.append({"observed_at": observed_at, "change": change, "source_uuid": uuid,
                           "object_id": oid, "feature": feature})
        for uuid in sorted(set(old) - set(observed)):
            events.append({"observed_at": observed_at, "change": "removed_from_source",
                           "source_uuid": uuid, "object_id": old[uuid]["attributes"]["OBJECTID"]})

    if baseline or events:
        _require(new_snap["query_endpoint"] == QUERY_URL
                 and _time(new_snap["observed_at"]) == timestamp,
                 "New archive must represent the exact current observation")
    else:
        _require(new_raw == old_raw, "Unchanged observation must preserve archive bytes")

    prefix = old_history or b""
    current = new_history or b""
    _require(current.startswith(prefix), "History prefix was changed or removed")
    suffix = current[len(prefix):]
    if events:
        _require(not prefix or prefix.endswith(b"\n"), "Previous history not newline terminated")
        _require(suffix.endswith(b"\n"), "History append not newline terminated")
        appended = [_json(line) for line in suffix.splitlines()]
        _require(sorted(_canonical(x) for x in appended) == sorted(_canonical(x) for x in events),
                 "History suffix must contain exactly the observed changes")
    else:
        _require(not suffix, "Baseline or unchanged observation may not append history")

    return {
        "schema_version": 1, "source_id": SOURCE_ID, "source": LAYER_URL,
        "query_endpoint": query_endpoint, "layer_name": layer_name, "status": "complete",
        "observed_at_utc": observed_at, "archive_observed_at_utc": new_snap["observed_at"],
        "scope": {"type": "declared_source_layer", "geography": "Sweden",
                  "query_where": query_where, "spatial_filter": spatial_filter, "coverage_verified": False},
        "completeness": {"expected_ids": len(expected), "returned_features": len(observed),
                         "unique_object_ids": len(returned), "unique_source_uuids": len(observed),
                         "missing_ids": 0, "unexpected_ids": 0,
                         "inventory_checks": 2, "inventory_stable": True},
        "baseline_created": baseline,
        "change_counts": {"added": sum(e["change"] == "added" for e in events),
                          "updated": sum(e["change"] == "updated" for e in events),
                          "removed_from_source": sum(e["change"] == "removed_from_source" for e in events),
                          "history_events_written": len(events)},
        "archive": _file_metadata(SNAPSHOT, new_raw),
        "history": _file_metadata(HISTORY, new_history),
        "verification": "local producer readback; not an independent remote audit",
        "limitation": "Agreement polygons do not prove physical ditch plugging or customer rights.",
    }
