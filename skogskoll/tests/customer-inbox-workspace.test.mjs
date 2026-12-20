import test from "node:test";
import assert from "node:assert/strict";
import {createWorkspace} from "./browser/customer-journey/workspace.mjs";
const dates=["2026-01-01","2026-01-02","2026-01-03"];
async function setup(options){const c=createWorkspace(options);await c.login("A");await c.addArea("Skog","radius");await c.navigate("inbox");return c;}
async function play(c){for(const d of dates)await c.processInboxDay(d);return c.snapshot();}
test("viewing a day never creates receipts; complete baseline silent, partial silent, next complete deduplicated",async()=>{
  const c=await setup();
  await c.chooseDay(dates[2]);assert.equal(c.snapshot().inbox.length,0);
  let s=await c.processInboxDay(dates[0]);assert.equal(s.inbox.length,0);assert.equal(s.inboxState.status,"complete");
  s=await c.processInboxDay(dates[1]);assert.equal(s.inbox.length,0);assert.equal(s.inboxState.status,"partial");
  s=await c.processInboxDay(dates[2]);assert.equal(s.inbox.length,2);assert.equal(s.inboxState.status,"new");
  assert.equal(new Set(s.inbox.map(r=>r.id)).size,2);assert.ok(s.inbox.every(r=>!r.read));
  const replay=await c.processInboxDay(dates[2]);assert.deepEqual(replay.inbox,s.inbox);assert.equal(replay.inboxState.status,"already_processed");
});
test("no skipping chronology; new area after first baseline has no historical alerts",async()=>{
  const c=await setup();let s=await c.processInboxDay(dates[2]);assert.equal(s.inboxState.status,"invalid");assert.equal(s.inbox.length,0);
  await c.processInboxDay(dates[0]);
  const late=await c.addArea("Late","radius"),lateId=late.selected;
  await c.navigate("inbox");await c.processInboxDay(dates[1]);s=await c.processInboxDay(dates[2]);
  assert.equal(s.inbox.length,2);assert.ok(s.inbox.every(r=>r.areaId!==lateId));
});
test("receipt open selects matching authorized area and date then checks detail against release client",async()=>{
  const c=await setup(),s=await play(c),r=s.inbox[0];
  const d=await c.openNotification(r.id);assert.equal(d.view,"overview");assert.equal(d.selected,r.areaId);assert.equal(d.day,r.day);
  assert.equal(d.detail.label,r.label);assert.ok(d.feed.some(e=>e.eventId===d.detail.eventId));
  await c.navigate("inbox");const read=await c.markNotificationRead(r.id);assert.equal(read.inbox.filter(x=>x.read).length,1);
  assert.equal((await c.markNotificationRead(r.id)).inbox.filter(x=>x.read).length,1);
});
test("account isolation, disable, revocation and logout hide receipts and deny stale targets",async()=>{
  const c=await setup(),s=await play(c),r=s.inbox[0];
  await c.login("B");await c.navigate("inbox");
  assert.deepEqual(c.snapshot().inbox,[]);
  assert.equal((await c.openNotification(r.id)).status,"unavailable");
  await c.login("A");await c.navigate("inbox");assert.equal(c.snapshot().inbox.length,2);
  await c.disable(r.areaId);assert.deepEqual(c.snapshot().inbox,[]);
  assert.equal((await c.openNotification(r.id)).status,"unavailable");
  await c.addArea("Late","radius");await c.navigate("inbox");assert.deepEqual(c.snapshot().inbox,[]);
  const revoked=await c.revoke();assert.deepEqual(revoked.inbox,[]);assert.equal(revoked.inboxState.status,"denied");
  assert.deepEqual((await c.logout()).inbox,[]);
});
test("property-area receipts preserve matching scope, late response after logout cannot reappear",async()=>{
  let hold=false,resume,started;const waiting=new Promise(r=>{started=r;});
  const c=await setup({wrapTransport:fn=>async req=>{if(hold){hold=false;await new Promise(r=>{resume=r;started();});}return fn(req);}});
  await c.searchProperty("TEST 1:1");await c.previewProperty("fixture-property-north",500);
  const added=await c.confirmProperty("fixture-property-north",500),areaId=added.selected;
  await c.navigate("inbox");const s=await play(c);assert.equal(s.inbox.length,5);
  assert.equal(s.inbox.filter(x=>x.areaId===areaId).length,3);
  assert.equal(s.inbox.filter(x=>x.areaId===areaId&&x.label.endsWith("nära")).length,1);
  hold=true;const pending=c.openNotification(s.inbox[0].id);await waiting;
  await c.logout();resume();assert.deepEqual(await pending,{status:"superseded"});assert.deepEqual(c.snapshot().inbox,[]);
});
