"""Inert bridge from artificial common-grid support to blind reference review.

Existing blind-review/eligibility logic, not a second label authority.
A support receipt cannot supply the independent observation or a model result.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_laser_reference_support_contract"}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_sentinel_overlap_contract as overlap
from . import sentinel_reference_blind_review as blind

_SUPPORT_KEYS = {"header", "payload", "mask", "raster_receipt", "index_rows", "associations",
                 "scan_receipt", "coarse", "before_mask", "after_mask", "receipt"}
_REVIEW_KEYS = {"packet", "packet_bytes", "expected_packet_sha256", "expected_reviewers",
                "votes", "gates"}


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, cls=None):
    return {"decision": "HOLD", "reason": reason,
            "synthetic_reference_support_consistent": cls is not None,
            "synthetic_reference_class": cls,
            "synthetic_binary_fixture_eligible": cls in ("positive_harvest", "negative_stable"),
            "actual_common_grid_verified": False, "actual_reference_evidence_verified": False,
            "actual_independence_verified": False, "actual_blinding_verified": False,
            "actual_reviewer_identity_verified": False, "actual_leakage_control_verified": False,
            "actual_model_execution_verified": False, "actual_accuracy_verified": False,
            "model_evaluation_authorized": False, "owner_approval_verified": False,
            "listing_authorized": False, "download_authorized": False,
            "storage_write_authorized": False, "network_requests": 0}


def rehearse_reference_support(support, review, receipt):
    """Require whole artificial area support and independently reviewed label.

    The strict whole-area criterion is an invented conservative fixture gate,
    not a production sampling threshold. A bound exact digest is consistency,
    not genuine evidence, independence, identity, blinding, or secure custody.
    """
    if type(support) is not dict or set(support) != _SUPPORT_KEYS:
        return _report("fixture_support_shape_rejected")
    result = overlap.rehearse_overlap(**support)
    if result["synthetic_overlap_consistent"] is not True:
        return _report("fixture_overlap_required")
    census = result["synthetic_overlap_census"]
    if census["full_support_cells"] != census["coarse_cells"]:
        return _report("fixture_full_area_support_required")
    if type(review) is not dict or set(review) != _REVIEW_KEYS:
        return _report("fixture_review_shape_rejected")
    try:
        reviewed = blind.reconcile_synthetic_reviews(**review, confirm_synthetic=True)
    except (TypeError, ValueError):
        return _report("fixture_blind_review_rejected")
    packet = review["packet"]
    coarse = support["coarse"]
    # Domain-separated artificial AOI representation, not a real geometry hash.
    area = _hash(["fixture_common_grid_area_v1", coarse["epsg"], coarse["bounds"]])
    if (packet.area_sha256 != area or
            packet.window_start.isoformat() != coarse["before_day"] or
            packet.window_end.isoformat() != coarse["after_day"]):
        return _report("fixture_review_area_or_window_mismatch")
    # Reject exact reuse of any prior receipt digest or pinned sample/header/mask
    # as observation evidence. Non-equality is necessary, never sufficient for
    # independence; provenance/rights/blinding in the existing fixture are still hypothetical.
    support_digests = set()
    for name in ("raster_receipt", "scan_receipt", "receipt"):
        prior = support[name]
        support_digests.add(_hash(prior))
        support_digests.update(v for v in prior.values() if type(v) is str)
    if ({packet.before_evidence_sha256, packet.after_evidence_sha256} & support_digests):
        return _report("fixture_support_evidence_reuse_rejected")
    if reviewed["status"] != "eligible_fixture" or reviewed["eligibility"]["fixture_eligible"] is not True:
        return _report("fixture_independent_review_ineligible")
    cls = reviewed["eligibility"]["fixture_class"]
    if cls not in ("positive_harvest", "negative_stable", "other_change"):
        return _report("fixture_review_class_rejected")
    expected = {"synthetic_only": True, "overlap_receipt_sha256": _hash(support["receipt"]),
                "review_receipt_sha256": reviewed["receipt_sha256"], "area_sha256": area}
    if (type(receipt) is not dict or set(receipt) != set(expected) or
            any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_reference_support_receipt_rejected")
    return _report("synthetic_reference_support_complete", cls)
