import unittest

from scripts.property_boden_capacity_fixture import (
    capacity_fixture, GIB, RESERVE, COMPLETED_MEMBER_BYTES,
    WORK_QUOTA, STAGE_QUOTA_CANDIDATE,
)


class BodenCapacityFixtureTests(unittest.TestCase):
    def scenario(self, **kw):
        args = dict(separate_domains=True, stage_used_bytes=0,
                    stage_free_bytes=STAGE_QUOTA_CANDIDATE,
                    stage_other_increment_bytes=0, work_used_bytes=0,
                    work_free_bytes=WORK_QUOTA, work_increment_bytes=GIB)
        args.update(kw)
        return capacity_fixture(**args)

    def test_candidate_fit_never_authorizes(self):
        r = self.scenario()
        self.assertEqual(r["status"], "fits_candidate_arithmetic_only")
        self.assertTrue(r["fixture_only"])
        for flag in ("execution_allowed", "provisioning_authorized",
                     "custody_verified", "resource_enforcement_verified",
                     "private_pilot_ready"):
            self.assertIs(r[flag], False)

    def test_shared_or_unknown_domain_is_held(self):
        for v in (False, None, 1, "true"):
            self.assertEqual(self.scenario(separate_domains=v)["reason"],
                             "separate_domains_not_assumed")
        self.assertGreater(COMPLETED_MEMBER_BYTES + RESERVE, WORK_QUOTA)

    def test_missing_and_invalid_bytes_hold(self):
        for v in (None, True, -1, 0.5, "1"):
            with self.subTest(v=v):
                self.assertEqual(self.scenario(stage_other_increment_bytes=v)["reason"],
                                 "unknown_or_invalid_capacity")
        self.assertEqual(self.scenario(work_increment_bytes=None)["status"], "hold")

    def test_stage_boundary_and_one_byte_over(self):
        available = STAGE_QUOTA_CANDIDATE - RESERVE - COMPLETED_MEMBER_BYTES
        self.assertEqual(self.scenario(stage_other_increment_bytes=available)["status"],
                         "fits_candidate_arithmetic_only")
        self.assertEqual(self.scenario(stage_other_increment_bytes=available + 1)["reason"],
                         "stage_budget_exceeded")

    def test_work_boundary_and_one_byte_over(self):
        self.assertEqual(self.scenario(work_increment_bytes=WORK_QUOTA - RESERVE)["status"],
                         "fits_candidate_arithmetic_only")
        self.assertEqual(self.scenario(work_increment_bytes=WORK_QUOTA - RESERVE + 1)["reason"],
                         "work_budget_exceeded")

    def test_existing_usage_and_free_capacity_are_both_charged(self):
        self.assertEqual(self.scenario(stage_used_bytes=7 * GIB,
                                       stage_free_bytes=9 * GIB)["reason"],
                         "stage_budget_exceeded")
        self.assertEqual(self.scenario(work_free_bytes=GIB)["reason"],
                         "work_budget_exceeded")
        self.assertEqual(self.scenario(stage_free_bytes=COMPLETED_MEMBER_BYTES + RESERVE - 1)["reason"],
                         "stage_budget_exceeded")

    def test_inconsistent_effective_free_is_not_host_free(self):
        self.assertEqual(self.scenario(stage_free_bytes=STAGE_QUOTA_CANDIDATE + 1)["reason"],
                         "stage_inconsistent_capacity")
        self.assertEqual(self.scenario(work_used_bytes=1)["reason"],
                         "work_inconsistent_capacity")


if __name__ == "__main__":
    unittest.main()
