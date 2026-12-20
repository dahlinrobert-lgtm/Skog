import test from "node:test";
import assert from "node:assert/strict";
import {searchSyntheticProperties,previewSyntheticProperty,matchSyntheticPropertyPoint} from "./browser/customer-journey/property-fixture.mjs";
import {createWorkspace} from "./browser/customer-journey/workspace.mjs";
const north="fixture-property-north",south="fixture-property-south";
test("catalogue separates ambiguous designation, municipality and honest empty",()=>{
  const results=searchSyntheticProperties(" test 1:1 ");
  assert.equal(results.status,"ok");assert.deepEqual(results.candidates.map(c=>c.id),[north,south]);
  assert.deepEqual(searchSyntheticProperties("TEST NORR 1:1").candidates.map(c=>c.id),[north]);
  assert.deepEqual(searchSyntheticProperties("TEST 9:9").candidates,[]);
  assert.equal(searchSyntheticProperties("other address").status,"invalid");
});
test("multi-part geometry unchanged and point relations distinguish boundary and proximity",()=>{
  const a=previewSyntheticProperty(north,0),b=previewSyntheticProperty(north,500);
  assert.equal(a.geometry.type,"MultiPolygon");assert.equal(a.geometry.coordinates.length,2);
  assert.deepEqual(a.geometry,b.geometry);
  assert.equal(matchSyntheticPropertyPoint([.01,.01],a).relation,"inside");
  assert.equal(matchSyntheticPropertyPoint([2,2],a).relation,"inside");
  assert.equal(matchSyntheticPropertyPoint([.028,.01],a).relation,"boundary");
  assert.equal(matchSyntheticPropertyPoint([.033,.01],b).distanceM,500);
  assert.equal(matchSyntheticPropertyPoint([.033,.01],b).relation,"nearby");
  assert.equal(matchSyntheticPropertyPoint([.03301,.01],b).relation,"outside");
  assert.equal(matchSyntheticPropertyPoint([.03,.03],a).relation,"outside");
  assert.equal(matchSyntheticPropertyPoint([.03,.03],b).relation,"nearby");
  for(const n of [-1,501,2.5,"500",NaN])assert.equal(previewSyntheticProperty(north,n),null);
  b.geometry.coordinates.pop();assert.equal(matchSyntheticPropertyPoint([.01,.01],b).status,"unavailable");
});
async function create(c,id,buffer){
  await c.searchProperty("TEST 1:1");await c.previewProperty(id,buffer);
  return c.confirmProperty(id,buffer);
}
test("explicit selection, preview and confirm creates original multi-part area and coherent projections",async()=>{
  const c=createWorkspace();await c.login("A");
  const s=await c.searchProperty("TEST 1:1");assert.equal(s.areas.length,0);assert.equal(s.propertySearch.candidates.length,2);
  const p=await c.previewProperty(north,0);assert.equal(p.areas.length,0);assert.equal(p.propertyPreview.partCount,2);
  const a=await c.confirmProperty(north,0);assert.equal(a.areas.length,1);assert.equal(a.areas[0].geometry.coordinates.length,2);
  assert.equal(a.feed.length,2);assert.ok(a.feed.every(e=>e.label.endsWith("inom")));
  assert.deepEqual(a.feed,a.history);assert.deepEqual(a.feed,a.map);
  const b=await create(c,north,500);assert.equal(b.areas.length,2);assert.equal(b.feed.length,3);
  assert.equal(b.feed.filter(e=>e.label.endsWith("nära")).length,1);assert.deepEqual(b.feed,b.map);
  const d=await c.openDetail(b.feed.find(e=>e.label.endsWith("nära")).eventId);assert.ok(d.detail.label.endsWith("nära"));
  assert.deepEqual((await c.chooseDay("2026-01-02")).feed,[]);
});
test("invalid or stale preview and mismatched confirmation never creates area",async()=>{
  const c=createWorkspace();await c.login("A");
  await c.searchProperty("TEST NORR 1:1");
  assert.equal((await c.previewProperty(south,0)).propertyPreview,null);
  await c.previewProperty(north,501);assert.equal((await c.confirmProperty(north,501)).areas.length,0);
  await c.searchProperty("TEST 1:1");await c.previewProperty(north,0);
  assert.equal((await c.confirmProperty(north,500)).areas.length,0);
  await create(c,north,0);assert.equal((await c.confirmProperty(north,0)).areas.length,1);
});
test("account change and revocation clear pending selection; property metadata isolated",async()=>{
  const c=createWorkspace();await c.login("A");const a=await create(c,north,500);
  await c.searchProperty("TEST 1:1");await c.previewProperty(south,0);
  let b=await c.login("B");assert.equal(b.propertyPreview,null);assert.deepEqual(b.areas,[]);
  assert.equal((await c.confirmProperty(south,0)).areas.length,0);
  await c.login("A");let own=await c.select(a.selected);assert.equal(own.areas[0].property.bufferM,500);
  await c.searchProperty("TEST 1:1");await c.previewProperty(south,0);
  own=await c.revoke();assert.equal(own.propertyPreview,null);assert.deepEqual(own.feed,[]);
  assert.equal((await c.confirmProperty(south,0)).areas.length,1);
  assert.equal((await c.searchProperty("TEST")).propertySearch.status,"denied");
});
