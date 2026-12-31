"""Offline S3d.4c1b relationship/chain parity for identical planned context.

Compare exact builder output rows, not geometry computations or source access.
Native semantic replay must already match. Extra retained rows HOLD, never
delete. No publication or causal/absence authority.
"""
import hashlib
import json

from .samrad_history_semantic import compare_native_semantics, MAX_ROW_BYTES, MAX_SECTION_BYTES
from .samrad_history_parity import SOURCE, EVENT_PREFIX, MAX_IDENTITIES, need

PLANNED_SOURCE = "skogsstyrelsen.harvest_notifications"
PLANNED_EVENT = "planned-harvest:"
PLANNED_OBS = "obs:" + PLANNED_SOURCE + ":"
PLANNED_RUN = PLANNED_SOURCE + ":"
REL_FIELDS = {"relationship_id", "from_event_id", "to_event_id", "relationship_type",
              "match_method", "evidence_refs", "confidence_class", "rule_version", "review_status"}
CHAIN_FIELDS = {"chain_id", "chain_type", "primary_area_ref", "started_at", "last_activity_at",
                "chain_status", "summary", "confidence_class", "event_ids"}


def _rows(bundle, section):
    rows = bundle.get(section)
    need(isinstance(rows, list) and len(rows) <= MAX_IDENTITIES
         and all(isinstance(row, dict) for row in rows))
    return rows


def _index(rows, key):
    result = {}
    total = 0
    for row in rows:
        k = key(row)
        need(isinstance(k, (str, tuple)) and k not in result)
        raw = json.dumps(row, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
        total += len(raw)
        need(len(raw) <= MAX_ROW_BYTES and total <= MAX_SECTION_BYTES)
        result[k] = hashlib.sha256(raw).digest()
    return result


def _project(bundle):
    runs = {r["run_id"]: r for r in _rows(bundle, "source_runs") if r.get("source_id") == PLANNED_SOURCE}
    need(bool(runs))
    planned_runs = [r for r in _rows(bundle, "source_runs") if r.get("source_id") == PLANNED_SOURCE]
    need(all(isinstance(k, str) and k.startswith(PLANNED_RUN) for k in runs))
    observations = _rows(bundle, "observations")
    events = _rows(bundle, "events")
    evidence = _rows(bundle, "evidence")
    obs = {r["observation_id"]: r for r in observations}
    ev = {r["event_id"]: r for r in events}
    need(len(obs) == len(observations) and len(ev) == len(events))
    pobs = [r for r in observations if r.get("source_id") == PLANNED_SOURCE]
    pevents = [r for r in events if str(r.get("event_id", "")).startswith(PLANNED_EVENT)]
    need(bool(pobs) and bool(pevents))
    need(all(str(r["observation_id"]).startswith(PLANNED_OBS) and r["run_id"] in runs for r in pobs))
    need(all(r.get("event_type") == "planned_harvest_notification" for r in pevents))
    p_evidence = [r for r in evidence if str(r.get("event_id", "")).startswith(PLANNED_EVENT)
                  or str(r.get("observation_id", "")).startswith(PLANNED_OBS)]
    for row in p_evidence:
        need(str(row["event_id"]).startswith(PLANNED_EVENT) and row["event_id"] in ev
             and row["observation_id"] in obs and obs[row["observation_id"]]["source_id"] == PLANNED_SOURCE)
    context = {
        "runs": _index(planned_runs, lambda r: r["run_id"]),
        "observations": _index(pobs, lambda r: r["observation_id"]),
        "events": _index(pevents, lambda r: r["event_id"]),
        "evidence": _index(p_evidence, lambda r: (r["event_id"], r["observation_id"])),
    }
    need({r["event_id"] for r in p_evidence} == {r["event_id"] for r in pevents}
         and {r["observation_id"] for r in p_evidence} == {r["observation_id"] for r in pobs})
    evidence_pairs = {(r["event_id"], r["observation_id"]) for r in evidence}
    relations = _rows(bundle, "relationships")
    chains = _rows(bundle, "chains")
    for r in relations:
        need(set(r) == REL_FIELDS and r["from_event_id"] in ev and r["to_event_id"] in ev)
        a, b = r["from_event_id"], r["to_event_id"]
        need(a.startswith(PLANNED_EVENT) and b.startswith(EVENT_PREFIX))
        refs = r["evidence_refs"]
        need(isinstance(refs, list) and 2 <= len(refs) <= 4 and len(set(refs)) == len(refs)
             and (a, refs[0]) in evidence_pairs and all((b, ref) in evidence_pairs for ref in refs[1:]))
        need(r["confidence_class"] in ("verified", "supported", "indicative"))
    linked = {r["event_id"]: set() for r in pevents}
    for r in relations:
        if r["confidence_class"] in ("verified", "supported"):
            linked[r["from_event_id"]].add(r["to_event_id"])
    seen = set()
    for r in chains:
        need(set(r) == CHAIN_FIELDS and isinstance(r["event_ids"], list) and bool(r["event_ids"]))
        ids = r["event_ids"]
        a = ids[0]
        need(a in linked and a not in seen and len(set(ids)) == len(ids)
             and set(ids[1:]) == linked[a])
        seen.add(a)
        ref = r["primary_area_ref"]
        need(isinstance(ref, str) and ref.startswith("observation:")
             and (a, ref[len("observation:"):]) in evidence_pairs)
    need(seen == set(linked))
    return context, {"relationships": _index(relations, lambda r: r["relationship_id"]),
                     "chains": _index(chains, lambda r: r["chain_id"])}


def compare_spatial_links(replay, retained):
    result = {"status": "HOLD", "reason": "native_semantic_or_link_projection_hold",
              "counts": {}, "computed_geometry_verified": False, "causality_authorized": False,
              "absence_authorized": False, "baseline_authorized": False,
              "event_authorized": False, "publication_authorized": False}
    try:
        if compare_native_semantics(replay, retained)["status"] != "PASS_NATIVE_SEMANTIC_SUPPORT_ONLY":
            return result
        ca, a = _project(replay)
        cb, b = _project(retained)
        if ca != cb:
            result["reason"] = "planned_context_mismatch"
            return result
        for section in a:
            left, right = a[section], b[section]
            result["counts"][section] = {
                "replay": len(left), "retained": len(right),
                "missing_from_retained": len(left.keys() - right.keys()),
                "retained_extra": len(right.keys() - left.keys()),
                "changed": sum(left[k] != right[k] for k in left.keys() & right.keys()),
            }
        result["reason"] = "link_or_chain_difference"
        if all(not (v["missing_from_retained"] or v["retained_extra"] or v["changed"])
               for v in result["counts"].values()):
            result["status"] = "PASS_SCOPED_LINK_SUPPORT_ONLY"
            result["reason"] = "exact_scoped_relationships_and_chains"
    except Exception:
        result["counts"] = {}
    return result
