import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { adaptDiaryView,adaptNeutralFixture } from "../src/synthetic-consumer-bridge-rehearsal.mjs";
import { createSyntheticPreviewHost } from "../src/synthetic-preview-host-rehearsal.mjs";

const vectors=JSON.parse(readFileSync(new URL("../../tests/fixtures/synthetic-diary-consumer-bridge-v1.json",import.meta.url),"utf8")).vectors;
const view=name=>vectors.find(x=>x.name===name);
function context(name) {const x=view(name);return adaptDiaryView(x.view,x.view_pin,x.view,x.view_pin,x.aliases,x.alias_pin,x.scope)}
const good=context("recent"), bound=context("bound-map"), stale=context("stale-map"), bad=context("incomplete");
const canonical=x=>Array.isArray(x)?"["+x.map(canonical).join(",")+"]":
  x!==null&&typeof x==="object"?"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}":JSON.stringify(x);
function neutral() {
  const x={schema:"synthetic-neutral-bridge-v1",scope:"synthetic-neutralscope",asOf:2,attemptTick:2,
    pollRun:{id:"synthetic-run",source:"synthetic-neutral",status:"success",fetched_count:0,finished_at:"2000-01-01T00:00:00.000Z"},
    scanSession:{id:"synthetic-scan",source:"synthetic-neutral",status:"complete",source_count:0,fetched_count:0,next_offset:0,completed_at:"2000-01-01T00:00:00.000Z"},
    metadata:{product:"synthetic-product",endpoint:"https://synthetic.invalid/fixture",layer:"synthetic-layer",query_definition:"synthetic-query",
      coverage_key:"synthetic-neutralscope",schema_version:"synthetic-v1",identity_version:"synthetic-v1"}};
  const raw=canonical(x),pin=createHash("sha256").update(raw,"ascii").digest("hex");
  return adaptNeutralFixture(raw,pin,raw,pin);
}
function rig(raw=good, surfaces=new Map()) {
  const {source,scope}=JSON.parse(raw),id=source+":"+scope;
  const state={hidden:false,staged:null,display:"legacy",calls:[],faults:new Set()};
  surfaces.set(id,state);
  const event=k=>{state.calls.push(k);if(state.faults.has(k))throw Error(k)};
  const port={
    hide(){event("hide");state.hidden=true;return true},
    clear(){event("clear");state.staged=state.display=null;return true},
    stage(x){event("stage");state.staged=x;return true},
    commit(){event("commit");state.display=state.staged;state.staged=null;return true},
    reveal(){event("reveal");state.hidden=false;return true}
  };
  const host=createSyntheticPreviewHost({source,scope,port});
  return {host,state,port,surfaces,id};
}
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}}
const flush=()=>new Promise(resolve=>setImmediate(resolve));
function denied(h) {
  const s=h.snapshot();assert.equal(s.diagnostic,null);
  assert.ok(Object.values(s.authority).every(x=>x===false));
  assert.equal(s.status.role,"status");assert.equal(s.status.ariaLive,"polite");
  assert.equal(s.status.ariaAtomic,true);assert.ok(s.status.text);
}
async function load(h,raw=good) {assert.ok(h.setCurrent(raw));assert.ok(await h.load(async()=>raw));return h.snapshot()}
test("initial hide, detached prepare, atomic diagnostic reveal, accessible minimized projection",async()=>{
  const {host:h,state}=rig();assert.equal(state.hidden,true);denied(h);
  assert.ok(h.setCurrent(good));
  const req=deferred(), prep=deferred();let signal,prepSignal;
  const flight=h.load(args=>{assert.deepEqual(Object.keys(args),["signal"]);signal=args.signal;return req.promise},
    args=>{assert.deepEqual(Object.keys(args),["signal"]);prepSignal=args.signal;return prep.promise});
  assert.equal(h.snapshot().phase,"LOADING");assert.equal(state.hidden,true);
  req.resolve(good);await flush();
  assert.equal(h.snapshot().phase,"PREPARING");assert.equal(state.hidden,true);
  assert.equal(state.display,null);assert.ok(state.staged);assert.equal(signal,prepSignal);
  prep.resolve(true);assert.ok(await flight);
  assert.equal(h.snapshot().phase,"DIAGNOSTIC");assert.equal(state.hidden,false);
  assert.equal(h.snapshot().status.text.includes("Aktuell"),true);
  assert.equal(h.snapshot().suppression,"DIAGNOSTIC_ONLY");
  assert.deepEqual(Object.keys(state.display).sort(),["audience","status","lastCompleteTick","attemptTick","mapBuildTick","mapStatus","result"].sort());
  assert.equal("observationReceipt" in state.display,false);
  assert.ok(Object.values(h.snapshot().authority).every(x=>x===false));
});
test("no independent context or invalid context cannot admit arriving data",async()=>{
  const {host:h,state}=rig();assert.equal(await h.load(async()=>good),false);denied(h);
  assert.equal(h.setCurrent({features:[]}),false);
  assert.equal(await h.load(async()=>good),false);assert.equal(state.hidden,true);
});
test("HTTP-like failure clears previous display and shows status independent of hidden surface",async()=>{
  const {host:h,state}=rig();await load(h);
  assert.equal(await h.load(async()=>{throw Error("HTTP 404 with raw private detail")}),false);
  denied(h);assert.equal(state.display,null);assert.equal(state.hidden,true);
  assert.equal(h.snapshot().status.text.includes("private"),false);
});
test("malformed candidate, embedded map features, and stale candidate all denied",async()=>{
  const {host:h,state}=rig();await load(h);
  for(const candidate of [stale,{features:[]},good+" ",JSON.stringify({...JSON.parse(good),features:[]})]){
    assert.equal(await h.load(async()=>candidate),false);denied(h);
    assert.equal(state.hidden,true);assert.equal(state.display,null);
  }
});
test("new context aborts old request; late success cannot replace new diagnostic",async()=>{
  const {host:h,state}=rig();h.setCurrent(good);
  const old=deferred();let signal;const a=h.load(x=>{signal=x.signal;return old.promise});
  await load(h,stale);await flush();assert.equal(signal.aborted,true);
  const calls=state.calls.length;old.resolve(good);assert.equal(await a,false);
  assert.equal(state.calls.length,calls);assert.equal(state.display.status,"STALE");
});
test("late old request rejection cannot clear newer result",async()=>{
  const {host:h,state}=rig();h.setCurrent(good);
  const old=deferred(), flight=h.load(()=>old.promise);
  await load(h,bound);const count=state.calls.length;
  old.reject(Error("late"));assert.equal(await flight,false);
  assert.equal(state.calls.length,count);assert.equal(state.display.mapStatus,"SYNTHETIC_BOUND_ONLY");
});
test("superseded same-context load uses generation not context or abort alone",async()=>{
  const {host:h,state}=rig();h.setCurrent(good);
  const old=deferred();let signal;const flight=h.load(x=>{signal=x.signal;return old.promise});
  assert.ok(await h.load(async()=>good));await flush();assert.ok(signal.aborted);
  const count=state.calls.length;old.resolve(good);assert.equal(await flight,false);
  assert.equal(state.calls.length,count);
});
test("late detached preparation success ignored after new generation",async()=>{
  const {host:h,state}=rig();h.setCurrent(good);
  const prep=deferred();let signal;
  const flight=h.load(async()=>good,x=>{signal=x.signal;return prep.promise});
  await flush();assert.equal(h.snapshot().phase,"PREPARING");assert.equal(state.hidden,true);
  await load(h,stale);await flush();assert.ok(signal.aborted);
  const count=state.calls.length;prep.resolve(true);assert.equal(await flight,false);
  assert.equal(state.calls.length,count);assert.equal(state.display.status,"STALE");
});
test("late detached preparation rejection cannot clear newer generation",async()=>{
  const {host:h,state}=rig();h.setCurrent(good);
  const prep=deferred(),flight=h.load(async()=>good,()=>prep.promise);
  await flush();await load(h,bound);const count=state.calls.length;
  prep.reject(Error("late"));assert.equal(await flight,false);assert.equal(state.calls.length,count);
});
test("current preparation false or reject clears stage, never reveals",async()=>{
  const {host:h,state}=rig();h.setCurrent(good);
  for(const prep of [async()=>false,async()=>{throw Error("prep")}]) {
    assert.equal(await h.load(async()=>good,prep),false);denied(h);
    assert.equal(state.hidden,true);assert.equal(state.staged,null);assert.equal(state.display,null);
    assert.equal(state.calls.includes("reveal"),false);
  }
});
test("visibility off during preparation invalidates, re-enable requires a new load",async()=>{
  const {host:h,state}=rig();h.setCurrent(good);
  const prep=deferred(),flight=h.load(async()=>good,()=>prep.promise);await flush();
  assert.ok(h.setVisibility(false,true));assert.equal(state.hidden,true);
  assert.ok(h.setVisibility(true,true));denied(h);prep.resolve(true);
  assert.equal(await flight,false);assert.equal(state.hidden,true);
  assert.ok(await h.load(async()=>good));
});
test("focus-away clears committed diagnostic; focus restoration does not resurrect",async()=>{
  const {host:h,state}=rig();await load(h);
  assert.ok(h.setVisibility(true,false));denied(h);assert.equal(state.hidden,true);
  assert.equal(await h.load(async()=>good),false);
  assert.ok(h.setVisibility(true,true));denied(h);assert.equal(state.hidden,true);
});
test("explicit context update invalidates displayed data without a new response",async()=>{
  const {host:h,state}=rig();await load(h);
  assert.ok(h.setCurrent(stale));denied(h);assert.equal(state.hidden,true);
  assert.equal(state.display,null);
});
test("renderer clear failure leaves legacy objects but independent gate keeps them hidden",async()=>{
  const {host:h,state}=rig();await load(h);
  state.faults.add("clear");
  assert.equal(await h.load(async()=>good),false);denied(h);
  assert.equal(h.snapshot().clearFailed,true);assert.equal(state.hidden,true);
  assert.ok(state.display);assert.equal(h.snapshot().suppression,"HIDDEN");
  state.faults.clear();assert.ok(await h.load(async()=>good));assert.equal(state.hidden,false);
});
test("hide and clear failure reports physical suppression unknown, admission blocked",async()=>{
  const {host:h,state}=rig();await load(h);state.faults.add("hide");state.faults.add("clear");
  assert.equal(h.setCurrent(stale),false);denied(h);
  assert.equal(h.snapshot().suppression,"UNKNOWN");assert.equal(h.snapshot().reason,"HOST_SUPPRESSION_FAILED");
  assert.match(h.snapshot().status.text,/Isolera/);
  assert.equal(state.hidden,false);assert.ok(state.display);
  let requested=false;assert.equal(await h.load(async()=>{requested=true;return stale}),false);
  assert.equal(requested,false);
  state.faults.clear();assert.ok(await h.load(async()=>stale));assert.equal(state.display.status,"STALE");
});
test("renderer stage and commit failures remain hidden and clear stage",async()=>{
  for(const fault of ["stage","commit"]){
    const {host:h,state}=rig();h.setCurrent(good);state.faults.add(fault);
    assert.equal(await h.load(async()=>good),false);denied(h);assert.equal(state.hidden,true);
    assert.equal(state.staged,null);assert.equal(state.display,null);assert.equal(state.calls.includes("reveal"),false);
  }
});
test("reveal failure triggers hide and invalidates committed diagnostic",async()=>{
  const {host:h,state,port}=rig();h.setCurrent(good);
  port.reveal=()=>{state.hidden=false;throw Error("partial reveal")};
  assert.equal(await h.load(async()=>good),false);denied(h);assert.equal(state.hidden,true);assert.equal(state.display,null);
});
test("non-acknowledging async renderer return does not permit admission",async()=>{
  const {host:h,state,port}=rig();h.setCurrent(good);
  port.stage=()=>Promise.resolve(true); // unsupported async port; no side effects
  assert.equal(await h.load(async()=>good),false);denied(h);assert.equal(state.hidden,true);
});
test("missing, no baseline, incomplete and stale status remains distinct and contains no raw details",async()=>{
  for(const [name,needle] of [["missing","saknas"],["no-baseline","baslinje"],["incomplete","ofullständig"],["stale-map","föråldrad"]]){
    const raw=context(name),{host:h,state}=rig(raw);await load(h,raw);
    assert.ok(h.snapshot().status.text.includes(needle));assert.equal(state.display.status,JSON.parse(raw).status);
    assert.equal("source" in state.display,false);assert.equal("observationReceipt" in state.display,false);
    assert.ok(Object.values(h.snapshot().authority).every(x=>x===false));
  }
});
test("two source surfaces remain separate through visibility and failure",async()=>{
  const surfaces=new Map([["unrelated","keep"]]), nr=neutral(), a=rig(good,surfaces),b=rig(nr,surfaces);
  await load(a.host);await load(b.host,nr);
  const n=b.state.calls.length;
  a.host.setVisibility(false,true);denied(a.host);
  assert.equal(b.state.hidden,false);assert.equal(b.state.calls.length,n);
  assert.equal(surfaces.get("unrelated"),"keep");
  assert.equal(b.state.display.result,"VERIFIED_ZERO_FIXTURE");
});
