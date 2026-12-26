// Test-only projection of an independently pinned synthetic worker receipt.
// No DB, provider, event, or customer authority. A digest is not an attestation.
import { createHash } from "node:crypto";
import { SOURCE_ID } from "../../src/observation-core.mjs";
import { mapWorkerScanToSnapshotEnvelope, buildComparabilityKey } from "../../src/snapshot-envelope-adapter.mjs";

export const SOURCE_KEY = "skogsstyrelsen.harvest_notifications";
export const REGISTRY_BLOB = "0d9135d808f518a96d06c910eeae01b91a3beabb";
export const SCOPE = Object.freeze({
  product: "harvest_notifications",
  endpoint: "https://example.invalid/MapServer/0",
  layer: "0",
  query_definition: "synthetic-query-v1",
  coverage_key: "synthetic-bounded-scope-v1",
  schema_version: "synthetic-schema-v1",
  identity_version: "synthetic-identity-v1",
  customer_visibility: "not_assessed",
  rights_evidence_ref: null
});
const scopeKey = buildComparabilityKey({ source: SOURCE_ID, metadata: SCOPE });
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const reject = () => { throw new Error("invalid synthetic attempt evidence"); };
const shape = (x, keys) => {
  if (!x || Object.getPrototypeOf(x) !== Object.prototype ||
      Object.keys(x).sort().join("|") !== keys.split(" ").sort().join("|")) reject();
};
const canonical = x => Array.isArray(x) ? x.map(canonical) :
  x && typeof x === "object" ? Object.fromEntries(Object.keys(x).sort().map(k => [k, canonical(x[k])])) : x;
const equal = (a,b) => JSON.stringify(canonical(a)) === JSON.stringify(canonical(b));
const time = x => {
  if (typeof x !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(x) ||
      !Number.isFinite(Date.parse(x)) || new Date(x).toISOString() !== x) reject();
  return Date.parse(x);
};
const count = x => { if (!Number.isSafeInteger(x) || x < 0) reject(); return x; };
const id = x => { if (typeof x !== "string" || !/^fixture-[a-z0-9-]{1,60}$/.test(x)) reject(); return x; };

/**
 * externalPin must be independently supplied by the isolated test harness.
 * Never accept a digest embedded in the evidence. No live reader or attestation.
 */
export function projectPinnedHarvestAttempts(raw, externalPin) {
  if (!Buffer.isBuffer(raw) || !raw.length || raw.length > 128*1024 ||
      typeof externalPin !== "string" || !/^[a-f0-9]{64}$/.test(externalPin) ||
      sha(raw) !== externalPin) reject();
  let packet;
  try { packet = JSON.parse(raw.toString("utf8")); } catch { reject(); }
  // Exact canonical transport also rejects duplicate JSON keys and invalid UTF-8.
  if (!raw.equals(Buffer.from(JSON.stringify(canonical(packet))))) reject();
  shape(packet, "mode source_key registry_blob as_of attempts");
  if (packet.mode !== "synthetic" || packet.source_key !== SOURCE_KEY ||
      packet.registry_blob !== REGISTRY_BLOB || !Array.isArray(packet.attempts) ||
      packet.attempts.length > 32) reject();
  const cutoff = time(packet.as_of);
  let latest = null, complete = null, previousFinish = -Infinity;
  let previousStart = -Infinity;
  const runs = new Set(), scans = new Set();
  for (const entry of packet.attempts) {
    shape(entry, "poll_run scan_session seen_id_count registered_envelope");
    const p = entry.poll_run, s = entry.scan_session;
    shape(p, "id source status started_at finished_at fetched_count diagnostics");
    shape(s, "id poll_run_id source status completed_at source_count fetched_count next_offset diagnostics");
    shape(p.diagnostics, "mode snapshot_metadata");
    shape(s.diagnostics, "mode snapshot_metadata");
    if (runs.has(id(p.id)) || scans.has(id(s.id)) || s.poll_run_id !== p.id ||
        p.source !== SOURCE_ID || s.source !== SOURCE_ID ||
        !equal(p.diagnostics.snapshot_metadata,SCOPE) || !equal(s.diagnostics.snapshot_metadata,SCOPE) ||
        p.diagnostics.mode !== s.diagnostics.mode ||
        !["baseline","incremental"].includes(p.diagnostics.mode)) reject();
    runs.add(p.id); scans.add(s.id);
    const start = time(p.started_at);
    if (start <= previousStart || start < previousFinish || start > cutoff) reject();
    previousStart = start;
    const total = count(s.source_count), fetched = count(s.fetched_count);
    if (count(s.next_offset) !== fetched || count(entry.seen_id_count) !== fetched ||
        fetched > total || count(p.fetched_count) !== fetched) reject();
    const inProgress = s.status === "running" && ["running","warning"].includes(p.status);
    const success = s.status === "complete" && p.status === "success";
    const failure = ["failed","abandoned"].includes(s.status) && p.status === "failed";
    if (!inProgress && !success && !failure) reject();
    let status;
    if (inProgress) {
      if (p.finished_at !== null || s.completed_at !== null || entry.registered_envelope !== null) reject();
      previousFinish = Infinity; // No later attempt may follow an unresolved scan in this bounded replay.
      status = "partial";
    } else {
      const finish = time(p.finished_at);
      const captured = s.completed_at === null && failure ? finish : time(s.completed_at);
      if (finish < start || captured < start || captured > cutoff || finish > cutoff) reject();
      previousFinish = Math.max(finish,captured);
      const mapped = mapWorkerScanToSnapshotEnvelope({pollRun:p,scanSession:s,metadata:SCOPE});
      if (!mapped.valid || mapped.envelope.comparability_key !== scopeKey) reject();
      if (success) {
        if (mapped.envelope.status !== "complete" || fetched !== total ||
            entry.registered_envelope === null || !equal(entry.registered_envelope,mapped.envelope)) reject();
        // The separately pinned receipt models registration plus seen-ID count;
        // it does not prove these rows actually came from PostgreSQL.
        complete = mapped.envelope.captured_at;
        status = "complete";
      } else {
        if (mapped.envelope.status !== "failed" ||
            (entry.registered_envelope !== null && !equal(entry.registered_envelope,mapped.envelope))) reject();
        status = "failed";
      }
    }
    latest = { status, started_at:p.started_at, finished_at:p.finished_at };
  }
  return {
    mode:"synthetic_internal_only", source_key:SOURCE_KEY,
    latest_attempt:latest, last_complete_at:complete,
    source_date:null, freshness:null, whole_day_verified:false,
    snapshot_evidence_verified:false, customer_display_authorized:false,
    public_metadata_authorized:false, events:[], removals:[], alerts:[]
  };
}
