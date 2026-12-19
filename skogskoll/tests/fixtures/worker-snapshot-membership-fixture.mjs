// Proposed immutable per-scan membership receipt, test-only. Existing scan_seen_ids
// does NOT contain content hashes or history IDs. No database or production writes.
import { createHash } from "node:crypto";
import { contentHash, canonicalize } from "../../src/observation-core.mjs";
import { mapWorkerScanToSnapshotEnvelope } from "../../src/snapshot-envelope-adapter.mjs";
import { fixtureRecordDigest } from "./durable-baseline-fixture.mjs";

const MAX=2000;
const text=v=>typeof v==="string" && v.length>0 && v.length<=2048 && v.trim()===v;
const sha=v=>typeof v==="string" && /^[a-f0-9]{64}$/.test(v);
const time=v=>typeof v==="string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(v) &&
  Number.isFinite(Date.parse(v)) && new Date(v).toISOString()===v.replace("Z",".000Z");
const object=v=>v!==null && typeof v==="object" && Object.getPrototypeOf(v)===Object.prototype;
const exact=(v,k)=>object(v) && JSON.stringify(Object.keys(v).sort())===JSON.stringify([...k].sort());
const canonical=v=>JSON.stringify(canonicalize(v));
const same=(a,b)=>canonical(a)===canonical(b);
const require=v=>{if(!v) throw Error("unverified membership");};
const rows=v=>Array.isArray(v) && v.length<=MAX;
const unique=(m,k,v)=>{require(!m.has(k));m.set(k,v);};
const sort=(a,b)=>a.source_id<b.source_id?-1:a.source_id>b.source_id?1:0;
const historyKey=v=>typeof v==="string" && /^[1-9][0-9]{0,18}$/.test(v);

// Trusted receipt is captured atomically with scan pages in the *proposed* model.
// Hash is for consistency, not authentication or a recovery of missing evidence.
export function fixtureMembershipDigest(envelope,members) {
  require(rows(members));
  return createHash("sha256").update(canonical(["worker-membership-fixture-v1",envelope,[...members].sort(sort)])).digest("hex");
}

const registryFields=["snapshot_id","run_id","scan_session_id","source","product","endpoint","layer","captured_at",
  "status","coverage_key","schema_version","identity_version","comparability_key","customer_visibility","rights_evidence_ref"];
const memberFields=["snapshot_id","scan_session_id","run_id","source_id","content_hash","history_id"];
const historyFields=["id","source","source_id","poll_run_id","observed_at","event_type","content_hash","attributes","geom"];
function validPayload(h) {
  // Narrow JSON primitive attributes + exact 2D point; no PostGIS conversion proof.
  return object(h.attributes) && Object.keys(h.attributes).length<=32 &&
    Object.values(h.attributes).every(v=>v===null || typeof v==="boolean" ||
      (typeof v==="string" && v.length<=512) || (typeof v==="number" && Number.isFinite(v) && !Object.is(v,-0))) &&
    exact(h.geom,["type","coordinates"]) && h.geom.type==="Point" &&
    Array.isArray(h.geom.coordinates) && h.geom.coordinates.length===2 &&
    h.geom.coordinates.every(v=>Number.isFinite(v) && !Object.is(v,-0)) &&
    Math.abs(h.geom.coordinates[0])<180 && Math.abs(h.geom.coordinates[1])<80;
}

export function mapWorkerMembershipFixture(input) {
  try {
    require(exact(input,["registry","pollRun","scanSession","seen","members","history","receipt"]));
    const {registry,pollRun,scanSession,seen,members,history,receipt}=input;
    require(exact(registry,[...registryFields,"envelope"]) && object(pollRun) && object(scanSession) &&
      object(scanSession.diagnostics?.snapshot_metadata) &&
      same(scanSession.diagnostics.snapshot_metadata,pollRun.diagnostics?.snapshot_metadata));
    const metadata=scanSession.diagnostics.snapshot_metadata;
    const mapped=mapWorkerScanToSnapshotEnvelope({pollRun,scanSession,metadata});
    const e=mapped.envelope;
    require(mapped.valid && e.status==="complete" && time(e.captured_at) &&
      time(pollRun.finished_at) && pollRun.finished_at===e.captured_at &&
      scanSession.poll_run_id===pollRun.id && e.source.startsWith("synthetic:") &&
      e.endpoint.startsWith("https://fixture.invalid/") && e.customer_visibility==="approved" &&
      typeof e.rights_evidence_ref==="string" && e.rights_evidence_ref.startsWith("fixture-only:") &&
      same(e,registry.envelope));
    for(const k of registryFields) require(registry[k]===(k==="scan_session_id"?scanSession.id:e[k]));
    const count=scanSession.source_count;
    require(Number.isSafeInteger(count) && count>0 && count<=MAX &&
      rows(seen) && rows(members) && rows(history) && seen.length===count && members.length===count &&
      exact(receipt,["snapshot_id","count","membership_sha256"]) &&
      receipt.snapshot_id===e.snapshot_id && receipt.count===count &&
      sha(receipt.membership_sha256) && receipt.membership_sha256===fixtureMembershipDigest(e,members));
    const seenIds=new Map(), offsets=new Map(), byHist=new Map(), byMember=new Map();
    for(const row of seen) {
      require(exact(row,["scan_id","source_id","first_offset"]) && row.scan_id===scanSession.id &&
        text(row.source_id) && Number.isSafeInteger(row.first_offset) && row.first_offset>=0 && row.first_offset<count);
      unique(seenIds,row.source_id,row); unique(offsets,row.first_offset,row);
    }
    for(const h of history) {
      require(exact(h,historyFields) && historyKey(h.id) && text(h.source) && text(h.source_id) &&
        text(h.poll_run_id) && time(h.observed_at) && ["baseline","inserted","changed","unchanged"].includes(h.event_type) &&
        sha(h.content_hash) && validPayload(h) && contentHash({properties:h.attributes,geometry:h.geom})===h.content_hash);
      unique(byHist,h.id,h);
    }
    const records=[], bindings=[];
    for(const m of [...members].sort(sort)) {
      require(exact(m,memberFields) && m.snapshot_id===e.snapshot_id && m.scan_session_id===scanSession.id &&
        m.run_id===pollRun.id && seenIds.has(m.source_id) && sha(m.content_hash) && historyKey(m.history_id));
      unique(byMember,m.source_id,m);
      const h=byHist.get(m.history_id);
      require(h && h.source===e.source && h.source_id===m.source_id && h.content_hash===m.content_hash &&
        h.observed_at<=e.captured_at);
      // The exact receipt proves re-observation. History is content storage only;
      // its original poll_run_id/event_type do not assert snapshot completeness.
      records.push({source_id:m.source_id,content_hash:m.content_hash,source_event_at:null,source_published_at:null});
      bindings.push({snapshot_id:e.snapshot_id,run_id:e.run_id,source_id:m.source_id,
        content_hash:m.content_hash,history_id:h.id,geometry:structuredClone(h.geom)});
    }
    return {status:"ok",envelope:e,records,pin:{count,records_sha256:fixtureRecordDigest(records)},bindings};
  } catch { return {status:"hold"}; }
}
