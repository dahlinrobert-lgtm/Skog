"""Artificial bounded geographic nomination; no real geography or acquisition.

Only disjoint integer rectangles in an invented local grid are admitted.
Real EPSG:3006 polygon geometry, catalog completeness and authority remain HOLD.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_geographic_nomination_contract"}')
    raise SystemExit(2)

import re
from . import sentinel_reference_laser_local_pilot_contract as pilot
from . import sentinel_reference_laser_delivery_pair_contract as pair

MAX_CELLS = 8
_SCOPE = {"synthetic_only": True, "scope": "fixture-lulea-nomination",
          "geometry": "fixture-integer-rectangles", "census_complete": True}
_PLAN_KEYS = {"source_plan", "intent", "mappings", "transcript", "receipt"}


def _report(reason, census=None, paired=False):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_nomination_consistent": census is not None,
            "synthetic_nomination_census": census,
            "synthetic_pair_bound": paired,
            "actual_geography_verified": False, "actual_catalog_verified": False,
            "actual_cell_selected": False, "actual_historical_availability_verified": False,
            "actual_rights_verified": False, "owner_approval_verified": False,
            "listing_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "customer_release_authorized": False,
            "network_requests": 0}


def _intersection(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def rehearse_nomination(scope, candidates, receipt):
    """Select by canonical fixture ID only after validating the complete roster.

    All rows must have valid whole-object plans, even rejected geographic rows.
    Partial/boundary-only coverage is deliberately excluded. The independent
    roster pin and declared census are artificial, not proof of actual discovery.
    Existing single-cell fixture alias is internal to each candidate plan.
    """
    if (not pilot._exact(scope, _SCOPE, {"municipality_bounds", "expected_ids"})
            or not pilot._bounds(scope["municipality_bounds"])
            or type(scope["expected_ids"]) is not list
            or not 1 <= len(scope["expected_ids"]) <= MAX_CELLS
            or not all(type(x) is str and re.fullmatch(r"fixture-cell-[a-z]", x)
                       for x in scope["expected_ids"])
            or scope["expected_ids"] != sorted(set(scope["expected_ids"]))):
        return _report("fixture_geographic_scope_rejected")
    if type(candidates) is not list or len(candidates) != len(scope["expected_ids"]):
        return _report("fixture_roster_incomplete")
    by_id = {}
    seen_bounds = []
    for row in candidates:
        if (type(row) is not dict or set(row) != {"cell_id", "pilot"}
                or type(row["cell_id"]) is not str
                or row["cell_id"] not in scope["expected_ids"]
                or row["cell_id"] in by_id
                or type(row["pilot"]) is not dict or set(row["pilot"]) != _PLAN_KEYS):
            return _report("fixture_candidate_shape_or_identity_rejected")
        plan = row["pilot"]
        if pilot.rehearse_local_pilot(**plan)["synthetic_local_pilot_consistent"] is not True:
            return _report("fixture_candidate_whole_object_plan_rejected")
        bounds = plan["intent"]["cell_bounds"]
        if any(_intersection(bounds, old) for old in seen_bounds):
            return _report("fixture_overlapping_index_cells_rejected")
        seen_bounds.append(bounds)
        by_id[row["cell_id"]] = plan
    if sorted(by_id) != scope["expected_ids"]:
        return _report("fixture_roster_incomplete")
    pins = [{"cell_id": key, "pilot_receipt_sha256": pilot._hash(by_id[key]["receipt"])}
            for key in sorted(by_id)]
    expected = {"synthetic_only": True, "scope_sha256": pilot._hash(scope),
                "roster_sha256": pilot._hash(pins)}
    if not pilot._exact(receipt, expected, set()):
        return _report("fixture_nomination_receipt_rejected")
    full, partial, outside = [], 0, 0
    for key in sorted(by_id):
        bounds = by_id[key]["intent"]["cell_bounds"]
        covered = _intersection(bounds, scope["municipality_bounds"])
        area = (bounds[2]-bounds[0]) * (bounds[3]-bounds[1])
        if covered == area:
            full.append(key)
        elif covered:
            partial += 1
        else:
            outside += 1
    if not full:
        return _report("fixture_no_fully_covered_cell")
    chosen = full[0]
    return _report("synthetic_geographic_nomination_complete", {
        "candidate_cells": len(by_id), "fully_covered_cells": len(full),
        "partial_cells": partial, "outside_or_boundary_only_cells": outside,
        "nominated_fixture_cell": chosen,
        "pilot_receipt_sha256": pilot._hash(by_id[chosen]["receipt"]),
    })


def rehearse_nominated_pair(scope, candidates, receipt, before, after, pair_receipt):
    """Only the independently validated nominated plan may link to a pair.

    Initial engineering object may be either temporal member. Both observations
    and distinct delivery receipts are still validated by the existing pair gate.
    """
    nomination = rehearse_nomination(scope, candidates, receipt)
    if nomination["synthetic_nomination_consistent"] is not True:
        return nomination
    checked = pair.rehearse_delivery_pair(before, after, pair_receipt)
    if checked["synthetic_delivery_pair_consistent"] is not True:
        return _report("fixture_delivery_pair_rejected")
    census = nomination["synthetic_nomination_census"]
    selected = census["pilot_receipt_sha256"]
    if selected not in (pilot._hash(before["pilot"]["receipt"]),
                        pilot._hash(after["pilot"]["receipt"])):
        return _report("fixture_pair_not_bound_to_nomination")
    return _report("synthetic_nominated_pair_complete", census, paired=True)
