import base64
import hashlib
import io
import stat
import unittest
import warnings
import zipfile
from unittest.mock import patch

from scripts.property_boden_capacity_fixture import (
    capacity_fixture, GIB, RESERVE, COMPLETED_MEMBER_BYTES,
    WORK_QUOTA, STAGE_QUOTA_CANDIDATE, p0a_capacity_fixture, PROPERTY_MEMBER_BYTES,
    p0a_planned_zip_fixture, SYNTHETIC_PLANNED_MEMBER, SYNTHETIC_ZIP_LIMIT,
    SYNTHETIC_EXPANDED_LIMIT,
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

class BodenP0aPlannedZipFixtureTests(unittest.TestCase):
    def archive(self, entries=None, compression=zipfile.ZIP_DEFLATED):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w", compression=compression) as z:
            for name, payload in (entries if entries is not None else
                                  [(SYNTHETIC_PLANNED_MEMBER, b"x" * 8192)]):
                z.writestr(name, payload)
        return stream.getvalue()

    def replay(self, data, **kw):
        args = dict(archive_bytes=data, expected_zip_bytes=len(data),
                    expected_zip_sha256=hashlib.sha256(data).hexdigest(),
                    originals_outside_work_domain=True, work_used_bytes=0,
                    work_free_bytes=WORK_QUOTA, work_other_increment_bytes=0)
        args.update(kw)
        r = p0a_planned_zip_fixture(**args)
        for flag in ("execution_allowed", "provisioning_authorized",
                     "custody_verified", "resource_enforcement_verified",
                     "private_pilot_ready", "completed_phase_authorized",
                     "member_payload_verified"):
            self.assertIs(r[flag], False)
        return r

    def test_pinned_metadata_uses_expanded_not_compressed_without_payload_access(self):
        data = base64.b64decode(
            'UEsDBBQAAAAIAAAAIVDFBTkSGQAAAAAgAAAWAAAAc3ludGhldGljLXBsYW5uZWQuZ3Br'
            'Z+3BAQ0AAADCoNqPbw43oAAAAAAAAACAdwNQSwECFAMUAAAACAAAACFQxQU5EhkAAAAA'
            'IAAAFgAAAAAAAAAAAAAAgAEAAAAAc3ludGhldGljLXBsYW5uZWQuZ3BrZ1BLBQYAAAAA'
            'AQABAEQAAABNAAAAAAA=')
        self.assertLess(len(data), 8192)
        with patch.object(zipfile.ZipFile, "open", side_effect=AssertionError), patch.object(
                zipfile.ZipFile, "extract", side_effect=AssertionError), patch.object(
                zipfile.ZipFile, "extractall", side_effect=AssertionError):
            r = self.replay(data, expected_zip_bytes=167,
                            expected_zip_sha256='38046f3729ee6ee101fe12b84c16f0c8c6a4b8301000753cabcef43708007d71')
        self.assertTrue(r["synthetic_metadata_accepted"])
        self.assertEqual(r["advertised_planned_member_bytes"], 8192)
        self.assertEqual(r["required_increment_bytes"], PROPERTY_MEMBER_BYTES + 8192)
        self.assertEqual(r["status"], "fits_candidate_arithmetic_only")

    def test_pin_mismatch_and_invalid_input_hold(self):
        data = self.archive()
        cases = (("wrong_size", dict(expected_zip_bytes=len(data)+1)),
                 ("wrong_hash", dict(expected_zip_sha256="0"*64)),
                 ("boolean_size", dict(expected_zip_bytes=True)),
                 ("mutable_archive", dict(archive_bytes=bytearray(data))),
                 ("missing_hash", dict(expected_zip_sha256=None)))
        for label, kw in cases:
            with self.subTest(case=label):
                r = self.replay(data, **kw)
                self.assertEqual(r["reason"], "synthetic_zip_pin_mismatch")
                self.assertIsNone(r["required_increment_bytes"])

    def test_invalid_archive_or_unbounded_fixture_holds(self):
        for data in (b"not a zip", self.archive()[:-10]):
            self.assertEqual(self.replay(data)["reason"], "synthetic_zip_invalid")
        self.assertEqual(self.replay(b"x"*(SYNTHETIC_ZIP_LIMIT+1))["reason"],
                         "synthetic_zip_pin_mismatch")
        data = self.archive([(SYNTHETIC_PLANNED_MEMBER, b"x"*(SYNTHETIC_EXPANDED_LIMIT+1))])
        self.assertEqual(self.replay(data)["reason"], "synthetic_zip_member_rejected")

    def test_unexpected_and_ambiguous_members_hold(self):
        for name in ("../synthetic-planned.gpkg", "/synthetic-planned.gpkg",
                     "completed.gpkg", "synthetic-planned.gpkg/"):
            self.assertEqual(self.replay(self.archive([(name, b"x")]))["reason"],
                             "synthetic_zip_member_rejected")
        symlink = zipfile.ZipInfo(SYNTHETIC_PLANNED_MEMBER)
        symlink.create_system = 3
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        self.assertEqual(self.replay(self.archive([(symlink, b"target")]))["reason"],
                         "synthetic_zip_member_rejected")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            data = self.archive([(SYNTHETIC_PLANNED_MEMBER, b"x")]*2)
        self.assertEqual(self.replay(data)["reason"], "synthetic_zip_shape_rejected")
        self.assertEqual(self.replay(self.archive([]))["reason"],
                         "synthetic_zip_shape_rejected")

    def test_metadata_success_does_not_override_capacity_or_domain(self):
        data = self.archive()
        limit = WORK_QUOTA - RESERVE - PROPERTY_MEMBER_BYTES - 8192
        for other, expected in ((limit, "fits_candidate_arithmetic_only"),
                                (limit+1, "hold")):
            r = self.replay(data, work_other_increment_bytes=other)
            self.assertTrue(r["synthetic_metadata_accepted"])
            self.assertEqual(r["status"], expected)
        self.assertEqual(self.replay(data, originals_outside_work_domain=None)["reason"],
                         "original_domain_scope_unconfirmed")
        self.assertEqual(self.replay(data, work_other_increment_bytes=None)["reason"],
                         "unknown_or_invalid_capacity")


if __name__ == "__main__":
    unittest.main()
