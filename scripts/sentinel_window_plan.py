"""Plan cumulative metadata windows without treating future dates as missing data."""
from datetime import date, timedelta

BEFORE = (14, 30, 60)
AFTER = (42, 90, 180, 360)

def plan_windows(anchor: date, as_of: date):
    rows = []
    for before in BEFORE:
        for after in AFTER:
            end = anchor + timedelta(days=after)
            rows.append({"before_days": before, "after_days": after,
                         "start": (anchor-timedelta(days=before)).isoformat(),
                         "end": end.isoformat(),
                         "status": "eligible" if end < as_of else "not_mature"})
    return rows
