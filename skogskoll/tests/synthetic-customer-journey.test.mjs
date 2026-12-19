import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { createClient } from "./browser/supabase-fixture.mjs";
import { createWatchAreaRepository } from "../src/watch-area-repository.mjs";
import { createLocalMatchPreview } from "../src/watch-area-preview.mjs";
import { mapWorkerScanToSnapshotEnvelope } from "../src/snapshot-envelope-adapter.mjs";
import { buildFeedEvents } from "../src/change-feed-contract.mjs";

// Test-only composition of existing client/contract components. No runtime
// customer feed, actual map renderer, database, network or notification service.
const credentials = { email: "fixture@example.invalid", password: "fixture-only-not-a-password" };
const source = "synthetic:harvest-notifications";
const rights = "fixture-only:synthetic-rights-not-a-real-approval";
const meta = {
  product: "synthetic-harvest", endpoint: "https://fixture.invalid/never-called",
  layer: "fixture", query_definition: "synthetic scope", coverage_key: "synthetic-area-v1",
  schema_version: "1", identity_version: "fixture-v1",
  customer_visibility: "approved", rights_evidence_ref: rights
};
function record(id, coordinates, label) {
  const geometry = { type: "Point", coordinates };
  return { source_id: id, geometry, label, content_hash:
    createHash("sha256").update(JSON.stringify({geometry,label})).digest("hex") };
}
const baselineRecords = [record("changed-near", [0.01,0.01], "synthetic old"),
  record("unchanged", [0.02,0.02], "synthetic same"), record("absent", [0,0], "synthetic absent")];
const afterRecords = [record("changed-near", [0.01,0.01], "synthetic updated"),
  baselineRecords[1], record("new-near", [0.03,0.03], "synthetic new"),
  record("new-far", [2,2], "synthetic distant")];
function snapshot(day, records, { partial = false, overrides = {} } = {}) {
  const date = "2026-01-" + String(day).padStart(2,"0") + "T10:00:00Z";
  const count = records.length;
  const fetched = partial ? Math.max(0,count-1) : count;
  const result = mapWorkerScanToSnapshotEnvelope({
    pollRun: {id:"fixture-run-"+day, source, status:partial?"warning":"success", fetched_count:fetched, finished_at:date},
    scanSession: {id:"fixture-scan-"+day, source, status:partial?"running":"complete",
      source_count:count, fetched_count:fetched, next_offset:fetched, completed_at:date},
    metadata: {...meta,...overrides}
  });
  assert.equal(result.valid,true);
  return result.envelope;
}
function pair(previous, current, previousRecords=baselineRecords, currentRecords=afterRecords) {
  return buildFeedEvents({previousSnapshot:previous,currentSnapshot:current,previousRecords,currentRecords});
}
function memoryStorage() {
  const values = new Map();
  return { getItem: key => values.get(key) ?? null, setItem: (key,value) => values.set(key,String(value)) };
}
const near = {name:"SYNTHETIC home",type:"radius",center:[0,0],radiusM:10000};
const distant = {name:"SYNTHETIC remote",type:"radius",center:[5,5],radiusM:10000};

test("synthetic journey uses real repository, snapshot adapter, event classifier and local match preview", async()=>{
  const client = createClient(), repo = createWatchAreaRepository(client);
  const authEvents = [];
  client.auth.onAuthStateChange((event,session)=>authEvents.push([event,Boolean(session)]));
  await assert.rejects(repo.list(),/Authentication required/);
  await client.auth.signInWithPassword(credentials);
  assert.deepEqual(await repo.list(),[]);
  const area = await repo.create(near);
  const other = await repo.create(distant);
  assert.equal((await repo.list()).length,2);

  const first = snapshot(1,baselineRecords);
  const baseline = buildFeedEvents({previousSnapshot:null,currentSnapshot:first,currentRecords:baselineRecords});
  assert.equal(baseline.eligible,true);
  assert.equal(baseline.baseline,true);
  assert.deepEqual(baseline.events,[]);

  const current = snapshot(3,afterRecords);
  const feed = pair(first,current);
  assert.equal(feed.eligible,true);
  assert.deepEqual(feed.events.map(e=>[e.source_id,e.event_type]),[
    ["changed-near","changed"],["new-near","first_seen"],["new-far","first_seen"]]);
  for(const event of feed.events) {
    assert.equal(event.source,source);
    assert.equal(event.snapshot_id,current.snapshot_id);
    assert.equal(event.run_id,current.run_id);
    assert.equal(event.detected_at,current.captured_at);
    assert.equal(event.source_event_at,null);
    assert.equal(event.source_published_at,null);
    assert.equal(event.rights_evidence_ref,rights);
  }

  // This join is only a fixture projection. Real read model, owner/rights
  // enforcement, event-map/history rendering and stable event IDs are absent.
  const preview = createLocalMatchPreview({storage:memoryStorage()});
  preview.saveObservations(feed.events.map(e=>{
    const row=afterRecords.find(r=>r.source_id===e.source_id);
    assert.equal(e.content_hash,row.content_hash);
    return {sourceId:e.source_id,geometry:row.geometry,label:row.label,eventType:e.event_type};
  }));
  const matched = preview.run({areas:await repo.list()});
  assert.deepEqual(matched.map(x=>[x.areaId,x.observationId,x.eventType]),[
    [area.id,"changed-near","changed"],[area.id,"new-near","first_seen"]]);
  await repo.update(area.id,{...near,name:"SYNTHETIC renamed"});
  assert.ok(preview.run({areas:await repo.list()}).every(x=>x.areaName==="SYNTHETIC renamed"));
  await repo.remove(area.id);
  assert.deepEqual(preview.run({areas:await repo.list()}),[]);
  assert.equal((await repo.list())[0].id,other.id);
  await client.auth.signOut();
  await assert.rejects(repo.list(),/Authentication required/);
  assert.deepEqual(authEvents,[["SIGNED_IN",true],["SIGNED_OUT",false]]);
});

test("incomplete intermediate run cannot produce events and never replaces the complete baseline",()=>{
  const first=snapshot(1,baselineRecords), incomplete=snapshot(2,afterRecords,{partial:true});
  assert.equal(incomplete.status,"partial");
  const failed=pair(first,incomplete);
  assert.equal(failed.eligible,false);
  assert.deepEqual(failed.events,[]);
  const later=pair(first,snapshot(3,afterRecords));
  assert.equal(later.eligible,true);
  assert.deepEqual(later.events.map(e=>e.source_id),["changed-near","new-near","new-far"]);
});

test("both current and previous rights must be approved even for complete synthetic snapshots",()=>{
  const first=snapshot(1,baselineRecords), current=snapshot(3,afterRecords);
  for(const denied of [{customer_visibility:"not_assessed"}, {rights_evidence_ref:null}]) {
    const noCurrent=pair(first,snapshot(3,afterRecords,{overrides:denied}));
    const noPrevious=pair(snapshot(1,baselineRecords,{overrides:denied}),current);
    for(const result of [noCurrent,noPrevious]) {
      assert.equal(result.eligible,false);
      assert.deepEqual(result.events,[]);
      assert.ok(result.reasons.some(x=>x.endsWith("_rights_not_approved")));
    }
  }
});

test("adapter endpoint/query key is enforced; missing or changed metadata fails closed",()=>{
  const first=snapshot(1,baselineRecords), current=snapshot(3,afterRecords);
  for(const overrides of [{endpoint:"https://another.invalid/never-called"},{query_definition:"different synthetic scope"}]) {
    const changed=snapshot(3,afterRecords,{overrides});
    assert.notEqual(changed.comparability_key,first.comparability_key);
    const result=pair(first,changed);
    assert.equal(result.eligible,false);
    assert.deepEqual(result.events,[]);
    assert.ok(result.reasons.includes("incompatible_comparability_key"));
  }
  const {comparability_key:ignored,...missing}=current;
  assert.equal(pair(first,missing).eligible,false);
  assert.equal(pair(first,{...current,comparability_key:null}).eligible,false);
  assert.equal(pair(first,{...current,endpoint:"https://another.invalid/never-called"}).eligible,false);
  assert.equal(pair(first,{...current,query_definition:"different synthetic scope"}).eligible,false);
  assert.equal(pair(first,current).eligible,true);
});
