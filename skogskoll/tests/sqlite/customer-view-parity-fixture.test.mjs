import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { mapWorkerScanToSnapshotEnvelope } from "../../src/snapshot-envelope-adapter.mjs";
import { createBaselineFixture,commitBaselineFixture,readBaselineFixture,fixtureRecordDigest }
  from "../fixtures/durable-baseline-fixture.mjs";
import { createCustomerViewFixture,fixtureViewRecordHash,fixtureViewAreaRevision }
  from "../fixtures/customer-view-parity-fixture.mjs";

const source="synthetic:harvest-notifications",product="synthetic-harvest",layer="fixture";
const evidence="fixture-only:no-real-rights";
const date=d=>"2026-01-"+String(d).padStart(2,"0")+"T10:00:00Z";
const day=d=>date(d).slice(0,10);
const point=(x,y)=>({type:"Point",coordinates:[x,y]});
const rect=(x,y,X,Y)=>({type:"Polygon",coordinates:[[[x,y],[X,y],[X,Y],[x,Y],[x,y]]]});
const payload=(geometry,revision_label)=>({geometry,revision_label});
const area=(id,user_id,shape)=>{
  const a={id,user_id,enabled:true,created_at:date(1)};
  return {...a,revision:fixtureViewAreaRevision(a,shape)};
};
const request=(watch_area_id,d=2)=>({watch_area_id,day:day(d)});
const unavailable={status:"unavailable"}, no={status:"not_found"};
function commit(path,head,d,payloads) {
  const time=date(d), records=Object.entries(payloads).map(([source_id,p])=>({
    source_id,content_hash:fixtureViewRecordHash(p),source_event_at:null,source_published_at:null}));
  const n=records.length;
  const r=mapWorkerScanToSnapshotEnvelope({
    pollRun:{id:"run-"+d,source,status:"success",fetched_count:n,finished_at:time},
    scanSession:{id:"scan-"+d,source,status:"complete",source_count:n,fetched_count:n,next_offset:n,completed_at:time},
    metadata:{product,layer,endpoint:"https://fixture.invalid/never-called",query_definition:"fixture scope",
      coverage_key:"fixture-area-v1",schema_version:"1",identity_version:"fixture-v1",
      customer_visibility:"approved",rights_evidence_ref:evidence}
  });
  assert.equal(r.valid,true);
  return commitBaselineFixture(path,{expectedHead:head,envelope:r.envelope,records,
    pin:{count:n,records_sha256:fixtureRecordDigest(records)}});
}
function setup(t,{radius=false,baselineOnly=false}={}) {
  const dir=mkdtempSync(join(tmpdir(),"skog-view-parity-")); t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const path=join(dir,"baseline.sqlite"); createBaselineFixture(path);
  const old={A:payload(point(20,64),"a1"),B:payload(point(21,64),"b1")};
  const next={A:payload(point(20.01,64),"a2"),B:payload(point(21,64),"b2"),
    C:payload(radius?point(20.02,64):rect(20.02,64,20.03,64.01),"c2")};
  const later={...next,A:payload(point(21.01,64),"a3")};
  const first=commit(path,null,1,old);
  assert.deepEqual(first.events,[]);
  const second=baselineOnly?first:commit(path,first.head,2,next);
  const third=baselineOnly?first:commit(path,second.head,3,later);
  const state=readBaselineFixture(path), byDay=d=>Object.fromEntries(state.events.filter(e=>e.detected_at===date(d)).map(e=>[e.source_id,e]));
  const shapeA=radius?{type:"radius",center:[20,64],radiusM:2000}:{type:"polygon",geometry:rect(19.9,63.9,20.1,64.1)};
  const shapeB={type:"polygon",geometry:rect(20.9,63.9,21.1,64.1)};
  const shapeC={type:"polygon",geometry:rect(19.95,63.95,20.06,64.06)};
  const a=area("area-a","alice",shapeA), b=area("area-b","bob",shapeB), c=area("area-c","alice",shapeC);
  const ctx={principal:{user_id:"alice",authenticated:true},now:date(4),geometryReads:0,
    policy:{baseline_head:third.head,areas:[a,b,c],rights:[{source,product,layer,customer_visibility:"approved",
      rights_evidence_ref:evidence,valid_from:date(1),valid_until:date(10)}]},
    shapes:{baseline_head:third.head,areas:[[a,shapeA],[b,shapeB],[c,shapeC]].map(([a,shape])=>({
      area_id:a.id,revision:a.revision,shape})),events:state.events.map(e=>({event_id:e.event_id,
      snapshot_id:e.snapshot_id,run_id:e.run_id,source_id:e.source_id,
      payload:structuredClone((e.detected_at===date(2)?next:later)[e.source_id])}))}};
  const api=createCustomerViewFixture({baselinePath:path,resolvePrincipal:()=>ctx.principal,clock:()=>ctx.now,
    readPolicy:()=>ctx.policy,readGeometry:()=>{ctx.geometryReads++;return ctx.shapes;}});
  return {api,ctx,path,a,b,c,byDay,third,later};
}
function parity(r) {
  assert.equal(r.status,"ok");
  assert.deepEqual(r.feed,r.history);
  assert.deepEqual(r.feed.map(e=>e.event_id),r.map.features.map(f=>f.id));
  for(const [i,f] of r.map.features.entries()) {
    assert.deepEqual(f.properties,{event_id:r.feed[i].event_id,watch_area_id:r.feed[i].watch_area_id,
      event_type:r.feed[i].event_type});
  }
  return r.feed.map(e=>e.event_id).sort();
}

test("same authorized IDs in day feed, history, map and detail; snapshot geometry exact",t=>{
  const {api,byDay}=setup(t),e=byDay(2),r=api.view(request("area-a"));
  assert.deepEqual(parity(r),[e.A.event_id,e.C.event_id].sort());
  for(const [i,event] of r.feed.entries()) assert.deepEqual(api.detail({...request("area-a"),event_id:event.event_id}),
    {status:"ok",event,feature:r.map.features[i]});
  assert.deepEqual(r.map.features.find(f=>f.id===e.A.event_id).geometry,point(20.01,64));
  assert.deepEqual(r.map.features.find(f=>f.id===e.C.event_id).geometry,rect(20.02,64,20.03,64.01));
});
test("later geometry changes do not replace previous day's geometry or event identity",t=>{
  const {api,ctx,byDay}=setup(t),older=byDay(2).A,later=byDay(3).A;
  assert.notEqual(older.event_id,later.event_id);
  assert.deepEqual(parity(api.view(request("area-a",3))),[]);
  assert.deepEqual(api.detail({...request("area-a",3),event_id:older.event_id}),no);
  ctx.principal={user_id:"bob",authenticated:true};
  const view=api.view(request("area-b",3));
  assert.deepEqual(parity(view),[later.event_id]);
  assert.deepEqual(view.map.features[0].geometry,point(21.01,64));
  ctx.principal={user_id:"alice",authenticated:true};
  assert.deepEqual(api.detail({...request("area-a"),event_id:older.event_id}).feature.geometry,point(20.01,64));
});
test("overlap preserves IDs, but foreign areas and details never reach geometry reader",t=>{
  const {api,ctx,byDay}=setup(t);
  assert.deepEqual(parity(api.view(request("area-a"))),parity(api.view(request("area-c"))));
  const reads=ctx.geometryReads;
  assert.deepEqual(api.view(request("area-b")),no);
  assert.deepEqual(api.detail({...request("area-b"),event_id:byDay(2).B.event_id}),no);
  assert.equal(ctx.geometryReads,reads);
});
test("revoked rights hide all three projections and detail without erasing history",t=>{
  const {api,ctx,path,byDay}=setup(t),before=readBaselineFixture(path);
  ctx.policy.rights[0].customer_visibility="revoked";
  assert.deepEqual(parity(api.view(request("area-a"))),[]);
  assert.deepEqual(api.detail({...request("area-a"),event_id:byDay(2).A.event_id}),no);
  assert.deepEqual(readBaselineFixture(path),before);
});
test("radius fixture matches points with the same IDs in all views",t=>{
  const {api,byDay}=setup(t,{radius:true});
  assert.deepEqual(parity(api.view(request("area-a"))),[byDay(2).A.event_id,byDay(2).C.event_id].sort());
});
test("first baseline and days without events are honest empty projections",t=>{
  const {api}=setup(t,{baselineOnly:true});
  assert.deepEqual(parity(api.view(request("area-a",1))),[]);
  assert.deepEqual(parity(api.view(request("area-a",2))),[]);
});
test("missing, duplicated, stale snapshot/run/source, or wrong content geometry all fail closed",t=>{
  const {api,ctx}=setup(t),s=ctx.shapes;
  for(const mutate of [
    x=>x.events.pop(),x=>x.events[1]=x.events[0],x=>x.events[0].snapshot_id="wrong",
    x=>x.events[0].run_id="wrong",x=>x.events[0].source_id="wrong",
    x=>x.events[0].payload.geometry=point(22,64),x=>x.events[0].payload.revision_label="wrong",
    x=>x.events[0].payload.geometry.crs="fake",x=>x.events[0].payload.geometry.coordinates=[20,64,1]
  ]) {
    ctx.shapes=structuredClone(s); mutate(ctx.shapes);
    assert.deepEqual(api.view(request("area-a")),unavailable);
  }
});
test("area shape substitute and revision mismatch fail closed; disabled/foreign remain not found",t=>{
  const {api,ctx,a}=setup(t),s=structuredClone(ctx.shapes);
  ctx.shapes.areas[0].shape.geometry=rect(20.8,63.9,21.1,64.1);
  assert.deepEqual(api.view(request("area-a")),unavailable);
  ctx.shapes=s; a.revision="a".repeat(64);
  assert.deepEqual(api.view(request("area-a")),unavailable);
  a.enabled=false; assert.deepEqual(api.view(request("area-a")),no);
});
test("stale policy or sidecar head, including actual later SQLite commit, cannot mix revisions",t=>{
  const {api,ctx,path,third,later}=setup(t);
  const oldHead=ctx.shapes.baseline_head; ctx.shapes.baseline_head="a".repeat(64);
  assert.deepEqual(api.view(request("area-a")),unavailable);
  ctx.shapes.baseline_head=oldHead;
  commit(path,third.head,4,{...later,A:payload(point(20.04,64),"a4")});
  assert.deepEqual(api.view(request("area-a")),unavailable);
});
test("unsupported radius/polygon match is unavailable, not guessed",t=>{
  const {api,ctx,a}=setup(t),shape={type:"radius",center:[20,64],radiusM:2000};
  a.revision=fixtureViewAreaRevision(a,shape);
  ctx.shapes.areas[0]={area_id:a.id,revision:a.revision,shape};
  assert.deepEqual(api.view(request("area-a")),unavailable);
});
test("malformed rectangular shapes and ambiguous point-on-boundary fail closed",t=>{
  const {api,ctx,a}=setup(t);
  assert.throws(()=>fixtureViewRecordHash(payload({type:"Polygon",coordinates:[[[20,64],[20,65],[21,64],[20,64]]]},"bad")));
  const shape={type:"polygon",geometry:rect(20.01,63.9,20.1,64.1)};
  a.revision=fixtureViewAreaRevision(a,shape);ctx.shapes.areas[0]={area_id:a.id,revision:a.revision,shape};
  assert.deepEqual(api.view(request("area-a")),unavailable);
});
test("invalid calendar or injected scope is rejected; unauthorized access is not a map",t=>{
  const {api,ctx}=setup(t);
  for(const q of [{...request("area-a"),day:"2026-02-30"},{...request("area-a"),user_id:"bob"},
    {...request("area-a"),bbox:[0,0,180,90]}]) assert.deepEqual(api.view(q),{status:"invalid_request"});
  ctx.principal=null;assert.deepEqual(api.view(request("area-a")),{status:"unauthenticated"});
});
test("returned map contains allowlisted fields only, and mutation cannot affect later reads",t=>{
  const {api}=setup(t),q=request("area-a"),r=api.view(q),origin=structuredClone(r);
  for(const f of r.map.features) {
    assert.deepEqual(Object.keys(f).sort(),["geometry","id","properties","type"].sort());
    assert.deepEqual(Object.keys(f.properties).sort(),["event_id","watch_area_id","event_type"].sort());
  }
  r.map.features[0].geometry.coordinates=[];r.feed[0].event_type="fake";
  assert.deepEqual(api.view(q),origin);
});
test("commit during geometry retrieval is detected by final serving gate",t=>{
  const {ctx,path,third,later}=setup(t);
  const api=createCustomerViewFixture({baselinePath:path,resolvePrincipal:()=>ctx.principal,clock:()=>ctx.now,
    readPolicy:()=>ctx.policy,readGeometry:()=>{
      commit(path,third.head,4,{...later,A:payload(point(20.04,64),"a4")});
      return ctx.shapes;
    }});
  assert.deepEqual(api.view(request("area-a")),unavailable);
});


// PM-021-C test-only selection across the already verified authorized view fixture.
import { createCustomerViewSelectionFixture } from "../fixtures/pm021-customer-view-selection-fixture.mjs";
function selection(api,overrides={}){
 let revision=0;
 const model=createCustomerViewSelectionFixture({view:q=>api.view(q),detail:q=>api.detail(q),
  readRevision:()=>revision.toString(16).padStart(64,"0"),...overrides});
 return {model,bump:()=>{revision++;}};
}
function cleared(s,status){
 assert.equal(s.status,status);assert.deepEqual(s.feed,[]);assert.deepEqual(s.history,[]);
 assert.deepEqual(s.map,{type:"FeatureCollection",features:[]});
 assert.equal(s.selectedEventId,null);assert.equal(s.detail,null);
 assert.deepEqual(s.selection,{feed:null,history:null,map:null});
}
function selected(s,eventId,areaId){
 assert.equal(s.status,"ready");assert.equal(s.selectedEventId,eventId);assert.equal(s.detailStatus,"ready");
 assert.deepEqual(s.selection,{feed:eventId,history:eventId,map:eventId});
 assert.equal(s.detail.event.event_id,eventId);assert.equal(s.detail.event.watch_area_id,areaId);
 assert.equal(s.detail.feature.id,eventId);assert.equal(s.detail.feature.properties.watch_area_id,areaId);
 assert.deepEqual(s.feed,s.history);assert.deepEqual(s.feed.map(e=>e.event_id),s.map.features.map(f=>f.id));
}
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return {promise,resolve,reject};}
test("PM-021 selection from feed, map or history highlights the same authorized event and geometry",async t=>{
 const {api,byDay}=setup(t),{model}=selection(api),q=request("area-a"),e=byDay(2);
 await model.changeScope(q);assert.deepEqual(parity({...model.snapshot(),status:"ok"}),[e.A.event_id,e.C.event_id].sort());
 for(const origin of ["feed","map","history"]){
  const r=await model.selectEvent({origin,event_id:e.A.event_id});assert.equal(r.status,"applied");
  selected(r.state,e.A.event_id,"area-a");assert.deepEqual(r.state.detail.feature.geometry,point(20.01,64));
 }
 await model.selectEvent({origin:"map",event_id:e.C.event_id});selected(model.snapshot(),e.C.event_id,"area-a");
});
test("PM-021 changing day or area clears old selection, including same event in overlapping area",async t=>{
 const {api,byDay}=setup(t),{model}=selection(api),event_id=byDay(2).A.event_id;
 await model.changeScope(request("area-a"));await model.selectEvent({origin:"feed",event_id});
 await model.changeScope(request("area-c"));const s=model.snapshot();assert.equal(s.selectedEventId,null);
 assert(s.feed.every(e=>e.watch_area_id==="area-c"));await model.selectEvent({origin:"history",event_id});selected(model.snapshot(),event_id,"area-c");
 await model.changeScope(request("area-a",3));cleared(model.snapshot(),"empty");assert.equal(model.snapshot().scope.day,day(3));
});
test("PM-021 foreign area, invalid day and unknown event do not expose a detail",async t=>{
 const {api,byDay}=setup(t);let calls=0;const {model}=selection(api,{detail:q=>{calls++;return api.detail(q);}});
 await model.changeScope(request("area-a"));await model.selectEvent({origin:"map",event_id:byDay(2).B.event_id});
 assert.equal(calls,0);assert.equal(model.snapshot().selectedEventId,null);
 await model.changeScope(request("area-b"));cleared(model.snapshot(),"blocked");
 await model.changeScope({watch_area_id:"area-a",day:"2026-02-30"});cleared(model.snapshot(),"blocked");
 await model.changeScope({...request("area-a"),user_id:"bob"});cleared(model.snapshot(),"blocked");
});
test("PM-021 first baseline and authorized empty day are distinguished from unavailable",async t=>{
 const {api,ctx}=setup(t,{baselineOnly:true}),{model}=selection(api);
 await model.changeScope(request("area-a",1));cleared(model.snapshot(),"empty");
 ctx.principal=null;await model.changeScope(request("area-a",1));cleared(model.snapshot(),"blocked");
});
test("PM-021 denied detail after rights revocation clears every previously visible projection",async t=>{
 const {api,ctx,byDay}=setup(t),{model}=selection(api),event_id=byDay(2).A.event_id;
 await model.changeScope(request("area-a"));await model.selectEvent({origin:"feed",event_id});selected(model.snapshot(),event_id,"area-a");
 ctx.policy.rights[0].customer_visibility="revoked";
 await model.selectEvent({origin:"history",event_id});cleared(model.snapshot(),"blocked");
});
test("PM-021 revision change and explicit invalidation clear all panes without another selection",async t=>{
 const {api,ctx,byDay}=setup(t),{model,bump}=selection(api);
 await model.changeScope(request("area-a"));await model.selectEvent({origin:"feed",event_id:byDay(2).A.event_id});
 bump();cleared(model.snapshot(),"blocked");
 ctx.principal={user_id:"bob",authenticated:true};model.invalidate();cleared(model.snapshot(),"idle");
 await model.changeScope(request("area-b",3));await model.selectEvent({origin:"map",event_id:byDay(3).A.event_id});
 selected(model.snapshot(),byDay(3).A.event_id,"area-b");model.invalidate();cleared(model.snapshot(),"idle");
});
test("PM-021 delayed scope response cannot replace newer day/area, even on repeated scope",async t=>{
 const {api}=setup(t),hold=deferred();let calls=0;
 const {model}=selection(api,{view:q=>{const r=api.view(q);return ++calls===1?hold.promise.then(()=>r):r;}});
 const old=model.changeScope(request("area-a"));cleared(model.snapshot(),"loading");
 await model.changeScope(request("area-a",3));cleared(model.snapshot(),"empty");
 await model.changeScope(request("area-a"));assert.equal(model.snapshot().status,"ready");
 const current=model.snapshot();hold.resolve();assert.deepEqual(await old,{status:"superseded"});assert.deepEqual(model.snapshot(),current);
});
test("PM-021 delayed detail cannot replace newer event or restore a cleared session",async t=>{
 const {api,byDay}=setup(t),first=deferred(),third=deferred();let calls=0;
 const {model}=selection(api,{detail:q=>{const r=api.detail(q);calls++;return calls===1?first.promise.then(()=>r):calls===3?third.promise.then(()=>r):r;}});
 await model.changeScope(request("area-a"));const e=byDay(2);
 const a=model.selectEvent({origin:"feed",event_id:e.A.event_id});
 assert.equal(model.snapshot().selectedEventId,null);assert.equal(model.snapshot().detailStatus,"loading");
 await model.selectEvent({origin:"map",event_id:e.C.event_id});selected(model.snapshot(),e.C.event_id,"area-a");
 first.resolve();assert.deepEqual(await a,{status:"superseded"});selected(model.snapshot(),e.C.event_id,"area-a");
 const c=model.selectEvent({origin:"history",event_id:e.A.event_id});model.invalidate();
 third.resolve();assert.deepEqual(await c,{status:"superseded"});cleared(model.snapshot(),"idle");
});
test("PM-021 response mismatch or malformed parity never populates any pane",async t=>{
 const {api}=setup(t);
 for(const mutate of [r=>r.day="2026-01-03",r=>r.history.pop(),r=>r.map.features.reverse(),
  r=>{r.feed[0].watch_area_id="area-b";r.history[0].watch_area_id="area-b";},
  r=>{r.feed[1]=r.feed[0];r.history[1]=r.history[0];r.map.features[1]=r.map.features[0];},
  r=>{delete r.feed[0];delete r.history[0];},r=>r.map.features[0].properties.raw_owner="secret"]){
  const {model}=selection(api,{view:q=>{const r=api.view(q);mutate(r);return r;}});
  await model.changeScope(request("area-a"));cleared(model.snapshot(),"blocked");
 }
});
test("PM-021 mismatched detail geometry, error and revision drift fail closed",async t=>{
 const {api,byDay}=setup(t),event_id=byDay(2).A.event_id;
 for(const detail of [q=>{const r=api.detail(q);r.feature.geometry=point(22,64);return r;},()=>{throw Error("synthetic error");}]){
  const {model}=selection(api,{detail});await model.changeScope(request("area-a"));
  await model.selectEvent({origin:"map",event_id});cleared(model.snapshot(),"blocked");
 }
 const wait=deferred(),{model,bump}=selection(api,{view:q=>{const r=api.view(q);return wait.promise.then(()=>r);}});
 const p=model.changeScope(request("area-a"));bump();wait.resolve();await p;cleared(model.snapshot(),"blocked");
});
test("PM-021 returned snapshots are isolated copies and invalid selections clear highlight",async t=>{
 const {api,byDay}=setup(t),{model}=selection(api),event_id=byDay(2).A.event_id;
 await model.changeScope(request("area-a"));await model.selectEvent({origin:"feed",event_id});
 const s=model.snapshot();s.feed.length=0;s.detail.feature.geometry.coordinates=[];s.selection.feed="fake";
 selected(model.snapshot(),event_id,"area-a");
 assert.equal((await model.selectEvent({origin:"invalid",event_id})).status,"not_found");
 assert.equal(model.snapshot().selectedEventId,null);assert.equal(model.snapshot().detail,null);
});


// Offline HTML preview evidence; simulated DOM only, not browser acceptance.
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { createContext, runInContext } from "node:vm";
import { isDeepStrictEqual } from "node:util";
import { buildData, buildPreview, jsonSame, browserSelectionSource, PREVIEW } from "../fixtures/pm021-customer-view-preview-build.mjs";
const previewFile=new URL("../fixtures/"+PREVIEW,import.meta.url);
const previewHTML=()=>readFileSync(previewFile,"utf8");
const previewScript=()=>previewHTML().match(/<script>([\s\S]*?)<\/script>/)[1];
test("PM-021 offline preview deterministic bytes and exact CSP pins",()=>{
 const html=previewHTML(),src=readFileSync(new URL("../fixtures/pm021-customer-view-selection-fixture.mjs",import.meta.url),"utf8");
 assert.equal(html,buildPreview());
 assert.equal((html.match(/<script>/g)||[]).length,1);
 assert.equal((html.match(/<style>/g)||[]).length,1);
 for(const tag of ["script","style"]){
  const inner=html.match(new RegExp("<"+tag+">([\\s\\S]*?)</"+tag+">"))[1];
  assert(html.includes(tag+"-src 'sha256-"+createHash("sha256").update(inner).digest("base64")+"'"));
 }
 assert(html.includes("default-src 'none'")&&html.includes("connect-src 'none'")&&html.includes("form-action 'none'"));
 assert(!/\b(?:src|href)\s*=|https?:\/\//i.test(html));
 assert(previewScript().includes(browserSelectionSource(src)));
 assert(html.includes(createHash("sha256").update(src).digest("hex")));
});
test("PM-021 preview embeds six real synthetic fixture responses without baseline alerts",()=>{
 const data=buildData();
 assert.deepEqual(data.responses.map(r=>r.view.feed.length),[0,2,0,0,1,1]);
 assert.equal(data.responses.length,6);
 for(const r of data.responses){
  assert.deepEqual(r.view.feed,r.view.history);
  assert.deepEqual(r.view.map.features.map(f=>f.id),r.view.feed.map(e=>e.event_id));
  assert.deepEqual(r.details,r.view.feed.map((event,i)=>({status:"ok",event,feature:r.view.map.features[i]})));
 }
 assert(!JSON.stringify(data).includes("synthetic-owner"));
});
test("PM-021 JSON equality adapter matches Node deep equality for JSON contract",()=>{
 for(const a of [null,1,"1",false,[],[1,2],{a:1,b:[2]}, {b:[2],a:1},{a:1,b:[3]}, {a:null}])
 for(const b of [null,1,"1",false,[],[1,2],{a:1,b:[2]}, {b:[2],a:1},{a:1,b:[3]}, {a:null}])
  assert.equal(jsonSame(a,b),isDeepStrictEqual(a,b));
});
async function previewDom(){
 let doc;
 class El{
  constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.attrs={};this.handlers={};this.value="";this.textContent="";}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  setAttribute(k,v){this.attrs[k]=v;}
  getAttribute(k){return this.attrs[k];}
  addEventListener(k,f){this.handlers[k]=f;}
  async fire(k){assert.equal(typeof this.handlers[k],"function");await this.handlers[k]();}
  focus(){doc.activeElement=this;}
 }
 const nodes=Object.fromEntries(["area","day","availability","status","feed","map","history","detail"].map(k=>[k,new El(k)]));
 doc={getElementById:k=>nodes[k],createElement:k=>new El(k),activeElement:null};
 const ctx=createContext({document:doc});
 // JSON-only clone in the same realm: not a browser structuredClone proof.
 runInContext("globalThis.structuredClone=v=>JSON.parse(JSON.stringify(v));",ctx);
 runInContext(previewScript(),ctx,{timeout:1000});
 await runInContext("ready",ctx);
 return {nodes,buttons:k=>nodes[k].children.filter(x=>x.tag==="button")};
}
const previewOrigins=["feed","map","history"];
function previewSelected(d,id){
 for(const k of previewOrigins){
  const buttons=d.buttons(k);
  assert.deepEqual(buttons.filter(b=>b.getAttribute("aria-pressed")==="true").map(b=>b.dataset.eventId),id?[id]:[]);
 }
}
test("PM-021 exact preview script selects the same event from each pane",async()=>{
 const d=await previewDom();
 for(const k of previewOrigins)assert.equal(d.buttons(k).length,2);
 previewSelected(d,null);
 for(const [k,i] of [["map",1],["feed",0],["history",1]]){
  const b=d.buttons(k)[i],id=b.dataset.eventId;
  await b.fire("click");previewSelected(d,id);
  assert(d.nodes.detail.textContent.includes(id.slice(0,12)));
  assert(d.nodes.detail.textContent.includes("Område A"));
 }
});
test("PM-021 exact preview script clears selection across day and area scope",async()=>{
 const d=await previewDom();
 await d.buttons("feed")[0].fire("click");
 d.nodes.day.value="2026-01-01";await d.nodes.day.fire("change");
 for(const k of previewOrigins)assert.equal(d.buttons(k).length,0);
 assert(d.nodes.status.textContent.includes("inga händelser"));assert.equal(d.nodes.detail.textContent,"Ingen händelse vald.");
 d.nodes.day.value="2026-01-03";await d.nodes.day.fire("change");
 d.nodes.area.value="area-b";await d.nodes.area.fire("change");
 for(const k of previewOrigins)assert.equal(d.buttons(k).length,1);
 previewSelected(d,null);
 const id=d.buttons("history")[0].dataset.eventId;
 await d.buttons("history")[0].fire("click");previewSelected(d,id);
 assert(d.nodes.detail.textContent.includes("Område B"));
});
test("PM-021 exact preview script distinguishes unavailable from empty and recovers without stale selection",async()=>{
 const d=await previewDom();
 await d.buttons("map")[0].fire("click");
 await d.nodes.availability.fire("click");
 for(const k of previewOrigins)assert.equal(d.buttons(k).length,0);
 assert(d.nodes.status.textContent.includes("Okänt"));assert.equal(d.nodes.detail.textContent,"Ingen händelse vald.");
 await d.nodes.availability.fire("click");
 for(const k of previewOrigins)assert.equal(d.buttons(k).length,2);
 previewSelected(d,null);
 assert(d.nodes.status.textContent.includes("2 händelser"));
});

/* PM-025-B: positive observation evidence is separate from the event-list result.
 * This is a new test-only adapter; legacy view/preview bytes are unchanged. */
import { createObservedDayViewFixture } from "../fixtures/pm025-observed-day-view-fixture.mjs";
import { readBaselineObservationFixture } from "../fixtures/durable-baseline-fixture.mjs";
import { DatabaseSync } from "node:sqlite";

function observed(f,overrides={}){
 const {path,ctx}=f;
 return createObservedDayViewFixture({baselinePath:path,resolvePrincipal:()=>ctx.principal,
  clock:()=>ctx.now,readPolicy:()=>ctx.policy,readGeometry:()=>{ctx.geometryReads++;return ctx.shapes;},...overrides});
}
const observedMark=status=>({status,whole_day_verified:false});
function candidateAt(time,payloads,{partial=false,run="run-"+time,rights=evidence}={}){
 const records=Object.entries(payloads).map(([source_id,p])=>({source_id,
  content_hash:fixtureViewRecordHash(p),source_event_at:null,source_published_at:null}));
 const n=records.length,k=partial?n-1:n;
 const x=mapWorkerScanToSnapshotEnvelope({
  pollRun:{id:run,source,status:partial?"warning":"success",fetched_count:k,finished_at:time},
  scanSession:{id:"scan-"+run,source,status:partial?"running":"complete",source_count:n,
   fetched_count:k,next_offset:k,completed_at:time},
  metadata:{product,layer,endpoint:"https://fixture.invalid/never-called",query_definition:"fixture scope",
   coverage_key:"fixture-area-v1",schema_version:"1",identity_version:"fixture-v1",
   customer_visibility:"approved",rights_evidence_ref:rights}
 });
 assert.equal(x.valid,true);
 return {envelope:x.envelope,records,pin:{count:n,records_sha256:fixtureRecordDigest(records)}};
}
function syncHead(f,head){f.ctx.policy.baseline_head=head;f.ctx.shapes.baseline_head=head;}

test("PM-025-B baseline-only and missing day no longer collapse into same qualified empty response",t=>{
 const f=setup(t,{baselineOnly:true}),api=observed(f);
 assert.deepEqual(parity(f.api.view(request("area-a",1))),[]);
 assert.deepEqual(parity(f.api.view(request("area-a",2))),[]);
 const baseline=api.view(request("area-a",1));
 assert.deepEqual(parity(baseline),[]);
 assert.deepEqual(baseline.observation,observedMark("baseline_only"));
 assert.deepEqual(api.view(request("area-a",2)),unavailable);
 assert.deepEqual(api.view(request("area-a",4)),unavailable);
});
test("PM-025-B rejected partial attempt cannot certify a day or alter retained history; later unchanged complete is observed empty",t=>{
 const f=setup(t),before=readBaselineFixture(f.path),beforeProof=readBaselineObservationFixture(f.path);
 const x=candidateAt(date(4),f.later,{partial:true});
 assert.equal(x.envelope.status,"partial");
 assert.throws(()=>commitBaselineFixture(f.path,{expectedHead:f.third.head,...x}),/incomplete/);
 assert.deepEqual(readBaselineFixture(f.path),before);
 assert.deepEqual(readBaselineObservationFixture(f.path),beforeProof);
 assert.deepEqual(observed(f).view(request("area-a",4)),unavailable);
 const later=commit(f.path,f.third.head,5,f.later);
 assert.deepEqual(later.events,[]);
 syncHead(f,later.head);f.ctx.now=date(6);
 const api=observed(f),r=api.view(request("area-a",5));
 assert.deepEqual(parity(r),[]);assert.deepEqual(r.observation,observedMark("comparable_snapshot_observed"));
 assert.deepEqual(api.view(request("area-a",4)),unavailable);
 assert.deepEqual(api.view(request("area-a",6)),unavailable);
 assert.deepEqual(readBaselineFixture(f.path).events,before.events);
});
test("PM-025-B qualified feed/map/history/detail preserve exact authorized event IDs and old geometry",t=>{
 const f=setup(t),api=observed(f),q=request("area-a",2),prior=f.api.view(q),r=api.view(q);
 assert.deepEqual(r,{...prior,observation:observedMark("comparable_snapshot_observed")});
 assert.deepEqual(parity(r),parity(prior));
 for(const event of r.feed){
  const detail={...q,event_id:event.event_id};
  assert.deepEqual(api.detail(detail),{...f.api.detail(detail),observation:observedMark("comparable_snapshot_observed")});
 }
 assert.deepEqual(api.view(request("area-b",2)),no);
 assert.deepEqual(api.detail({...request("area-b",2),event_id:f.byDay(2).B.event_id}),no);
 assert.doesNotMatch(JSON.stringify(r),/rights_evidence_ref|snapshot_id|run_id|source_id|records_sha256/);
 assert.equal(r.observation.whole_day_verified,false);
});
test("PM-025-B approval revocation, expired/missing/mismatched evidence never confer observed-day status",t=>{
 const f=setup(t),api=observed(f),q=request("area-a",2),orig=structuredClone(f.ctx.policy.rights);
 const before=readBaselineFixture(f.path);
 for(const rows of [[],[{...orig[0],customer_visibility:"revoked"}],[{...orig[0],rights_evidence_ref:"fixture-only:other"}],
  [{...orig[0],valid_until:date(4)}],[{...orig[0],valid_from:date(3)}],[{...orig[0],product:"other"}],
  [...orig,...orig]]){
  f.ctx.policy.rights=rows;
  assert.deepEqual(api.view(q),unavailable);
 }
 f.ctx.policy.rights=orig;assert.equal(api.view(q).status,"ok");
 assert.deepEqual(readBaselineFixture(f.path),before);
});
test("PM-025-B owner/disabled/unauthenticated and injected request preserve prior gates before geometry access",t=>{
 const f=setup(t),api=observed(f),reads=f.ctx.geometryReads;
 assert.deepEqual(api.view({...request("area-a"),observation:"verified"}),{status:"invalid_request"});
 assert.deepEqual(api.view(request("area-b")),no);
 f.a.enabled=false;assert.deepEqual(api.view(request("area-a")),no);f.a.enabled=true;
 f.ctx.principal=null;assert.deepEqual(api.view(request("area-a")),{status:"unauthenticated"});
 assert.equal(f.ctx.geometryReads,reads);
});
test("PM-025-B future capture and pre-area capture cannot qualify a selected day",t=>{
 const f=setup(t),api=observed(f),q=request("area-a",2),s=f.ctx.shapes.areas[0].shape;
 f.ctx.now=date(1);assert.deepEqual(api.view(q),unavailable);
 f.ctx.now=date(4);f.a.created_at=date(3);f.a.revision=fixtureViewAreaRevision(f.a,s);
 f.ctx.shapes.areas[0].revision=f.a.revision;
 assert.deepEqual(api.view(q),unavailable);
});
test("PM-025-B same-day baseline and later comparable capture indicate observed comparison, not full-day coverage",t=>{
 const f=setup(t,{baselineOnly:true}),first=readBaselineFixture(f.path),stateBefore=readBaselineObservationFixture(f.path);
 const x=candidateAt("2026-01-01T11:00:00Z",{A:payload(point(20,64),"a1"),B:payload(point(21,64),"b1")});
 const second=commitBaselineFixture(f.path,{expectedHead:first.head,...x});
 assert.deepEqual(second.events,[]);syncHead(f,second.head);
 const r=observed(f).view(request("area-a",1));
 assert.deepEqual(parity(r),[]);assert.deepEqual(r.observation,observedMark("comparable_snapshot_observed"));
 const state=readBaselineObservationFixture(f.path);assert.equal(state.observations.length,2);
 assert.deepEqual(state.observations[0],stateBefore.observations[0]);
 assert.deepEqual(state.observations.map(o=>o.baseline),[true,false]);
});
test("PM-025-B all same-day receipts must have current matching rights evidence; no partial observation claim",t=>{
 const f=setup(t,{baselineOnly:true}),first=readBaselineFixture(f.path);
 const x=candidateAt("2026-01-01T11:00:00Z",{A:payload(point(20,64),"a1"),B:payload(point(21,64),"b1")},
  {rights:"fixture-only:other"});
 const second=commitBaselineFixture(f.path,{expectedHead:first.head,...x});syncHead(f,second.head);
 assert.deepEqual(second.events,[]);assert.deepEqual(observed(f).view(request("area-a",1)),unavailable);
 f.ctx.policy.rights[0].rights_evidence_ref="fixture-only:other";
 assert.deepEqual(observed(f).view(request("area-a",1)),unavailable);
});
test("PM-025-B stale head and actual commit during geometry read fail closed without old qualified projection",t=>{
 const f=setup(t),q=request("area-a",2),api=observed(f);
 assert.equal(api.view(q).status,"ok");
 const competing=observed(f,{readGeometry:()=>{
  commit(f.path,f.third.head,4,f.later);return f.ctx.shapes;
 }});
 assert.deepEqual(competing.view(q),unavailable);
 assert.deepEqual(api.view(q),unavailable);
});
test("PM-025-B corrupted immutable chain cannot yield observation evidence, independent reads return fresh copies",t=>{
 const f=setup(t),proof=readBaselineObservationFixture(f.path),copy=structuredClone(proof);
 proof.observations[0].captured_at=date(9);
 assert.deepEqual(readBaselineObservationFixture(f.path),copy);
 const db=new DatabaseSync(f.path);
 try{db.exec("DROP TRIGGER commits_no_update; UPDATE commits SET result='{}' WHERE seq=1");}
 finally{db.close();}
 assert.throws(()=>readBaselineObservationFixture(f.path),/fixture_history_mismatch/);
 assert.deepEqual(observed(f).view(request("area-a",2)),unavailable);
});
test("PM-025-B dependency frame uses the same validated policy and principal once; invalid scope does not read them",t=>{
 const f=setup(t),calls={principal:0,clock:0,policy:0};
 const api=observed(f,{resolvePrincipal:()=>{calls.principal++;return f.ctx.principal;},
  clock:()=>{calls.clock++;return f.ctx.now;},readPolicy:()=>{calls.policy++;return f.ctx.policy;}});
 assert.deepEqual(api.view({...request("area-a"),day:"2026-02-30"}),{status:"invalid_request"});
 assert.deepEqual(calls,{principal:0,clock:0,policy:0});
 assert.equal(api.view(request("area-a")).status,"ok");
 assert.deepEqual(calls,{principal:1,clock:1,policy:1});
});

test("PM-025-B complete-partial-complete replay detects only on verified capture day, with no deletion or gap reappearance alert",t=>{
 const f=setup(t,{baselineOnly:true}),initial=readBaselineFixture(f.path);
 const next={A:payload(point(20.01,64),"a2"),C:payload(point(20.02,64),"c2")};
 const partial=candidateAt(date(2),next,{partial:true});
 assert.throws(()=>commitBaselineFixture(f.path,{expectedHead:initial.head,...partial}),/incomplete/);
 assert.equal(readBaselineFixture(f.path).head,initial.head);
 const complete=commit(f.path,initial.head,3,next);syncHead(f,complete.head);
 const e=complete.events;
 assert.deepEqual(e.map(x=>[x.source_id,x.event_type]),[["A","changed"],["C","first_seen"]]);
 assert.ok(e.every(x=>x.detected_at===date(3)&&x.snapshot_captured_at===date(3)&&x.source_event_at===null));
 f.ctx.shapes.events=e.map(x=>({event_id:x.event_id,snapshot_id:x.snapshot_id,run_id:x.run_id,
  source_id:x.source_id,payload:next[x.source_id]}));
 f.ctx.now=date(5);
 const api=observed(f);
 assert.deepEqual(api.view(request("area-a",2)),unavailable);
 assert.deepEqual(parity(api.view(request("area-a",3))),e.map(x=>x.event_id).sort());
 const reappearance=commit(f.path,complete.head,4,{...next,B:payload(point(21,64),"b-reappeared")});
 assert.equal(reappearance.suppressed,1);assert.deepEqual(reappearance.events,[]);
 syncHead(f,reappearance.head);
 const result=api.view(request("area-a",4));
 assert.deepEqual(parity(result),[]);assert.deepEqual(result.observation,observedMark("comparable_snapshot_observed"));
 assert.deepEqual(readBaselineFixture(f.path).events,e);
 assert.deepEqual(parity(api.view(request("area-a",3))),e.map(x=>x.event_id).sort());
});


// PM-025-B isolated observation preview: new fixture only, no browser/production authority.
import { createObservedPreviewSelection } from "../fixtures/pm025-observed-preview-selection.mjs";
import { buildObservedData, buildObservedPreview, PREVIEW as OBSERVED_PREVIEW } from "../fixtures/pm025-observed-day-preview-build.mjs";
const observedHTML=()=>readFileSync(new URL("../fixtures/"+OBSERVED_PREVIEW,import.meta.url),"utf8");
const observedScript=()=>observedHTML().match(/<script>([\s\S]*?)<\/script>/)[1];
const observedScope=n=>({watch_area_id:"area-a",day:"2026-01-0"+n});
function observedCoordinator(overrides={}){
 const data=buildObservedData();let rev=0;
 const lookup=q=>data.responses.find(r=>r.q.watch_area_id===q.watch_area_id&&r.q.day===q.day);
 const view=q=>structuredClone(lookup(q)?.view??{status:"unavailable"});
 const detail=q=>structuredClone(lookup(q)?.details.find(d=>d.event.event_id===q.event_id)??{status:"unavailable"});
 const model=createObservedPreviewSelection({makeSelection:createCustomerViewSelectionFixture,view,detail,
  readRevision:()=>rev.toString(16).padStart(64,"0"),...overrides});
 return {model,view,detail,bump:()=>rev++};
}
test("PM-025 preview ten actual synthetic scope responses distinguish baseline partial comparison and missing",()=>{
 const data=buildObservedData();
 assert.equal(data.responses.length,10);
 for(const [i,r] of data.responses.entries()){
  const day=i%5;
  if(day===1||day===4){assert.deepEqual(r.view,{status:"unavailable"});assert.deepEqual(r.details,[]);continue;}
  assert.equal(r.view.status,"ok");
  assert.deepEqual(r.view.observation,observedMark(day===0?"baseline_only":"comparable_snapshot_observed"));
  assert.equal(r.view.feed.length,day===2?(i<5?2:1):0);
  assert.deepEqual(r.view.feed,r.view.history);
  assert.deepEqual(r.view.map.features.map(f=>f.id),r.view.feed.map(e=>e.event_id));
  assert.deepEqual(r.details,r.view.feed.map((event,j)=>({status:"ok",event,feature:r.view.map.features[j],observation:r.view.observation})));
 }
 assert.doesNotMatch(JSON.stringify(data),/synthetic-owner|rights_evidence_ref|snapshot_id|run_id|source_id|records_sha256/);
});
test("PM-025 preview deterministic separate HTML, same old style and exact script/style pins",()=>{
 const html=observedHTML();assert.equal(html,buildObservedPreview());assert.equal(previewHTML(),buildPreview());
 assert.equal(html.match(/<style>([\s\S]*?)<\/style>/)[1],previewHTML().match(/<style>([\s\S]*?)<\/style>/)[1]);
 for(const tag of ["script","style"]){
  const inner=html.match(new RegExp("<"+tag+">([\\s\\S]*?)</"+tag+">"))[1];
  assert(html.includes(tag+"-src 'sha256-"+createHash("sha256").update(inner).digest("base64")+"'"));
 }
 assert(html.includes("default-src 'none'")&&html.includes("connect-src 'none'")&&html.includes("form-action 'none'"));
 assert(!/\b(?:src|href)\s*=|https?:\/\//i.test(html));
 const src=readFileSync(new URL("../fixtures/pm025-observed-preview-selection.mjs",import.meta.url),"utf8");
 assert(observedScript().includes(src.replace("export function createObservedPreviewSelection(","function createObservedPreviewSelection(")));
});
test("PM-025 preview coordinator separates observed empty baseline unavailable and synchronized selection",async()=>{
 const {model}=observedCoordinator();
 await model.changeScope(observedScope(1));cleared(model.snapshot(),"empty");assert.deepEqual(model.snapshot().observation,observedMark("baseline_only"));
 await model.changeScope(observedScope(2));cleared(model.snapshot(),"blocked");assert.equal(model.snapshot().observation,null);
 await model.changeScope(observedScope(3));let s=model.snapshot();assert.equal(s.status,"ready");assert.deepEqual(s.observation,observedMark("comparable_snapshot_observed"));
 for(const origin of ["feed","map","history"]){const id=s.feed[0].event_id;await model.selectEvent({origin,event_id:id});selected(model.snapshot(),id,"area-a");}
 await model.changeScope(observedScope(4));cleared(model.snapshot(),"empty");assert.deepEqual(model.snapshot().observation,observedMark("comparable_snapshot_observed"));
 await model.changeScope(observedScope(5));cleared(model.snapshot(),"blocked");assert.equal(model.snapshot().observation,null);
});
test("PM-025 preview coordinator rejects missing malformed full-day and baseline-with-events markers",async()=>{
 const normal=observedCoordinator();
 for(const mutate of [r=>delete r.observation,r=>r.observation.whole_day_verified=true,r=>r.observation.extra=1,
  r=>r.observation.status="baseline_only",r=>r.observation.status="unexpected"]){
  const {model}=observedCoordinator({view:q=>{const r=normal.view(q);mutate(r);return r;}});
  await model.changeScope(observedScope(3));cleared(model.snapshot(),"blocked");assert.equal(model.snapshot().observation,null);
 }
});
test("PM-025 preview coordinator rejects mismatched detail markers and revision drift",async()=>{
 const normal=observedCoordinator();
 for(const mutate of [r=>r.observation.status="baseline_only",r=>r.observation.whole_day_verified=true,r=>delete r.observation]){
  const {model}=observedCoordinator({detail:q=>{const r=normal.detail(q);mutate(r);return r;}});
  await model.changeScope(observedScope(3));await model.selectEvent({origin:"map",event_id:model.snapshot().feed[0].event_id});
  cleared(model.snapshot(),"blocked");assert.equal(model.snapshot().observation,null);
 }
 await normal.model.changeScope(observedScope(3));normal.bump();cleared(normal.model.snapshot(),"blocked");assert.equal(normal.model.snapshot().observation,null);
});
test("PM-025 preview coordinator discards delayed view of same scope and delayed detail after invalidation",async()=>{
 const normal=observedCoordinator(),viewHold=deferred(),detailHold=deferred();let calls=0;
 const {model}=observedCoordinator({view:q=>{const r=normal.view(q);return ++calls===1?viewHold.promise.then(()=>r):r;},
  detail:q=>{const r=normal.detail(q);return detailHold.promise.then(()=>r);}});
 const pending=model.changeScope(observedScope(3));assert.equal(model.snapshot().observation,null);
 await model.changeScope(observedScope(4));await model.changeScope(observedScope(3));
 const current=model.snapshot();viewHold.resolve();assert.deepEqual(await pending,{status:"superseded"});assert.deepEqual(model.snapshot(),current);
 const detail=model.selectEvent({origin:"map",event_id:current.feed[0].event_id});model.invalidate();
 detailHold.resolve();assert.deepEqual(await detail,{status:"superseded"});cleared(model.snapshot(),"idle");assert.equal(model.snapshot().observation,null);
});
async function observedDom(){
 let doc;
 class El{
  constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.attrs={};this.handlers={};this.value="";this.textContent="";}
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  setAttribute(k,v){this.attrs[k]=v;}
  getAttribute(k){return this.attrs[k];}
  addEventListener(k,f){this.handlers[k]=f;}
  async fire(k){assert.equal(typeof this.handlers[k],"function");await this.handlers[k]();}
  focus(){doc.activeElement=this;}
 }
 const nodes=Object.fromEntries(["area","day","availability","status","coverage","feed","map","history","detail"].map(k=>[k,new El(k)]));
 doc={getElementById:k=>nodes[k],createElement:k=>new El(k),activeElement:null};
 const ctx=createContext({document:doc});
 // JSON-only clone in the same realm: not a browser structuredClone proof.
 runInContext("globalThis.structuredClone=v=>JSON.parse(JSON.stringify(v));",ctx);
 runInContext(observedScript(),ctx,{timeout:1000});
 await runInContext("ready",ctx);
 return {nodes,buttons:k=>nodes[k].children.filter(x=>x.tag==="button")};
}
test("PM-025 preview exact inline script labels all five days and always denies full-day proof",async()=>{
 const d=await observedDom();
 const check=(count,word)=>{
  for(const k of previewOrigins)assert.equal(d.buttons(k).length,count);
  assert(d.nodes.status.textContent.includes(word),d.nodes.status.textContent);
  assert.equal(d.nodes.coverage.textContent,"Hela dygnets täckning är inte verifierad.");
 };
 check(2,"2 registrerade testhändelser");
 for(const origin of previewOrigins){const b=d.buttons(origin)[0];await b.fire("click");previewSelected(d,b.dataset.eventId);}
 for(const [n,count,word] of [[1,0,"Första baslinjen"],[2,0,"Okänt"],[3,2,"2 registrerade"],[4,0,"inga registrerade"],[5,0,"Okänt"]]){
  d.nodes.day.value=observedScope(n).day;await d.nodes.day.fire("change");check(count,word);
  previewSelected(d,null);assert.equal(d.nodes.detail.textContent,"Ingen händelse vald.");
 }
 d.nodes.day.value=observedScope(3).day;await d.nodes.day.fire("change");
 d.nodes.area.value="area-b";await d.nodes.area.fire("change");check(1,"1 registrerad");
 await d.buttons("history")[0].fire("click");await d.nodes.availability.fire("click");check(0,"Okänt");
 await d.nodes.availability.fire("click");check(1,"1 registrerad");previewSelected(d,null);
});
