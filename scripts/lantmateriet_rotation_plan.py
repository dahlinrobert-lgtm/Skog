"""Offline calendar plan for the existing Lantmäteriet 27-group manifest.

Only public municipality codes and historical ZIP-size planning metadata.
No clock, I/O, source requests, Azure writes, retention or activation.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
from collections import Counter

from scripts.lantmateriet_stac_coverage_audit import load_expected_municipality_codes

FIELDS = ["group", "planned_calendar_day", "municipality_code", "zip_size_bytes"]


def rotation_day_plan(manifest_bytes: bytes, reference_bytes: bytes, *, calendar_day: int) -> dict:
    """Validate the entire manifest before returning an inert day's selection."""
    if type(calendar_day) is not int or not 1 <= calendar_day <= 31:
        raise ValueError("invalid explicit calendar day")
    expected = load_expected_municipality_codes(reference_bytes.decode("utf-8-sig"))
    if len(expected) != 290 or any(not re.fullmatch(r"[0-9]{4}", c) for c in expected):
        raise ValueError("SCB reference must contain exactly 290 municipality codes")
    expected_set = set(expected)
    reader = csv.DictReader(io.StringIO(manifest_bytes.decode("utf-8-sig")))
    if reader.fieldnames != FIELDS:
        raise ValueError("invalid rotation manifest header")
    groups = {g: [] for g in range(1, 28)}
    observed = set()
    for row in reader:
        if set(row) != set(FIELDS) or any(v is None for v in row.values()):
            raise ValueError("invalid rotation row")
        g = row["group"]
        day = row["planned_calendar_day"]
        code = row["municipality_code"]
        size = row["zip_size_bytes"]
        if g not in {str(n) for n in groups} or day != g:
            raise ValueError("invalid group or calendar assignment")
        if code not in expected_set or code in observed:
            raise ValueError("unknown or duplicate municipality")
        if not re.fullmatch(r"[1-9][0-9]{0,14}", size):
            raise ValueError("invalid positive ZIP byte count")
        observed.add(code)
        groups[int(g)].append({"municipality_code": code, "zip_size_bytes": int(size)})
    if observed != expected_set:
        raise ValueError("incomplete municipality coverage")
    if Counter(map(len, groups.values())) != {10: 7, 11: 20}:
        raise ValueError("invalid group cardinality")
    selected = sorted(groups.get(calendar_day, []), key=lambda r: r["municipality_code"])
    return {
        "status": "calendar_group_planned" if calendar_day <= 27 else "reserve_window_only",
        "calendar_day": calendar_day,
        "group": calendar_day if calendar_day <= 27 else None,
        "packages": selected,
        "planned_zip_bytes": sum(r["zip_size_bytes"] for r in selected),
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "reference_sha256": hashlib.sha256(reference_bytes).hexdigest(),
        "municipality_count": len(observed),
        "group_count": len(groups),
        "plan_only": True, "download_authorized": False,
        "azure_write_authorized": False, "rotation_activated": False,
        "national_release_authorized": False, "retention_change_authorized": False,
    }
