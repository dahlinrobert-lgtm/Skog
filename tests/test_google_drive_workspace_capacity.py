import copy
import hashlib
import unittest

from scripts import google_drive_workspace_capacity as c


def bounds():
    return dict(max_stage_bytes=1048576, max_one_way_bytes=2097152,
                max_roundtrip_bytes=4194304, max_stage_ms=120000,
                uploads_per_stage=1, reads_per_stage=1)


def controls():
    return dict.fromkeys(c.CONTROLS, True)


NAMES = ["s16k", "s64k", "s256k", "s1m"]


class WorkspaceCapacity(unittest.TestCase):
    def assert_hold(self, r):
        self.assertEqual(r["decision"], "HOLD")
        self.assertEqual({k for k, v in r.items() if v is True}, set())

    def test_exact_sizes_and_repeatability(self):
        pins = ("733c1605bcf791d14de59a36d6d54ee5b6dd7df922a3f00fac1e5b1b6f09dc87",
                "24b69ab67ee63f575e3b22f42a705845266197825f1349acd2312a3df96171a9",
                "15b08eea1e66436466bc9cfc426a62f7fcbf109d4f062ab3b1f6ce7c56e3bd17",
                "8930b33499a798dfa69fcabeb57953af934ffd1d117526ab063c663055e47844")
        for name, size, pin in zip(NAMES, (16384, 65536, 262144, 1048576), pins):
            b = c.build_sample(name)
            self.assertEqual(len(b), size)
            self.assertEqual(hashlib.sha256(b).hexdigest(), pin)
            self.assertEqual(b, c.build_sample(name))
            self.assertEqual(b[:32], hashlib.sha256(
                b"GD9.3-synthetic:" + name.encode() + b"\x00" * 4).digest())

    def test_invalid_sample(self):
        for s in ("other", "../private", None, True, 16, ["s16k"]):
            with self.assertRaisesRegex(ValueError, "invalid_stage"):
                c.build_sample(s)

    def test_prefix_oracle(self):
        for n, total in enumerate((16384, 81920, 344064, 1392640), 1):
            r = c.assess_capacity_plan(NAMES[:n], bounds(), controls())
            self.assertEqual(r["classification"], "complete_declaration_for_review")
            self.assertEqual(r["planned_stage_count"], n)
            self.assertEqual(r["planned_one_way_bytes"], total)
            self.assertEqual(r["planned_roundtrip_bytes"], 2 * total)
            self.assert_hold(r)

    def test_non_prefix_refused(self):
        for s in ([], ["s64k"], ["s16k", "s16k"], ["s16k", "s256k"],
                  NAMES + ["s1m"], tuple(NAMES), ["s16k", True]):
            r = c.assess_capacity_plan(s, bounds(), controls())
            self.assertEqual(r["reason"], "invalid_stage_sequence")
            self.assert_hold(r)

    def test_exact_budget_boundary(self):
        e = bounds()
        e.update(max_stage_bytes=1048576, max_one_way_bytes=1392640,
                 max_roundtrip_bytes=2785280)
        self.assertEqual(c.assess_capacity_plan(NAMES, e, controls())["classification"],
                         "complete_declaration_for_review")
        for field in ("max_stage_bytes", "max_one_way_bytes", "max_roundtrip_bytes"):
            bad = dict(e)
            bad[field] -= 1
            r = c.assess_capacity_plan(NAMES, bad, controls())
            self.assertEqual(r["reason"], "logical_budget_exceeded")
            self.assert_hold(r)

    def test_envelope_ceiling(self):
        for field, value in (("max_stage_bytes", 1048577),
                             ("max_one_way_bytes", 2097153),
                             ("max_roundtrip_bytes", 4194305),
                             ("max_stage_ms", 120001)):
            e = bounds(); e[field] = value
            self.assertEqual(c.assess_capacity_plan(NAMES, e, controls())["reason"],
                             "invalid_envelope")

    def test_invalid_integer_types(self):
        for key in bounds():
            for value in (True, False, None, "1", 1.0, 0, -1):
                e = bounds(); e[key] = value
                self.assertEqual(c.assess_capacity_plan(NAMES, e, controls())["reason"],
                                 "invalid_envelope")

    def test_no_retry_or_extra_operations(self):
        for field in ("uploads_per_stage", "reads_per_stage"):
            e = bounds(); e[field] = 2
            self.assertEqual(c.assess_capacity_plan(NAMES, e, controls())["reason"],
                             "invalid_envelope")

    def test_missing_and_extra_envelope_fields(self):
        for key in bounds():
            e = bounds(); del e[key]
            self.assertEqual(c.assess_capacity_plan(NAMES, e, controls())["reason"],
                             "invalid_envelope")
        e = bounds(); e["url"] = "synthetic-placeholder"
        self.assertEqual(c.assess_capacity_plan(NAMES, e, controls())["reason"],
                         "invalid_envelope")

    def test_every_false_and_unknown_control_holds(self):
        for key in c.CONTROLS:
            for value in (False, None):
                d = controls(); d[key] = value
                r = c.assess_capacity_plan(NAMES, bounds(), d)
                self.assertEqual(r["reason"], "unmet_controls")
                self.assertEqual(r["unmet_controls"], (key,))
                self.assert_hold(r)

    def test_missing_extra_malformed_controls(self):
        for key in c.CONTROLS:
            d = controls(); del d[key]
            self.assertEqual(c.assess_capacity_plan(NAMES, bounds(), d)["reason"],
                             "invalid_control_declaration")
            for value in ("true", 1, 0, [], {}):
                d = controls(); d[key] = value
                self.assertEqual(c.assess_capacity_plan(NAMES, bounds(), d)["reason"],
                                 "invalid_control_declaration")
        d = controls(); d["extra"] = True
        self.assertEqual(c.assess_capacity_plan(NAMES, bounds(), d)["reason"],
                         "invalid_control_declaration")

    def test_current_observed_functional_evidence_not_admission(self):
        d = controls()
        for key in ("atomic_version_binding", "hard_wire_byte_cap",
                    "hard_total_deadline_cleanup", "independent_enforcement_review"):
            d[key] = None
        r = c.assess_capacity_plan(NAMES[:1], bounds(), d)
        self.assertEqual(r["reason"], "unmet_controls")
        self.assertEqual(len(r["unmet_controls"]), 4)
        self.assert_hold(r)

    def test_input_unchanged_no_private_echo(self):
        e, d, p = bounds(), controls(), list(NAMES)
        orig = copy.deepcopy((e, d, p))
        r = c.assess_capacity_plan(p, e, d)
        self.assertEqual((e, d, p), orig)
        self.assert_hold(r)
        r = c.assess_capacity_plan(["private-placeholder"], e, d)
        self.assertNotIn("private-placeholder", repr(r))


if __name__ == "__main__":
    unittest.main()
