"""Owner-independent fictional cross-observation and archive mutations."""
import copy
from pathlib import Path
import runpy
import unittest

ROOT = Path(__file__).parent
B = runpy.run_path(str(ROOT / "pm035-metadata-1661-binding.py"))
F = runpy.run_path(str(ROOT / "pm035-metadata-1661-readback.test.py"))
M = F["M"]
RB = (ROOT / "pm035-metadata-1661-readback.py").read_bytes()
WF = (ROOT / "pm035-private-metadata-runner-v1661.yml.txt").read_bytes()


def declaration(raw, conclusion="success"):
    identity = copy.deepcopy(B["IDENTITY"])
    run_id, job_id, artifact_id = (B[k] for k in ("RUN_ID", "JOB_ID", "ARTIFACT_ID"))
    digest = F["digest"](raw)
    before = {"identity": identity, "run_id": run_id, "attempt": 1,
              "artifact_id": artifact_id, "name": B["ARCHIVE"], "size": len(raw), "digest": digest,
              "expired": False, "private": True, "artifact_count": 1, "census_complete": True,
              "created_at": 200, "expires_at": 200 + 3*86400, "observed_at": 300}
    return copy.deepcopy({
        "schema": B["SCHEMA"], "kind": "SYNTHETIC_ONLY",
        "review": {"identity": identity, "version": "1.66.1", "private": True,
                   "pre_run_count": 0, "census_complete": True,
                   "confirmation": "RUN-METADATA-ONLY:" + identity["head_sha"],
                   "reviewed_at": 100, "decision": "SYNTHETIC_REVIEW_ONLY"},
        "run": {"identity": identity, "private": True, "id": run_id,
                "event": "workflow_dispatch", "actor": identity["owner"],
                "triggering_actor": identity["owner"], "number": 1, "attempt": 1,
                "status": "completed", "conclusion": conclusion, "started_at": 150, "completed_at": 250},
        "job": {"run_id": run_id, "attempt": 1, "id": job_id, "name": "metadata",
                "status": "completed", "conclusion": conclusion, "job_census_complete": True,
                "job_count": 1, "runner": "ubuntu-24.04", "started_at": 160, "completed_at": 245,
                "steps": [
                    {"name": "Validate scope and stage private metadata receipt", "conclusion": "success"},
                    {"name": "Upload single private original ZIP without re-archiving", "conclusion": "success"},
                    {"name": "Distinguish metadata consistency from HOLD", "conclusion": conclusion}]},
        "before": before, "after": {**before, "observed_at": 320},
        "delivery": {"repo_id": identity["repo_id"], "run_id": run_id, "attempt": 1,
                     "artifact_id": artifact_id, "size": len(raw), "digest": digest,
                     "received_at": 310, "mode": "SYNTHETIC_ORIGINAL_BYTES", "rearchived": False,
                     "private_custody": "SYNTHETIC_DECLARED", "receipt_complete": True}
    })


class TestBinding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ctx = M["temporary_candidate"]()
        target = ctx.__enter__()
        cls.addClassCleanup(ctx.__exit__, None, None, None)
        cls.gate = (target / M["GATE"]).read_bytes()
        cls.runner_bytes = (target / M["ADAPTER"]).read_bytes()
        cls.pack = staticmethod(runpy.run_path(str(target / M["ADAPTER"]))["pack"])
        cls.full, _ = cls.pack(F["valid"](), 0)
        cls.partial, _ = cls.pack({"attempt-started.json": F["valid"]()["attempt-started.json"]}, 2)

    def call(self, raw, d, rb=RB, wf=WF, gate=None, runner=None):
        packet = d if type(d) is bytes else B["canonical"](d)
        result = B["review_fixture"](raw, packet, rb, wf,
                                     self.gate if gate is None else gate,
                                     self.runner_bytes if runner is None else runner)
        self.assertEqual(result["decision"], "HOLD")
        for key, value in result.items():
            if key not in ("decision", "state", "synthetic_binding_match", "synthetic_semantic_replay_consistent"):
                self.assertIs(value, False)
        return result

    def reject(self, raw, d, **kw):
        self.assertEqual(self.call(raw, d, **kw), B["hold"]())

    def mutate(self, section, mutations):
        for k, v in mutations.items():
            with self.subTest(section=section, field=k):
                d = declaration(self.full);d[section][k] = v;self.reject(self.full,d)

    def test_complete_match(self):
        r=self.call(self.full,declaration(self.full))
        self.assertEqual(r,B["hold"]("SYNTHETIC_BOUND_COMPLETE_CONSISTENT",True,True))

    def test_partial_failure_match(self):
        r=self.call(self.partial,declaration(self.partial,"failure"))
        self.assertEqual(r,B["hold"]("SYNTHETIC_BOUND_PARTIAL_OR_FAILED",True))
        failed_full,_=self.pack(F["valid"](),2)
        self.assertEqual(self.call(failed_full,declaration(failed_full,"failure")),r)

    def test_outcome_contradictions(self):
        self.reject(self.partial,declaration(self.partial,"success"))
        self.reject(self.full,declaration(self.full,"failure"))
        for c in ("skipped","cancelled","timed_out","neutral","action_required","in_progress"):
            self.reject(self.full,declaration(self.full,c))

    def test_review(self):
        self.mutate("review",{"version":"1.66.0","private":False,"pre_run_count":1,
            "census_complete":False,"confirmation":"DO-NOT-RUN","reviewed_at":0,
            "decision":"APPROVED"})

    def test_identity_cross_binding(self):
        for section in ("review","run","before","after"):
            for key, value in {"repo":"REAL","repo_id":"other","workflow_id":"other",
                "workflow_path":".github/workflows/pm035-consolidated-metadata-01.yml",
                "workflow_sha256":"a"*64,"head_sha":"2"*40,"ref":"refs/heads/other",
                "owner":"other"}.items():
                with self.subTest(section=section,key=key):
                    d=declaration(self.full)
                    # Break alias intentionally; test deep copy preserves source identity.
                    d[section]["identity"]={**d[section]["identity"],key:value}
                    self.reject(self.full,d)

    def test_run(self):
        self.mutate("run",{"private":False,"id":"other","event":"push","actor":"other",
            "triggering_actor":"other","number":2,"attempt":True,"status":"in_progress",
            "started_at":401,"completed_at":451})

    def test_job(self):
        self.mutate("job",{"run_id":"other","attempt":2,"id":"other","name":"wrong",
            "status":"queued","conclusion":"failure","job_census_complete":False,"job_count":2,
            "runner":"self-hosted","started_at":149,"completed_at":251,"steps":[]})
        for i in range(3):
            d=declaration(self.full);d["job"]["steps"][i]["conclusion"]="skipped";self.reject(self.full,d)
        d=declaration(self.full);d["job"]["steps"].reverse();self.reject(self.full,d)

    def test_artifact_census_and_cross_run(self):
        for section in ("before","after"):
            self.mutate(section,{"run_id":"other","attempt":2,"artifact_id":"other",
                "name":"wrong.zip","size":len(self.full)+1,"digest":"sha256:"+"0"*64,
                "expired":True,"private":False,"artifact_count":2,"census_complete":False,
                "created_at":159,"expires_at":200,"observed_at":249})
        d=declaration(self.full);d["after"]["created_at"]+=1;self.reject(self.full,d)

    def test_delivery(self):
        self.mutate("delivery",{"repo_id":"other","run_id":"other","attempt":2,
            "artifact_id":"other","size":False,"digest":"sha256:"+"0"*64,"received_at":299,
            "mode":"REAL","rearchived":True,"private_custody":"PUBLIC","receipt_complete":False})

    def test_time_bounds(self):
        for section,key,value in (("delivery","received_at",421),("after","observed_at",431),
            ("after","observed_at",309),("before","expires_at",310),("before","observed_at",259450),
            ("run","started_at",99),("job","completed_at",159)):
            d=declaration(self.full);d[section][key]=value;self.reject(self.full,d)
        d=declaration(self.full)
        d["delivery"]["received_at"]=420;d["after"]["observed_at"]=540
        self.assertTrue(self.call(self.full,d)["synthetic_binding_match"])

    def test_pins_and_bytes(self):
        d=declaration(self.full)
        self.reject(self.full,d,rb=RB+b" ");self.reject(self.full,d,wf=WF+b" ")
        self.reject(self.full,d,gate=self.gate+b" ");self.reject(self.full,d,runner=self.runner_bytes+b" ")
        altered=self.full[:-1]+bytes([self.full[-1]^1])
        self.reject(altered,d);self.reject(altered,declaration(altered))
        self.reject(self.full+b" ",declaration(self.full+b" "))

    def test_false_complete_semantic_replay(self):
        data=F["valid"]()
        data["playwright.json"]=data["playwright.json"].replace(b'1.66.1',b'1.66.0')
        raw,_=self.pack(data,0)
        self.reject(raw,declaration(raw))

    def test_closed_shape_and_serialization(self):
        d=declaration(self.full)
        for key in d:
            mutated=copy.deepcopy(d);del mutated[key];self.reject(self.full,mutated)
        for k,v in (("metadata_authorized",True),("kind","REAL"),("schema","old")):
            mutated=copy.deepcopy(d);mutated[k]=v;self.reject(self.full,mutated)
        raw=B["canonical"](d)
        for malformed in (raw+b" ",b'{"x":1,"x":2}',b'{"x":NaN}',b"\xff",b"",b" "*16385):
            self.reject(self.full,malformed)


if __name__=="__main__":
    unittest.main(verbosity=2)
