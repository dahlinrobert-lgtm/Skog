// Offline synthetic test fixture ONLY. No production data, migrations,
// browser imports, network, customer delivery or independent archive.
import { DatabaseSync } from "node:sqlite";
import { createHash } from "node:crypto";
import { closeSync, existsSync, lstatSync, openSync } from "node:fs";
import { isAbsolute } from "node:path";
import { buildFeedEvents } from "../../src/change-feed-contract.mjs";
import { buildComparabilityKey } from "../../src/snapshot-envelope-adapter.mjs";

const MAX_RECORDS = 10000, MAX_SNAPSHOTS = 64;
const text = v => typeof v === "string" && v.length > 0 && v.length <= 2048 && v.trim() === v;
const sha = v => typeof v === "string" && /^[a-f0-9]{64}$/.test(v);
const hash = v => createHash("sha256").update(v, "utf8").digest("hex");
const check = (v, reason) => { if (!v) throw new Error(reason); };
const object = v => v !== null && typeof v === "object" && !Array.isArray(v);
const keys = (v, expected) => object(v) &&
  JSON.stringify(Object.keys(v).sort()) === JSON.stringify([...expected].sort());
const fields = ["snapshot_id","run_id","source","product","endpoint","layer","query_definition",
  "captured_at","status","coverage_key","schema_version","identity_version","comparability_key",
  "customer_visibility","rights_evidence_ref","diagnostics"];
const diagFields = ["scan_session_id","scan_status","poll_run_status","source_count","fetched_count",
  "next_offset","poll_run_fetched_count","completeness_reasons"];

function canonical(v) {
  if (Array.isArray(v)) return "[" + v.map(canonical).join(",") + "]";
  if (object(v)) return "{" + Object.keys(v).sort().map(k => JSON.stringify(k)+":"+canonical(v[k])).join(",") + "}";
  return JSON.stringify(v);
}

function normalized(rows) {
  check(Array.isArray(rows) && rows.length > 0 && rows.length <= MAX_RECORDS, "record_budget");
  const seen = new Set();
  const result = rows.map(r => {
    check(keys(r,["source_id","content_hash","source_event_at","source_published_at"]) &&
      text(r.source_id) && sha(r.content_hash) && r.source_event_at === null &&
      r.source_published_at === null && !seen.has(r.source_id), "invalid_or_duplicate_record");
    seen.add(r.source_id);
    return {source_id:r.source_id,content_hash:r.content_hash,source_event_at:null,source_published_at:null};
  });
  return result.sort((a,b)=>a.source_id < b.source_id ? -1 : a.source_id > b.source_id ? 1 : 0);
}

// A caller-supplied digest is a consistency check, not an authenticity proof.
export function fixtureRecordDigest(rows) { return hash(canonical(normalized(rows))); }

function prepare(envelope, records, pin) {
  check(keys(envelope, fields) && keys(envelope.diagnostics,diagFields), "envelope_shape");
  const e = envelope, d = e.diagnostics;
  check(fields.filter(k=>k!=="diagnostics").every(k=>text(e[k])), "envelope_field");
  check(e.source.startsWith("synthetic:") && e.endpoint.startsWith("https://fixture.invalid/") &&
    e.rights_evidence_ref.startsWith("fixture-only:") && e.customer_visibility==="approved", "fixture_rights");
  check(e.status==="complete" && d.scan_status==="complete" && d.poll_run_status==="success" &&
    Array.isArray(d.completeness_reasons) && d.completeness_reasons.length===0 &&
    text(d.scan_session_id) && e.snapshot_id==="skogskoll-worker:"+e.run_id+":"+d.scan_session_id,
    "incomplete_or_wrong_identity");
  check(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(e.captured_at) &&
    Number.isFinite(Date.parse(e.captured_at)) &&
    new Date(e.captured_at).toISOString()===e.captured_at.replace("Z",".000Z"), "capture_time_invalid");
  check(e.comparability_key===buildComparabilityKey({source:e.source,metadata:e}), "bad_comparability_key");
  const r = normalized(records);
  check(keys(pin,["count","records_sha256"]) && Number.isSafeInteger(pin.count) &&
    pin.count===r.length && [d.source_count,d.fetched_count,d.next_offset,d.poll_run_fetched_count].every(n=>n===pin.count)
    && sha(pin.records_sha256) && fixtureRecordDigest(r)===pin.records_sha256, "count_or_digest_mismatch");
  const payload = JSON.parse(canonical({envelope:e,records:r,pin}));
  return {payload, payload_sha256:hash(canonical(payload))};
}

function derive(previous, payload, known) {
  const {envelope,records} = payload;
  const r = buildFeedEvents({previousSnapshot:previous?.envelope??null,currentSnapshot:envelope,
    previousRecords:previous?.records,currentRecords:records});
  check(r.eligible, "comparison_not_eligible:"+r.reasons.join(","));
  // A reappearance after an observation gap is not a verified new application.
  // Suppress that candidate even when its hash changed during the gap.
  let suppressed=0;
  const events=[];
  for(const event of r.events) {
    if(event.event_type==="first_seen" && known.has(event.source_id)) { suppressed++; continue; }
    events.push({...event,event_id:hash(canonical(event))});
  }
  return {events, suppressed, baseline:r.baseline};
}

const DDL = `
CREATE TABLE fixture_meta (id INTEGER PRIMARY KEY CHECK(id=1), version TEXT NOT NULL);
INSERT INTO fixture_meta VALUES(1,'synthetic-baseline-v1');
CREATE TABLE commits (
 seq INTEGER PRIMARY KEY, snapshot_id TEXT NOT NULL UNIQUE, run_id TEXT NOT NULL UNIQUE,
 prior_head TEXT, payload TEXT NOT NULL, payload_sha TEXT NOT NULL,
 result TEXT NOT NULL, head TEXT NOT NULL UNIQUE
);
CREATE TRIGGER commits_no_update BEFORE UPDATE ON commits BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER commits_no_delete BEFORE DELETE ON commits BEGIN SELECT RAISE(ABORT,'immutable'); END;
`;

function openDB(path) {
  check(typeof path==="string" && isAbsolute(path) && existsSync(path) && lstatSync(path).isFile() &&
    !lstatSync(path).isSymbolicLink(), "fixture_file_missing_or_invalid");
  const db=new DatabaseSync(path);
  try {
    db.exec("PRAGMA busy_timeout=1000; PRAGMA synchronous=FULL;");
    check(db.prepare("PRAGMA journal_mode").get().journal_mode==="delete", "journal_mode_mismatch");
    return db;
  } catch(e) { db.close(); throw e; }
}

// Explicit creation, never auto-recreate a missing baseline.
export function createBaselineFixture(path) {
  check(typeof path==="string" && isAbsolute(path), "fixture_file_invalid");
  closeSync(openSync(path,"wx",0o600));
  const db=openDB(path);
  try { db.exec("BEGIN IMMEDIATE;"+DDL+"COMMIT;"); }
  finally { db.close(); }
}

function inspect(db) {
  check(db.prepare("PRAGMA quick_check").get().quick_check==="ok", "fixture_integrity");
  check(db.prepare("SELECT version FROM fixture_meta WHERE id=1").get()?.version==="synthetic-baseline-v1",
    "fixture_version");
  const rows=db.prepare("SELECT * FROM commits ORDER BY seq LIMIT ?").all(MAX_SNAPSHOTS+1);
  check(rows.length<=MAX_SNAPSHOTS,"snapshot_budget");
  let previous=null,head=null;
  const known=new Set(), events=[], observations=[], bySnapshot=new Map(), byRun=new Set();
  for(const [i,row] of rows.entries()) {
    const p=JSON.parse(row.payload);
    const prepared=prepare(p.envelope,p.records,p.pin);
    const result=derive(previous,prepared.payload,known);
    const expectedHead=hash(canonical([i+1,head,prepared.payload_sha256,result]));
    check(row.seq===i+1 && row.prior_head===head && row.snapshot_id===p.envelope.snapshot_id &&
      row.run_id===p.envelope.run_id && row.payload===canonical(prepared.payload) &&
      row.payload_sha===prepared.payload_sha256 && row.result===canonical(result) &&
      row.head===expectedHead && !bySnapshot.has(row.snapshot_id) && !byRun.has(row.run_id),
      "fixture_history_mismatch");
    previous=prepared.payload; head=row.head;
    bySnapshot.set(row.snapshot_id,{payload_sha:row.payload_sha,head});
    byRun.add(row.run_id); for(const rec of p.records) known.add(rec.source_id);
    events.push(...result.events);
    // Only receipts that have just passed immutable chain and comparison validation.
    const e=prepared.payload.envelope;
    observations.push({captured_at:e.captured_at,source:e.source,product:e.product,layer:e.layer,
      rights_evidence_ref:e.rights_evidence_ref,baseline:result.baseline});
  }
  return {head,previous,known,events,observations,bySnapshot,byRun,count:rows.length};
}

export function readBaselineFixture(path) {
  const db=openDB(path);
  try {
    db.exec("BEGIN;");
    const s=inspect(db);
    db.exec("COMMIT;");
    return {head:s.head, snapshot_id:s.previous?.envelope.snapshot_id??null,
      snapshots:s.count,events:s.events};
  } finally { db.close(); }
}

// Internal synthetic evidence, never a customer response. No raw records or even snapshot IDs.
// Reuses the same integrity-checked chain, not an independent inventory or an event-derived day index.
export function readBaselineObservationFixture(path) {
  const db=openDB(path);
  try {
    db.exec("BEGIN;");
    const s=inspect(db);
    db.exec("COMMIT;");
    return {head:s.head,observations:s.observations};
  } finally { db.close(); }
}

// expectedHead is a CAS against the last committed receipt, not just snapshot ID.
// beforeCommit is a test-only crash injection seam, never a production callback.
export function commitBaselineFixture(path,{expectedHead,envelope,records,pin,beforeCommit}) {
  const prepared=prepare(envelope,records,pin);
  const db=openDB(path);
  try {
    db.exec("BEGIN IMMEDIATE;");
    const s=inspect(db);
    const existing=s.bySnapshot.get(envelope.snapshot_id);
    if(existing) {
      check(existing.payload_sha===prepared.payload_sha256,"snapshot_reuse_conflict");
      db.exec("COMMIT;");
      return {status:"replay",head:s.head,events:[]};
    }
    check(!s.byRun.has(envelope.run_id),"run_reuse_conflict");
    check(expectedHead===s.head,"stale_head");
    check(s.count<MAX_SNAPSHOTS,"snapshot_budget");
    const result=derive(s.previous,prepared.payload,s.known);
    const next=hash(canonical([s.count+1,s.head,prepared.payload_sha256,result]));
    db.prepare("INSERT INTO commits VALUES(?,?,?,?,?,?,?,?)").run(
      s.count+1,envelope.snapshot_id,envelope.run_id,s.head,canonical(prepared.payload),
      prepared.payload_sha256,canonical(result),next);
    if(beforeCommit) beforeCommit();
    db.exec("COMMIT;");
    return {status:"committed",head:next,...result};
  } catch(e) {
    try { db.exec("ROLLBACK;"); } catch {}
    throw e;
  } finally { db.close(); }
}
