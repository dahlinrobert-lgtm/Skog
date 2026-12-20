"""Fail-closed unit tests of the 200-row-only resource envelope."""
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from scripts.private_property_envelope_preflight import (
    ChangedMembership, ROLES, sample, validate, workload,
)
from scripts.private_property_synchronized_resource_sampler import (
    IncompleteSampling, TransientTreeMutation, MAX_SAMPLE_GAP_NS,
)
from scripts.private_property_isolated_generation_resource import run


class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.roles = {role: (i+10, i+100) for i, role in enumerate(sorted(ROLES))}
        self.members = tuple(self.roles.values())

    def candidate(self, **overrides):
        args = dict(census=Mock(return_value=self.members),
                    rss=Mock(return_value=1024),
                    tree=Mock(return_value=(512, 1)),
                    free=Mock(return_value=SimpleNamespace(free=4096)),
                    clock=Mock(side_effect=[10, 20]))
        args.update(overrides)
        return sample(self.roles["coordinator"][0], Path("."), **args)

    def series(self):
        return [self.candidate() | {"timestamp_ns": t} for t in (30, 50)]

    def report(self):
        return dict(serving=dict(
            overlap_requests=[dict(reader=r, step=s, start_ns=20+s, end_ns=21+s,
                                   classification="matched")
                              for r in range(4) for s in range(8)],
            post_switch_old_denials=4, new_reference_matches=1),
            builder=dict(build_interval_ns=[10, 40]))

    def test_sums_all_members_and_disk_once(self):
        r = self.candidate()
        self.assertEqual(r["sum_rss_bytes"], len(ROLES)*1024)
        self.assertEqual(r["allocated_file_bytes"], 512)
        self.assertEqual(r["filesystem_free_bytes"], 4096)

    def test_birth_exit_or_pid_reuse_discard_whole_sample(self):
        for changed in (self.members[:-1], self.members+((99, 99),),
                        self.members[:-1]+((self.members[-1][0], 999),)):
            with self.subTest(changed=changed), self.assertRaises(ChangedMembership):
                self.candidate(census=Mock(side_effect=[self.members, changed]))

    def test_tree_mutation_not_accepted(self):
        with self.assertRaises(TransientTreeMutation):
            self.candidate(tree=Mock(side_effect=TransientTreeMutation("vanished")))

    def test_invalid_rss_and_span_rejected(self):
        for case, args in zip(('zero_rss', 'excess_sampling_span'),
                    (dict(rss=Mock(return_value=0)),
                     dict(clock=Mock(side_effect=[0, 250_000_001]))), strict=True):
            with self.subTest(case=case), self.assertRaises(IncompleteSampling):
                self.candidate(**args)

    def test_roles_and_gap(self):
        result = validate(self.series(), self.roles, 10, 70, 1)
        self.assertEqual(result["observed_process_identities"], 7)
        self.assertEqual(result["max_gap_including_start_exit_ns"], 20)
        self.assertEqual(result["discarded_observations"], 1)
        with self.assertRaises(IncompleteSampling):
            validate(self.series(), self.roles, 10, MAX_SAMPLE_GAP_NS+51, 0)
        missing = [s | {"members": tuple(v for v in s["members"]
                                      if v != self.roles["manager"])} for s in self.series()]
        with self.assertRaises(IncompleteSampling):
            validate(missing, self.roles, 10, 70, 0)

    def test_no_joint_role_coverage(self):
        samples = self.series()
        samples[0]["members"] = tuple(v for v in self.members if v != self.roles["manager"])
        samples[1]["members"] = tuple(v for v in self.members if v != self.roles["monitor"])
        with self.assertRaises(IncompleteSampling):
            validate(samples, self.roles, 10, 70, 0)

    def test_workload_accounting(self):
        self.assertEqual(workload(self.report())["overlapping_interval_requests"], 32)
        for modification in ("missing", "duplicate", "denied", "no_overlap"):
            r = self.report()
            records = r["serving"]["overlap_requests"]
            if modification == "missing":
                records.pop()
            elif modification == "duplicate":
                records[-1] = records[0]
            elif modification == "denied":
                records[0]["classification"] = "denied"
            else:
                r["builder"]["build_interval_ns"] = [100, 200]
            with self.subTest(modification=modification), self.assertRaises(AssertionError):
                workload(r)

    def test_large_overlap_rejected_before_io(self):
        with self.assertRaises(ValueError):
            run(200000, overlap=True, envelope_root=Path("."))


if __name__ == "__main__":
    unittest.main()
