import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdtempSync, rmSync, unlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { mapWorkerScanToSnapshotEnvelope } from "../../src/snapshot-envelope-adapter.mjs";
import { createBaselineFixture, commitBaselineFixture, readBaselineFixture, fixtureRecordDigest }
  from "../fixtures/durable-baseline-fixture.mjs";
import { createCustomerFeedFixture } from "../fixtures/customer-feed-serving-fixture.mjs";

const hash = v => createHash("sha256").update(v).digest("hex");
const source="synthetic:harvest-notifications", product="synthetic-harvest", layer="fixture";
const evidence="fixture-only:no-real-rights";
const date = day => "2026-01-"+String(day).padStart(2,"0")+"T10:00:00Z";
const row=(id,value)=>({source_id:id,content_hash:hash(value),source_event_at:null,source_published_at:null});
const old=[row("A","old"),row("B","old"),row("C","unchanged")];
const next=[row("A","new"),row("B","new"),old[2],row("D","new")];
function commit(path, head, day, records) {
  const count=records.length, time=date(day);
  const x=mapWorkerScanToSnapshotEnvelope({
    pollRun:{id:"run-"+day,source,status:"success",fetched_count:count,finished_at:time},
    scanSession:{id:"scan-"+day,source,status:"complete",source_count:count,fetched_count:count,
      next_offset:count,completed_at:time},
    metadata:{product,layer,endpoint:"https://fixture.invalid/never-called",query_definition:"fixture scope",
      coverage_key:"fixture-area-v1",schema_version:"1",identity_version:"fixture-v1",
      customer_visibility:"approved",rights_evidence_ref:evidence}
  });
  assert.equal(x.valid,true);
  return commitBaselineFixture(path,{expectedHead:head,envelope:x.envelope,records,
    pin:{count,records_sha256:fixtureRecordDigest(records)}});
}
const area=(id,user_id)=>({id,user_id,enabled:true,revision:hash(id+"-r1"),created_at:date(1)});
const match=(a,e,matched=true)=>({area_id:a.id,user_id:a.user_id,area_revision:a.revision,event_id:e.event_id,matched});
const req = watch_area_id=>({watch_area_id});
const detail=(watch_area_id,event_id)=>({watch_area_id,event_id});
function setup(t, baselineOnly=false) {
  const dir=mkdtempSync(join(tmpdir(),"skog-synthetic-serving-"));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const path=join(dir,"baseline.sqlite");
  createBaselineFixture(path);
  const first=commit(path,null,1,old);
  assert.deepEqual(first.events,[]);
  const state=baselineOnly?first:commit(path,first.head,2,next);
  const byId=Object.fromEntries(state.events.map(e=>[e.source_id,e]));
  const a=area("area-a","alice"), b=area("area-b","bob"), c=area("area-c","alice");
  const policy={baseline_head:state.head,areas:[a,b,c],
    rights:[{source,product,layer,customer_visibility:"approved",rights_evidence_ref:evidence,
      valid_from:date(1),valid_until:date(10)}],
    matches:baselineOnly?[]:[match(a,byId.A),match(a,byId.D),match(b,byId.B),match(b,byId.D),
      match(c,byId.B,false)]};
  const ctx={principal:{user_id:"alice",authenticated:true},now:date(3),policy};
  const api=createCustomerFeedFixture({baselinePath:path,resolvePrincipal:()=>ctx.principal,
    clock:()=>ctx.now,readPolicy:()=>ctx.policy});
  return {path,state,byId,a,b,c,ctx,api};
}
const ids=r=>r.events.map(e=>e.event_id).sort();
const no={status:"not_found"}, unavailable={status:"unavailable"};

test("silent persisted first baseline exposes no customer events",t=>{
  const {api}=setup(t,true);
  assert.deepEqual(api.list(req("area-a")),{status:"ok",events:[]});
});
test("two accounts and overlapping receipts selectively release persistent IDs",t=>{
  const {api,ctx,byId}=setup(t);
  assert.deepEqual(ids(api.list(req("area-a"))),[byId.A.event_id,byId.D.event_id].sort());
  assert.deepEqual(api.list(req("area-b")),no);
  ctx.principal={user_id:"bob",authenticated:true};
  assert.deepEqual(ids(api.list(req("area-b"))),[byId.B.event_id,byId.D.event_id].sort());
  assert.deepEqual(api.list(req("area-a")),no);
});
test("detail is authorized using exactly the same membership as lists",t=>{
  const {api,byId}=setup(t);
  const list=api.list(req("area-a"));
  for(const event of list.events) assert.deepEqual(api.detail(detail("area-a",event.event_id)),{status:"ok",event});
  assert.deepEqual(api.detail(detail("area-a",byId.B.event_id)),no);
  assert.deepEqual(api.detail(detail("area-b",byId.D.event_id)),no);
  assert.deepEqual(api.detail(detail("missing",byId.D.event_id)),no);
  assert.deepEqual(api.detail(detail("area-a",hash("unknown"))),no);
});
test("request cannot select principal, override rights or supply time",t=>{
  const {api,byId}=setup(t);
  for(const injection of [{user_id:"bob"},{authenticated:true},{customer_visibility:"approved"},
    {now:date(2)},{rights_evidence_ref:evidence}])
    assert.deepEqual(api.list({...req("area-a"),...injection}),{status:"invalid_request"});
  assert.deepEqual(api.detail({...detail("area-a",byId.A.event_id),owner:"bob"}),{status:"invalid_request"});
});
test("unauthenticated or malformed context cannot release data",t=>{
  const {api,ctx,byId}=setup(t);
  for(const principal of [null,{user_id:"alice",authenticated:false},{user_id:"",authenticated:true},
    {user_id:"alice",authenticated:true,role:"service_role"}]) {
    ctx.principal=principal;
    assert.deepEqual(api.list(req("area-a")),{status:"unauthenticated"});
    assert.deepEqual(api.detail(detail("area-a",byId.A.event_id)),{status:"unauthenticated"});
  }
});
test("disable, revision change or reassignment prevents reuse of earlier matches",t=>{
  const {api,a,ctx,byId}=setup(t);
  a.enabled=false;
  assert.deepEqual(api.list(req(a.id)),no);
  assert.deepEqual(api.detail(detail(a.id,byId.A.event_id)),no);
  a.enabled=true; a.revision=hash("new-geometry");
  assert.deepEqual(api.list(req(a.id)),{status:"ok",events:[]});
  a.revision=hash(a.id+"-r1"); a.user_id="bob";
  assert.deepEqual(api.list(req(a.id)),no);
  ctx.principal={user_id:"bob",authenticated:true};
  assert.deepEqual(api.list(req(a.id)),{status:"ok",events:[]});
});
test("no historical backfill before watch area creation, no false or absent match",t=>{
  const {api,a,byId}=setup(t);
  assert.deepEqual(api.list(req("area-c")),{status:"ok",events:[]});
  a.created_at=date(3);
  assert.deepEqual(api.list(req(a.id)),{status:"ok",events:[]});
  assert.deepEqual(api.detail(detail(a.id,byId.D.event_id)),no);
});
test("current rights revocation denies earlier persisted candidates without mutating history",t=>{
  const {api,ctx,byId,path}=setup(t),before=readBaselineFixture(path);
  assert.equal(api.list(req("area-a")).events.length,2);
  ctx.policy.rights[0].customer_visibility="revoked";
  assert.deepEqual(api.list(req("area-a")),{status:"ok",events:[]});
  assert.deepEqual(api.detail(detail("area-a",byId.A.event_id)),no);
  assert.deepEqual(readBaselineFixture(path),before);
});
test("rights missing, wrong product/layer/source or mismatched evidence cannot release data",t=>{
  const {api,ctx}=setup(t),r=ctx.policy.rights[0];
  for(const rights of [[],[{...r,product:"other"}],[{...r,layer:"other"}],
    [{...r,source:"synthetic:other"}],[{...r,rights_evidence_ref:"fixture-only:other"}],
    [{...r,rights_evidence_ref:null}],[{...r,customer_visibility:"not_assessed"}]]) {
    ctx.policy.rights=rights;
    assert.deepEqual(api.list(req("area-a")),{status:"ok",events:[]});
  }
});
test("rights validity interval and server clock gate display at read time",t=>{
  const {api,ctx,byId}=setup(t),r=ctx.policy.rights[0];
  ctx.now=date(10);
  assert.deepEqual(api.detail(detail("area-a",byId.A.event_id)),no);
  ctx.now=date(3); r.valid_from=date(3);
  assert.deepEqual(api.list(req("area-a")),{status:"ok",events:[]});
  r.valid_from=date(1); ctx.now=date(1);
  assert.deepEqual(api.list(req("area-a")),{status:"ok",events:[]});
  ctx.now="bad-clock";
  assert.deepEqual(api.list(req("area-a")),unavailable);
});
test("stale policy head, duplicate rights or match records fail closed, not zero",t=>{
  const {api,ctx}=setup(t),p=ctx.policy;
  for(const policy of [{...p,baseline_head:hash("older")},
    {...p,rights:[...p.rights,...p.rights]},{...p,matches:[...p.matches,...p.matches]},
    {...p,areas:[...p.areas,...p.areas]},null]) {
    ctx.policy=policy; assert.deepEqual(api.list(req("area-a")),unavailable);
  }
});
test("new durable commit requires fresh matching policy; no fallback to cached projection",t=>{
  const {api,path,state,ctx,byId}=setup(t);
  const after=commit(path,state.head,4,[...next,row("E","later")]);
  assert.deepEqual(api.list(req("area-a")),unavailable);
  assert.deepEqual(api.detail(detail("area-a",byId.A.event_id)),unavailable);
  ctx.policy.baseline_head=after.head; ctx.now=date(4);
  assert.deepEqual(ids(api.list(req("area-a"))),[byId.A.event_id,byId.D.event_id].sort());
});
test("missing DB or failing server dependency produces generic unavailable",t=>{
  const {api,path}=setup(t);
  unlinkSync(path);
  assert.deepEqual(api.list(req("area-a")),unavailable);
  const failing=createCustomerFeedFixture({baselinePath:path,resolvePrincipal:()=>{throw Error("private");},
    readPolicy:()=>null,clock:()=>date(3)});
  assert.deepEqual(failing.list(req("area-a")),unavailable);
});
test("projection exposes only declared fields, stable order and no internal match/rights data",t=>{
  const {api}=setup(t),first=api.list(req("area-a")),again=api.list(req("area-a"));
  assert.deepEqual(first,again);
  assert.deepEqual(first.events.map(e=>e.event_id),ids(first));
  assert.deepEqual(Object.keys(first.events[0]).sort(),["event_id","watch_area_id","event_type",
    "detected_at","source_event_at","source_published_at","snapshot_captured_at","source","product","layer"].sort());
  assert.ok(first.events.every(e=>e.watch_area_id==="area-a" && e.source_event_at===null));
});
