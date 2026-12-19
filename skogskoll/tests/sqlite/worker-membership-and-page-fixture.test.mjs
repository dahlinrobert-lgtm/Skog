import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdtempSync,rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { contentHash } from "../../src/observation-core.mjs";
import { mapWorkerScanToSnapshotEnvelope } from "../../src/snapshot-envelope-adapter.mjs";
import { createBaselineFixture,commitBaselineFixture,readBaselineFixture,fixtureRecordDigest }
  from "../fixtures/durable-baseline-fixture.mjs";
import { mapWorkerMembershipFixture,fixtureMembershipDigest } from "../fixtures/worker-snapshot-membership-fixture.mjs";
import { fixtureViewRecordHash,fixtureViewAreaRevision } from "../fixtures/customer-view-parity-fixture.mjs";
import { createCustomerViewPageFixture } from "../fixtures/customer-view-page-fixture.mjs";

const source="synthetic:harvest-notifications",product="synthetic-harvest",layer="fixture",evidence="fixture-only:no-real-rights";
const date=d=>"2026-01-"+String(d).padStart(2,"0")+"T10:00:00Z";
const point=(x,y)=>({type:"Point",coordinates:[x,y]});
const hash=v=>createHash("sha256").update(v).digest("hex");
const metadata={product,layer,endpoint:"https://fixture.invalid/never-called",query_definition:"fixture scope",
  coverage_key:"fixture-area-v1",schema_version:"1",identity_version:"fixture-v1",
  customer_visibility:"approved",rights_evidence_ref:evidence};
function envelope(d,n) {
  const pollRun={id:"run-"+d,source,status:"success",fetched_count:n,finished_at:date(d),diagnostics:{snapshot_metadata:metadata}};
  const scanSession={id:"scan-"+d,poll_run_id:pollRun.id,source,status:"complete",source_count:n,
    fetched_count:n,next_offset:n,completed_at:date(d),diagnostics:{snapshot_metadata:metadata}};
  const e=mapWorkerScanToSnapshotEnvelope({pollRun,scanSession,metadata}).envelope;
  const {diagnostics,query_definition,...registryFields}=e;
  return {e,pollRun,scanSession,registry:{...registryFields,scan_session_id:scanSession.id,envelope:e}};
}
function hist(id,source_id,observedDay,geom,revision,poll_run_id="run-"+observedDay) {
  const attributes={revision};return {id:String(id),source,source_id,poll_run_id,observed_at:date(observedDay),
    event_type:"changed",content_hash:contentHash({properties:attributes,geometry:geom}),attributes,geom};
}
const a1=hist(1,"A",1,point(20,64),"a1"),b1=hist(2,"B",1,point(20.1,64),"b1");
const a2=hist(3,"A",2,point(20.02,64),"a2","failed-run-2"),a4=hist(4,"A",4,point(21,64),"a4");
function bundle(d,selected,history=[a1,b1,a2,a4]) {
  const {e,pollRun,scanSession,registry}=envelope(d,selected.length);
  const seen=selected.map((h,i)=>({scan_id:scanSession.id,source_id:h.source_id,first_offset:i}));
  const members=selected.map(h=>({snapshot_id:e.snapshot_id,scan_session_id:scanSession.id,run_id:pollRun.id,
    source_id:h.source_id,content_hash:h.content_hash,history_id:h.id}));
  return structuredClone({registry,pollRun,scanSession,seen,members,history,
    receipt:{snapshot_id:e.snapshot_id,count:selected.length,membership_sha256:fixtureMembershipDigest(e,members)}});
}
const repin=b=>{b.receipt.membership_sha256=fixtureMembershipDigest(b.registry.envelope,b.members);return b;};
const hold={status:"hold"};
function db(t) {
  const dir=mkdtempSync(join(tmpdir(),"skog-mapping-"));t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const path=join(dir,"baseline.sqlite");createBaselineFixture(path);return path;
}
test("complete membership uses exact history ID, including unchanged content from an earlier run",()=>{
  const r=mapWorkerMembershipFixture(bundle(3,[a2,b1]));
  assert.equal(r.status,"ok");
  assert.deepEqual(r.bindings.map(b=>[b.source_id,b.history_id,b.geometry]),[["A","3",a2.geom],["B","2",b1.geom]]);
  assert.ok(r.records.every(x=>x.source_event_at===null && x.source_published_at===null));
});
test("partial-run content is not a release; later exact complete scan receipt allows content reuse",t=>{
  const path=db(t),first=mapWorkerMembershipFixture(bundle(1,[a1,b1]));
  assert.equal(first.status,"ok");
  const base=commitBaselineFixture(path,{expectedHead:null,envelope:first.envelope,records:first.records,pin:first.pin});
  assert.deepEqual(base.events,[]);
  const failed=bundle(2,[a2,b1]);failed.pollRun.status="failed";failed.scanSession.status="failed";
  assert.deepEqual(mapWorkerMembershipFixture(failed),hold);
  const next=mapWorkerMembershipFixture(bundle(3,[a2,b1]));
  const b=commitBaselineFixture(path,{expectedHead:base.head,envelope:next.envelope,records:next.records,pin:next.pin});
  assert.deepEqual(b.events.map(e=>[e.source_id,e.event_type,e.detected_at]),[["A","changed",date(3)]]);
  const event=readBaselineFixture(path).events[0];
  const binding=next.bindings.find(x=>x.snapshot_id===event.snapshot_id && x.run_id===event.run_id &&
    x.source_id===event.source_id && x.content_hash===event.content_hash);
  assert.equal(binding.history_id,"3");assert.deepEqual(binding.geometry,a2.geom);
});
test("seen IDs and count without the proposed membership receipt are insufficient",()=>{
  const b=bundle(3,[a2,b1]);delete b.members;delete b.receipt;
  assert.deepEqual(mapWorkerMembershipFixture(b),hold);
});
test("registry, metadata, run/scan linking and capture agreement fail closed",()=>{
  for(const mutate of [b=>b.registry.status="partial",b=>b.registry.envelope.coverage_key="wrong",
    b=>b.scanSession.poll_run_id="wrong",b=>b.pollRun.finished_at=date(4),
    b=>b.pollRun.diagnostics.snapshot_metadata.product="other",b=>b.registry.scan_session_id="other",
    b=>b.scanSession.fetched_count=1]) {
    const b=bundle(3,[a2,b1]);mutate(b);assert.deepEqual(mapWorkerMembershipFixture(b),hold);
  }
});
test("seen identity and offset sets must cover each membership exactly",()=>{
  for(const mutate of [b=>b.seen[0].scan_id="wrong",b=>b.seen[0].first_offset=1,
    b=>b.seen[0].source_id="B",b=>b.seen[0].source_id="C",b=>b.members[0].source_id="B"]) {
    const b=bundle(3,[a2,b1]);mutate(b);repin(b);assert.deepEqual(mapWorkerMembershipFixture(b),hold);
  }
});
test("history substitution, missing reference, duplicates and digest inconsistencies fail closed",()=>{
  for(const mutate of [b=>b.members[0].history_id="4",b=>b.members[0].history_id="999",
    b=>b.members[0].run_id="wrong",b=>b.members[0].content_hash=a1.content_hash,
    b=>b.history[2].geom=point(22,64),b=>b.history[2].attributes.revision="tampered",
    b=>b.history[2].observed_at=date(4),b=>b.history.push(b.history[2])]) {
    const b=bundle(3,[a2,b1]);mutate(b);repin(b);assert.deepEqual(mapWorkerMembershipFixture(b),hold);
  }
  const b=bundle(3,[a2,b1]);b.receipt.membership_sha256=hash("wrong");
  assert.deepEqual(mapWorkerMembershipFixture(b),hold);
});
test("later current geometry cannot replace historical version even with recomputed receipt digest",()=>{
  const b=bundle(3,[a2,b1]);b.members[0].history_id="4";b.members[0].content_hash=a4.content_hash;
  assert.deepEqual(mapWorkerMembershipFixture(repin(b)),hold);
});
test("receipt order does not change mapping; zero coverage stays HOLD",()=>{
  const b=bundle(3,[a2,b1]),expected=mapWorkerMembershipFixture(b);
  b.members.reverse();b.history.reverse();b.seen.reverse();
  assert.deepEqual(mapWorkerMembershipFixture(b),expected);
  assert.deepEqual(mapWorkerMembershipFixture(bundle(3,[])),hold);
});

function pageSetup(t) {
  const path=db(t),old={A:{geometry:point(20,64),revision_label:"a1"}};
  const next={A:{geometry:point(20,64),revision_label:"a2"},B:{geometry:point(20.01,64),revision_label:"b2"},
    C:{geometry:point(20.02,64),revision_label:"c2"}};
  function commit(d,head,payloads) {
    const records=Object.entries(payloads).map(([source_id,p])=>({source_id,content_hash:fixtureViewRecordHash(p),
      source_event_at:null,source_published_at:null}));
    const {e}=envelope(d,records.length);
    return commitBaselineFixture(path,{expectedHead:head,envelope:e,records,pin:{count:records.length,records_sha256:fixtureRecordDigest(records)}});
  }
  const base=commit(1,null,old),state=commit(2,base.head,next);
  const shape={type:"radius",center:[20,64],radiusM:2000};
  const makeArea=(id,user_id)=>{const a={id,user_id,enabled:true,created_at:date(1)};return {...a,revision:fixtureViewAreaRevision(a,shape)};};
  const a=makeArea("area-a","alice"),b=makeArea("area-b","bob"),c=makeArea("area-c","alice");
  const ctx={principal:{user_id:"alice",authenticated:true},now:date(3),revision:hash("rev1"),
    policy:{baseline_head:state.head,areas:[a,b,c],rights:[{source,product,layer,customer_visibility:"approved",
      rights_evidence_ref:evidence,valid_from:date(1),valid_until:date(10)}]},
    shapes:{baseline_head:state.head,areas:[a,b,c].map(x=>({area_id:x.id,revision:x.revision,shape})),
      events:state.events.map(e=>({event_id:e.event_id,snapshot_id:e.snapshot_id,run_id:e.run_id,source_id:e.source_id,payload:next[e.source_id]}))}};
  const key=Buffer.alloc(32,7);
  const deps={baselinePath:path,resolvePrincipal:()=>ctx.principal,clock:()=>ctx.now,readPolicy:()=>ctx.policy,
    readGeometry:()=>ctx.shapes,readRevision:()=>ctx.revision,key};
  const api=createCustomerViewPageFixture(deps);
  return {ctx,api,deps,commit,state,next};
}
const q=(cursor=null,watch_area_id="area-a",limit=1)=>({watch_area_id,day:"2026-01-02",limit,cursor});
const parity=r=>{assert.equal(r.status,"ok");assert.deepEqual(r.feed,r.history);
  assert.deepEqual(r.feed.map(e=>e.event_id),r.map.features.map(f=>f.id));return r.feed.map(e=>e.event_id);};
test("keyset pages are disjoint, complete, same IDs across all three views",t=>{
  const {api}=pageSetup(t),all=api.page(q(null,"area-a",100)),a=api.page(q()),b=api.page(q(a.next_cursor)),c=api.page(q(b.next_cursor));
  assert.deepEqual([...parity(a),...parity(b),...parity(c)],parity(all));
  assert.equal(c.next_cursor,null);assert.equal(new Set(parity(all)).size,3);
  assert.deepEqual(api.page(q(a.next_cursor)),b);
});
test("signed cursor rejects modifications, foreign scope, different day or limit",t=>{
  const {api,ctx}=pageSetup(t),a=api.page(q()),cursor=a.next_cursor;
  const corrupted=cursor.slice(0,-1)+(cursor.at(-1)==="0"?"1":"0");
  assert.deepEqual(api.page(q(corrupted)),{status:"invalid_cursor"});
  assert.deepEqual(api.page(q(cursor,"area-c")),{status:"invalid_cursor"});
  assert.deepEqual(api.page(q(cursor,"area-a",2)),{status:"invalid_cursor"});
  assert.deepEqual(api.page({...q(cursor),day:"2026-01-03"}),{status:"invalid_cursor"});
  ctx.principal={user_id:"bob",authenticated:true};
  assert.deepEqual(api.page(q(cursor)),{status:"not_found"});
  assert.deepEqual(api.page(q(cursor,"area-b")),{status:"invalid_cursor"});
});
test("cursor has bounded non-sliding expiry and rejects reversed clock",t=>{
  const {api,ctx}=pageSetup(t),a=api.page(q());
  ctx.now="2026-01-03T10:00:30Z";const b=api.page(q(a.next_cursor));assert.equal(b.status,"ok");
  ctx.now="2026-01-03T10:01:00Z";assert.deepEqual(api.page(q(b.next_cursor)),{status:"stale_cursor"});
  ctx.now="2026-01-03T09:59:59Z";assert.deepEqual(api.page(q(a.next_cursor)),{status:"stale_cursor"});
});
test("version change or rights revocation invalidates continuation even with old cursor",t=>{
  const {api,ctx}=pageSetup(t),a=api.page(q());
  ctx.revision=hash("rev2");assert.deepEqual(api.page(q(a.next_cursor)),{status:"stale_cursor"});
  ctx.revision=hash("rev1");ctx.policy.rights[0].customer_visibility="revoked";
  assert.deepEqual(api.page(q(a.next_cursor)),{status:"stale_cursor"});
  assert.deepEqual(parity(api.page(q())),[]);
});
test("new baseline commit or revision changing inside read is unavailable",t=>{
  const {api,ctx,deps,commit,state,next}=pageSetup(t),a=api.page(q());
  const raced=createCustomerViewPageFixture({...deps,readGeometry:()=>{ctx.revision=hash("raced");return ctx.shapes;}});
  assert.deepEqual(raced.page(q()),{status:"unavailable"});
  commit(3,state.head,{...next,A:{geometry:point(20.03,64),revision_label:"a3"}});
  assert.deepEqual(api.page(q(a.next_cursor)),{status:"unavailable"});
});
test("cursor cannot be decoded into principal or raw server revision; other key fails verification",t=>{
  const {api,deps}=pageSetup(t),a=api.page(q());
  const body=JSON.parse(Buffer.from(a.next_cursor.split(".")[0],"base64url").toString("utf8"));
  assert.deepEqual(Object.keys(body).sort(),["v","scope","revision","after","issued","expires"].sort());
  assert.ok(!JSON.stringify(body).includes("alice"));
  assert.notEqual(body.revision,hash("rev1"));
  const other=createCustomerViewPageFixture({...deps,key:Buffer.alloc(32,8)});
  assert.deepEqual(other.page(q(a.next_cursor)),{status:"invalid_cursor"});
});
test("invalid page requests reject injection and missing auth; disabled area is not found",t=>{
  const {api,ctx}=pageSetup(t);
  for(const r of [{...q(),limit:0},{...q(),limit:101},{...q(),user_id:"bob"},{...q(),cursor:"x".repeat(1025)}])
    assert.deepEqual(api.page(r),{status:"invalid_request"});
  ctx.policy.areas[0].enabled=false;assert.deepEqual(api.page(q()),{status:"not_found"});
  ctx.principal=null;assert.deepEqual(api.page(q()),{status:"unauthenticated"});
});
