"""T2B.3: fixture-only A–D coverage and declared acquisition dependency audit.

Never a real label/independence/release decision. Replays T2B.2, not caller counts.
"""
from collections import defaultdict
from dataclasses import dataclass

from scripts.sentinel_fusion_source_receipts_synthetic import review_synthetic_source_receipts
from scripts.sentinel_reference_coastal_pilot_scope import TOKEN

MODELS = {
    "A": ("sentinel2_l2a",),
    "B": ("sentinel2_l2a", "ordinary_orthophoto"),
    "C": ("sentinel2_l2a", "laser_tree_height"),
    "D": ("sentinel2_l2a", "ordinary_orthophoto", "laser_tree_height"),
}
# Dispositions are diagnostic; preserve each original source status separately.
COMBO_PRECEDENCE = ("invalid", "unsupported", "missing", "unknown", "candidate_overlap",
                    "qualified_metadata")
DEPENDENCY_STATES = ("not_assessed", "shared_fixture_group", "unknown_mapping",
                     "no_known_shared_fixture_group")


@dataclass(frozen=True)
class SyntheticAcquisitionAlias:
    namespace: str
    acquisition_id: str
    group: str


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _token(value):
    _require(type(value) is str and TOKEN.fullmatch(value) is not None, "invalid_alias_token")


def _owners(receipts, references):
    # Owner is (role, slot, source, phase), not individual contributors. Several
    # captures inside one observation do not independently increase sample n.
    inputs, refs, benchmarks = {}, {}, {}
    for r in receipts:
        p = r.payload
        def add(table, phase, keys):
            table[(r.slot_id, r.source, phase)] = set(keys)
        if r.source == "sentinel2_l2a":
            add(inputs, "before", (("s2", p.before.acquisition_id),))
            add(inputs, "after", (("s2", p.after.acquisition_id),))
        elif r.source == "ordinary_orthophoto":
            add(inputs, "input", (("ortho", c.capture_id) for c in p.contributors))
        elif r.source == "laser_tree_height":
            add(inputs, "input", (("laser_scan", p.scan_id), ("laser_delivery", p.delivery_id)))
        elif r.source == "satmosaik":
            add(benchmarks, "benchmark", (("mosaic", p.mosaic_id),))
    for r in references:
        for phase, obs in (("before", r.before), ("after", r.after)):
            refs[(r.slot_id, "reference", phase)] = {("ortho", c.capture_id) for c in obs.contributors}
    return inputs, refs, benchmarks


def _aliases(aliases, all_keys):
    _require(type(aliases) is tuple and len(aliases) <= 2048, "alias_budget")
    mapping = {}
    for row in aliases:
        _require(type(row) is SyntheticAcquisitionAlias, "invalid_alias")
        for value in (row.namespace, row.acquisition_id, row.group):
            _token(value)
        key = (row.namespace, row.acquisition_id)
        _require(key in all_keys, "unknown_alias_identity")
        _require(key not in mapping, "duplicate_alias_identity")
        mapping[key] = row.group
    return mapping


def _audit(owners, mapping):
    direct, groups, unknown = defaultdict(set), defaultdict(set), set()
    for owner, keys in owners.items():
        if not keys:
            unknown.add(owner)
        for key in keys:
            direct[key].add(owner)
            if key in mapping:
                groups[mapping[key]].add(owner)
            else:
                unknown.add(owner)
    shared = set()
    for members in list(direct.values()) + list(groups.values()):
        if len(members) > 1:
            shared.update(members)
    return shared, unknown


def _status(owners, shared, unknown):
    if owners & shared:
        return "shared_fixture_group"
    if not owners or owners & unknown:
        return "unknown_mapping"
    return "no_known_shared_fixture_group"


def review_synthetic_combinations(slots, policies, receipts, aliases=(), references=(), *,
                                  confirm_synthetic):
    replay = review_synthetic_source_receipts(slots, policies, receipts, references,
                                              confirm_synthetic=confirm_synthetic)
    matrix = replay["matrix"]
    inputs, refs, benchmarks = _owners(receipts, references)
    all_keys = set().union(*inputs.values(), *refs.values(), *benchmarks.values())
    mapping = _aliases(aliases, all_keys)
    lookup = {(r["slot_id"], r["source"]): r["status"] for r in matrix["outcomes"]}
    planned = matrix["planned_per_source"]
    reports = {}
    for model, sources in MODELS.items():
        eligible_inputs = {k: v for k, v in inputs.items() if k[1] in sources}
        shared, unknown = _audit(eligible_inputs, mapping)
        counts = dict.fromkeys(("not_selected",) + COMBO_PRECEDENCE, 0)
        counts["not_selected"] = planned - len(slots)
        deps = dict.fromkeys(DEPENDENCY_STATES, 0)
        deps["not_assessed"] = counts["not_selected"]
        outcomes = []
        for slot in sorted(slots, key=lambda x: x.slot_id):
            per_source = {source: lookup[slot.slot_id, source] for source in sources}
            status = next(s for s in COMBO_PRECEDENCE if s in per_source.values())
            counts[status] += 1
            owned = {o for o in eligible_inputs if o[0] == slot.slot_id}
            dep = _status(owned, shared, unknown) if status == "qualified_metadata" else "not_assessed"
            deps[dep] += 1
            outcomes.append({"slot_id": slot.slot_id, "source_statuses": per_source,
                             "metadata_status": status, "dependency_status": dep})
        _require(sum(counts.values()) == planned and sum(deps.values()) == planned,
                 "unreconciled_combination_counts")
        reports[model] = {"required_sources": list(sources), "planned": planned,
                          "metadata_counts": counts, "dependency_counts": deps, "outcomes": outcomes}
    # Independent reference examination includes every input and reference
    # owner, even unresolved inputs. Excludes explicitly benchmark-only data.
    # This never marks a reference independent, even when no known sharing.
    shared, unknown = _audit({**inputs, **refs}, mapping)
    references_report = []
    for r in replay["reference_intervals"]:
        owned = {o for o in refs if o[0] == r["slot_id"]}
        dep = _status(owned, shared, unknown)
        references_report.append({**r, "dependency_status": dep})
    return {"status": "synthetic_combination_census_complete",
            "policy_digest": replay["policy_digest"], "planned_per_model": planned,
            "models": reports, "benchmark_only": matrix["counts_by_source"]["satmosaik"],
            "reference_diagnostics": references_report,
            "reference_missing_slots": replay["reference_missing_slots"],
            "actual_independence_verified": False, "actual_combination_coverage_verified": False,
            "actual_reference_verified": False, "model_evaluation_authorized": False,
            "assets_requested": False, "source_requests": 0, "customer_publication": False}
