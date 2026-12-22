"""Artificial paired-height change descriptors, not a cause classifier.

Same normalized grid and independently bound scan-date fixtures only.
Zero/missing/low samples stay excluded. Shape and intensity descriptors
cannot establish that a height loss is caused by clearcut or thinning.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_change_features_contract"}')
    raise SystemExit(2)

import hashlib
import json
import struct
from . import sentinel_reference_laser_scan_date_contract as scan

_KEYS = {"header", "payload", "mask", "raster_receipt", "index_rows", "associations", "receipt"}
# Artificial diagnostic bin only, not a forestry or product threshold.
FIXTURE_LARGE_LOSS_DM = 50


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode("ascii")).hexdigest()


def _report(reason, census=None):
    return {"decision": "HOLD", "reason": reason, "synthetic_change_features_consistent": census is not None,
            "synthetic_change_features": census, "actual_geometry_verified": False,
            "actual_scan_dates_verified": False, "actual_physical_change_verified": False,
            "actual_cause_verified": False, "actual_clearcut_verified": False,
            "actual_thinning_verified": False, "actual_accuracy_verified": False,
            "customer_release_authorized": False, "model_evaluation_authorized": False,
            "network_requests": 0}


def _components(indices, width, height):
    # Four-edge connectivity only; diagonals do not join patches.
    remaining = set(indices)
    sizes = []
    while remaining:
        todo = [remaining.pop()]
        size = 0
        while todo:
            i = todo.pop()
            size += 1
            r, c = divmod(i, width)
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                rr, cc = r+dr, c+dc
                j = rr*width+cc
                if 0 <= rr < height and 0 <= cc < width and j in remaining:
                    remaining.remove(j)
                    todo.append(j)
        sizes.append(size)
    return len(sizes), max(sizes, default=0)


def rehearse_change_features(before, after, receipt):
    """Rebuild prior QA/date receipts, then count paired physical descriptors.

    No alignment/resampling/model or actual extent. A non-increasing pair
    has no temporal support. Every pixel is counted exactly once as excluded,
    non-increasing, loss, equal, or gain. No implied stand height/volume loss.
    """
    for observation in (before, after):
        if type(observation) is not dict or set(observation) != _KEYS:
            return _report("fixture_observation_shape_rejected")
        if scan.rehearse_scan_dates(**observation)["synthetic_scan_date_consistent"] is not True:
            return _report("fixture_scan_date_required")
    h1, h2 = before["header"], after["header"]
    if h1 != h2:
        return _report("fixture_same_grid_required")
    expected = {"synthetic_only": True, "before_scan_receipt_sha256": _hash(before["receipt"]),
                "after_scan_receipt_sha256": _hash(after["receipt"])}
    if (type(receipt) is not dict or set(receipt) != set(expected) or
            any(type(receipt[k]) is not type(v) or receipt[k] != v for k, v in expected.items())):
        return _report("fixture_feature_receipt_rejected")
    w, h = h1["width"], h1["height"]
    census = dict(total_pixels=w*h, excluded_pixels=0, non_increasing_date_pixels=0,
                  loss_pixels=0, equal_pixels=0, gain_pixels=0,
                  loss_dm_sum=0, gain_dm_sum=0, large_loss_pixels=0,
                  large_loss_components=0, largest_large_loss_component=0)
    large_loss = set()
    for i, ((a,), (b,), ma, mb, da, db) in enumerate(zip(
            struct.iter_unpack("<h", before["payload"]), struct.iter_unpack("<h", after["payload"]),
            before["mask"], after["mask"], before["associations"], after["associations"])):
        if not ma or not mb or a < 5 or b < 5:
            census["excluded_pixels"] += 1
        elif da["acquisition_day"] >= db["acquisition_day"]:
            census["non_increasing_date_pixels"] += 1
        elif a > b:
            loss = a-b
            census["loss_pixels"] += 1
            census["loss_dm_sum"] += loss
            if loss >= FIXTURE_LARGE_LOSS_DM:
                large_loss.add(i)
        elif a < b:
            census["gain_pixels"] += 1
            census["gain_dm_sum"] += b-a
        else:
            census["equal_pixels"] += 1
    census["large_loss_pixels"] = len(large_loss)
    census["large_loss_components"], census["largest_large_loss_component"] = _components(large_loss, w, h)
    if sum(census[k] for k in ("excluded_pixels", "non_increasing_date_pixels", "loss_pixels",
                               "equal_pixels", "gain_pixels")) != w*h:
        return _report("fixture_feature_denominator_rejected")
    if census["excluded_pixels"] + census["non_increasing_date_pixels"] == w*h:
        return _report("fixture_no_eligible_pair")
    return _report("synthetic_change_features_complete", census)
