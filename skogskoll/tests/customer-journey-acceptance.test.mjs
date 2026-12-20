import test from "node:test";
import assert from "node:assert/strict";
import {createWorkspace} from "./browser/customer-journey/workspace.mjs";

const days=["2026-01-01","2026-01-02","2026-01-03"];
const property="fixture-property-north";
const ids=s=>s.feed.map(e=>e.eventId);
function parity(s,n){
  assert.equal(s.feed.length,n);
  assert.deepEqual(s.feed,s.map);
  assert.deepEqual(s.feed,s.history);
  assert.equal(new Set(ids(s)).size,n);
}
function cleared(s){
  parity(s,0);
  assert.equal(s.detail,null);
  assert.deepEqual(s.inbox,[]);
  assert.equal(s.propertyPreview,null);
}
async function watch(c){
  const search=await c.searchProperty("TEST 1:1");
  assert.deepEqual(search.propertySearch.candidates.map(p=>p.id),[property,"fixture-property-south"]);
  assert.equal(search.areas.length,0);
  const preview=await c.previewProperty(property,500);
  assert.equal(preview.propertyPreview.partCount,2);
  assert.equal(preview.areas.length,0);
  const s=await c.confirmProperty(property,500);
  assert.equal(s.areas.length,1);
  assert.equal(s.areas[0].property.bufferM,500);
  assert.deepEqual(s.areas[0].geometry,preview.propertyPreview.geometry);
  assert.deepEqual(s.areas[0].geometry,s.areas[0].property.geometry);
  return s.selected;
}
async function replay(c){
  await c.navigate("inbox");
  const baseline=await c.processInboxDay(days[0]);
  assert.equal(baseline.inboxState.status,"complete");
  assert.deepEqual(baseline.inbox,[]);
  const partial=await c.processInboxDay(days[1]);
  assert.equal(partial.inboxState.status,"partial");
  assert.deepEqual(partial.inbox,[]);
  const complete=await c.processInboxDay(days[2]);
  assert.equal(complete.inboxState.status,"new");
  assert.equal(complete.inbox.length,3);
  assert.equal(new Set(complete.inbox.map(r=>r.id)).size,3);
  assert.ok(complete.inbox.every(r=>!r.read));
  assert.deepEqual((await c.processInboxDay(days[2])).inbox,complete.inbox);
  return complete.inbox;
}
test("V1 acceptance: property-first full journey, historical comparison, inbox, logout and second customer",async()=>{
  const c=createWorkspace();
  cleared(await c.state());
  assert.equal((await c.login("A")).account,"A");
  const area=await watch(c);
  const today=await c.navigate("overview");
  assert.equal(today.status,"ready");parity(today,3);
  assert.equal(today.feed.filter(e=>e.label.endsWith("nära")).length,1);
  const baseline=await c.chooseDay(days[0]);
  assert.equal(baseline.status,"baseline");parity(baseline,0);
  const partial=await c.chooseDay(days[1]);
  assert.equal(partial.status,"unavailable");parity(partial,0);
  const restored=await c.chooseDay(days[2]);
  assert.deepEqual(restored.feed,today.feed);parity(restored,3);
  assert.deepEqual((await c.navigate("inbox")).inbox,[]);
  const receipts=await replay(c);
  assert.ok(receipts.every(r=>r.areaId===area&&r.day===days[2]));
  const near=receipts.find(r=>r.label.endsWith("nära"));
  assert.ok(near);
  const opened=await c.openNotification(near.id);
  assert.equal(opened.selected,area);assert.equal(opened.day,days[2]);
  assert.equal(opened.view,"overview");parity(opened,3);
  assert.deepEqual(opened.detail,today.feed.find(e=>e.label===near.label));
  await c.navigate("inbox");
  const read=await c.markNotificationRead(near.id);
  assert.equal(read.inbox.filter(r=>r.read).length,1);
  const loggedOut=await c.logout();
  assert.equal(loggedOut.account,null);assert.deepEqual(loggedOut.areas,[]);
  assert.equal(loggedOut.selected,null);assert.equal(loggedOut.propertySearch,null);
  cleared(loggedOut);
  const denied=await c.openNotification(near.id);
  assert.equal(denied.account,null);cleared(denied);

  const b=await c.login("B");
  assert.equal(b.account,"B");assert.deepEqual(b.areas,[]);cleared(b);
  assert.equal((await c.select(area)).status,"unavailable");
  assert.equal((await c.openNotification(near.id)).status,"unavailable");
  const bArea=await watch(c);
  assert.notEqual(bArea,area);
  const bToday=await c.navigate("overview");parity(bToday,3);
  assert.ok(ids(bToday).every(id=>!ids(today).includes(id)));
  assert.equal((await c.openDetail(opened.detail.eventId)).detail,null);
  assert.deepEqual((await c.navigate("inbox")).inbox,[]);
  const bReceipts=await replay(c);
  assert.ok(bReceipts.every(r=>r.areaId===bArea&&!receipts.some(a=>a.id===r.id)));
  await c.logout();
  await c.login("A");
  const own=await c.navigate("inbox");
  assert.deepEqual(own.inbox,read.inbox);
  assert.deepEqual(own.areas.map(a=>a.id),[area]);
});
test("V1 acceptance: delayed property notification cannot restore customer A after switching to B",{timeout:5000},async()=>{
  let hold=false,resume,started;
  const waiting=new Promise(r=>{started=r;});
  const c=createWorkspace({wrapTransport:fn=>async req=>{
    if(hold && req.url.includes("/events/")){
      hold=false;await new Promise(r=>{resume=r;started();});
    }
    return fn(req);
  }});
  await c.login("A");await watch(c);
  const receipts=await replay(c);
  hold=true;
  const pending=c.openNotification(receipts[0].id);
  await waiting;
  try{
    const b=await c.login("B");
    assert.equal(b.account,"B");cleared(b);assert.deepEqual(b.areas,[]);
  }finally{resume();}
  assert.deepEqual(await pending,{status:"superseded"});
  assert.equal(c.snapshot().account,"B");cleared(c.snapshot());
});

