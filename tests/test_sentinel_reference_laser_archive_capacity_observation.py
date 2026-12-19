import copy
import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_archive_capacity_observation as c
from test_sentinel_reference_laser_private_archive_contract import sample


def evidence():
    return dict(synthetic_only=True, generation="fixture-v2",
        evaluation_utc="2026-12-19T12:05:00Z",
        targets=dict(staging_volume="fixture-volume-a", archive_volume="fixture-volume-a",
            working_volume="fixture-volume-a", cloud_account="fixture-account-a"),
        pairs=[
            dict(local=dict(volume="fixture-volume-a", observed_utc="2026-12-19T12:00:00Z",
                fixed_local=True, complete=True, total_bytes=1000, free_bytes=130,
                caller_available_bytes=110),
                cloud=dict(account="fixture-account-a", observed_utc="2026-12-19T12:00:30Z",
                    complete=True, quota_state="normal", total_bytes=1000, used_bytes=850,
                    remaining_bytes=100)),
            dict(local=dict(volume="fixture-volume-a", observed_utc="2026-12-19T12:04:00Z",
                fixed_local=True, complete=True, total_bytes=1000, free_bytes=120,
                caller_available_bytes=100),
                cloud=dict(account="fixture-account-a", observed_utc="2026-12-19T12:04:20Z",
                    complete=True, quota_state="normal", total_bytes=1000, used_bytes=850,
                    remaining_bytes=130))])


def verify(f=None, e=None):
    return c.verify_synthetic_capacity(sample() if f is None else f,
                                       evidence() if e is None else e)


class Capacity(unittest.TestCase):
    def assert_hold(self, r, reason):
        self.assertEqual(r["status"], "blocked")
        self.assertEqual(r["reason"], reason)
        self.assertIsNone(r["synthetic_capacity_plan"])
        self.assertIsNone(r["synthetic_transfer_ceiling_bytes"])
        self.assertIsNone(r["synthetic_capacity_observation_sha256"])
        self.assertFalse(r["download_authorized"])
        self.assertFalse(r["storage_write_authorized"])
        self.assertEqual(r["network_requests"], 0)

    def test_complete(self):
        r = verify()
        self.assertEqual(r["reason"], "synthetic_capacity_observation_complete")
        self.assertEqual(r["synthetic_transfer_ceiling_bytes"], 30)
        self.assertEqual(len(r["synthetic_capacity_observation_sha256"]), 64)
        self.assertEqual(r["status"], "blocked")
        for key in ("actual_capacity_verified", "actual_local_capacity_verified",
                    "actual_cloud_quota_verified", "actual_target_identity_verified",
                    "actual_capacity_reserved", "actual_clock_verified",
                    "receipt_is_authorization", "download_authorized", "storage_write_authorized"):
            self.assertIs(r[key], False)
        for private in ("fixture-account-a", "fixture-volume-a", "sample.zip"):
            self.assertNotIn(private, str(r))

    def test_exact_capacity_boundary(self):
        f = sample(); f["capacity"].update(local_reserve_bytes=73, cloud_reserve_bytes=91,
                                            transfer_budget_bytes=9)
        self.assertEqual(verify(f)["synthetic_transfer_ceiling_bytes"], 9)

    def test_cloud_limit(self):
        f = sample(); f["capacity"]["cloud_reserve_bytes"] = 80
        self.assertEqual(verify(f)["synthetic_transfer_ceiling_bytes"], 20)

    def test_transfer_limit(self):
        f = sample(); f["capacity"]["transfer_budget_bytes"] = 10
        self.assertEqual(verify(f)["synthetic_transfer_ceiling_bytes"], 10)

    def test_local_reserve_insufficient(self):
        f = sample(); f["capacity"]["local_reserve_bytes"] = 74
        self.assert_hold(verify(f), "local_capacity")

    def test_cloud_reserve_insufficient(self):
        f = sample(); f["capacity"]["cloud_reserve_bytes"] = 92
        self.assert_hold(verify(f), "cloud_capacity")

    def test_plan_cannot_use_higher_local(self):
        f = sample(); f["capacity"]["local_free_bytes"] = 110
        self.assert_hold(verify(f), "capacity_observation_mismatch")

    def test_plan_cannot_use_higher_cloud(self):
        f = sample(); f["capacity"]["cloud_free_bytes"] = 130
        self.assert_hold(verify(f), "capacity_observation_mismatch")

    def test_earlier_lower_local_retained(self):
        e = evidence(); e["pairs"][0]["local"]["caller_available_bytes"] = 90
        self.assert_hold(verify(e=e), "capacity_observation_mismatch")

    def test_later_lower_cloud_retained(self):
        e = evidence(); e["pairs"][1]["cloud"]["remaining_bytes"] = 90
        self.assert_hold(verify(e=e), "capacity_observation_mismatch")

    def test_caller_available_not_volume_free(self):
        f = sample(); f["capacity"]["local_free_bytes"] = 120
        self.assert_hold(verify(f), "capacity_observation_mismatch")

    def test_remaining_not_total_minus_used(self):
        f = sample(); f["capacity"]["cloud_free_bytes"] = 150
        self.assert_hold(verify(f), "capacity_observation_mismatch")

    def test_split_volume(self):
        e = evidence(); e["targets"]["working_volume"] = "fixture-volume-b"
        self.assert_hold(verify(e=e), "single_volume_required")

    def test_volume_substitution(self):
        e = evidence(); e["pairs"][1]["local"]["volume"] = "fixture-volume-b"
        self.assert_hold(verify(e=e), "volume_identity")

    def test_account_substitution(self):
        e = evidence(); e["pairs"][1]["cloud"]["account"] = "fixture-account-b"
        self.assert_hold(verify(e=e), "account_identity")

    def test_no_real_identity(self):
        e = evidence(); e["targets"]["cloud_account"] = "owner@example.com"
        self.assert_hold(verify(e=e), "account_identity")

    def test_generation(self):
        e = evidence(); e["generation"] = "fixture-v3"
        self.assert_hold(verify(e=e), "observation_generation")

    def test_missing_pair(self):
        e = evidence(); e["pairs"].pop()
        self.assert_hold(verify(e=e), "observation_pair_count")

    def test_extra_pair(self):
        e = evidence(); e["pairs"].append(e["pairs"][0])
        self.assert_hold(verify(e=e), "observation_pair_count")

    def test_stale(self):
        e = evidence(); e["pairs"][0]["local"]["observed_utc"] = "2026-12-19T11:59:59Z"
        self.assert_hold(verify(e=e), "observation_age")

    def test_future(self):
        e = evidence(); e["pairs"][1]["local"]["observed_utc"] = "2026-12-19T12:05:01Z"
        self.assert_hold(verify(e=e), "observation_age")

    def test_skew(self):
        e = evidence(); e["pairs"][0]["cloud"]["observed_utc"] = "2026-12-19T12:00:31Z"
        self.assert_hold(verify(e=e), "observation_skew")

    def test_replay_pair(self):
        e = evidence(); e["pairs"][1] = copy.deepcopy(e["pairs"][0])
        self.assert_hold(verify(e=e), "observation_order")

    def test_bad_time(self):
        e = evidence(); e["evaluation_utc"] = "2026-02-30T12:05:00Z"
        self.assert_hold(verify(e=e), "timestamp_invalid")

    def test_incomplete_local(self):
        for key in ("complete", "fixed_local"):
            e = evidence(); e["pairs"][1]["local"][key] = False
            self.assert_hold(verify(e=e), "local_observation_incomplete")

    def test_incomplete_cloud(self):
        e = evidence(); e["pairs"][1]["cloud"]["complete"] = False
        self.assert_hold(verify(e=e), "cloud_observation_incomplete")

    def test_quota_status(self):
        for value in ("unknown", "restricted", None):
            e = evidence(); e["pairs"][1]["cloud"]["quota_state"] = value
            self.assert_hold(verify(e=e), "cloud_quota_state")

    def test_local_inconsistent(self):
        e = evidence(); e["pairs"][1]["local"]["caller_available_bytes"] = 121
        self.assert_hold(verify(e=e), "local_capacity_inconsistent")

    def test_cloud_inconsistent(self):
        e = evidence(); e["pairs"][1]["cloud"]["remaining_bytes"] = 151
        self.assert_hold(verify(e=e), "cloud_capacity_inconsistent")

    def test_total_changed(self):
        for source in ("local", "cloud"):
            e = evidence(); e["pairs"][1][source]["total_bytes"] += 1
            self.assert_hold(verify(e=e), "capacity_total_changed")

    def test_invalid_byte_types(self):
        for value in (True, 1.0, -1, 2**50+1, None):
            e = evidence(); e["pairs"][1]["local"]["free_bytes"] = value
            self.assert_hold(verify(e=e), "observation_bytes")

    def test_no_live(self):
        e = evidence(); e["synthetic_only"] = False
        self.assert_hold(verify(e=e), "observation_not_synthetic")

    def test_extra_field(self):
        e = evidence(); e["pairs"][1]["cloud"]["token"] = "not-used"
        r = verify(e=e)
        self.assert_hold(r, "cloud_observation_shape")
        self.assertNotIn("not-used", str(r))

    def test_receipt_binds_nonminimum_reading(self):
        e = evidence(); e["pairs"][0]["local"]["caller_available_bytes"] = 111
        self.assertNotEqual(verify()["synthetic_capacity_observation_sha256"],
                            verify(e=e)["synthetic_capacity_observation_sha256"])

    def test_receipt_binds_manifest(self):
        f = sample(); f["entries"][0]["retrieved_utc"] = "2026-12-19T12:01:00Z"
        self.assertNotEqual(verify()["synthetic_capacity_observation_sha256"],
                            verify(f)["synthetic_capacity_observation_sha256"])

    def test_receipt_deterministic(self):
        self.assertEqual(verify(), verify())

    def test_cli_inert(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", c.__file__, "--live"],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stderr, "")
        self.assertEqual(json.loads(p.stdout), {"status":"blocked",
            "reason":"capacity_observation_activation_not_implemented","network_requests":0})
