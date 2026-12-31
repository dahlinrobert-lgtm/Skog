"""Isolated S3d.4c1 semantic comparison of native replay and retained history.

No reads, writes, baseline or publication. Callers must qualify exact native
archive membership/profile and builder replay independently. Legacy positive
witnesses are not replay inputs. Extra retained rows HOLD, never authorize
deletion. Computed geometry, cross-source relationships/chains are excluded.
"""
import hashlib
import json

from .samrad_history_parity import SOURCE, EVENT_PREFIX, MAX_IDENTITIES, need, project_bundle

RUN_PREFIX = SOURCE + ":"
OBS_PREFIX = "obs:" + SOURCE + ":"
MAX_ROW_BYTES = 1024 * 1024
MAX_SECTION_BYTES = 64 * 1024 * 1024
FIELDS = {
    "source_runs": {"run_id", "source_id", "started_at", "finished_at", "status",
                    "scope_hash", "source_snapshot_at", "records_seen", "records_valid",
                    "records_rejected", "snapshot_ref", "checksum", "diagnostics"},
    "observations": {"observation_id", "source_id", "source_record_id", "run_id", "observed_at",
                     "source_created_at", "source_updated_at", "valid_time", "content_hash",
                     "raw_ref", "geometry_ref", "geometry_crs", "quality_status", "attributes"},
    "events": {"event_id", "event_type", "event_status", "title", "summary", "event_time_start",
               "event_time_end", "first_observed_at", "last_observed_at", "geometry_ref",
               "confidence_class", "interpretation_version"},
    "evidence": {"event_id", "observation_id", "evidence_role", "match_method", "match_score",
                 "confidence_class", "reason_codes", "review_status"},
}


def _key(section, row):
    if section == "source_runs":
        k = row.get("run_id")
        if row.get("source_id") == SOURCE:
            need(isinstance(k, str) and k.startswith(RUN_PREFIX))
            return k
        need(not str(k).startswith(RUN_PREFIX))
    elif section == "observations":
        if row.get("source_id") == SOURCE:
            return row["observation_id"]
        need(not str(row.get("run_id", "")).startswith(RUN_PREFIX))
    elif section == "events":
        if str(row.get("event_id", "")).startswith(EVENT_PREFIX):
            return row["event_id"]
    elif section == "evidence":
        if str(row.get("event_id", "")).startswith(EVENT_PREFIX):
            return (row["event_id"], row["observation_id"])
    return None


def _index(bundle):
    # Reuse the identity graph checks before any semantic acceptance.
    need(isinstance(bundle, dict) and all(isinstance(bundle.get(k), list)
         and len(bundle[k]) <= MAX_IDENTITIES for k in FIELDS))
    project_bundle(bundle)
    indexed = {}
    runs = {}
    for section, fields in FIELDS.items():
        rows = bundle.get(section)
        need(isinstance(rows, list) and len(rows) <= MAX_IDENTITIES)
        index = {}
        total = 0
        for row in rows:
            need(isinstance(row, dict))
            key = _key(section, row)
            if key is None:
                continue
            need(set(row) == fields and key not in index)
            if section == "source_runs":
                runs[key] = row
            elif section == "observations":
                run = runs.get(row["run_id"])
                need(run is not None and row["observed_at"] == run["source_snapshot_at"])
            # Exact JSON values (including bool vs int, missing vs null), not
            # Python equality or weak sets of selected attributes.
            raw = json.dumps(row, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")
            total += len(raw)
            need(len(raw) <= MAX_ROW_BYTES and total <= MAX_SECTION_BYTES)
            index[key] = hashlib.sha256(raw).digest()
        indexed[section] = index
    need(bool(runs))
    return indexed


def compare_native_semantics(replay, retained):
    """Compare exact scoped rows by identity; return only counts and fixed labels."""
    result = {"status": "HOLD", "reason": "semantic_projection_invalid", "counts": {},
              "absence_authorized": False, "baseline_authorized": False,
              "event_authorized": False, "publication_authorized": False,
              "runner_attested": False, "source_total_reconciled": False,
              "computed_geometry_verified": False, "relationships_verified": False}
    try:
        a, b = _index(replay), _index(retained)
        for section in FIELDS:
            left, right = a[section], b[section]
            result["counts"][section] = {
                "replay": len(left), "retained": len(right),
                "missing_from_retained": len(left.keys() - right.keys()),
                "retained_extra": len(right.keys() - left.keys()),
                "changed": sum(left[k] != right[k] for k in left.keys() & right.keys()),
            }
        result["reason"] = "semantic_difference"
        if all(not (v["missing_from_retained"] or v["retained_extra"] or v["changed"])
               for v in result["counts"].values()):
            result["status"] = "PASS_NATIVE_SEMANTIC_SUPPORT_ONLY"
            result["reason"] = "exact_scoped_rows"
    except Exception:
        result["counts"] = {}
    return result
