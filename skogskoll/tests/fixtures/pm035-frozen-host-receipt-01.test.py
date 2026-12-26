"""Offline-only checks of activation projection and receipt custody; no host/run."""
import hashlib
import importlib.util
import pathlib
import runpy
import unittest

HERE=pathlib.Path(__file__).parent
ROOT=HERE.parents[2]
P=runpy.run_path(str(HERE/"pm035-frozen-host-census-01.test.py"))
M=P["M"]
spec=importlib.util.spec_from_file_location("receipt",HERE/"pm035-frozen-host-receipt-01.py")
R=importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
WORKFLOW=ROOT/".github/workflows/pm035-frozen-host-census-01.yml"


def binding(raw):
    return {"repository":R.REPO,"visibility":"public","workflowId":"777777777","workflowPath":R.PATH,
            "workflowSha256":R.WORKFLOW_SHA,"sourceSha256":R.SOURCE_SHA,"defaultWorkflowSha256AtReview":R.WORKFLOW_SHA,
            "reviewedRevision":"a"*40,"refBefore":"a"*40,"refAfter":"a"*40,"ref":R.REF,
            "event":"workflow_dispatch","actor":R.OWNER,"triggeringActor":R.OWNER,
            "runId":"999999999","runNumber":1,"runAttempt":1,"runStatus":"completed","runConclusion":"success",
            "headSha":"a"*40,"jobId":"777777778","jobRunId":"999999999","jobName":"host-census",
            "jobStatus":"completed","jobConclusion":"success","runnerId":"123456789","runnerLabel":"ubuntu-24.04",
            "zeroRunCensusBefore":0,"runCensusComplete":True,"ownerScope":R.SCOPE,
            "receiptSha256":hashlib.sha256(raw).hexdigest()}


def report():
    return M.collect(P["env"](),"a"*40,M.SCOPE,P["facts"])


class Tests(unittest.TestCase):
    def test_exact_retirement_projection(self):
        actual=WORKFLOW.read_bytes()
        active=P["proposed_projection"](P["SOURCE"].read_bytes())
        self.assertEqual(hashlib.sha256(active).hexdigest(),R.WORKFLOW_SHA)
        seam=b"    if: ${{ github.event_name"
        self.assertEqual(active.count(seam),1)
        self.assertEqual(actual,active.replace(seam,b"    if: ${{ false && github.event_name",1))
        self.assertIn(b"refs/heads/ci/pm035-host-census-frozen-01",actual)
        self.assertEqual(actual.count(b"    if: ${{ false && "),1)
        self.assertEqual(actual.split(b"        run: |\n",1)[1],P["FIXTURE"].read_bytes().split(b"        run: |\n",1)[1])

    def test_missing_and_matching_receipt_remain_hold(self):
        self.assertEqual(R.inspect()["status"],"MISSING_CENSUS")
        raw=M.encode(report())
        result=R.inspect(binding(raw),raw)
        self.assertEqual(result["status"],"CENSUS_BYTES_MATCH_UNATTESTED")
        self.assertEqual(result["release"],"HOLD")
        self.assertEqual(result["actualBrowserRuns"],0)
        for k in ("externalBindingAuthenticated","hostQualified","runtimeQualified","osNoEgressVerified",
                  "browserAuthorized","metadataAuthorized","acquisitionAuthorized","hostingAuthorized","publicationAuthorized"):
            self.assertIs(result[k],False)

    def test_binding_each_field_missing_or_modified(self):
        raw=M.encode(report())
        b=binding(raw)
        for k in b:
            with self.subTest(key=k):
                with self.assertRaises(ValueError):
                    R.inspect({key:val for key,val in b.items() if key!=k},raw)
                with self.assertRaises(ValueError):
                    R.inspect({**b,k:"unexpected"},raw)
        with self.assertRaises(ValueError):
            R.inspect({**b,"raw":"extra"},raw)

    def test_replays_skip_drift_and_retry_denied(self):
        raw=M.encode(report())
        b=binding(raw)
        for k,v in (("workflowId","468529558"),("runId","51966666410"),("jobId","160671949038"),
                    ("runAttempt",2),("runNumber",2),("jobConclusion","skipped"),("runConclusion","skipped"),
                    ("ref","refs/heads/main"),("refAfter","b"*40),("zeroRunCensusBefore",1),
                    ("runCensusComplete",False),("runnerId",None),("runNumber",True)):
            with self.subTest(key=k,value=v):
                with self.assertRaises(ValueError):
                    R.inspect({**b,k:v},raw)

    def test_receipt_mutations_denied_even_with_new_digest(self):
        for k,v in (("schema","old"),("scope","wrong"),("browserStarts",False),("containerStarts",1),
                    ("runtimeQualified",0),("browserAuthorized",True),("release","PASS")):
            r=report()
            r[k]=v
            raw=R.canonical(r)
            with self.assertRaises(ValueError):
                R.inspect(binding(raw),raw)
        for k,v in (("runId","11111111"),("runNumber",True),("ref","refs/heads/main"),("reviewedRevision","b"*40)):
            r=report()
            r["identity"][k]=v
            raw=R.canonical(r)
            with self.assertRaises(ValueError):
                R.inspect(binding(raw),raw)

    def test_noncanonical_invalid_and_oversize_denied(self):
        raw=M.encode(report())
        for data in (raw+b" ",raw.replace(b'{',b'{"schema":"duplicate",',1),b"\xff",b"x"*8193,b""):
            with self.assertRaises(ValueError):
                R.inspect(binding(data),data)
        with self.assertRaises(ValueError):
            R.inspect(binding(raw),raw+b"x")

    def test_missing_tools_is_distinct_hold(self):
        facts={**P["facts"](),"uidClass":"root","dockerExecutablePresent":False}
        raw=M.encode(M.collect(P["env"](),"a"*40,M.SCOPE,lambda:facts))
        result=R.inspect(binding(raw),raw)
        self.assertEqual(result["status"],"HOST_REQUIREMENTS_MISSING_UNATTESTED")
        self.assertEqual(set(result["missing"]),{"dockerExecutablePresent","nonroot_host_uid"})
        self.assertEqual(result["release"],"HOLD")


if __name__=="__main__":
    unittest.main(verbosity=2)
