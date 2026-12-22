import unittest

from scripts.property_boden_capacity_fixture import (
    capacity_fixture, GIB, RESERVE, COMPLETED_MEMBER_BYTES,
    WORK_QUOTA, STAGE_QUOTA_CANDIDATE, p0a_capacity_fixture, PROPERTY_MEMBER_BYTES,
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



class BodenP0aCapacityFixtureTests(unittest.TestCase):
    def scenario(self, **kw):
        args = dict(originals_outside_work_domain=True, planned_member_bytes=2*GIB,
                    work_used_bytes=GIB, work_free_bytes=WORK_QUOTA-GIB,
                    work_other_increment_bytes=GIB)
        args.update(kw)
        result = p0a_capacity_fixture(**args)
        self.assertEqual(result["phase"], "P0a")
        self.assertIs(result["fixture_only"], True)
        for flag in ("execution_allowed", "provisioning_authorized", "custody_verified",
                     "resource_enforcement_verified", "private_pilot_ready",
                     "completed_phase_authorized"):
            self.assertIs(result[flag], False)
        return result

    def test_p0a_charges_two_expanded_members_and_other_allocations(self):
        r = self.scenario()
        self.assertEqual(r["status"], "fits_candidate_arithmetic_only")
        self.assertEqual(r["property_member_bytes"], 43380736)
        self.assertEqual(r["required_increment_bytes"], 43380736 + 3*GIB)

    def test_missing_expansion_does_not_infer_from_zip_or_free(self):
        for size in (None, 0, -1, True, 1.5, "72534184"):
            with self.subTest(size=size):
                r = self.scenario(planned_member_bytes=size)
                self.assertEqual(r["reason"], "planned_expanded_size_unknown_or_invalid")
                self.assertIsNone(r["required_increment_bytes"])

    def test_original_scope_must_be_explicit(self):
        for scope in (False, None, 1, "true"):
            self.assertEqual(self.scenario(originals_outside_work_domain=scope)["reason"],
                             "original_domain_scope_unconfirmed")

    def test_work_budget_exact_and_one_byte_over(self):
        used, other = GIB, GIB
        remaining = WORK_QUOTA - RESERVE - used - other - PROPERTY_MEMBER_BYTES
        self.assertEqual(self.scenario(planned_member_bytes=remaining)["status"],
                         "fits_candidate_arithmetic_only")
        self.assertEqual(self.scenario(planned_member_bytes=remaining+1)["reason"],
                         "work_budget_exceeded")
        self.assertEqual(self.scenario(work_other_increment_bytes=other+1,
                                       planned_member_bytes=remaining)["reason"],
                         "work_budget_exceeded")

    def test_effective_free_independent_of_quota_and_host_free(self):
        required = PROPERTY_MEMBER_BYTES + 3*GIB + RESERVE
        self.assertEqual(self.scenario(work_free_bytes=required)["status"],
                         "fits_candidate_arithmetic_only")
        self.assertEqual(self.scenario(work_free_bytes=required-1)["reason"],
                         "work_budget_exceeded")
        self.assertEqual(self.scenario(work_free_bytes=WORK_QUOTA)["reason"],
                         "work_inconsistent_capacity")
        self.assertEqual(self.scenario(work_used_bytes=WORK_QUOTA+1)["reason"],
                         "work_inconsistent_capacity")

    def test_missing_or_invalid_other_and_existing_usage_not_zero(self):
        for name in ("work_used_bytes", "work_free_bytes", "work_other_increment_bytes"):
            for value in (None, -1, True, "0"):
                with self.subTest(name=name, value=value):
                    self.assertEqual(self.scenario(**{name: value})["reason"],
                                     "unknown_or_invalid_capacity")

    def test_p0b_model_does_not_supply_p0a_expansion_or_authority(self):
        self.assertGreater(COMPLETED_MEMBER_BYTES + RESERVE, WORK_QUOTA)
        self.assertEqual(self.scenario(planned_member_bytes=None)["status"], "hold")
        self.assertEqual(self.scenario(planned_member_bytes=COMPLETED_MEMBER_BYTES)["status"],
                         "hold")

if __name__ == "__main__":
    unittest.main()
