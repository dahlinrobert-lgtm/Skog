import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {createJourney,days} from "./browser/customer-journey/model.mjs";
const ids=s=>s.feed.map(e=>e.eventId);
async function ready(m,kind="radius"){await m.login("A");return m.addArea("Test",kind);}
test("signed out blocks data and all customer navigation or mutation",async()=>{
  const m=createJourney();assert.equal((await m.state()).status,"signed-out");
  await assert.rejects(m.navigate("feed"));await assert.rejects(m.addArea("X","radius"));
  await assert.rejects(m.login("C"));assert.equal((await m.state()).status,"signed-out");
});
test("customer journey creates radius, navigates map/history/feed with identical event IDs",async()=>{
  const m=createJourney();const s=await ready(m);assert.equal(s.status,"ready");
  assert.equal(s.feed.length,2);assert.deepEqual(s.feed.map(e=>e.type),["changed","first_seen"]);
  for(const view of ["map","history","feed"]){
    const t=await m.navigate(view);assert.equal(t.view,view);
    assert.deepEqual(t.map.map(e=>e.eventId),ids(s));assert.deepEqual(t.history.map(e=>e.eventId),ids(s));
  }
  assert.equal((await m.openDetail(ids(s)[0])).detail.eventId,ids(s)[0]);
  assert.equal((await m.openDetail("foreign")).detail,null);
});
test("baseline silent, partial distinct from honest empty, latest comparison remains correct",async()=>{
  const m=createJourney();await ready(m);
  const a=await m.chooseDay(days[0]);assert.equal(a.status,"baseline");assert.deepEqual(a.feed,[]);
  const b=await m.chooseDay(days[1]);assert.equal(b.status,"unavailable");assert.deepEqual(b.map,[]);
  const c=await m.chooseDay(days[2]);assert.equal(c.status,"ready");assert.equal(c.history.length,2);
  const d=await m.addArea("Far","distant");assert.equal(d.status,"empty");assert.deepEqual(d.feed,[]);
});
test("polygon, rename, disable and deletion use existing repository",async()=>{
  const m=createJourney();const s=await ready(m,"polygon");assert.equal(s.feed.length,2);
  assert.equal((await m.rename(s.selected,"Changed")).areas[0].name,"Changed");
  await m.openDetail(ids(s)[0]);
  const d=await m.disable(s.selected);assert.equal(d.status,"denied");assert.deepEqual(d.feed,[]);assert.equal(d.detail,null);
  const gone=await m.remove(s.selected);assert.equal(gone.status,"choose-area");assert.deepEqual(gone.areas,[]);
});
test("two isolated fixture namespaces; logout clears visible state and re-login restores only own fixture rows",async()=>{
  const m=createJourney();const a=await ready(m);await m.openDetail(ids(a)[0]);
  const b=await m.login("B");assert.deepEqual(b.areas,[]);assert.deepEqual(b.feed,[]);assert.equal(b.detail,null);
  await assert.rejects(m.select(a.selected));await assert.rejects(m.rename(a.selected,"Foreign"));
  const ownB=await m.addArea("B only","distant");assert.notEqual(ownB.selected,a.selected);await assert.rejects(m.select(a.selected));const out=await m.logout();assert.equal(out.account,null);assert.deepEqual(out.areas,[]);assert.deepEqual(out.history,[]);
  const returned=await m.login("A");assert.equal(returned.areas[0].name,"Test");assert.equal(returned.selected,null);
  assert.equal((await m.select(a.selected)).feed.length,2);
});
test("synthetic rights revocation clears list/detail across navigation, other namespace intact",async()=>{
  const m=createJourney();const s=await ready(m);await m.openDetail(ids(s)[0]);
  const r=await m.revoke();assert.equal(r.status,"denied");assert.equal(r.detail,null);
  for(const v of ["map","history","feed"]){const t=await m.navigate(v);assert.deepEqual(t.feed,[]);assert.deepEqual(t.map,[]);assert.deepEqual(t.history,[]);}
  await m.login("B");assert.equal((await m.addArea("Other","radius")).status,"ready");
  await m.login("A");assert.equal((await m.select(s.selected)).status,"denied");
});
test("invalid inputs do not mutate fixture state",async()=>{
  const m=createJourney();await ready(m);
  for(const action of [()=>m.chooseDay("x"),()=>m.navigate("unknown"),()=>m.addArea("x","constructor"),()=>m.addArea("","radius"),()=>m.remove("missing")]) await assert.rejects(action());
  assert.equal((await m.state()).areas.length,1);
});
test("standalone page requires only local relative modules, strict CSP and no real credential form",()=>{
  const dir=new URL("./browser/customer-journey/",import.meta.url);
  const html=readFileSync(new URL("index.html",dir),"utf8");
  assert.match(html,/connect-src 'none'/);assert.match(html,/form-action 'none'/);
  assert.match(html,/script-src 'self'/);assert.doesNotMatch(html,/https?:\/\/|<form|type="password"/i);
  const allowed=new Set(["./model.mjs","./workspace.mjs","./release-client.mjs","./property-fixture.mjs","./inbox-fixture.mjs","../supabase-fixture.mjs","../../../src/watch-area-repository.mjs","../../../src/geometry-match.mjs","../../../src/snapshot-envelope-adapter.mjs","../../../src/change-feed-contract.mjs"]);
  for(const file of ["ui.mjs","model.mjs","workspace.mjs","release-client.mjs","property-fixture.mjs","inbox-fixture.mjs"]){
    const src=readFileSync(new URL(file,dir),"utf8");
    for(const match of src.matchAll(/from "([^"]+)"/g))assert.ok(allowed.has(match[1]));
    assert.doesNotMatch(src,/\b(?:fetch|WebSocket|XMLHttpRequest|localStorage|sessionStorage)\s*\(/);
  }
  assert.match(html,/\.\/ui\.mjs/);assert.match(html,/\.\/journey\.css/);
});
