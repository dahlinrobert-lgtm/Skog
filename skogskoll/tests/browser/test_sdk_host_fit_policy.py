import json
import unittest
from sdk_host_fit_policy import assess, SCOPE, ROLES, MAX_JSON


def example():
    return dict(decision="HOLD", scope=SCOPE, observation_complete=True,
                os_edition="Core", display_version="25H2", build=26200, ubr=123,
                architecture="AMD64", is_64bit_process=True, logical_processors=16,
                root_capacity=[dict(role=r, root_group=0, free_gib_floor=100) for r in ROLES],
                network_requests=0, external_programs_executed=0,
                acquisition_allowed=False, installation_allowed=False, compiler_executed=False)


def encode(value):
    return json.dumps(value).encode("utf-8")


class HostFitTests(unittest.TestCase):
    def assert_hold(self, result):
        self.assertEqual(result["decision"], "HOLD")
        for key in ("host_support_verified", "provenance_verified", "acquisition_allowed",
                    "installation_allowed", "compiler_execution_allowed",
                    "browser_execution_allowed", "google_requests_allowed"):
            self.assertIs(result[key], False)

    def rejected(self, value, reason):
        result = assess(encode(value))
        self.assert_hold(result)
        self.assertFalse(result["shape_valid"])
        self.assertEqual(result["reason"], reason)

    def test_complete(self):
        r = assess(encode(example()))
        self.assert_hold(r)
        self.assertTrue(r["shape_valid"])
        self.assertTrue(r["observation_complete"])

    def test_distinct_roots(self):
        value = example()
        value["root_capacity"][4].update(root_group=1, free_gib_floor=0)
        self.assert_hold(assess(encode(value)))
        self.assertTrue(assess(encode(value))["shape_valid"])

    def test_stop(self):
        value = {k:v for k,v in example().items() if k in
                 ("decision", "scope", "observation_complete", "network_requests",
                  "external_programs_executed", "acquisition_allowed", "installation_allowed",
                  "compiler_executed")}
        value.update(observation_complete=False, stopped_at="capacity")
        r = assess(encode(value))
        self.assert_hold(r)
        self.assertTrue(r["shape_valid"])
        self.assertFalse(r["observation_complete"])
        value["stopped_at"] = "private path"
        self.rejected(value, "stage")

    def test_extra_field(self):
        value = example()
        value["host_name"] = "not-allowed"
        self.rejected(value, "fields")

    def test_missing_field(self):
        value = example()
        del value["ubr"]
        self.rejected(value, "fields")

    def test_authority(self):
        for key in ("acquisition_allowed", "installation_allowed", "compiler_executed"):
            value = example()
            value[key] = True
            self.rejected(value, "authority")

    def test_activity(self):
        for key in ("network_requests", "external_programs_executed"):
            for count in (1, False, None):
                value = example()
                value[key] = count
                self.rejected(value, "activity")

    def test_wrong_scope(self):
        value = example()
        value["scope"] = "other"
        self.rejected(value, "scope")

    def test_wrong_architecture(self):
        value = example()
        value["architecture"] = "ARM64"
        self.rejected(value, "architecture")

    def test_boolean_integer(self):
        value = example()
        value["build"] = True
        self.rejected(value, "build")

    def test_bad_version(self):
        value = example()
        value["display_version"] = "25H3"
        self.rejected(value, "version")

    def test_bad_edition(self):
        value = example()
        value["os_edition"] = "raw path"
        self.rejected(value, "edition")

    def test_capacity_conflict(self):
        value = example()
        value["root_capacity"][2]["free_gib_floor"] = 99
        self.rejected(value, "capacity_conflict")

    def test_group_gap(self):
        value = example()
        value["root_capacity"][3]["root_group"] = 2
        self.rejected(value, "group_order")

    def test_capacity_range(self):
        value = example()
        value["root_capacity"][0]["free_gib_floor"] = -1
        self.rejected(value, "capacity")

    def test_order(self):
        value = example()
        value["root_capacity"].reverse()
        self.rejected(value, "capacity")

    def test_private_path(self):
        value = example()
        value["root_capacity"][0]["path"] = "not-allowed"
        self.rejected(value, "capacity_fields")

    def test_duplicate_keys(self):
        r = assess(b'{"decision":"HOLD","decision":"HOLD"}')
        self.assert_hold(r)
        self.assertEqual(r["reason"], "duplicate_key")

    def test_no_float_or_nan(self):
        for data in (b'{"x":1.0}', b'{"x":NaN}'):
            r = assess(data)
            self.assert_hold(r)
            self.assertEqual(r["reason"], "noninteger_number")

    def test_invalid_input(self):
        for data in (b"", b"x"*(MAX_JSON+1), b"\xff", b"{" , "text"):
            r = assess(data)
            self.assert_hold(r)
            self.assertFalse(r["shape_valid"])


if __name__ == "__main__":
    unittest.main()
