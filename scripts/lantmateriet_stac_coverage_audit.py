"""Read-only comparison of Lantmäteriet STAC item IDs with the SCB 2026 register."""
from __future__ import annotations

import csv
import io
import re
from collections import Counter
from typing import Any


def load_expected_municipality_codes(csv_text: str) -> list[str]:
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames or "municipality_code" not in reader.fieldnames:
        raise ValueError("SCB reference CSV is missing municipality_code column")
    codes = [row["municipality_code"].strip() for row in reader]
    if any(not re.fullmatch(r"\d{4}", code) for code in codes):
        raise ValueError("SCB reference contains an invalid four-digit municipality code")
    duplicates = sorted(code for code, count in Counter(codes).items() if count > 1)
    if duplicates:
        raise ValueError(f"SCB reference contains duplicate municipality codes: {duplicates}")
    if not codes:
        raise ValueError("SCB reference contains no municipality codes")
    return codes


def audit_inventory_coverage(items: list[dict[str, Any]], expected_codes: list[str]) -> dict[str, Any]:
    """Compare item IDs as four-digit strings; do not infer from asset titles."""
    if not items:
        raise ValueError("Refusing to audit an empty STAC item inventory")
    if not expected_codes:
        raise ValueError("Refusing to audit without an expected municipality register")

    item_ids = [item.get("item_id") for item in items]
    invalid_ids = sorted({value for value in item_ids if not isinstance(value, str) or not re.fullmatch(r"\d{4}", value)})
    valid_ids = [value for value in item_ids if isinstance(value, str) and re.fullmatch(r"\d{4}", value)]
    counts = Counter(valid_ids)
    duplicates = sorted(code for code, count in counts.items() if count > 1)
    expected = set(expected_codes)
    observed = set(valid_ids)
    missing = sorted(expected - observed)
    unknown = sorted(observed - expected)

    asset_count = 0
    known_size_bytes = 0
    assets_missing_size = 0
    items_without_one_data_asset = []
    for item in items:
        assets = item.get("assets")
        if not isinstance(assets, list):
            assets = []
        asset_count += len(assets)
        data_assets = [asset for asset in assets if isinstance(asset, dict) and asset.get("key") == "data" and "data" in (asset.get("roles") or [])]
        if len(assets) != 1 or len(data_assets) != 1:
            items_without_one_data_asset.append(item.get("item_id"))
        for asset in assets:
            size = asset.get("file_size") if isinstance(asset, dict) else None
            if isinstance(size, int) and not isinstance(size, bool) and size >= 0:
                known_size_bytes += size
            else:
                assets_missing_size += 1

    return {
        "expected_count": len(expected_codes),
        "observed_item_count": len(items),
        "distinct_valid_code_count": len(observed),
        "duplicate_codes": duplicates,
        "invalid_item_ids": invalid_ids,
        "missing_codes": missing,
        "unknown_codes": unknown,
        "coverage_exact": not (duplicates or invalid_ids or missing or unknown) and len(items) == len(expected_codes),
        "asset_count": asset_count,
        "known_asset_size_bytes": known_size_bytes,
        "assets_missing_size": assets_missing_size,
        "items_without_exactly_one_data_asset": sorted(str(value) for value in items_without_one_data_asset),
    }
