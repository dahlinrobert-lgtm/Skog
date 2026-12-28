from dataclasses import replace
from datetime import datetime, timezone
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

from scripts import source_acquisition_metadata_mappers as m
from scripts import source_acquisition_policy_rehearsal as core


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def frame(url, data):
    raw = data if type(data) is bytes else encode(data)
    return m.Frame(url, "GET", 200, (("Content-Type","application/json"),
                                     ("Content-Length",str(len(raw)))),
                   (raw[:3], raw[3:]), True, 50)


def timestamp(day):
    return int(datetime(2026, 12, day, tzinfo=timezone.utc).timestamp())


def github():
    p = m.GitHubPlan(11, 12, 13, 14, 15, "a"*40, "2026-12-01T00:00:00Z",
                     "2026-12-02T00:00:00Z", 4096, timestamp(3))
    run = dict(id=13, run_number=14, workflow_id=12, run_attempt=1,
               repository={"id":11,"full_name":"fixture/pm"},
               head_repository={"id":11,"full_name":"fixture/pm"},
               name="Project manager read-only inventory", path=m.GH_WORKFLOW,
               head_branch="main", event="schedule", status="completed",
               conclusion="success", head_sha=p.head_sha, run_started_at=p.started,
               updated_at=p.updated)
    wr = dict(id=13,repository_id=11,head_repository_id=11,head_sha=p.head_sha,head_branch="main")
    obj = dict(id=15,name="project-manager-inventory-13",expired=False,size_in_bytes=128,
               workflow_run=wr,digest="sha256:"+"b"*64,created_at=p.started,
               updated_at=p.updated,expires_at="2026-12-04T00:00:00Z")
    return p, [run, {"total_count":1,"artifacts":[obj]},copy.deepcopy(obj),copy.deepcopy(run)]


def stac():
    collection="fixture-2026"
    data=dict(status="complete",item_count=2,items=[
        dict(item_id=code,collection_id=collection,updated="2026-12-02T00:00:00Z",
             assets=[dict(key="data",href=f"https://stac-assets.invalid/{collection}/{code}.zip",
                          type="application/zip",roles=["data"],file_size=128,
                          checksum="1220"+"c"*64)]) for code in ("0001","0002")])
    p=m.StacPlan(collection,("0001","0002"),"0001",hashlib.sha256(encode(data)).hexdigest(),
                 data["items"][0]["assets"][0]["href"],timestamp(3),timestamp(4),4096)
    return p,[data,copy.deepcopy(data["items"][0]),copy.deepcopy(data)]


def gf(p, docs):
    return tuple(frame(u,d) for u,d in zip(m.github_routes(p),docs))


def sf(p, docs):
    return tuple(frame(u,d) for u,d in zip(m.stac_routes(p),docs))


class MapperTests(unittest.TestCase):
    def assert_hold(self, result, classification="unverified"):
        self.assertEqual(result.classification,classification)
        self.assertEqual(result.decision,"HOLD")
        self.assertFalse(result.live_acquisition_allowed)
        self.assertFalse(result.authenticated_provenance)
        self.assertFalse(result.custody_verified)
        self.assertFalse(result.publication_allowed)
        self.assertEqual(result.bytes_verified,0)

    def test_both_profiles_call_same_unmodified_core(self):
        p,d=github(); s,e=stac()
        with patch.object(core,"review_pin",wraps=core.review_pin) as called:
            self.assert_hold(m.review_github(p,gf(p,d)),"synthetic_pin_consistent")
            self.assert_hold(m.review_stac(s,sf(s,e)),"synthetic_pin_consistent")
            self.assertEqual(called.call_count,2)
            gh,st=[call.args for call in called.call_args_list]
            self.assertEqual(gh[0].scope.provider,"github")
            self.assertEqual(st[0].scope.provider,"stac")
            self.assertEqual(gh[1].exact.sha256,"b"*64)
            self.assertEqual(st[1].exact.sha256,"c"*64)
            self.assertEqual(st[1].exact.expires_at,s.lease_expires_at)

    def test_no_exact_id_or_final_bracket_no_pass(self):
        p,d=github(); f=gf(p,d)
        for incomplete in (f[:2],f[:3],f+(f[3],), (f[0],f[1],f[1],f[3])):
            self.assert_hold(m.review_github(p,incomplete))

    def test_run_identity_mutations_either_bracket(self):
        for index in (0,3):
            for key,val in (("id",99),("run_number",True),("workflow_id",99),
                            ("run_attempt",2),("status","in_progress"),("conclusion","failure"),
                            ("head_branch","other"),("head_sha","d"*40),("event","push"),
                            ("path","other.yml"),("name","other"),("updated_at","2026-12-03T00:00:00Z"),
                            ("repository",{"id":11,"full_name":"other/pm"}),
                            ("head_repository",{"id":99,"full_name":"fixture/pm"})):
                p,d=github();d[index][key]=val
                self.assert_hold(m.review_github(p,gf(p,d)))

    def test_github_selection_counts(self):
        for count in (0,2,True,1.0,None):
            p,d=github();d[1]["total_count"]=count
            self.assert_hold(m.review_github(p,gf(p,d)))
        p,d=github();d[1]["artifacts"].append(d[2])
        self.assert_hold(m.review_github(p,gf(p,d)))

    def test_github_artifact_fields_in_each_read(self):
        for index in (1,2):
            for key,val in (("id",16),("name","other"),("size_in_bytes",True),
                            ("size_in_bytes",4097),("expired",True),("expired",0),
                            ("digest","b"*64),("digest","sha256:"+"x"*64),
                            ("expires_at","2026-12-03T00:00:00Z"),
                            ("created_at","2026-12-03T00:00:00Z"),
                            ("updated_at","2026-12-04T00:00:00Z"),
                            ("run_attempt",2)):
                p,d=github();obj=d[1]["artifacts"][0] if index==1 else d[2];obj[key]=val
                self.assert_hold(m.review_github(p,gf(p,d)))

    def test_github_type_and_stamp_drift(self):
        for key,val in (("size_in_bytes",129),("digest","sha256:"+"d"*64),
                        ("expires_at","2026-12-05T00:00:00Z"),
                        ("updated_at","2026-12-02T12:00:00Z")):
            p,d=github();d[2][key]=val
            self.assert_hold(m.review_github(p,gf(p,d)))

    def test_github_nested_run_scope(self):
        for key,val in (("id",99),("repository_id",99),("head_repository_id",99),
                        ("head_sha","c"*40),("head_branch","other"),("run_attempt",True)):
            p,d=github();d[2]["workflow_run"][key]=val
            self.assert_hold(m.review_github(p,gf(p,d)))

    def test_github_missing_digest_or_exact_error(self):
        p,d=github();del d[2]["digest"]
        self.assert_hold(m.review_github(p,gf(p,d)))
        p,d=github();d[2]={"message":"invented error"}
        self.assert_hold(m.review_github(p,gf(p,d)))

    def test_frame_route_method_status_eof(self):
        p,d=github();f=gf(p,d)
        for mutated in (replace(f[2],url=f[2].url+"/zip"),
                        replace(f[2],url="https://github.com/x"),
                        replace(f[2],method="POST"),replace(f[2],status=302),
                        replace(f[2],status=403),replace(f[2],eof=False)):
            self.assert_hold(m.review_github(p,(f[0],f[1],mutated,f[3])))

    def test_duplicate_invalid_json_and_nonfinite(self):
        for raw in (b'{"id":13,"id":13}',b'{"v":NaN}',b'{"v":1e9999}',b'[]',b'{"x":"\xff"}'):
            p,d=github();f=gf(p,d);bad=frame(f[2].url,raw)
            self.assert_hold(m.review_github(p,(f[0],f[1],bad,f[3])))

    def test_frame_header_denials(self):
        p,d=github();f=gf(p,d)
        for headers in (f[2].headers+(("Content-Encoding","gzip"),),
                        f[2].headers+(("Transfer-Encoding","chunked"),),
                        f[2].headers+(("content-type","application/json"),),
                        f[2].headers+(("Location","https://other.invalid/x"),),
                        f[2].headers+(("Set-Cookie","invented"),),
                        f[2].headers[:1],(("Content-Type","application/json"),("Content-Length","262145"))):
            self.assert_hold(m.review_github(p,(f[0],f[1],replace(f[2],headers=headers),f[3])))

    def test_frame_body_and_deadline_denials(self):
        p,d=github();f=gf(p,d)
        for bad in (replace(f[2],chunks=f[2].chunks+(b"x",)),
                    replace(f[2],chunks=f[2].chunks[:-1]),
                    replace(f[2],chunks=(b"",)+f[2].chunks),
                    replace(f[2],elapsed_ms=59900)):
            self.assert_hold(m.review_github(p,(f[0],f[1],bad,f[3])))

    def test_stac_inventory_pin_and_bracket(self):
        for idx in (0,2):
            p,d=stac();d[idx]["items"][1]["updated"]="2026-12-03T00:00:00Z"
            self.assert_hold(m.review_stac(p,sf(p,d)))

    def test_stac_exact_item_and_collection(self):
        for field,val in (("item_id","0002"),("collection_id","foreign"),
                          ("updated","2026-12-03T00:00:00Z"),("assets",[])):
            p,d=stac();d[1][field]=val
            self.assert_hold(m.review_stac(p,sf(p,d)))

    def test_stac_bad_exact_asset(self):
        for field,val in (("href","https://evil.invalid/x"),("file_size",129),
                          ("checksum","1220"+"d"*64),("type","application/json")):
            p,d=stac();d[1]["assets"][0][field]=val
            self.assert_hold(m.review_stac(p,sf(p,d)))

    def test_stac_coverage_and_no_digest_despite_new_pin(self):
        for mutation in ("duplicate","missing","partial","nohash","badsize","nouupdated","foreign"):
            p,d=stac();v=d[0]
            if mutation=="duplicate": v["items"][1]["item_id"]="0001"
            elif mutation=="missing": v["items"].pop();v["item_count"]=1
            elif mutation=="partial": v["status"]="partial"
            elif mutation=="nohash": v["items"][0]["assets"][0]["checksum"]=None
            elif mutation=="badsize": v["items"][0]["assets"][0]["file_size"]=True
            elif mutation=="nouupdated": v["items"][0]["updated"]=None
            elif mutation=="foreign": v["items"][0]["collection_id"]="foreign"
            p=replace(p,inventory_sha256=hashlib.sha256(encode(v)).hexdigest())
            d=[v,copy.deepcopy(v["items"][0]),copy.deepcopy(v)]
            self.assert_hold(m.review_stac(p,sf(p,d)))

    def test_stac_plan_expiry_and_exact_route(self):
        p,d=stac();f=sf(p,d)
        self.assert_hold(m.review_stac(replace(p,lease_expires_at=p.observed_at),f))
        self.assert_hold(m.review_stac(replace(p,href="https://stac-assets.invalid/other.zip"),f))
        self.assert_hold(m.review_stac(p,(f[0],f[0],f[2])))

    def test_stac_existing_checksum_parser_encodings(self):
        for prefix in ("","sha256:","1220"):
            p,d=stac();v=d[0];v["items"][0]["assets"][0]["checksum"]=prefix+"c"*64
            p=replace(p,inventory_sha256=hashlib.sha256(encode(v)).hexdigest())
            d=[v,copy.deepcopy(v["items"][0]),copy.deepcopy(v)]
            self.assert_hold(m.review_stac(p,sf(p,d)),"synthetic_pin_consistent")

    def test_sanitized_result(self):
        p,d=github();r=m.review_github(p,gf(p,d))
        self.assertNotIn("b"*64,repr(r))
        self.assertNotIn("https:",repr(r))
        self.assertNotIn("fixture/pm",repr(r))


if __name__=="__main__":
    unittest.main()
