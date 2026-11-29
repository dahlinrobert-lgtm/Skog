import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.national_harvest_worm_lock_guard import evaluate

BASELINE = {
    "policyEtag": "8df4d86f534b96a",
    "retentionDays": 1,
    "objects": [
        {"name": "synthetic/a.txt", "size": 3, "etag": "0xabc", "blobType": "BlockBlob"}
    ],
}
POLICY = {
    "hasImmutabilityPolicy": True,
    "immutabilityPolicy": {
        "etag": '"8df4d86f534b96a"',
        "immutabilityPeriodSinceCreationInDays": 1,
        "state": "Unlocked",
    },
    "hasLegalHold": False,
    "leaseState": "Available",
    "publicAccess": "None",
}
BLOBS = [{"name": "synthetic/a.txt", "size": 3, "etag": "0xabc", "blobType": "BlockBlob"}]
AFTER_DATE = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)


class WormLockGuardTests(unittest.TestCase):
    def test_waits_before_lock_date(self):
        status, _ = evaluate(POLICY, BLOBS, datetime(2026, 12, 27, 23, 59, tzinfo=timezone.utc), BASELINE)
        self.assertEqual(status, "WAIT")

    def test_policy_drift_blocks_even_before_lock_date(self):
        changed = json.loads(json.dumps(POLICY))
        changed["immutabilityPolicy"]["etag"] = '"different"'
        status, reason = evaluate(
            changed,
            BLOBS,
            datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc),
            BASELINE,
        )
        self.assertEqual(status, "BLOCKED", reason)

    def test_blob_inventory_drift_blocks_even_before_lock_date(self):
        changed = BLOBS + [{"name": "synthetic/unexpected.txt", "size": 1, "etag": "0xnew", "blobType": "BlockBlob"}]
        status, reason = evaluate(
            POLICY,
            changed,
            datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc),
            BASELINE,
        )
        self.assertEqual(status, "BLOCKED", reason)

    def test_exact_baseline_is_ready_on_or_after_date(self):
        status, _ = evaluate(POLICY, BLOBS, AFTER_DATE, BASELINE)
        self.assertEqual(status, "READY")

    def test_committed_azure_inventory_baseline_passes_guard(self):
        baseline = json.loads(Path("data/national_harvest_worm_lock_baseline.json").read_text(encoding="utf-8"))
        policy = {
            "hasImmutabilityPolicy": True,
            "immutabilityPolicy": {
                "etag": f'"{baseline["policyEtag"]}"',
                "immutabilityPeriodSinceCreationInDays": baseline["retentionDays"],
                "state": "Unlocked",
            },
            "hasLegalHold": False,
            "leaseState": "Available",
            "publicAccess": "None",
        }
        status, reason = evaluate(policy, baseline["objects"], AFTER_DATE, baseline)
        self.assertEqual(status, "READY", reason)
        self.assertEqual(len(baseline["objects"]), 11)

    def test_policy_etag_change_blocks(self):
        changed = json.loads(json.dumps(POLICY))
        changed["immutabilityPolicy"]["etag"] = '"different"'
        status, _ = evaluate(changed, BLOBS, AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_retention_change_blocks(self):
        changed = json.loads(json.dumps(POLICY))
        changed["immutabilityPolicy"]["immutabilityPeriodSinceCreationInDays"] = 2
        status, _ = evaluate(changed, BLOBS, AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_new_blob_blocks(self):
        changed = BLOBS + [{"name": "synthetic/new.txt", "size": 1, "etag": "0xnew", "blobType": "BlockBlob"}]
        status, _ = evaluate(POLICY, changed, AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_missing_blob_blocks(self):
        status, _ = evaluate(POLICY, [], AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_changed_blob_etag_blocks(self):
        changed = [dict(BLOBS[0], etag="0xchanged")]
        status, _ = evaluate(POLICY, changed, AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_legal_hold_blocks(self):
        changed = json.loads(json.dumps(POLICY))
        changed["hasLegalHold"] = True
        status, _ = evaluate(changed, BLOBS, AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_lease_blocks(self):
        changed = json.loads(json.dumps(POLICY))
        changed["leaseState"] = "Leased"
        status, _ = evaluate(changed, BLOBS, AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_public_container_blocks(self):
        changed = json.loads(json.dumps(POLICY))
        changed["publicAccess"] = "Blob"
        status, _ = evaluate(changed, BLOBS, AFTER_DATE, BASELINE)
        self.assertEqual(status, "BLOCKED")

    def test_locked_policy_is_idempotent(self):
        changed = json.loads(json.dumps(POLICY))
        changed["immutabilityPolicy"]["state"] = "Locked"
        status, _ = evaluate(changed, BLOBS, AFTER_DATE, BASELINE)
        self.assertEqual(status, "ALREADY_LOCKED")

    def test_missing_timezone_blocks(self):
        status, _ = evaluate(POLICY, BLOBS, datetime(2026, 12, 28), BASELINE)
        self.assertEqual(status, "BLOCKED")


if __name__ == "__main__":
    unittest.main()
