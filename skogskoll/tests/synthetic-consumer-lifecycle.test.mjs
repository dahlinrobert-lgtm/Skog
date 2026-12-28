import test from "node:test";
import assert from "node:assert/strict";
import { createSyntheticConsumer } from "../src/synthetic-consumer-lifecycle.mjs";

const source = "synthetic-diary", scope = "synthetic-north";
const wire = (overrides = {}) => {
  const x = { schema: "synthetic-consumer-context-v1", source, scope,
    context: "a".repeat(64), asOf: 4, status: "RECENT_SCOPE_ONLY",
    lastCompleteTick: 2, attemptTick: 2, observationReceipt: "b".repeat(64),
    result: "NOT_PROJECTED", mapStatus: "SYNTHETIC_BOUND_ONLY", mapBuildTick: 3,
    ...overrides };
  return JSON.stringify(Object.fromEntries(Object.keys(x).sort().map(k => [k, x[k]])));
};
const missing = () => wire({ status: "MISSING_SCOPE", lastCompleteTick: null,
  attemptTick: null, observationReceipt: null, mapStatus: "NOT_PROVIDED", mapBuildTick: null });
function rig(s = source, k = scope, layers = new Map()) {
  const id = s + ":" + k;
  const spy = { count: 0, pending: null, fault: null };
  const port = {
    clear() {
      spy.count++;
      if (spy.fault === "clear") throw Error("clear");
      layers.delete(id); spy.pending = null;
    },
    stage(view) {
      spy.pending = view;
      if (spy.fault === "stage") throw Error("stage");
    },
    commit() {
      layers.set(id, spy.pending);
      if (spy.fault === "commit") throw Error("commit");
      spy.pending = null;
    }
  };
  return { c: createSyntheticConsumer({source:s, scope:k, renderer:port}), spy, layers, id, port };
}
function submit(c, raw) {
  const t = c.begin(raw);
  assert.ok(t);
  assert.ok(c.stage(t, raw, raw));
  assert.ok(c.commit(t, raw));
  return t;
}
const assertDenied = c => {
  assert.equal(c.snapshot().diagnostic, null);
  assert.ok(Object.values(c.snapshot().authority).every(x => x === false));
};

test("current diagnostic staged off-display and atomically committed; no geometry or authority", () => {
  const {c, layers, id, spy} = rig(); layers.set(id, "legacy");
  const raw = wire(), t = c.begin(raw);
  assert.equal(layers.has(id), false);
  assert.equal(c.snapshot().phase, "LOADING");
  assert.ok(c.stage(t, raw, raw));
  assert.equal(layers.has(id), false);
  assert.equal(c.snapshot().diagnostic, null);
  assert.ok(spy.pending);
  assert.ok(c.commit(t, raw));
  const view = c.snapshot().diagnostic;
  assert.equal(layers.get(id), view);
  assert.deepEqual([view.lastCompleteTick, view.attemptTick, view.mapBuildTick], [2,2,3]);
  assert.ok(Object.values(view.authority).every(x => x === false));
  assert.equal("features" in view, false);
  assert.ok(Object.isFrozen(view));
});
test("missing is unknown and explicit fixture zero is distinct", () => {
  const {c} = rig();
  submit(c, missing());
  assert.equal(c.snapshot().diagnostic.lastCompleteTick, null);
  assert.equal(c.snapshot().diagnostic.result, "NOT_PROJECTED");
  submit(c, wire({ result: "VERIFIED_ZERO_FIXTURE" }));
  assert.equal(c.snapshot().diagnostic.result, "VERIFIED_ZERO_FIXTURE");
});
test("status and timestamps remain separate when incomplete or stale", () => {
  const {c} = rig();
  submit(c, wire({status:"INCOMPLETE", attemptTick:4, mapStatus:"QUARANTINE"}));
  assert.deepEqual([c.snapshot().diagnostic.status,c.snapshot().diagnostic.lastCompleteTick,
    c.snapshot().diagnostic.attemptTick,c.snapshot().diagnostic.mapBuildTick], ["INCOMPLETE",2,4,3]);
  submit(c, wire({status:"STALE", asOf:8, mapStatus:"QUARANTINE"}));
  assert.equal(c.snapshot().diagnostic.status,"STALE");
});
test("legacy or bare empty GeoJSON never admitted", () => {
  const {c,layers,id} = rig(); submit(c,wire());
  for (const raw of ['{"features":[]}', '{}']) {
    assert.equal(c.begin(raw),null); assertDenied(c); assert.equal(layers.has(id),false);
  }
});
test("wrong exact candidate, even with new self-supplied context hash, denied", () => {
  const {c} = rig(), raw = wire(), t = c.begin(raw);
  assert.equal(c.stage(t,wire({context:"c".repeat(64)}),raw),false);
  assertDenied(c);
});
test("same context hash with altered timestamps/status and extra payload rejected", () => {
  for (const edit of [{lastCompleteTick:1},{status:"STALE"},{features:[]},{customerRelease:true}]) {
    const {c} = rig(), raw = wire(), t = c.begin(raw);
    assert.equal(c.stage(t,wire(edit),raw),false); assertDenied(c);
  }
});
test("strict normalized fixture rejects invalid identities, time, map and result", () => {
  const {c} = rig();
  const invalid = [{source:"synthetic-other"},{scope:"synthetic-other"},{asOf:true},
    {lastCompleteTick:5},{attemptTick:1},{mapBuildTick:6},{observationReceipt:null},
    {result:"VERIFIED_ZERO_FIXTURE",attemptTick:4},{status:"MISSING_SCOPE"},
    {status:"NO_BASELINE"},{mapStatus:"NOT_PROVIDED"},{mapBuildTick:null},
    {result:"VERIFIED_ZERO_FIXTURE",status:"STALE"},{status:"STALE"},
    {mapBuildTick:1},{context:"a".repeat(64)+"\n"}];
  for (const edit of invalid) { assert.equal(c.begin(wire(edit)),null); assertDenied(c); }
});
test("noncanonical, duplicate keys and oversized contexts denied", () => {
  const {c} = rig();
  for (const raw of [wire()+" ",wire().replace('{"asOf":4','{"asOf":4,"asOf":4'),
    " ".repeat(4097),wire({context:"x"})]) {
    assert.equal(c.begin(raw),null); assertDenied(c);
  }
});
test("older success cannot replace new loading, staged or committed generations", () => {
  const {c,layers,id} = rig(), a=wire(), b=wire({context:"c".repeat(64),asOf:5});
  const old=c.begin(a), fresh=c.begin(b);
  assert.equal(c.stage(old,a,a),false);
  assert.ok(c.stage(fresh,b,b));
  assert.equal(c.commit(old,a),false);
  assert.ok(c.commit(fresh,b));
  assert.equal(c.stage(old,a,a),false);
  assert.equal(layers.get(id).asOf,5);
});
test("late failure cannot clear new successful view", () => {
  const {c,layers,id,spy} = rig(), a=wire(), old=c.begin(a);
  submit(c,wire({asOf:5})); const n=spy.count;
  assert.equal(c.fail(old),false); assert.equal(spy.count,n);
  assert.equal(layers.get(id).asOf,5);
});
test("current HTTP failure clears no fallback; late success cannot recover", () => {
  const {c,layers,id} = rig(), raw=wire(); submit(c,raw);
  const t=c.begin(raw); assert.ok(c.fail(t));
  assert.equal(c.snapshot().phase,"HOLD"); assertDenied(c);
  assert.equal(c.stage(t,raw,raw),false); assert.equal(layers.has(id),false);
});
test("context changes between begin and stage", () => {
  const {c} = rig(), raw=wire(), t=c.begin(raw);
  assert.equal(c.stage(t,raw,wire({asOf:5})),false); assertDenied(c);
});
test("context changes between stage and commit", () => {
  const {c,layers,id,spy} = rig(), raw=wire(), t=c.begin(raw);
  assert.ok(c.stage(t,raw,raw));
  assert.equal(c.commit(t,wire({asOf:5})),false);
  assert.equal(layers.has(id),false); assert.equal(spy.pending,null); assertDenied(c);
});
test("external current tick/evidence update revokes committed view", () => {
  const {c,layers,id} = rig(), raw=wire(); submit(c,raw);
  assert.ok(c.checkCurrent(raw));
  assert.equal(c.checkCurrent(wire({asOf:5})),false);
  assertDenied(c); assert.equal(layers.has(id),false);
});
test("toggle off during stage then on requires new generation", () => {
  const {c,layers,id,spy} = rig(), raw=wire(), t=c.begin(raw);
  assert.ok(c.stage(t,raw,raw)); assert.ok(c.setVisibility(false,true));
  assert.equal(spy.pending,null); assert.equal(c.commit(t,raw),false);
  assert.ok(c.setVisibility(true,true)); assertDenied(c); assert.equal(layers.has(id),false);
  assert.equal(c.commit(t,raw),false); submit(c,raw);
});
test("focus-away clears committed view and blocks loading until focus restored", () => {
  const {c,layers,id}=rig(), raw=wire(); submit(c,raw);
  assert.ok(c.setVisibility(true,false)); assert.equal(layers.has(id),false);
  assert.equal(c.begin(raw),null); assert.equal(c.snapshot().phase,"HIDDEN");
  assert.ok(c.setVisibility(true,true)); assertDenied(c);
});
test("failed stage and commit clear both pending and partial display", () => {
  for (const fault of ["stage","commit"]) {
    const {c,layers,id,spy}=rig(), raw=wire(), t=c.begin(raw);
    spy.fault=fault;
    if(fault==="stage") assert.equal(c.stage(t,raw,raw),false);
    else { assert.ok(c.stage(t,raw,raw)); assert.equal(c.commit(t,raw),false); }
    assert.equal(c.snapshot().phase,"HOLD"); assertDenied(c);
    assert.equal(layers.has(id),false); assert.equal(spy.pending,null);
  }
});
test("clear exception is explicit HOLD, blocks admission, no physical-clear claim", () => {
  const {c,layers,id,spy}=rig(), raw=wire(); submit(c,raw);
  spy.fault="clear"; assert.equal(c.begin(raw),null); assertDenied(c);
  assert.equal(c.snapshot().clearFailed,true); assert.equal(layers.has(id),true);
  spy.fault=null; const t=c.begin(raw); assert.ok(t); assert.equal(layers.has(id),false);
  assert.equal(c.snapshot().clearFailed,false);
});
test("two source identities and same-source second scope are independently isolated", () => {
  const layers=new Map([["unrelated","keep"]]), a=rig(source,scope,layers),
    b=rig("synthetic-stac","synthetic-north",layers), c=rig(source,"synthetic-west",layers);
  submit(a.c,wire()); submit(b.c,wire({source:"synthetic-stac"}));
  submit(c.c,wire({scope:"synthetic-west"}));
  const t=a.c.begin(wire()); assert.ok(a.c.fail(t));
  assert.equal(layers.has(a.id),false); assert.ok(layers.has(b.id)); assert.ok(layers.has(c.id));
  assert.equal(layers.get("unrelated"),"keep");
  const tb=b.c.begin(wire({source:"synthetic-stac"}));
  assert.equal(b.c.stage(t,wire(),wire()),false);
  assert.ok(b.c.stage(tb,wire({source:"synthetic-stac"}),wire({source:"synthetic-stac"})));
});
test("forged token and duplicate/early commit cannot publish", () => {
  const {c}=rig(),raw=wire(),t=c.begin(raw);
  assert.equal(c.stage({},raw,raw),false);
  assert.equal(c.commit(t,raw),false);assertDenied(c);
  const done=submit(c,raw);
  assert.equal(c.commit(done,raw),false); assert.equal(c.fail(done),false);
});
test("renderer reentry cannot supersede active operation", () => {
  const {c,port,layers,id}=rig(), raw=wire(), t=c.begin(raw);
  port.stage=()=>c.begin(raw);
  assert.equal(c.stage(t,raw,raw),false);
  assertDenied(c); assert.equal(layers.has(id),false);
});

test("visibility change during a load rejects old success and failure", () => {
  const {c,layers,id}=rig(), raw=wire(), t=c.begin(raw);
  assert.ok(c.setVisibility(false,true));
  assert.equal(c.stage(t,raw,raw),false);
  assert.equal(c.fail(t),false);
  assert.ok(c.setVisibility(true,true)); assertDenied(c);
  assert.equal(layers.has(id),false);
});
test("staged diagnostic cannot be committed after external context invalidation", () => {
  const {c,layers,id,spy}=rig(),raw=wire(),t=c.begin(raw);
  assert.ok(c.stage(t,raw,raw));
  assert.equal(c.checkCurrent(wire({context:"d".repeat(64)})),false);
  assert.equal(c.commit(t,raw),false);
  assert.equal(spy.pending,null);assert.equal(layers.has(id),false);
});
