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

// HTTP-shaped synthetic path: genuine Ed25519 signatures, never real Supabase JWTs.
import { generateKeyPairSync,sign } from "node:crypto";
import { createCustomerFeedHttpFixture } from "../fixtures/customer-feed-http-fixture.mjs";
const fixtureOrigin="https://customer.fixture.invalid";
const startSeconds=Date.parse(date(3))/1000;
const b64Json=v=>Buffer.from(JSON.stringify(v)).toString("base64url");
function httpSetup(t) {
  const {ctx,deps}=pageSetup(t),{publicKey,privateKey}=generateKeyPairSync("ed25519");
  const sessions=new Set(["alice:session-a","bob:session-b"]);
  const token=(sub="alice",sid="session-a",overrides={},meta={alg:"EdDSA",typ:"JWT"},key=privateKey)=>{
    const payload={iss:"https://auth.fixture.invalid",aud:"skogssikt-fixture",sub,sid,
      iat:startSeconds,exp:startSeconds+120,...overrides};
    const msg=b64Json(meta)+"."+b64Json(payload);
    return msg+"."+sign(null,Buffer.from(msg),key).toString("base64url");
  };
  const httpDeps={...deps,publicKey,sessionActive:(sub,sid)=>sessions.has(sub+":"+sid)};
  const http=createCustomerFeedHttpFixture(httpDeps);
  const url=(area="area-a",cursor=null,day="2026-01-02",limit=1)=>fixtureOrigin+"/v1/feed?"+
    new URLSearchParams({watch_area_id:area,day,limit:String(limit),...(cursor===null?{}:{cursor})});
  const get=(urlValue=url(),jwt=token(),options={})=>new Request(urlValue,{headers:jwt===null?{}:{authorization:"Bearer "+jwt},...options});
  const read=async(req,expected,handler=http)=>{
    const out=handler.handle(req);
    assert.equal(out.status,expected);
    assert.equal(out.headers.get("cache-control"),"private, no-store");
    assert.equal(out.headers.get("vary"),"Authorization");
    assert.equal(out.headers.get("x-content-type-options"),"nosniff");
    assert.equal(out.headers.get("content-type"),"application/json; charset=utf-8");
    if(expected===401) assert.equal(out.headers.get("www-authenticate"),"Bearer");
    const result=await out.json();
    if(expected!==200) assert.deepEqual(Object.keys(result),["status"]);
    return result;
  };
  return {ctx,deps,httpDeps,http,token,sessions,url,get,read};
}
test("HTTP fixture authenticates two signed sessions and reuses actual owner/page gates",async t=>{
  const {token,url,get,read}=httpSetup(t);
  const a=await read(get(url()),200);parity(a);
  const b=await read(get(url("area-b"),token("bob","session-b")),200);
  assert.equal(b.feed[0].watch_area_id,"area-b");
  assert.deepEqual(await read(get(url("area-a"),token("bob","session-b")),404),{status:"not_found"});
  assert.deepEqual(await read(get(url("missing")),404),{status:"not_found"});
  assert.deepEqual(await read(get(url("area-b")),404),{status:"not_found"});
  const next=await read(get(url("area-a",a.next_cursor)),200);parity(next);
  assert.notEqual(a.feed[0].event_id,next.feed[0].event_id);
  assert.deepEqual(await read(get(url("area-b",a.next_cursor),token("bob","session-b")),400),{status:"invalid_cursor"});
});
test("HTTP fixture rejects anonymous, forged, wrong-key, malformed and non-fixture claims",async t=>{
  const {token,url,get,read}=httpSetup(t);
  const orig=token(),parts=orig.split(".");
  const forged=parts[0]+"."+b64Json({...JSON.parse(Buffer.from(parts[1],"base64url")),sub:"bob"})+"."+parts[2];
  const wrongKey=generateKeyPairSync("ed25519").privateKey;
  for(const jwt of [null,"",forged,token("alice","session-a",{},undefined,wrongKey),
    token("alice","session-a",{iss:"https://real.invalid"}),token("alice","session-a",{aud:"other"}),
    token("alice","session-a",{role:"service_role"}),token("alice","session-a",{exp:startSeconds+301}),
    token("alice","session-a",{iat:startSeconds+1}),token("alice","session-a",{iat:startSeconds-121,exp:startSeconds}),
    token("alice","session-b"),token("alice","session-a",{}, {alg:"none",typ:"JWT"}),
    token("alice","session-a",{}, {alg:"EdDSA",typ:"JWT",kid:"untrusted"}),orig+".extra","x".repeat(2200)])
    assert.deepEqual(await read(get(url(),jwt),401),{status:"unauthenticated"});
});
test("HTTP fixture denies caller identity, duplicate parameters, foreign origins, writes and internal routes",async t=>{
  const {url,get,read,token}=httpSetup(t);
  for(const u of [url()+"&user_id=bob",url()+"&watch_area_id=area-b",url()+"&limit=2",
    url()+"&cursor=",url("area-a",null,"2026-01-02","01"),url("area-a",null,"2026-01-02",0),
    url().replace("customer.fixture.invalid","other.invalid"),fixtureOrigin+"/rest/v1/source_observations",
    url()+"#hidden",url("area-a",null,"2026-02-31")])
    assert.deepEqual(await read(get(u),400),{status:"invalid_request"});
  for(const options of [{method:"POST"},{headers:{authorization:"Bearer "+token(),cookie:"session=forged"}},
    {headers:{authorization:"Bearer "+token(),"x-user-id":"bob"}},
    {headers:{authorization:"Bearer "+token(),apikey:"fake"}}])
    assert.deepEqual(await read(get(url(),token(),options),400),{status:"invalid_request"});
});
test("HTTP detail independently rechecks authenticated owner, day and rights",async t=>{
  const {ctx,token,url,get,read}=httpSetup(t);
  const a=await read(get(url()),200),event=a.feed[0];
  const detail=(area,day="2026-01-02",id=event.event_id)=>fixtureOrigin+"/v1/feed/events/"+id+"?"+
    new URLSearchParams({watch_area_id:area,day});
  const one=await read(get(detail("area-a")),200);
  assert.deepEqual(one.event,event);assert.deepEqual(one.feature,a.map.features[0]);
  assert.deepEqual(await read(get(detail("area-a"),token("bob","session-b")),404),{status:"not_found"});
  assert.deepEqual(await read(get(detail("area-a","2026-01-03")),404),{status:"not_found"});
  assert.deepEqual(await read(get(detail("area-a","2026-01-02","0".repeat(64))),404),{status:"not_found"});
  ctx.policy.rights[0].customer_visibility="revoked";
  assert.deepEqual(await read(get(detail("area-a")),404),{status:"not_found"});
  assert.deepEqual(parity(await read(get(url()),200)),[]);
  assert.deepEqual(await read(get(url("area-a",a.next_cursor)),409),{status:"stale_cursor"});
});
test("HTTP session logout, expiry and read-time revocation discard data with no cached fallback",async t=>{
  const {ctx,deps,httpDeps,token,sessions,url,get,read}=httpSetup(t);
  const a=await read(get(url()),200);
  sessions.delete("alice:session-a");
  assert.deepEqual(await read(get(url("area-a",a.next_cursor)),401),{status:"unauthenticated"});
  assert.equal((await read(get(url("area-b"),token("bob","session-b")),200)).status,"ok");
  sessions.add("alice:session-a");
  ctx.now="2026-01-03T10:02:00Z";
  assert.deepEqual(await read(get(url()),401),{status:"unauthenticated"});
  ctx.now=date(3);
  const during=createCustomerFeedHttpFixture({...httpDeps,readGeometry:()=>{sessions.delete("alice:session-a");return deps.readGeometry();}});
  assert.deepEqual(await read(get(url()),401,during),{status:"unauthenticated"});
  sessions.add("alice:session-a");
  const expires=createCustomerFeedHttpFixture({...httpDeps,readGeometry:()=>{ctx.now="2026-01-03T10:02:00Z";return deps.readGeometry();}});
  assert.deepEqual(await read(get(url()),401,expires),{status:"unauthenticated"});
});
test("HTTP dependency failure and revision change during list and detail are unavailable, never empty success",async t=>{
  const {ctx,deps,httpDeps,url,get,read}=httpSetup(t);
  const first=await read(get(url()),200);
  const detail=fixtureOrigin+"/v1/feed/events/"+first.feed[0].event_id+"?watch_area_id=area-a&day=2026-01-02";
  for(const u of [url(),detail]) {
    const broken=createCustomerFeedHttpFixture({...httpDeps,readGeometry:()=>{throw Error("internal-secret");}});
    assert.deepEqual(await read(get(u),503,broken),{status:"unavailable"});
    ctx.revision=hash("rev1");
    const raced=createCustomerFeedHttpFixture({...httpDeps,readGeometry:()=>{ctx.revision=hash("race");return deps.readGeometry();}});
    assert.deepEqual(await read(get(u),503,raced),{status:"unavailable"});
  }
  const unknown=createCustomerFeedHttpFixture({...httpDeps,sessionActive:()=>null});
  assert.deepEqual(await read(get(url()),503,unknown),{status:"unavailable"});
});
test("HTTP rejects invalid session before calling policy or geometry and does not expose internals",async t=>{
  const {httpDeps,url,get,read}=httpSetup(t);let calls=0;
  const h=createCustomerFeedHttpFixture({...httpDeps,readPolicy:()=>{calls++;throw Error("unexpected lookup");}});
  assert.deepEqual(await read(get(url(),null),401,h),{status:"unauthenticated"});
  assert.equal(calls,0);
  const result=await read(get(url()),200);
  const serialized=JSON.stringify(result);
  for(const s of ["session-a","rights_evidence_ref","content_hash","baseline_head","history_id","alice"]) assert.ok(!serialized.includes(s),s);
});

import { createReleaseClient } from "../browser/customer-journey/release-client.mjs";
const clientQuery={watch_area_id:"area-a",day:"2026-01-02",limit:1};
test("release client collects signed pages atomically and detail matches all projections",async t=>{
  const {http,token}=httpSetup(t);
  let calls=0;
  const c=createReleaseClient({transport:r=>{calls++;return http.handle(r);}});
  c.session(token());
  const state=await c.open(clientQuery);
  assert.equal(state.status,"ok");assert.equal(calls,3);
  assert.equal(new Set(parity(state)).size,3);
  const selected=await c.detail(state.feed[1].event_id);
  assert.deepEqual(selected.detail,{event:state.feed[1],feature:state.map.features[1]});
  selected.feed.length=0;assert.equal(c.snapshot().feed.length,3);
  const empty=await c.open({...clientQuery,day:"2026-01-03"});
  assert.equal(empty.status,"ok");assert.deepEqual(empty.feed,[]);
});
test("release client refuses foreign scope and never restores old state after logout",async t=>{
  const {http,token}=httpSetup(t);let resume;
  const c=createReleaseClient({transport:r=>new Promise(resolve=>{resume=()=>resolve(http.handle(r));})});
  c.session(token());const old=c.open(clientQuery);
  assert.deepEqual(c.snapshot(),{status:"loading"});
  c.logout();resume();assert.deepEqual(await old,{status:"superseded"});
  assert.deepEqual(c.snapshot(),{status:"signed_out"});
  const b=createReleaseClient({transport:r=>http.handle(r)});
  b.session(token("bob","session-b"));
  assert.deepEqual(await b.open(clientQuery),{status:"not_found"});
  assert.equal((await b.open({...clientQuery,watch_area_id:"area-b"})).status,"ok");
  b.session(token());assert.deepEqual(b.snapshot(),{status:"idle"});
});
test("release client discards whole sequence on stale revision and session revocation",async t=>{
  const {http,token,ctx,sessions}=httpSetup(t);
  let calls=0;
  const c=createReleaseClient({transport:r=>{if(++calls===2)ctx.revision=hash("new");return http.handle(r);}});
  c.session(token());assert.deepEqual(await c.open(clientQuery),{status:"stale_cursor"});
  const other=createReleaseClient({transport:r=>http.handle(r)});
  other.session(token());const a=await other.open(clientQuery);assert.equal(a.status,"ok");
  sessions.delete("alice:session-a");
  assert.deepEqual(await other.detail(a.feed[0].event_id),{status:"unauthenticated"});
});
test("release client rejects corrupt parity, repeat cursor, wrong detail and cacheable output",async t=>{
  const {http,token}=httpSetup(t);
  const mutate=(r,b,headers=r.headers)=>new Response(JSON.stringify(b),{status:r.status,headers});
  for(const kind of ["parity","cursor","cache","detail"]){
    let cursor=null;
    const c=createReleaseClient({transport:async req=>{
      const r=http.handle(req),b=await r.json();
      if(kind==="parity")b.history=[];
      if(kind==="cursor"){if(cursor===null)cursor=b.next_cursor;else b.next_cursor=cursor;}
      if(kind==="detail" && req.url.includes("/events/"))b.feature.geometry.coordinates=[21,65];
      return mutate(r,b,kind==="cache"?{"content-type":"application/json; charset=utf-8"}:r.headers);
    }});
    c.session(token());const a=await c.open(clientQuery);
    if(kind==="detail"){assert.equal(a.status,"ok");assert.deepEqual(await c.detail(a.feed[0].event_id),{status:"unavailable"});}
    else assert.deepEqual(a,{status:"unavailable"});
  }
});
test("release client new selection wins over delayed older response and no implicit network",async t=>{
  const {http,token}=httpSetup(t);let release,first=true;
  const c=createReleaseClient({transport:r=>{
    if(first){first=false;return new Promise(resolve=>{release=()=>resolve(http.handle(r));});}
    return http.handle(r);
  }});
  c.session(token());const pending=c.open(clientQuery);
  const newer=await c.open({...clientQuery,day:"2026-01-03"});
  assert.equal(newer.status,"ok");assert.equal(newer.day,"2026-01-03");
  release();assert.deepEqual(await pending,{status:"superseded"});assert.deepEqual(c.snapshot(),newer);
  assert.deepEqual(await c.detail("0".repeat(64)),{status:"not_found"});
});

test("SEC-C2 list and detail deny missing, expired or unverified sessions before data callbacks",async t=>{
  const {httpDeps,token,url,get,read}=httpSetup(t);
  const a=await read(get(url()),200);
  const detail=fixtureOrigin+"/v1/feed/events/"+a.feed[0].event_id+"?watch_area_id=area-a&day=2026-01-02";
  for(const u of [url(),detail]){
    for(const mode of ["missing","expired","inactive","unknown","throws","nonboolean"]){
      const calls={session:0,revision:0,policy:0,geometry:0};
      const jwt=mode==="missing"?null:mode==="expired"?
        token("alice","session-a",{iat:startSeconds-121,exp:startSeconds}):token();
      const h=createCustomerFeedHttpFixture({...httpDeps,
        sessionActive:()=>{calls.session++;if(mode==="throws")throw Error("synthetic backend failure");
          return mode==="inactive"?false:mode==="nonboolean"?1:null;},
        readRevision:()=>{calls.revision++;return httpDeps.readRevision();},
        readPolicy:(...args)=>{calls.policy++;return httpDeps.readPolicy(...args);},
        readGeometry:(...args)=>{calls.geometry++;return httpDeps.readGeometry(...args);}
      });
      const denied=["missing","expired","inactive"].includes(mode);
      assert.deepEqual(await read(get(u,jwt),denied?401:503,h),
        {status:denied?"unauthenticated":"unavailable"},mode);
      assert.deepEqual(calls,{session:["missing","expired"].includes(mode)?0:1,revision:0,policy:0,geometry:0},mode);
    }
  }
  assert.equal((await read(get(url("area-b"),token("bob","session-b")),200)).feed[0].watch_area_id,"area-b");
});

test("SEC-C2 list and detail discard results when session becomes unverified during geometry read",async t=>{
  const {ctx,httpDeps,token,url,get,read}=httpSetup(t);
  const a=await read(get(url()),200);
  const detail=fixtureOrigin+"/v1/feed/events/"+a.feed[0].event_id+"?watch_area_id=area-a&day=2026-01-02";
  for(const u of [url(),detail]){
    for(const mode of ["expires","revoked","unknown","throws"]){
      ctx.now=date(3);
      let reads=0;
      const h=createCustomerFeedHttpFixture({...httpDeps,
        readGeometry:(...args)=>{
          const geometry=httpDeps.readGeometry(...args);
          reads++;
          if(mode==="expires" && reads===1)ctx.now="2026-01-03T10:02:00Z";
          return geometry;
        },
        sessionActive:(sub,sid)=>{
          if(reads>0 && sub==="alice"){
            if(mode==="revoked")return false;
            if(mode==="unknown")return null;
            if(mode==="throws")throw Error("synthetic backend failure");
          }
          return httpDeps.sessionActive(sub,sid);
        }
      });
      const denied=["expires","revoked"].includes(mode);
      assert.deepEqual(await read(get(u),denied?401:503,h),
        {status:denied?"unauthenticated":"unavailable"},mode);
      assert.ok(reads>0,mode+" must reach geometry");
      ctx.now=date(3);
      assert.equal((await read(get(url("area-b"),token("bob","session-b")),200,h)).feed[0].watch_area_id,"area-b");
    }
  }
  assert.deepEqual(await read(get(url()),200),a);
});

test("SEC-C2 already-authorized list and detail responses cannot restore prior account state",async t=>{
  const {http,token}=httpSetup(t);
  for(const kind of ["list","detail"]){
    for(const transition of ["switch","logout"]){
      let capture=false,release,calls=0;
      const c=createReleaseClient({transport:req=>{
        calls++;
        const response=http.handle(req);
        if(capture){
          capture=false;
          assert.equal(response.status,200);
          return new Promise(resolve=>{release=()=>resolve(response);});
        }
        return response;
      }});
      c.session(token());
      let event;
      if(kind==="detail"){
        const a=await c.open(clientQuery);
        assert.equal(a.status,"ok");
        event=a.feed[0].event_id;
      }
      capture=true;
      const pending=kind==="detail"?c.detail(event):c.open(clientQuery);
      assert.equal(typeof release,"function");
      assert.deepEqual(c.snapshot(),{status:"loading"});
      if(transition==="switch"){
        c.session(token("bob","session-b"));
        const b=await c.open({...clientQuery,watch_area_id:"area-b"});
        assert.equal(b.status,"ok");
        assert.ok(b.feed.length>0);
        assert.ok(b.feed.every(e=>e.watch_area_id==="area-b"));
      }else{
        c.logout();
        assert.deepEqual(c.snapshot(),{status:"signed_out"});
      }
      const expected=c.snapshot(),before=calls;
      release();
      assert.deepEqual(await pending,{status:"superseded"},kind+"/"+transition);
      assert.deepEqual(c.snapshot(),expected,kind+"/"+transition);
      assert.equal(calls,before,"no continuation with old credentials");
    }
  }
});

test("SEC-C2 pagination accepts exactly twenty complete pages and discards an over-bound sequence",async t=>{
  const {token,url,get,read}=httpSetup(t);
  const template=await read(get(url()),200);
  for(const complete of [true,false]){
    let calls=0;
    const c=createReleaseClient({transport:req=>{
      calls++;
      assert.equal(new URL(req.url).searchParams.get("cursor"),calls===1?null:"cursor-"+(calls-1));
      const b=structuredClone(template),event=hash("synthetic-page-"+calls);
      b.feed[0].event_id=event;
      b.history=structuredClone(b.feed);
      b.map.features[0].id=event;
      b.map.features[0].properties.event_id=event;
      b.next_cursor=complete && calls===20?null:"cursor-"+calls;
      return new Response(JSON.stringify(b),{status:200,headers:{
        "cache-control":"private, no-store","vary":"Authorization","content-type":"application/json; charset=utf-8"
      }});
    }});
    c.session(token());
    const state=await c.open(clientQuery);
    assert.equal(calls,20);
    if(complete){
      assert.equal(state.status,"ok");
      assert.equal(state.feed.length,20);
      assert.equal(new Set(parity(state)).size,20);
    }else{
      assert.deepEqual(state,{status:"unavailable"});
      assert.deepEqual(c.snapshot(),{status:"unavailable"});
    }
  }
});
