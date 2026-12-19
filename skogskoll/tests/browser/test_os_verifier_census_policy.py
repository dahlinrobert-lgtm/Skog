import json
import unittest
from os_verifier_census_policy import assess, NAMED, ASSEMBLIES, FILE_SCOPE, GAC_SCOPE


def common(scope):
    return dict(decision="HOLD", scope=scope, observation_complete=True,
                network_requests=0, external_programs_executed=0, signature_checked=False,
                trust_store_accessed=False, provenance_verified=False,
                acquisition_allowed=False, installation_allowed=False)


def named():
    v = common(FILE_SCOPE)
    v.update(ps_version="5.1.26100.10248", files=[
        dict(name=n, state="observed", bytes=12, sha256="a"*64) if i not in (1,2,4)
        else dict(name=n, state="not_observed") for i,n in enumerate(NAMED)])
    return v


def gac():
    v = common(GAC_SCOPE)
    v.update(prior_pins_checked=7, prior_pins_unchanged=True, candidates=[
        dict(name=ASSEMBLIES[0], bucket="GAC_MSIL", version_dir="v4.0_3.0.0.0__31bf3856ad364e35",
             bytes=42, sha256="a"*64)], loaded_observations=[
        dict(name=ASSEMBLIES[0], state="matches_named_gac_path"),
        dict(name=ASSEMBLIES[1], state="not_loaded")])
    return v


class CensusTests(unittest.TestCase):
    def run_case(self, value):
        result = assess(json.dumps(value).encode())
        self.assertEqual(result["decision"], "HOLD")
        for flag in ("provenance_verified", "signature_verified", "acquisition_allowed",
                     "installation_allowed", "google_requests_allowed", "browser_execution_allowed"):
            self.assertIs(result[flag], False)
        return result

    def reject(self, value, reason):
        result = self.run_case(value)
        self.assertFalse(result["shape_valid"])
        self.assertEqual(result["reason"], reason)

    def test_named(self):
        r = self.run_case(named())
        self.assertTrue(r["shape_valid"])
        self.assertEqual(r["observed_count"], 7)

    def test_gac(self):
        r = self.run_case(gac())
        self.assertTrue(r["shape_valid"])
        self.assertEqual(r["observed_count"], 1)

    def test_owner_a10b2_report_replay(self):
        # Reconstructed from the owner's reported values; not authenticated host evidence.
        v = common(GAC_SCOPE)
        v.update(prior_pins_checked=7, prior_pins_unchanged=True, candidates=[
            dict(name=ASSEMBLIES[0], bucket="GAC_MSIL",
                 version_dir="v4.0_3.0.0.0__31bf3856ad364e35", bytes=6721024,
                 sha256="da1e7260dbe790cf5ff0106821ce1ff75fb760e03542199d60c66a57b7cd4912"),
            dict(name=ASSEMBLIES[1], bucket="GAC_MSIL",
                 version_dir="v4.0_3.0.0.0__31bf3856ad364e35", bytes=93696,
                 sha256="9d24d2a9d3b5326a9bd8fcae8863fa5af32d37d7d0eee175600d7d4e89af8010"),
        ], loaded_observations=[
            dict(name=n, state="matches_named_gac_path") for n in ASSEMBLIES])
        r = self.run_case(v)
        self.assertTrue(r["shape_valid"])
        self.assertTrue(r["observation_complete"])
        self.assertEqual(r["observed_count"], 2)
        self.assertEqual(r["reason"], "shape_only_no_authority")

    def test_named_order(self):
        v = named()
        v["files"].reverse()
        self.reject(v, "file_order")

    def test_missing_extra_fields(self):
        v = named()
        v["files"][1]["sha256"] = "a"*64
        self.reject(v, "file_fields")

    def test_boolean_size(self):
        v = named()
        v["files"][0]["bytes"] = True
        self.reject(v, "file_identity")

    def test_bad_hash(self):
        v = named()
        v["files"][0]["sha256"] = "A"*64
        self.reject(v, "file_identity")

    def test_wrong_version(self):
        v = named()
        v["ps_version"] = "7.4"
        self.reject(v, "version")

    def test_authority(self):
        v = named()
        v["provenance_verified"] = True
        self.reject(v, "authority")

    def test_activity(self):
        v = gac()
        v["network_requests"] = False
        self.reject(v, "activity")

    def test_pin_changed(self):
        v = gac()
        v["prior_pins_unchanged"] = False
        self.reject(v, "prior_pins")

    def test_duplicate_candidate(self):
        v = gac()
        v["candidates"] *= 2
        self.reject(v, "duplicate_candidate")

    def test_unknown_bucket(self):
        v = gac()
        v["candidates"][0]["bucket"] = "GAC_32"
        self.reject(v, "candidate_scope")

    def test_raw_path_denied(self):
        v = gac()
        v["candidates"][0]["path"] = "not-allowed"
        self.reject(v, "candidate_fields")

    def test_loaded_mismatch(self):
        v = gac()
        v["loaded_observations"][1]["state"] = "matches_named_gac_path"
        self.reject(v, "loaded_binding")

    def test_unobserved_path_allowed_as_hold(self):
        v = gac()
        v["candidates"] = []
        v["loaded_observations"][0]["state"] = "outside_observed_paths"
        self.assertTrue(self.run_case(v)["shape_valid"])

    def test_stop(self):
        v = common(GAC_SCOPE)
        v.update(observation_complete=False, stopped_at="prior_pins")
        r = self.run_case(v)
        self.assertTrue(r["shape_valid"])
        self.assertFalse(r["observation_complete"])

    def test_duplicate_json_key(self):
        r = assess(b'{"decision":"HOLD","decision":"HOLD"}')
        self.assertFalse(r["shape_valid"])
        self.assertEqual(r["reason"], "duplicate_key")


if __name__ == "__main__":
    unittest.main()
