import json
import unittest
from os_network_census_policy import assess, SCOPE, FALSE
from os_network_rehearsal_policy import compare, REHEARSAL_SCOPE


def owner_baseline():
    return dict(decision="HOLD", scope=SCOPE, observation_complete=True,
                local_provider_calls=2, explicit_network_probes=0,
                adapter_count=18, adapter_classes=dict(hardware_up=1, hardware_other=2,
                    nonhardware_up=3, nonhardware_other=12, unknown_up=0, unknown_other=0),
                route_count=41, route_classes=dict(ipv4_default=1, ipv6_default=0, other=40),
                **dict.fromkeys(FALSE, False))


def raw(v):
    return json.dumps(v).encode()


def reports():
    b = owner_baseline()
    o = dict(owner_baseline(), scope=REHEARSAL_SCOPE, phase="offline")
    o["adapter_classes"].update(hardware_up=0, hardware_other=3)
    o["route_classes"].update(ipv4_default=0, other=40)
    o["route_count"] = 40
    r = dict(owner_baseline(), scope=REHEARSAL_SCOPE, phase="restored")
    return b, o, r


class RehearsalTests(unittest.TestCase):
    def check(self, b, o, r, complete=True):
        result = compare(raw(b), raw(o), raw(r))
        self.assertIs(result["comparison_complete"], complete)
        self.assertEqual(result["decision"], "HOLD")
        for key in ("isolation_verified", "restoration_verified", "service_quiescence_verified",
                    "live_execution_allowed", "acquisition_allowed", "installation_allowed",
                    "browser_execution_allowed"):
            self.assertIs(result[key], False)
        return result

    def test_owner_report_replay(self):
        result = assess(raw(owner_baseline()))
        self.assertTrue(result["shape_valid"])
        self.assertTrue(result["observation_complete"])
        self.assertEqual(result["reason"], "shape_only_not_isolation")

    def test_virtual_up_not_isolation(self):
        result = self.check(*reports())
        self.assertTrue(result["offline_nonhardware_up"])
        self.assertFalse(result["offline_hardware_or_unknown_up"])
        self.assertFalse(result["offline_default_routes"])
        self.assertTrue(result["restored_counts_match_baseline"])

    def test_hardware_up(self):
        b,o,r = reports()
        o["adapter_classes"].update(hardware_up=1, hardware_other=2)
        self.assertTrue(self.check(b,o,r)["offline_hardware_or_unknown_up"])

    def test_unknown_up(self):
        b,o,r = reports()
        o["adapter_classes"].update(unknown_up=1, hardware_other=2)
        self.assertTrue(self.check(b,o,r)["offline_hardware_or_unknown_up"])

    def test_default_route(self):
        b,o,r = reports()
        o["route_classes"].update(ipv6_default=1, other=39)
        self.assertTrue(self.check(b,o,r)["offline_default_routes"])

    def test_restore_different(self):
        b,o,r = reports()
        r["route_classes"]["other"] = 39
        r["route_count"] = 40
        self.assertFalse(self.check(b,o,r)["restored_counts_match_baseline"])

    def test_swapped_phases(self):
        b,o,r = reports()
        self.check(b,r,o,False)

    def test_same_phase_twice(self):
        b,o,r = reports()
        self.check(b,o,o,False)

    def test_no_scope_reuse(self):
        b,o,r = reports()
        self.check(b,b,r,False)

    def test_bad_baseline(self):
        b,o,r = reports()
        b["adapter_count"] = 17
        self.check(b,o,r,False)

    def test_stopped_offline(self):
        b,o,r = reports()
        for key in ("adapter_count","adapter_classes","route_count","route_classes"):
            del o[key]
        o.update(observation_complete=False, stopped_at="routes")
        self.check(b,o,r,False)

    def test_raw_identifier_denied(self):
        b,o,r = reports()
        o["ip"] = "not-allowed"
        self.check(b,o,r,False)

    def test_extra_authority_denied(self):
        b,o,r = reports()
        r["restoration_verified"] = True
        self.check(b,o,r,False)

    def test_oversize(self):
        b,o,r = reports()
        self.assertFalse(compare(raw(b), b" "*4097, raw(r))["comparison_complete"])


if __name__ == "__main__":
    unittest.main()
