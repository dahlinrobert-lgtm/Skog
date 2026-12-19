import json
import unittest
from os_network_census_policy import assess, SCOPE, ADAPTERS, ROUTES, FALSE


def fixture():
    adapters = dict.fromkeys(ADAPTERS, 0)
    adapters.update(hardware_up=1, nonhardware_other=2)
    routes = dict.fromkeys(ROUTES, 0)
    routes.update(ipv4_default=1, other=5)
    return dict(decision="HOLD", scope=SCOPE, observation_complete=True,
                local_provider_calls=2, explicit_network_probes=0,
                adapter_count=3, adapter_classes=adapters, route_count=6,
                route_classes=routes, **dict.fromkeys(FALSE, False))


class NetworkCensusTests(unittest.TestCase):
    def check(self, v, valid=True):
        result = assess(json.dumps(v).encode())
        self.assertIs(result["shape_valid"], valid)
        self.assertEqual(result["decision"], "HOLD")
        for key in ("isolation_verified", "restoration_verified", "live_execution_allowed",
                    "acquisition_allowed", "installation_allowed", "browser_execution_allowed"):
            self.assertIs(result[key], False)
        return result

    def test_connected_census(self):
        self.assertTrue(self.check(fixture())["observation_complete"])

    def test_empty_never_isolation(self):
        v = fixture()
        v.update(adapter_count=0, adapter_classes=dict.fromkeys(ADAPTERS, 0),
                 route_count=0, route_classes=dict.fromkeys(ROUTES, 0))
        self.assertTrue(self.check(v)["observation_complete"])

    def test_mismatch(self):
        self.check(dict(fixture(), route_count=5), False)

    def test_adapter_limit(self):
        v = fixture()
        v["adapter_classes"]["hardware_up"] = 129
        v["adapter_count"] = 131
        self.check(v, False)

    def test_route_limit(self):
        v = fixture()
        v["route_classes"]["other"] = 4096
        v["route_count"] = 4097
        self.check(v, False)

    def test_bool_count(self):
        self.check(dict(fixture(), local_provider_calls=True), False)

    def test_no_probes(self):
        self.check(dict(fixture(), explicit_network_probes=1), False)

    def test_no_authority(self):
        for flag in FALSE:
            with self.subTest(flag=flag):
                self.check(dict(fixture(), **{flag: True}), False)

    def test_no_identifiers(self):
        v = fixture()
        v["adapter_classes"]["adapter_name"] = "not-allowed"
        self.check(v, False)

    def test_unknown_class(self):
        v = fixture()
        v["adapter_classes"]["hardware_up"] = 0
        v["adapter_classes"]["unknown_up"] = 1
        self.check(v)

    def test_stop(self):
        v = fixture()
        for key in ("adapter_count", "adapter_classes", "route_count", "route_classes"):
            del v[key]
        v.update(observation_complete=False, stopped_at="routes", local_provider_calls=2)
        self.assertFalse(self.check(v)["observation_complete"])
        self.check(dict(v, stopped_at="scope"), False)

    def test_duplicate_key(self):
        self.assertFalse(assess(b'{"scope":"a","scope":"b"}')["shape_valid"])

    def test_oversize(self):
        self.assertFalse(assess(b" "*4097)["shape_valid"])


if __name__ == "__main__":
    unittest.main()
