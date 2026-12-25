import importlib.util
import pathlib
import unittest

P = pathlib.Path(__file__).with_name("pm035-github-host-census.py")
spec = importlib.util.spec_from_file_location("census", P)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
MAIN = "a" * 40


def env():
    return {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": M.REPO,
            "GITHUB_REF": "refs/heads/main", "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_ACTOR": M.OWNER, "GITHUB_TRIGGERING_ACTOR": M.OWNER,
            "GITHUB_RUN_NUMBER": "1", "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_WORKFLOW_REF": f"{M.REPO}/{M.WORKFLOW}@refs/heads/main",
            "GITHUB_SHA": MAIN, "GITHUB_WORKFLOW_SHA": MAIN,
            "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_OS": "Linux",
            "RUNNER_ARCH": "X64", "ImageOS": "ubuntu24",
            "GITHUB_RUN_ID": "999999999", "ImageVersion": "20261225.1.1",
            "UNRELATED_SECRET_FIXTURE": "SYNTHETIC-NOT-A-REAL-SECRET"}


def facts():
    return {"machine": "x86_64", "uidClass": "nonroot", "pythonVersion": "3.12.16",
            "nodeExecutablePresent": True, "dockerExecutablePresent": True,
            "timeoutExecutablePresent": True}


class CensusTests(unittest.TestCase):
    def test_exact_fake_observation_is_hold_and_bounded(self):
        r = M.collect(env(), MAIN, M.SCOPE, facts)
        raw = M.encode(r)
        self.assertNotIn(b"SYNTHETIC-NOT-A-REAL-SECRET", raw)
        self.assertEqual(r["release"], "HOLD")
        self.assertEqual(r["identity"]["runId"], "999999999")
        for k in ("explicitProviderCalls", "browserStarts", "installations", "containerStarts", "captures", "rawArtifactUploads"):
            self.assertEqual(r[k], 0)
        for k in ("isolationVerified", "runtimeQualified", "browserAuthorized", "acquisitionAuthorized"):
            self.assertIs(r[k], False)
        self.assertLessEqual(len(raw), M.MAX_BYTES)

    def test_every_identity_field_mutation_refused_before_observe(self):
        for k in env():
            if k == "UNRELATED_SECRET_FIXTURE":
                continue
            with self.subTest(key=k):
                e = env()
                e[k] = "invalid"
                with self.assertRaises(ValueError):
                    M.collect(e, MAIN, M.SCOPE, lambda: self.fail("observed before gate"))
                e = env()
                del e[k]
                with self.assertRaises(ValueError):
                    M.collect(e, MAIN, M.SCOPE, lambda: self.fail("observed before gate"))

    def test_wrong_scope_and_reviewed_sha(self):
        for sha, scope in [("bad", M.SCOPE), (MAIN, "RUN-BROWSER"), ("b" * 40, M.SCOPE)]:
            with self.assertRaises(ValueError):
                M.collect(env(), sha, scope, lambda: self.fail("observed before gate"))

    def test_facts_strict_and_zero_authority_on_missing_tools(self):
        for k, v in [("machine", "arm64"), ("uidClass", "unknown"), ("pythonVersion", "unbounded data"), ("dockerExecutablePresent", 1)]:
            f = facts()
            f[k] = v
            with self.assertRaises(ValueError):
                M.collect(env(), MAIN, M.SCOPE, lambda: f)
        f = facts()
        f["extra"] = "denied"
        with self.assertRaises(ValueError):
            M.collect(env(), MAIN, M.SCOPE, lambda: f)
        f = facts()
        f["dockerExecutablePresent"] = False
        f["uidClass"] = "root"
        r = M.collect(env(), MAIN, M.SCOPE, lambda: f)
        self.assertEqual(r["release"], "HOLD")
        self.assertFalse(r["facts"]["dockerExecutablePresent"])

    def test_size_ceiling(self):
        with self.assertRaises(ValueError):
            M.encode({"unexpected": "x" * M.MAX_BYTES})


if __name__ == "__main__":
    unittest.main()
