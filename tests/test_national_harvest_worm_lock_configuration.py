import json
import unittest
from pathlib import Path


class WormLockConfigurationTests(unittest.TestCase):
    def test_inventory_baseline_has_exactly_eleven_objects(self):
        baseline = json.loads(Path("data/national_harvest_worm_lock_baseline.json").read_text(encoding="utf-8"))
        self.assertEqual(len(baseline["objects"]), 11)
        self.assertEqual(baseline["retentionDays"], 1)
        self.assertEqual(baseline["policyEtag"], "8df4d86f534b96a")
        self.assertEqual(len({row["name"] for row in baseline["objects"]}), 11)

    def test_locker_role_has_no_blob_write_or_delete(self):
        role = json.loads(Path("config/azure/skog-national-harvest-worm-locker-role.json").read_text(encoding="utf-8"))
        self.assertIn("Microsoft.Storage/storageAccounts/blobServices/containers/immutabilityPolicies/lock/action", role["Actions"])
        self.assertIn("Microsoft.Storage/storageAccounts/blobServices/containers/immutabilityPolicies/read", role["Actions"])
        self.assertIn("Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read", role["DataActions"])
        self.assertFalse(any("write" in action.lower() or "delete" in action.lower() for action in role["Actions"] + role["DataActions"]))
        self.assertFalse(role["NotActions"])
        self.assertFalse(role["NotDataActions"])

    def test_bootstrap_targets_only_the_dedicated_container(self):
        script = Path("scripts/bootstrap_national_harvest_worm_locker.sh").read_text(encoding="utf-8")
        self.assertIn('CONTAINER="skogsstyrelsen-national-harvest"', script)
        self.assertIn('GITHUB_ENVIRONMENT="national-harvest-worm-lock"', script)
        self.assertIn('ROLE_FILE="config/azure/skog-national-harvest-worm-locker-role.json"', script)
        self.assertNotIn("Storage Blob Data Contributor", script)


if __name__ == "__main__":
    unittest.main()
