import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { SOURCE_ID } from "../src/observation-core.mjs";
import { mapWorkerScanToSnapshotEnvelope } from "../src/snapshot-envelope-adapter.mjs";
import { projectPinnedHarvestAttempts as project, SOURCE_KEY, REGISTRY_BLOB, SCOPE } from "./fixtures/pm025-harvest-attempt-evidence.mjs";

const canonical = x => Array.isArray(x) ? x.map(canonical) :
  x && typeof x === "object" ? Object.fromEntries(Object.keys(x).sort().map(k => [k,canonical(x[k])])) : x;
const bytes = x => Buffer.from(JSON.stringify(canonical(x)));
const hash = x => createHash("sha256").update(x).digest("hex");
const ts = (day,hour) => `2026-12-${String(day).padStart(2,"0")}T${String(hour).padStart(2,"0")}:00:00.000Z`;
function attempt(day, status="complete", mode="incremental", total=2) {
  const running = status === "partial", success = status === "complete";
  const fetched = success ? total : Math.min(1,total);
  const poll_run = { id:`fixture-run-${day}`, source:SOURCE_ID,
    status:running?"running":success?"success":"failed", started_at:ts(day,6),
    finished_at:running?null:ts(day,7), fetched_count:fetched,
    diagnostics:{ mode, snapshot_metadata:{...SCOPE} } };
  const scan_session = { id:`fixture-scan-${day}`, poll_run_id:poll_run.id, source:SOURCE_ID,
    status:running?"running":success?"complete":"failed", completed_at:running?null:ts(day,7),
    source_count:total, fetched_count:fetched, next_offset:fetched,
    diagnostics:{ mode, snapshot_metadata:{...SCOPE} } };
  return {poll_run,scan_session,seen_id_count:fetched,
    registered_envelope:running?null:mapWorkerScanToSnapshotEnvelope({pollRun:poll_run,scanSession:scan_session,metadata:SCOPE}).envelope};
}
const packet = (...attempts) => ({mode:"synthetic",source_key:SOURCE_KEY,registry_blob:REGISTRY_BLOB,as_of:ts(26,12),attempts});
// These pins are for isolated structural mutations, not independent evidence.
const isolated = p => { const raw=bytes(p); return project(raw,hash(raw)); };
const baseline = () => attempt(23,"complete","baseline");
const invalid = fn => {const p=packet(baseline(),attempt(24,"failed"));fn(p);assert.throws(()=>isolated(p),/invalid synthetic/);};

test("fixed independently specified synthetic receipt pin; any byte drift stops",()=>{
  const raw=bytes(packet(baseline(),attempt(24,"failed"),attempt(25,"partial")));
  const pin="4185817d4523ae9b37e25e93c11881707a2243c847ac2e9c5b6f57f3234a0285";
  assert.equal(hash(raw),pin);
  const r=project(raw,pin);
  assert.equal(r.latest_attempt.status,"partial");
  assert.equal(r.last_complete_at,ts(23,7));
  assert.throws(()=>project(Buffer.concat([raw,Buffer.from(" ")]),pin));
  assert.throws(()=>project(raw,"0".repeat(64)));
});
test("no receipt means unknown; partial first cannot create complete",()=>{
  assert.equal(isolated(packet()).latest_attempt,null);
  assert.equal(isolated(packet(attempt(23,"partial"))).last_complete_at,null);
});
test("baseline is quiet, failure retains complete, next complete advances",()=>{
  const b=isolated(packet(baseline()));
  assert.equal(b.last_complete_at,ts(23,7));
  assert.deepEqual(b.alerts,[]);
  assert.equal(isolated(packet(baseline(),attempt(24,"failed"))).last_complete_at,ts(23,7));
  const result=isolated(packet(baseline(),attempt(24,"failed"),attempt(25)));
  assert.equal(result.last_complete_at,ts(25,7));
  assert.deepEqual(result.events,[]);
});
test("zero counts may be internally complete but no removal or full-day claim",()=>{
  const r=isolated(packet(attempt(23,"complete","baseline",0)));
  assert.equal(r.last_complete_at,ts(23,7));
  assert.deepEqual(r.removals,[]);
  assert.equal(r.whole_day_verified,false);
});
test("count, membership count, registration and recomputed key must agree",()=>{
  for (const mutate of [
    p=>p.attempts[0].seen_id_count--,
    p=>p.attempts[0].scan_session.next_offset--,
    p=>p.attempts[0].registered_envelope=null,
    p=>p.attempts[0].registered_envelope.comparability_key="wrong",
    p=>p.attempts[0].registered_envelope.captured_at=ts(24,7),
    p=>p.attempts[0].poll_run.fetched_count--
  ]) invalid(mutate);
});
test("source, registry, start metadata and foreign scope substitution denied",()=>{
  for (const mutate of [
    p=>p.source_key="skogsstyrelsen.volume.omdrev3",
    p=>p.registry_blob="0".repeat(40),
    p=>p.attempts[0].scan_session.source="another",
    p=>p.attempts[0].scan_session.poll_run_id="fixture-other",
    p=>p.attempts[0].poll_run.diagnostics.snapshot_metadata.layer="1",
    p=>p.attempts[0].scan_session.diagnostics.snapshot_metadata.coverage_key="other",
    p=>p.attempts[0].poll_run.diagnostics.snapshot_metadata.customer_visibility="approved",
    p=>p.attempts[0].registered_envelope.customer_visibility="approved"
  ]) invalid(mutate);
});
test("duplicate IDs, nonmonotone sequence, overlap and future evidence denied",()=>{
  for (const mutate of [
    p=>p.attempts.reverse(),
    p=>p.attempts[1].poll_run.id=p.attempts[0].poll_run.id,
    p=>p.attempts[1].scan_session.id=p.attempts[0].scan_session.id,
    p=>p.attempts[1].poll_run.started_at=ts(23,6),
    p=>p.as_of=ts(23,6),
    p=>p.attempts[0].poll_run.started_at="2026-02-31T06:00:00.000Z"
  ]) invalid(mutate);
  assert.throws(()=>isolated(packet(attempt(23,"partial"),attempt(24))));
});
test("unregistered, incomplete or contradictory success rejected",()=>{
  invalid(p=>p.attempts[0].scan_session.status="running");
  invalid(p=>p.attempts[0].scan_session.source_count=3);
  invalid(p=>p.attempts[0].poll_run.status="warning");
  const p=packet(attempt(23,"partial"));p.attempts[0].registered_envelope=baseline().registered_envelope;
  assert.throws(()=>isolated(p));
});
test("strict transport and scope, no authority or internal receipt in result",()=>{
  const p=packet(baseline());const r=isolated(p);
  assert.equal(r.snapshot_evidence_verified,false);
  assert.equal(r.customer_display_authorized,false);
  assert.equal(r.public_metadata_authorized,false);
  assert.equal(r.source_date,null);assert.equal(r.freshness,null);
  assert.ok(!JSON.stringify(r).includes("fixture-run"));
  const duplicate=Buffer.from('{"mode":"synthetic",'+bytes(p).toString().slice(1));
  assert.throws(()=>project(duplicate,hash(duplicate)));
  invalid(p=>p.extra="unexpected");
  assert.throws(()=>project(Buffer.alloc(128*1024+1),"0".repeat(64)));
});
