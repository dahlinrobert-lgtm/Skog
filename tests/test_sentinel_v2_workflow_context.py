import unittest
from scripts.sentinel_v2_workflow_context import context, REPOSITORY, WORKFLOW_REF

def fixture():
    return {"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":REPOSITORY,
            "GITHUB_REF":"refs/heads/main","GITHUB_EVENT_NAME":"workflow_dispatch",
            "GITHUB_WORKFLOW_REF":WORKFLOW_REF,"GITHUB_SHA":"a"*40,
            "GITHUB_WORKFLOW_SHA":"a"*40,"GITHUB_RUN_ID":"123","GITHUB_RUN_ATTEMPT":"1"}

class TestContext(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(context(fixture(),"a"*40)["run_id"],123)
    def test_wrong_context(self):
        for key in ("GITHUB_ACTIONS","GITHUB_REPOSITORY","GITHUB_REF","GITHUB_EVENT_NAME","GITHUB_WORKFLOW_REF","GITHUB_WORKFLOW_SHA"):
            with self.subTest(key=key):
                env=fixture()
                env[key]="wrong"
                with self.assertRaises(ValueError):
                    context(env,"a"*40)
    def test_checkout(self):
        with self.assertRaises(ValueError):
            context(fixture(),"b"*40)
    def test_run(self):
        for value in ("0","-1","01","abc",""):
            with self.subTest(value=value):
                env=fixture()
                env["GITHUB_RUN_ATTEMPT"]=value
                with self.assertRaises(ValueError):
                    context(env,"a"*40)
