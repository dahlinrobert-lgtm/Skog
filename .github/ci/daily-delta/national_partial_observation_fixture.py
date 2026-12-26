"""PM-033 synthetic-only observation/diagnostic decision rehearsal.

Not imported by a production collector. No network, files, feature payloads,
provider identifiers, source adapter or customer/publication authority.
"""
from datetime import datetime
import re

SCOPE = "fixture-national-planned"
MAX_IDS = 1000


def _ids(values, *, allow_empty=False):
    if type(values) is not list or len(values) > MAX_IDS:
        raise ValueError("invalid fixture ID list")
    if not values and not allow_empty:
        raise ValueError("empty inventory")
    if any(type(value) is not str or re.fullmatch(r"FX[0-9]{4}", value) is None for value in values):
        raise ValueError("non-fixture identifier")
    if len(set(values)) != len(values):
        raise ValueError("duplicate identifier")
    return set(values)


def _timestamp(value):
    if type(value) is not str or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value) is None:
        raise ValueError("invalid UTC fixture timestamp")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def rehearse(*, scope, observed_at, initial_ids, observed_ids, integrity_verified,
             final_status, final_ids=None, baseline=None):
    """Compare separately supplied synthetic captures; never fetch or publish.

    observed_ids means independently validated positive fixture receipts, not an
    inference from an ID-only inventory. The boolean is a synthetic claim only.
    The actual national collector is unchanged and does not retain these rows.
    """
    if scope != SCOPE or type(scope) is not str:
        raise ValueError("unsupported scope")
    observed_time = _timestamp(observed_at)
    if integrity_verified is not True:
        raise ValueError("unverified retrieval")
    initial = _ids(initial_ids)
    observed = _ids(observed_ids, allow_empty=True)
    if not observed <= initial:
        raise ValueError("unexpected observed identifier")
    if type(final_status) is not str or final_status not in ("observed", "failed", "not_run"):
        raise ValueError("invalid final inventory status")
    if final_status == "observed":
        final = _ids(final_ids)
    elif final_ids is not None:
        raise ValueError("final inventory without observation")
    else:
        final = None

    preserved = None
    if baseline is not None:
        if type(baseline) is not dict or set(baseline) != {"scope", "observed_at", "ids"}:
            raise ValueError("invalid baseline shape")
        if baseline["scope"] != scope or _timestamp(baseline["observed_at"]) >= observed_time:
            raise ValueError("baseline scope/time mismatch")
        previous_ids = _ids(baseline["ids"])
        preserved = {"scope": scope, "observed_at": baseline["observed_at"],
                     "ids": sorted(previous_ids)}

    missing = initial - observed
    # This is diagnostic information, not a lifecycle classification.
    diagnostic = {
        "final_status": final_status,
        "initial_count": len(initial),
        "observed_count": len(observed),
        "unresolved_count": len(missing),
        "missing_still_listed_count": None,
        "missing_no_longer_listed_count": None,
        "newly_listed_count": None,
        "no_longer_listed_count": None,
        "inventory_stable": None,
    }
    if final is not None:
        diagnostic.update(
            missing_still_listed_count=len(missing & final),
            missing_no_longer_listed_count=len(missing - final),
            newly_listed_count=len(final - initial),
            no_longer_listed_count=len(initial - final),
            inventory_stable=final == initial,
        )
    complete_candidate = not missing and final is not None and final == initial
    if complete_candidate:
        status = "complete_candidate"
    elif not observed:
        status = "unavailable"
    elif missing:
        status = "partial"
    else:
        status = "inventory_unverified" if final is None else "inventory_changed"
    return {
        "scope": scope,
        "observed_at": observed_at,
        "status": status,
        "diagnostic": diagnostic,
        "positive_fixture_ids": sorted(observed),
        "last_complete_baseline": preserved,
        "baseline_replaced": False,
        "whole_day_verified": False,
        "absence_is_removal": False,
        "customer_publication_allowed": False,
        "alerts_allowed": False,
        "actual_source_requests": 0,
        "production_authority": False,
    }
