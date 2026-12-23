"""Atomic internal map/timeline review parity, never a customer feed.

The timeline groups by the fictional observation end date, not change,
detection or publication date. No baseline, event creation or release.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_shared_review_contract"}')
    raise SystemExit(2)

import hashlib
import json
from . import sentinel_reference_laser_map_projection_contract as map_review
from . import sentinel_reference_laser_scan_date_contract as scan

MAX_ITEMS = 8
_ITEM_KEYS = {"before", "after", "feature_receipt", "context", "common_receipt", "request", "receipt"}
_REQUEST_KEYS = {"synthetic_only", "view", "cell"}
_PROJECTION_PIN_KEYS = {"synthetic_only", "request_sha256", "feature_receipt_sha256",
                        "common_receipt_sha256", "candidate_result_sha256"}
_FLAGS = ("actual_geometry_verified", "actual_change_verified", "actual_class_verified",
          "actual_event_date_verified", "actual_quality_verified", "actual_rights_verified",
          "customer_release_authorized")
_CATEGORIES = {"fixture_clearcut_candidate": "fixture_review_clearcut_candidate",
               "fixture_thinning_candidate": "fixture_review_thinning_candidate",
               "fixture_indeterminate": "fixture_review_indeterminate"}
_COMMON = {"synthetic_only", "preview_ref", "cell", "category", "candidate_state", "candidate_reason",
           "observation_period", "quality", "projection_receipt_sha256", "customer_visibility",
           "rights_evidence_ref"}


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _hex(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _matches(obj, expected):
    return (type(obj) is dict and set(obj) == set(expected)
            and all(type(obj[k]) is type(v) and obj[k] == v for k, v in expected.items()))


def _report(reason, page=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_shared_review_consistent": page is not None,
            "synthetic_shared_review": page, "customer_map_payload": None, "customer_feed_payload": None,
            "actual_geometry_verified": False, "actual_change_verified": False, "actual_class_verified": False,
            "actual_event_date_verified": False, "actual_quality_verified": False, "actual_rights_verified": False,
            "actual_feed_event_created": False, "customer_release_authorized": False, "network_requests": 0}


def _preview(result, item):
    keys = set(_FLAGS) | {"decision", "reason", "network_requests", "synthetic_preview_consistent",
                          "synthetic_internal_preview", "customer_map_payload", "customer_feed_payload"}
    if (type(result) is not dict or set(result) != keys or result["decision"] != "HOLD"
            or result["reason"] != "synthetic_internal_map_preview_complete"
            or type(result["network_requests"]) is not int or result["network_requests"] != 0
            or any(result[k] is not False for k in _FLAGS) or result["synthetic_preview_consistent"] is not True
            or result["customer_map_payload"] is not None or result["customer_feed_payload"] is not None):
        return None
    p = result["synthetic_internal_preview"]
    r = item["receipt"]
    if (type(p) is not dict or set(p) != _COMMON | {"view", "local_extent"}
            or p["synthetic_only"] is not True or p["view"] != "fixture_internal_map_review"
            or p["cell"] != item["request"]["cell"] or p["projection_receipt_sha256"] != _hash(r)
            or p["preview_ref"] != "fixture_preview_" + _hash(r)
            or p["customer_visibility"] != "not_assessed" or p["rights_evidence_ref"] is not None
            or type(p["candidate_state"]) is not str or p["candidate_state"] not in _CATEGORIES
            or p["category"] != _CATEGORIES[p["candidate_state"]]):
        return None
    if p["candidate_state"] == "fixture_indeterminate":
        if p["candidate_reason"] not in ("fixture_context_unresolved", "fixture_no_coherent_candidate"):
            return None
    elif p["candidate_reason"] != "fixture_single_candidate_only":
        return None
    # The actual child validated this exact pair/context; verify the projected
    # period and local support extent, not a geographical change footprint.
    context, before = item["context"], item["before"]
    if type(context) is not dict or type(before) is not dict or type(before.get("header")) is not dict:
        return None
    h = before["header"]
    w, height = h.get("width"), h.get("height")
    b, a = context.get("before_day"), context.get("after_day")
    if (type(w) is not int or type(height) is not int or not 1 <= w <= 64 or not 1 <= height <= 64
            or not scan._day(b) or not scan._day(a) or b >= a
            or not _matches(p["observation_period"], {"before_day": b, "after_day": a, "treatment_date": None})):
        return None
    extent = p["local_extent"]
    if (not _matches(extent, {"frame": "fixture_pixel_grid", "bounds": [0, 0, w, height],
                              "role": "fixture_observation_support_not_change_footprint"})
            or any(type(v) is not int for v in extent["bounds"])):
        return None
    q = p["quality"]
    numeric = {"total_pixels", "usable_ordered_pixels", "loss_pixels", "equal_pixels", "gain_pixels",
               "large_loss_pixels"}
    if (type(q) is not dict or set(q) != numeric | {"calibrated_confidence"}
            or q["calibrated_confidence"] is not None
            or any(type(q[k]) is not int or q[k] < 0 for k in numeric)
            or q["total_pixels"] != w*height or q["usable_ordered_pixels"] != w*height
            or q["loss_pixels"] + q["equal_pixels"] + q["gain_pixels"] != w*height
            or q["large_loss_pixels"] > q["loss_pixels"]):
        return None
    return p


def rehearse_shared_review(items, receipt):
    """One bounded batch, one actual map projection per item, two review views.

    Reject the entire batch on a missing/invalid member, stale pin or duplicate
    cell. No successful subset, absent/empty layer or historical alert.
    """
    if type(items) is not list or not 1 <= len(items) <= MAX_ITEMS:
        return _report("fixture_review_batch_rejected")
    roster, cells = [], set()
    for item in items:
        if type(item) is not dict or set(item) != _ITEM_KEYS:
            return _report("fixture_review_item_rejected")
        req, pin = item["request"], item["receipt"]
        if (type(req) is not dict or set(req) != _REQUEST_KEYS or req["synthetic_only"] is not True
                or type(req["view"]) is not str or req["view"] != "fixture_internal_map_review"
                or type(req["cell"]) is not str or req["cell"] not in map_review.CELLS
                or type(pin) is not dict or set(pin) != _PROJECTION_PIN_KEYS or pin["synthetic_only"] is not True
                or any(not _hex(pin[k]) for k in _PROJECTION_PIN_KEYS - {"synthetic_only"})):
            return _report("fixture_review_item_rejected")
        if req["cell"] in cells:
            return _report("fixture_duplicate_review_cell")
        cells.add(req["cell"])
        roster.append({"cell": req["cell"], "projection_receipt_sha256": _hash(pin)})
    # Bind a canonical cell order. Incoming order is irrelevant to the views.
    expected = {"synthetic_only": True, "scope": "fixture_internal_shared_review",
                "member_roster_sha256": _hash(sorted(roster, key=lambda x: x["cell"]))}
    if not _matches(receipt, expected):
        return _report("fixture_shared_receipt_rejected")
    previews = []
    for item in items:
        p = _preview(map_review.rehearse_map_projection(**item), item)
        if p is None:
            return _report("fixture_member_projection_rejected")
        previews.append(p)
    if len({p["preview_ref"] for p in previews}) != len(items):
        return _report("fixture_duplicate_preview_ref")
    # Same ordering and shared row values for both views. The local extent is
    # map-only; the timeline day is explicitly the observation end day.
    previews.sort(key=lambda p: p["cell"])
    previews.sort(key=lambda p: p["observation_period"]["after_day"], reverse=True)
    maps, timeline = [], []
    for p in previews:
        shared = {k: p[k] for k in _COMMON}
        maps.append(dict(shared, local_extent=p["local_extent"],
                         observation_period=dict(p["observation_period"]), quality=dict(p["quality"])))
        timeline.append(dict(shared, observation_period=dict(p["observation_period"]), quality=dict(p["quality"]),
                             observation_end_day=p["observation_period"]["after_day"],
                             detected_at=None, event_id=None, source_event_at=None, source_published_at=None))
    return _report("synthetic_shared_review_complete", {
        "synthetic_only": True, "view": "fixture_internal_shared_review",
        "review_receipt_sha256": _hash(receipt), "observation_count": len(previews),
        "timeline_day_semantics": "fixture_observation_end_not_event_or_detection",
        "map_review_items": maps, "timeline_review_items": timeline})
