#!/usr/bin/env python3
"""Read-only, aggregate UUID identity rehearsal; never authorizes publication."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import uuid

from samrad_delta_benchmark import LAYERS, NAME, read_entries, unique_pairs

SOURCE = "skogsstyrelsen.samrad"
PROFILE = "samrad-layer-uuid-v1-shadow"
UUID_TEXT = re.compile(r"(?:[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})")
SCOPE = re.compile(r"[0-9a-f]{64}")
COUNTS = ("pages", "records_fetched_in_envelope", "records_in_scope",
          "records_outside_scope", "records_missing_geometry", "records_geometry_error")


def reject(code):
    # Fixed codes only, not identifiers or source values.
    raise ValueError(code)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def normalize_uuid(value):
    if not isinstance(value, str):
        reject("missing_or_invalid_uuid")
    if value.startswith("{") and value.endswith("}"):
        value = value[1:-1]
    if not UUID_TEXT.fullmatch(value):
        reject("missing_or_invalid_uuid")
    parsed = uuid.UUID(value)
    if parsed.int == 0:
        reject("nil_uuid")
    return str(parsed)


def oid(value):
    # Do not silently coerce numeric strings or discard leading zeroes.
    if type(value) is int and value >= 0:
        return str(value)
    if isinstance(value, str) and re.fullmatch(r"0|[1-9][0-9]*", value):
        return value
    reject("invalid_oid")


def read_observation(name, raw):
    x = json.loads(raw, object_pairs_hook=unique_pairs)
    if (not isinstance(x, dict) or type(x.get("schema_version")) is not int
            or x["schema_version"] != 1 or x.get("source_id") != SOURCE
            or x.get("status") != "success"):
        reject("unsupported_envelope")
    scope = x.get("scope_hash")
    if (not isinstance(scope, str) or not SCOPE.fullmatch(scope)
            or not isinstance(x.get("scope"), dict) or digest(x["scope"]) != scope):
        reject("invalid_scope")
    stamp = x.get("checked_at")
    m = NAME.fullmatch(name)
    if not isinstance(stamp, str) or not stamp.endswith("Z") or not m:
        reject("invalid_time")
    try:
        time = datetime.fromisoformat(stamp[:-1] + "+00:00")
        filename_time = datetime.strptime(m.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        reject("invalid_time")
    if time.replace(microsecond=0) != filename_time:
        reject("filename_time_mismatch")
    layers, counts = x.get("layers"), x.get("counts")
    if not isinstance(layers, dict) or set(layers) != set(LAYERS):
        reject("unsupported_layers")
    if not isinstance(counts, dict) or set(counts) != set(LAYERS):
        reject("unsupported_counts")
    rows, oid_keys = {}, {}
    structural = True
    legacy_layers = 0
    for layer in LAYERS:
        items = layers[layer]
        c = counts[layer]
        if (not isinstance(items, dict) or items.get("status") != "success"
                or not isinstance(items.get("features"), list)):
            reject("unsuccessful_layer")
        if not isinstance(c, dict):
            reject("unsupported_counts")
        features = items["features"]
        # Only the observed legacy counter shape is diagnostic-only.
        # Explicit contradictions are not silently downgraded to legacy.
        if type(c.get("records_in_scope")) is not int or c["records_in_scope"] != len(features):
            reject("scope_row_count_mismatch")
        legacy = set(c) == set(COUNTS[:3])
        if legacy:
            if (not all(type(c[k]) is int and c[k] >= 0 for k in COUNTS[:3])
                    or c["records_fetched_in_envelope"] < c["records_in_scope"]
                    or (c["pages"] == 0 and c["records_fetched_in_envelope"] != 0)):
                reject("invalid_legacy_counters")
            structural = False
            legacy_layers += 1
        elif (not all(type(c.get(k)) is int and c[k] >= 0 for k in COUNTS)
              or c["records_missing_geometry"] or c["records_geometry_error"]
              or c["records_fetched_in_envelope"] != c["records_in_scope"] + c["records_outside_scope"]
              or (c["pages"] == 0 and c["records_fetched_in_envelope"] != 0)):
            reject("invalid_complete_counters")
        for row in features:
            if not isinstance(row, dict) or not isinstance(row.get("properties"), dict):
                reject("invalid_feature")
            p = row["properties"]
            if row.get("type") != "Feature" or not isinstance(row.get("geometry"), dict):
                reject("invalid_feature")
            uid = normalize_uuid(p.get("UUID"))
            obj = oid(row.get("id"))
            if oid(p.get("ObjectId")) != obj:
                reject("oid_conflict")
            if "OBJECTID" in p and oid(p["OBJECTID"]) != obj:
                reject("oid_conflict")
            key = (scope, layer, uid)
            oid_key = (scope, layer, obj)
            if key in rows:
                reject("duplicate_normalized_uuid")
            if oid_key in oid_keys:
                reject("duplicate_oid")
            # Full raw observations stay untouched. Only technical identifiers
            # excluded from semantic comparison; unknown fields retained.
            props = {k:v for k,v in p.items() if k not in ("UUID", "ObjectId", "OBJECTID")}
            extra = {k:v for k,v in row.items() if k not in ("id", "properties", "geometry")}
            rows[key] = (obj, digest(row["geometry"]), digest([props,extra]), digest(row))
            oid_keys[oid_key] = key
    if legacy_layers not in (0, len(LAYERS)):
        reject("mixed_counter_generations")
    return time, scope, structural, rows, oid_keys


def compare(previous, current, seen, absent, counts):
    # Observed absence is not source deletion or completed work. On a
    # discontinuity the caller clears all continuity state.
    common = previous.keys() & current.keys()
    gone, appeared = previous.keys() - current.keys(), current.keys() - previous.keys()
    counts["matched"] += len(common)
    counts["observed_absence"] += len(gone)
    counts["first_seen_in_segment"] += len(appeared - seen)
    counts["observed_again"] += len(appeared & absent)
    absent.update(gone)
    absent.difference_update(appeared)
    seen.update(current)
    for k in common:
        a,b = previous[k],current[k]
        counts["oid_changed"] += a[0] != b[0]
        counts["geometry_changed"] += a[1] != b[1]
        counts["attributes_changed"] += a[2] != b[2]
        if a[1:3] != b[1:3]:
            counts["content_changed"] += 1
        elif a[3] != b[3]:
            counts["technical_only"] += 1
        else:
            counts["unchanged"] += 1


def census(observations, strict):
    counts = Counter({k:0 for k in (
        "observations", "rows", "segments", "transitions", "excluded",
        "matched", "observed_absence", "first_seen_in_segment", "observed_again",
        "oid_changed", "geometry_changed", "attributes_changed",
        "content_changed", "technical_only", "unchanged")})
    previous, prior_scope, seen, absent = None, None, set(), set()
    for _, scope, structural, rows, _ in observations:
        if strict and not structural:
            counts["excluded"] += 1
            previous, prior_scope, seen, absent = None, None, set(), set()
            continue
        counts["observations"] += 1
        counts["rows"] += len(rows)
        if previous is None or prior_scope != scope:
            counts["segments"] += 1
            seen, absent = set(rows), set()
            counts["segment_baseline_rows"] += len(rows)
        else:
            counts["transitions"] += 1
            compare(previous,rows,seen,absent,counts)
        previous, prior_scope = rows, scope
    return dict(counts)


def qualify(entries):
    observations, known_oids, uuids, layers_by_uuid = [], {}, set(), {}
    last_time = None
    for name, raw, _, _ in entries:
        observation = read_observation(name,raw)
        time, scope, structural, rows, oid_keys = observation
        if last_time is not None and time <= last_time:
            reject("non_monotonic_time")
        last_time = time
        for k,v in oid_keys.items():
            if k in known_oids and known_oids[k] != v:
                reject("historical_oid_reassignment")
            known_oids[k] = v
        for key in rows:
            uuids.add(key)
            layers_by_uuid.setdefault((key[0],key[2]),set()).add(key[1])
        observations.append(observation)
    if not observations:
        reject("empty_history")
    return {"profile":PROFILE, "publication_authorized":False,
            "unique_scope_layer_uuid":len(uuids), "unique_scope_layer_oid":len(known_oids),
            "cross_layer_uuid":sum(len(v)>1 for v in layers_by_uuid.values()),
            "historical_diagnostic":census(observations,False),
            "strict_counter_diagnostic":census(observations,True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("manifest",type=Path)
    args = parser.parse_args()
    print(json.dumps(qualify(read_entries(args.directory,args.manifest)),indent=2))


if __name__ == "__main__":
    main()
