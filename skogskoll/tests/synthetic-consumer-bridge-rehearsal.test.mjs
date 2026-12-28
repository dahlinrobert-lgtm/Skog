import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { adaptDiaryView, adaptNeutralFixture } from "../src/synthetic-consumer-bridge-rehearsal.mjs";
import { createSyntheticConsumer } from "../src/synthetic-consumer-lifecycle.mjs";

const data=JSON.parse(readFileSync(new URL("../../tests/fixtures/synthetic-diary-consumer-bridge-v1.json",import.meta.url),"utf8"));
const v=name=>data.vectors.find(r=>r.name===name);
const sha=s=>createHash("sha256").update(s,"ascii").digest("hex");
function canonical(x) {
  if(Array.isArray(x)) return "["+x.map(canonical).join(",")+"]";
  if(x!==null && typeof x==="object") return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
  return JSON.stringify(x);
}
function bridge(x,candidate=x.view,pin=x.view_pin,current=x,aliases=x.aliases,aliasPin=x.alias_pin,scope=x.scope) {
  return adaptDiaryView(candidate,pin,current.view,current.view_pin,aliases,aliasPin,scope);
}
function rig(raw,layers=new Map()) {
  const {source,scope}=JSON.parse(raw), id=source+":"+scope;
  let staged=null;
  const c=createSyntheticConsumer({source,scope,renderer:{
    clear(){staged=null;layers.delete(id)},stage(x){staged=x},commit(){layers.set(id,staged);staged=null}
  }});
  return {c,id,layers};
}
function submit(c,candidate,current) {
  const token=c.begin(current); assert.ok(token);
  assert.ok(c.stage(token,candidate,current)); assert.ok(c.commit(token,current));
  return c.snapshot().diagnostic;
}
test("every independently regenerated Python vector has exact JS canonical byte parity and lifecycle acceptance",()=>{
  assert.equal(data.schema,"synthetic-diary-bridge-vectors-v1");assert.equal(data.vectors.length,7);
  for(const x of data.vectors) {
    const raw=bridge(x);assert.equal(raw,x.context,x.name);
    const {c}=rig(x.context);
    const out=submit(c,raw,x.context);
    assert.ok(Object.values(out.authority).every(x=>x===false));
    assert.equal(out.result,"NOT_PROJECTED");
    assert.equal("features" in out,false);
    assert.equal("coverage" in out,false);
  }
});
test("missing and no-baseline do not become zero; complete-zero diary remains unprojected count",()=>{
  const vals=["missing","no-baseline","complete-zero-unknown-count"].map(n=>JSON.parse(bridge(v(n))));
  assert.deepEqual(vals.map(x=>x.status),["MISSING_SCOPE","NO_BASELINE","RECENT_SCOPE_ONLY"]);
  assert.deepEqual(vals.map(x=>x.lastCompleteTick),[null,null,1]);
  assert.ok(vals.every(x=>x.result==="NOT_PROJECTED"));
});
test("map receipt status not promoted; stale map and source remain distinct",()=>{
  const a=JSON.parse(bridge(v("bound-map"))), b=JSON.parse(bridge(v("stale-map")));
  assert.equal(a.mapStatus,"SYNTHETIC_BOUND_ONLY");assert.equal(b.mapStatus,"QUARANTINE");
  assert.equal(b.status,"STALE");assert.equal(b.mapBuildTick,1);assert.equal(b.asOf,4);
});
test("rehashed candidate not equal to independent current expected view",()=>{
  const x=v("recent"), edited=JSON.parse(x.view);edited.coverage.recent=4;
  const raw=canonical(edited);
  assert.throws(()=>bridge(x,raw,sha(raw)),/stale or altered/);
});
test("valid old producer view rejected by new independently supplied context",()=>{
  const old=v("bound-map"), fresh=v("stale-map");
  assert.throws(()=>bridge(old,old.view,old.view_pin,fresh),/stale or altered/);
  const c=rig(old.context).c;
  submit(c,bridge(old),old.context);
  assert.equal(c.checkCurrent(bridge(fresh)),false);
  assert.equal(c.snapshot().diagnostic,null);
});
test("alias manifest pin/order/uniqueness/roster and unknown scope fail closed",()=>{
  const x=v("recent");
  for(const edit of [a=>a.aliases.reverse(),a=>a.aliases[1].alias=a.aliases[0].alias,
    a=>a.aliases.pop(),a=>a.roster="a".repeat(64)]) {
    const a=JSON.parse(x.aliases);edit(a);const raw=canonical(a);
    assert.throws(()=>bridge(x,x.view,x.view_pin,x,raw,sha(raw)));
  }
  assert.throws(()=>bridge(x,x.view,x.view_pin,x,x.aliases,"e".repeat(64)));
  assert.throws(()=>bridge(x,x.view,x.view_pin,x,x.aliases,x.alias_pin,"e".repeat(64)));
});
test("noncanonical or duplicate raw view and excessive nesting fail even with matching supplied pin",()=>{
  const x=v("recent");
  for(const raw of [x.view+" ", x.view.replace('{"as_of_tick":1','{"as_of_tick":1,"as_of_tick":1'),"[".repeat(13)+"0"+"]".repeat(13)]) {
    const current={view:raw,view_pin:sha(raw)};
    assert.throws(()=>bridge(x,raw,sha(raw),current));
  }
});
test("aggregate coverage cannot be promoted in self-consistent supplied fixture",()=>{
  const x=v("recent"), val=JSON.parse(x.view);
  val.coverage.denominator="NATIONAL";const raw=canonical(val);
  assert.throws(()=>bridge(x,raw,sha(raw),{view:raw,view_pin:sha(raw)}),/declared coverage/);
});
test("two full identities in one alias roster cannot substitute lifecycle generations",()=>{
  const a=v("recent"), b=v("missing"), {c}=rig(a.context);
  const old=c.begin(a.context);
  assert.equal(c.stage(old,bridge(b),a.context),false);
  assert.equal(c.snapshot().diagnostic,null);
});
function neutral({count=0,partial=false,asOf=2,attemptTick=2}={}) {
  const source="synthetic-neutral", time="2000-01-01T00:00:00.000Z";
  return {schema:"synthetic-neutral-bridge-v1",scope:"synthetic-neutralscope",asOf,attemptTick,
    pollRun:{id:"synthetic-run",source,status:partial?"warning":"success",fetched_count:partial?0:count,finished_at:time},
    scanSession:{id:"synthetic-scan",source,status:partial?"running":"complete",source_count:count,
      fetched_count:partial?0:count,next_offset:partial?0:count,completed_at:partial?null:time},
    metadata:{product:"synthetic-product",endpoint:"https://synthetic.invalid/fixture",layer:"synthetic-layer",
      query_definition:"synthetic-query",coverage_key:"synthetic-neutralscope",schema_version:"synthetic-v1",identity_version:"synthetic-v1"}};
}
function neutralAdapt(obj) {const raw=canonical(obj);return adaptNeutralFixture(raw,sha(raw),raw,sha(raw));}
test("neutral complete reconciled zero differs from partial zero and diary unknown count",()=>{
  const z=neutralAdapt(neutral()), p=neutralAdapt(neutral({count:0,partial:true}));
  const zr=JSON.parse(z), pr=JSON.parse(p);
  assert.deepEqual([zr.status,zr.result,zr.lastCompleteTick],["RECENT_SCOPE_ONLY","VERIFIED_ZERO_FIXTURE",2]);
  assert.deepEqual([pr.status,pr.result,pr.lastCompleteTick],["INCOMPLETE","NOT_PROJECTED",null]);
  assert.equal(JSON.parse(bridge(v("complete-zero-unknown-count"))).result,"NOT_PROJECTED");
  for(const raw of [z,p]) {
    const {c}=rig(raw);assert.ok(Object.values(submit(c,raw,raw).authority).every(x=>x===false));
  }
});
test("neutral count mismatch, old synthetic tick and changed source/coverage fail or stay nonrecent",()=>{
  const mismatch=neutral({count:3}); mismatch.scanSession.fetched_count=1;
  assert.equal(JSON.parse(neutralAdapt(mismatch)).status,"INCOMPLETE");
  const stale=JSON.parse(neutralAdapt(neutral({asOf:5,attemptTick:2})));
  assert.equal(stale.status,"STALE");assert.equal(stale.result,"NOT_PROJECTED");
  for(const edit of [x=>x.scanSession.source="synthetic-other",x=>x.metadata.coverage_key="synthetic-other"]) {
    const x=neutral();edit(x);assert.throws(()=>neutralAdapt(x));
  }
});
test("neutral changed current context and same-length edited response do not pass",()=>{
  const old=canonical(neutral()),fresh=canonical(neutral({asOf:3}));
  assert.throws(()=>adaptNeutralFixture(old,sha(old),fresh,sha(fresh)),/stale or altered/);
});
test("two data-source instances coexist; invalidation clears only one source",()=>{
  const diary=v("recent"), neutralRaw=neutralAdapt(neutral()), layers=new Map([["unrelated","keep"]]);
  const a=rig(diary.context,layers), b=rig(neutralRaw,layers);
  submit(a.c,bridge(diary),diary.context);submit(b.c,neutralRaw,neutralRaw);
  assert.equal(a.c.checkCurrent(bridge(v("bound-map"))),false);
  assert.equal(layers.has(a.id),false);assert.equal(layers.has(b.id),true);assert.equal(layers.get("unrelated"),"keep");
});
