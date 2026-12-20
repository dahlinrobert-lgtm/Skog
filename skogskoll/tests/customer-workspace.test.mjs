import test from "node:test";
import assert from "node:assert/strict";
import {createWorkspace} from "./browser/customer-journey/workspace.mjs";
const parity=s=>{assert.deepEqual(s.feed,s.history);assert.deepEqual(s.feed,s.map);return s.feed.map(e=>e.eventId);};
const setup=async options=>{const c=createWorkspace(options);await c.login("A");await c.addArea("Skog","radius");return c;};
test("workspace composes release transport into simultaneous projections and detail",async()=>{
  let calls=0;const c=await setup({wrapTransport:fn=>r=>{calls++;return fn(r);}});
  const s=await c.navigate("overview");assert.equal(s.status,"ready");assert.equal(s.view,"overview");
  const ids=parity(s);assert.equal(ids.length,2);assert.equal(new Set(ids).size,2);assert.ok(ids.every(id=>/^[a-f0-9]{64}$/.test(id)));
  const before=calls;const d=await c.openDetail(ids[0]);assert.equal(calls,before+1);
  assert.deepEqual(d.detail,s.feed[0]);assert.deepEqual(parity(d),ids);
  assert.deepEqual(parity(await c.navigate("history")),ids);
});
test("distinguishes baseline, incomplete and truly empty and clears projections",async()=>{
  const c=await setup();assert.equal((await c.chooseDay("2026-01-01")).status,"baseline");
  const partial=await c.chooseDay("2026-01-02");assert.equal(partial.status,"unavailable");assert.deepEqual(parity(partial),[]);
  assert.equal((await c.chooseDay("2026-01-03")).status,"ready");
  const empty=await c.addArea("Avlägsen","distant");assert.equal(empty.status,"empty");assert.deepEqual(parity(empty),[]);
});
test("area switches and revoked rights never carry detail or another account results",async()=>{
  const c=await setup(),a=c.snapshot().selected,ids=parity(c.snapshot());
  await c.openDetail(ids[0]);const b=await c.addArea("Avlägsen","distant");assert.equal(b.detail,null);
  assert.deepEqual(parity(await c.select(a)),ids);
  const revoked=await c.revoke();assert.equal(revoked.status,"denied");assert.deepEqual(parity(revoked),[]);
  const logout=await c.logout();assert.equal(logout.account,null);assert.deepEqual(logout.feed,[]);
  const other=await c.login("B");assert.deepEqual(other.areas,[]);
  const bReady=await c.addArea("B skog","polygon");assert.equal(bReady.status,"ready");
  assert.notDeepEqual(parity(bReady),ids);
});
test("client clears all projections on page failure and later detail mismatch",async()=>{
  let mode="pass",calls=0;
  const c=await setup({wrapTransport:fn=>async r=>{
    const out=await fn(r);if(mode==="page"&&++calls===2)return new Response('{"status":"unavailable"}',{status:503,headers:out.headers});
    if(mode==="detail"&&r.url.includes("/events/")){const b=await out.json();b.feature.geometry.coordinates=[7,7];return new Response(JSON.stringify(b),{status:200,headers:out.headers});}
    return out;
  }});
  mode="page";const failed=await c.navigate("overview");assert.equal(failed.status,"unavailable");assert.deepEqual(parity(failed),[]);
  mode="pass";const a=await c.navigate("overview");assert.equal(a.status,"ready");
  mode="detail";const d=await c.openDetail(a.feed[0].eventId);assert.equal(d.status,"unavailable");assert.deepEqual(parity(d),[]);assert.equal(d.detail,null);
});
test("logout supersedes in-flight release without restoring prior data",async()=>{
  let hold=false,resume,started;
  const waiting=new Promise(r=>{started=r;});
  const c=await setup({wrapTransport:fn=>async r=>{
    if(hold){hold=false;await new Promise(resolve=>{resume=resolve;started();});}
    return fn(r);
  }});
  hold=true;const pending=c.navigate("overview");await waiting;
  assert.equal(c.snapshot().feed.length,0);
  const out=await c.logout();assert.equal(out.account,null);resume();
  assert.deepEqual(await pending,{status:"superseded"});assert.deepEqual(c.snapshot().feed,[]);
});
