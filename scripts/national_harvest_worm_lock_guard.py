#!/usr/bin/env python3
"""Fail-closed preflight for the one-time national-harvest WORM policy lock."""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

BASELINE_PATH = Path("data/national_harvest_worm_lock_baseline.json")
LOCK_NOT_BEFORE = date(2026, 12, 28)


def _load(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _normal_etag(value: Any) -> str:
    return str(value or "").strip().strip('"').lower()


def evaluate(policy_doc: dict, blob_rows: list[dict], now: datetime, baseline: dict) -> tuple[str, str]:
    if now.tzinfo is None:
        return "BLOCKED", "Current timestamp must include a timezone."
    if policy_doc.get("hasImmutabilityPolicy") is not True:
        return "BLOCKED", "Container immutability policy is missing."
    policy = policy_doc.get("immutabilityPolicy") or {}
    if str(policy.get("state", "")).lower() == "locked":
        return "ALREADY_LOCKED", "Policy is already locked; no mutation is required."
    if str(policy.get("state", "")).lower() != "unlocked":
        return "BLOCKED", "Policy state is not exactly Unlocked."
    if int(policy.get("immutabilityPeriodSinceCreationInDays", -1)) != baseline["retentionDays"]:
        return "BLOCKED", "Retention period differs from the approved one-day baseline."
    if _normal_etag(policy.get("etag")) != _normal_etag(baseline["policyEtag"]):
        return "BLOCKED", "Policy ETag differs from the approved baseline."
    if policy_doc.get("hasLegalHold") is not False:
        return "BLOCKED", "Legal hold state is not explicitly false."
    if policy_doc.get("leaseState") != "Available":
        return "BLOCKED", "Container lease state is not Available."
    if policy_doc.get("publicAccess") != "None":
        return "BLOCKED", "Container public access is not None."

    expected = {
        (row["name"], int(row["size"]), row["etag"], row["blobType"])
        for row in baseline["objects"]
    }
    actual = set()
    for row in blob_rows:
        try:
            actual.add((row["name"], int(row["size"]), row["etag"], row["blobType"]))
        except (KeyError, TypeError, ValueError):
            return "BLOCKED", "Blob inventory contains a row with missing or invalid fields."
    if len(actual) != len(blob_rows):
        return "BLOCKED", "Blob inventory contains duplicate rows."
    if actual != expected:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        return "BLOCKED", f"Blob inventory differs from baseline (missing={len(missing)}, changed_or_unexpected={len(unexpected)})."
    if now.date() < LOCK_NOT_BEFORE:
        return "WAIT", f"Baseline is unchanged; lock date has not arrived; earliest allowed date is {LOCK_NOT_BEFORE.isoformat()}."
    return "READY", "Policy and all 11 synthetic blobs exactly match the approved baseline."


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", required=True)
    parser.add_argument("--blobs", required=True)
    parser.add_argument("--now", help="Timezone-aware ISO-8601 timestamp; defaults to current UTC.")
    parser.add_argument("--github-output")
    args = parser.parse_args()

    baseline = _load(str(BASELINE_PATH))
    policy = _load(args.policy)
    blobs = _load(args.blobs)
    now = datetime.fromisoformat(args.now.replace("Z", "+00:00")) if args.now else datetime.now(timezone.utc)
    status, reason = evaluate(policy, blobs, now, baseline)
    result = {"status": status, "ready": status == "READY", "reason": reason}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as handle:
            handle.write(f"ready={'true' if status == 'READY' else 'false'}\n")
            handle.write(f"status={status}\n")
            handle.write(f"reason={reason}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
