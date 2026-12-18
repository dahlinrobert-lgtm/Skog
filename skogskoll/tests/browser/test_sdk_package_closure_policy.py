import unittest
from bootstrap_policy import digest
from sdk_package_closure_policy import SCOPE, assess, MAX_PACKAGE_BYTES


def example():
    return dict(scope=SCOPE, release="mock-release", roots=["mock-msvc", "mock-sdk"],
                catalog_sha256="a"*64, total_bytes=60, packages=[
                    dict(id="mock-msvc", sha256="1"*64, bytes=10, dependencies=["mock-common"]),
                    dict(id="mock-sdk", sha256="2"*64, bytes=20, dependencies=["mock-common"]),
                    dict(id="mock-common", sha256="3"*64, bytes=30, dependencies=[])])


def review_for(plan):
    return dict(scope=SCOPE, plan_sha256=digest(plan), catalog_sha256=plan["catalog_sha256"],
                verifier_sha256="4"*64, preexisting_inventory_sha256="5"*64,
                anchor_evidence_sha256="6"*64, reviewed_at=10, expires_at=100)


class ClosureTests(unittest.TestCase):
    def run_case(self, plan=None, review=None, **kw):
        plan = example() if plan is None else plan
        review = review_for(plan) if review is None else review
        args = dict(now=50, expected_plan_sha256=digest(plan), expected_review_sha256=digest(review))
        args.update(kw)
        result = assess(plan, review, **args)
        self.assertEqual(result["decision"], "HOLD")
        for flag in ("provenance_verified", "acquisition_allowed", "installation_allowed",
                     "signature_verified", "compiler_execution_allowed",
                     "google_requests_allowed", "browser_execution_allowed"):
            self.assertIs(result[flag], False)
        return result

    def reject(self, reason, plan=None, review=None, **kw):
        r = self.run_case(plan, review, **kw)
        self.assertFalse(r["fixture_ready"])
        self.assertEqual(r["reason"], reason)

    def test_complete(self):
        self.assertTrue(self.run_case()["fixture_ready"])

    def test_missing_dependency(self):
        p = example()
        p["packages"].pop()
        p["total_bytes"] = 30
        self.reject("missing_dependency", p)

    def test_cycle(self):
        p = example()
        p["packages"][2]["dependencies"] = ["mock-sdk"]
        self.reject("dependency_cycle", p)

    def test_extra_package(self):
        p = example()
        p["packages"].append(dict(id="mock-extra", sha256="7"*64, bytes=1, dependencies=[]))
        p["total_bytes"] += 1
        self.reject("unrequested_package", p)

    def test_duplicate_identity(self):
        p = example()
        p["packages"][2]["id"] = "mock-sdk"
        self.reject("duplicate_package", p)

    def test_duplicate_digest(self):
        p = example()
        p["packages"][2]["sha256"] = p["packages"][1]["sha256"]
        self.reject("duplicate_package", p)

    def test_duplicate_dependency(self):
        p = example()
        p["packages"][0]["dependencies"] *= 2
        self.reject("duplicate_dependency", p)

    def test_boolean_size(self):
        p = example()
        p["packages"][0]["bytes"] = True
        self.reject("invalid_time_or_limit", p)

    def test_package_limit(self):
        p = example()
        p["packages"][0]["bytes"] = MAX_PACKAGE_BYTES+1
        self.reject("package_bytes", p)

    def test_wrong_total(self):
        p = example()
        p["total_bytes"] -= 1
        self.reject("total_bytes", p)

    def test_real_id_denied(self):
        p = example()
        p["packages"][0]["id"] = "Microsoft.VisualStudio.Component.VC.Tools.x86.x64"
        self.reject("mock_identity", p)

    def test_wrong_roots(self):
        p = example()
        p["roots"] = ["mock-msvc"]
        self.reject("roots", p)

    def test_self_trust(self):
        p = example()
        r = review_for(p)
        r["verifier_sha256"] = p["packages"][0]["sha256"]
        self.reject("candidate_self_trust", p, r)

    def test_mixed_review_evidence(self):
        p = example()
        r = review_for(p)
        r["anchor_evidence_sha256"] = r["preexisting_inventory_sha256"]
        self.reject("candidate_self_trust", p, r)

    def test_catalog_binding(self):
        p = example()
        r = review_for(p)
        r["catalog_sha256"] = "f"*64
        self.reject("review_binding", p, r)

    def test_review_expired(self):
        self.reject("review_age", now=100)

    def test_wrong_external_pin(self):
        self.reject("pin_mismatch", expected_review_sha256="f"*64)

    def test_extra_authority(self):
        p = example()
        r = review_for(p)
        r["acquisition_allowed"] = True
        self.reject("unexpected_fields", p, r)


if __name__ == "__main__":
    unittest.main()
