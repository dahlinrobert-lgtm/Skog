"""Synthetic projection tests; actual project-manager inventory is not read."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("device_projection",Path(__file__).parent/"fixtures"/"pm038_device_projection.py")
h=importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)

BLOB="a"*40
NOW="2026-12-25T12:00:00Z"


def inputs():
    milestones=[
        {"id":"PM-038-A","status":"planned","dependencies":[]},
        {"id":"PM-038-B","status":"planned","dependencies":["PM-038-A"]},
        {"id":"PM-038-C","status":"blocked","dependencies":[]},
        {"id":"PM-038-D","status":"verified","dependencies":[]},
        {"id":"PM-038-E","status":"partial","dependencies":["F03"]},
        {"id":"PM-038-F","status":"partial","dependencies":["PM-038-D"]}]
    b={"schema_version":1,"status":"success","source_commit":BLOB,"task_count":1,
       "tasks":[{"id":"PM-038","priority":"P0 – critical","duplicate_id":False,"milestones":milestones}]}
    r={"schema_version":1,"status":"partial_coverage","backlog_blob_sha":BLOB,"observed_at_utc":NOW,
       "entries":[{"id":m["id"],"base_priority":"P0","milestone_status":m["status"],
                   "state":"outside_focus","recommended_priority":None,"phase":"mandatory","score":None} for m in milestones]}
    return b,r


def work(mid="PM-038-A",req="ai_preparation",data="synthetic",key="TEST"):
    return {"moment_id":key,"milestone_id":mid,"requirement":req,"data_class":data,
            "backlog_blob_sha":BLOB,"observed_at_utc":NOW,
            "valid_until_utc":"2026-12-25T13:00:00Z","source_ref":"synthetic:matrix"}
def env(profile="mobile",policy="unknown",available="yes",scope="yes"):
    return {"profile":profile,"work_policy":policy,"ai_available":available,"ai_scope_reviewed":scope}

def run(works,environment=None,b=None,r=None,now=NOW,blob=BLOB):
    bb,rr=inputs()
    return h.project(bb if b is None else b,rr if r is None else r,works,environment or env(),current_blob=blob,as_of_utc=now)
def row(result,mid="PM-038-A"):
    return next(x for x in result["rows"] if x["id"]==mid)
def state(result,mid="PM-038-A"):
    return row(result,mid)["moments"][0]["state"]


class ProjectionTests(unittest.TestCase):
    def test_mobile_ai_without_mutation_or_execution(self):
        b,r=inputs();before=copy.deepcopy((b,r))
        result=run([work()],b=b,r=r)
        self.assertEqual(result["status"],"review_only")
        self.assertEqual(state(result),"ready_for_review")
        self.assertEqual((b,r),before)
        self.assertEqual(row(result)["planning"],r["entries"][0])
        self.assertEqual(len(result["rows"]),6)
        for k in ["priority_changed","disposition_changed","execution_authorized","release_authorized"]:
            self.assertIs(result[k],False)

    def test_mobile_ai_unknown_denied_and_profile_switch(self):
        for e,want in [(env(available="unknown"),"conditional"),(env(scope="unknown"),"conditional"),
                       (env(scope="no"),"waiting_for_environment"),(env(available="no"),"waiting_for_environment"),
                       (env(profile="unknown"),"unknown")]:
            self.assertEqual(state(run([work()],e)),want)
        a=run([work()],env("mobile"));b=run([work()],env("work",policy="yes"))
        self.assertEqual([x["planning"] for x in a["rows"]],[x["planning"] for x in b["rows"]])

    def test_work_policy_and_private_never_ready_at_work(self):
        self.assertEqual(state(run([work()],env("work"))),"conditional")
        self.assertEqual(state(run([work()],env("work",policy="no"))),"waiting_for_environment")
        self.assertEqual(state(run([work()],env("work",policy="yes"))),"ready_for_review")
        for policy in ("yes","unknown","no"):
            self.assertEqual(state(run([work(req="private_local",data="private")],env("work",policy))),"waiting_for_environment")

    def test_other_unknown_device_public_read_only(self):
        self.assertEqual(state(run([work(req="public_read",data="public")],env("other"))),"ready_for_review")
        for req in ("owner_review","ai_preparation","live_provider","isolated_browser","private_local"):
            self.assertEqual(state(run([work(req=req)],env("other"))),"waiting_for_environment")

    def test_home_and_live_are_not_grants(self):
        self.assertEqual(state(run([work(req="private_local",data="private")],env("home"))),"conditional")
        self.assertEqual(state(run([work(req="live_provider")],env("home"))),"conditional")
        self.assertEqual(state(run([work(req="isolated_browser")],env("mobile"))),"conditional")
        self.assertEqual(state(run([work(data="unknown")])),"unknown")

    def test_dependencies_block_ready_and_verified_resolves_only_exact(self):
        for mid,want in [("PM-038-B","conditional"),("PM-038-E","conditional"),("PM-038-F","ready_for_review")]:
            result=run([work(mid=mid)])
            self.assertEqual(state(result,mid),want)
        self.assertEqual(row(run([work(mid="PM-038-E")]),"PM-038-E")["dependencies_unresolved"],["F03"])

    def test_existing_blocked_verified_and_unmapped_rows_preserved(self):
        r=run([work(mid="PM-038-C",key="C"),work(mid="PM-038-D",key="D")])
        self.assertEqual(state(r,"PM-038-C"),"unknown")
        self.assertEqual(state(r,"PM-038-D"),"unknown")
        self.assertEqual(row(r,"PM-038-C")["planning"]["milestone_status"],"blocked")
        self.assertEqual(row(r,"PM-038-D")["planning"]["milestone_status"],"verified")
        self.assertEqual(row(r)["coverage"],"unknown")
        self.assertEqual(row(r)["planning"]["base_priority"],"P0")

    def test_stale_future_wrong_revision_moments_never_ready(self):
        for change in [{"valid_until_utc":"2026-12-25T12:00:00Z"},{"observed_at_utc":"2026-12-25T12:10:00Z"},{"backlog_blob_sha":"b"*40}]:
            w={**work(),**change}
            now="2026-12-25T12:01:00Z" if "valid_until_utc" in change else NOW
            self.assertEqual(state(run([w],now=now)),"unknown")
        self.assertEqual(run([work()],blob="b"*40)["status"],"held")

    def test_ambiguous_stale_planning_and_phase_unchanged(self):
        b,r=inputs()
        for st in ("stale","future","invalid"):
            r["entries"][0]["state"]=st
            r["entries"][0]["phase"]="deferred_candidate"
            self.assertEqual(state(run([work()],b=b,r=r)),"unknown")
            self.assertEqual(row(run([work()],b=b,r=r))["planning"]["phase"],"deferred_candidate")
        b["tasks"][0]["duplicate_id"]=True
        for e in r["entries"]:e["state"]="ambiguous"
        self.assertEqual(state(run([work()],b=b,r=r)),"unknown")

    def test_invalid_missing_duplicate_and_unbound_inputs_held(self):
        for w in [[work(),work()],[work(mid="PM-999-A")],[{**work(),"execution_authorized":True}],
                  [{**work(),"valid_until_utc":"2026-12-24T12:00:00Z"}]]:
            r=run(w)
            self.assertEqual(r["status"],"held");self.assertEqual(r["rows"],[])
        b,r=inputs();r["entries"].pop()
        self.assertEqual(run([work()],b=b,r=r)["status"],"held")
        b,r=inputs();r["entries"][0]["base_priority"]="P3"
        self.assertEqual(run([work()],b=b,r=r)["status"],"held")

if __name__=="__main__":
    unittest.main()
