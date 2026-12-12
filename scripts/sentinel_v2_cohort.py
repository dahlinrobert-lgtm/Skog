"""Prepare the exact frozen cohort for V2; no network or persistence."""
import re
from scripts.probe_sentinel_extended_windows import frozen_report, checked_cohort, COLLECTION, utc_datetime
from scripts.probe_sentinel_planned_harvest_stac import canonical_sha256
from scripts.sentinel_v2_control import footprint, timestamp

def prepare(data_dir, archive):
    frozen = frozen_report(archive)
    events = checked_cohort(data_dir, frozen)
    if len(events) != 5 or len(frozen["events"]) != 5:
        raise ValueError("unexpected cohort size")
    result = []
    for index, (event, original) in enumerate(zip(events, frozen["events"], strict=True), 1):
        geometry = event["geometry"]
        footprint(geometry)
        digest = canonical_sha256(geometry)
        if digest != original["geometry_sha256"] or digest != event["geometry_sha256"]:
            raise ValueError("event geometry digest mismatch")
        known = next((item for item in original["sentinel"][COLLECTION]["items"]
                      if isinstance(item.get("item_id"), str) and isinstance(item.get("acquired_at"), str)), None)
        if not known or not known["item_id"]:
            raise ValueError("missing frozen control")
        historical = known.get("geometry_sha256")
        if not isinstance(historical, str) or not re.fullmatch(r"[0-9a-f]{64}", historical):
            raise ValueError("missing historical digest")
        result.append({"polygon_index":index, "geometry":geometry, "event_geometry_sha256":digest,
                       "known_id":known["item_id"], "known_acquired_at":timestamp(known["acquired_at"]),
                       "day":utc_datetime({"properties":{"datetime":known["acquired_at"]}}).date(),
                       "historical_footprint_sha256":historical})
    if len({event["event_id"] for event in events}) != 5:
        raise ValueError("duplicate event identity")
    return result
