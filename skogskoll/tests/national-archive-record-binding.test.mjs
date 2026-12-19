import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { archiveFixture } from "./national-archive-fixture.mjs";
import { bindNationalArchiveRecords as bind, buildNationalArchiveFeed as feed } from "../src/national-archive-record-binding.mjs";
import { buildFeedEvents, evaluateSnapshotPair } from "../src/change-feed-contract.mjs";

const root = fileURLToPath(new URL("../../", import.meta.url));
const python = `
import json, sys
from scripts.monitor_national import canonical_hash
from scripts.national_archive_record_normalizer import normalize_restored_receipt
data = json.load(sys.stdin)
report = data["report"]
report["canonical_sha256"] = canonical_hash(data["state"])
receipt = normalize_restored_receipt(data["state"], report)
print(json.dumps(receipt, ensure_ascii=True, allow_nan=False))
`;

function feature(id, marker = "same") {
  return { type: "Feature", id, properties: { OBJECTID: id, Beteckn: marker, Avvdatum: 123 },
    geometry: { type: "Polygon", coordinates: [[[1,1],[1,2],[2,1],[1,1]]] } };
}

function normalize(day, run, features) {
  const f = archiveFixture(day, run);
  const count = features.length;
  const state = { checked_at: f.manifest.captured_at_utc, source: f.provenance.endpoint,
    cutting_notifications: { status:"ok", url:f.provenance.endpoint,
      query_scope:{where:"1=1", coverage:"entire source layer; no spatial filter"},
      count, features } };
  f.manifest.records = f.manifest.completeness.id_count = f.manifest.completeness.feature_count = count;
  f.manifest.diagnostics.object_id_count = f.manifest.diagnostics.feature_count = count;
  f.manifest.latest_complete_state.records = f.restoreReport.record_count = count;
  const process = spawnSync("python3", ["-B", "-c", python], {
    cwd: root, input: JSON.stringify({ state, report: f.restoreReport }),
    encoding: "utf8", timeout: 10000, maxBuffer: 128 * 1024
  });
  assert.ifError(process.error);
  if (process.status !== 0) return { failed: true, stdout: process.stdout };
  const r = JSON.parse(process.stdout);
  f.restoreReport.canonical_sha256 = f.manifest.latest_complete_state.canonical_sha256 =
    f.provenance.state_sha256 = r.state_sha256;
  return { ...f, normalizationReceipt: r };
}

const previous = normalize("02", "100", [feature(3), feature(1), feature(2)]);
const current = normalize("03", "101", [feature(4), feature(2), feature(1, "changed")]);
assert.equal(previous.failed, undefined);
assert.equal(current.failed, undefined);

test("actual Python receipt is bound by Node with exact digest/count and no rights", () => {
  const before = structuredClone(current);
  const b = bind(current);
  assert.equal(b.valid, true);
  assert.equal(b.envelope.status, "complete");
  assert.equal(b.envelope.customer_visibility, "not_assessed");
  assert.equal(b.envelope.rights_evidence_ref, null);
  assert.equal(b.envelope.diagnostics.normalized_records_sha256, current.normalizationReceipt.records_sha256);
  assert.deepEqual(b.records.map(r => r.source_id), ["1","2","4"]);
  assert.ok(b.records.every(r => r.source_event_at === null && r.source_published_at === null));
  assert.deepEqual(current, before);
});

test("receipt omission, replay, scope count version or digest changes fail closed", () => {
  for (const change of [
    f => delete f.normalizationReceipt,
    f => f.normalizationReceipt = previous.normalizationReceipt,
    f => f.normalizationReceipt.record_count = 2,
    f => f.normalizationReceipt.source_snapshot_id = "other",
    f => f.normalizationReceipt.source_captured_at_utc = "other",
    f => f.normalizationReceipt.state_sha256 = "c".repeat(64),
    f => f.normalizationReceipt.receipt_version = "other",
    f => f.normalizationReceipt.content_version = "other",
    f => f.normalizationReceipt.identity_version = "other",
    f => f.normalizationReceipt.records_sha256 = "c".repeat(64),
    f => f.normalizationReceipt.records[0].content_hash = "c".repeat(64),
    f => f.normalizationReceipt.records.reverse(),
    f => f.normalizationReceipt.records[0].source_id = "2",
    f => f.normalizationReceipt.records[0].source_id = "01",
    f => f.normalizationReceipt.records[0].source_id = "1\\n",
    f => f.normalizationReceipt.records[0].content_hash += "\\n",
    f => f.normalizationReceipt.records[0].source_event_at = "2026-01-01",
    f => f.normalizationReceipt.records[0].geometry = {},
    f => f.normalizationReceipt.records.pop()
  ]) {
    const f = structuredClone(current);
    change(f);
    const b = bind(f);
    assert.equal(b.valid, false);
    assert.equal(b.envelope, null);
    assert.equal(b.records, null);
    assert.deepEqual(feed({previous, current:f}).events, []);
    assert.equal(feed({previous, current:f}).eligible, false);
  }
});

test("partial or ambiguous inputs remain HOLD at either side of the feed", () => {
  const partial = structuredClone(current);
  partial.manifest.status = "partial";
  assert.equal(bind(partial).valid, false);
  assert.equal(feed({previous:partial,current}).eligible, false);
  assert.deepEqual(feed({previous,current:partial}).events, []);
  assert.equal(feed({current}).eligible, false);
  assert.equal(feed(null).eligible, false);
  const bad = feature(1);
  bad.properties.OBJECTID = 2;
  const rejected = normalize("04", "102", [bad]);
  assert.equal(rejected.failed, true);
  assert.equal(rejected.stdout, "");
});

test("normalized envelopes compare only with same complete normalized contract", () => {
  const a = bind(previous), b = bind(current);
  assert.equal(evaluateSnapshotPair(a.envelope,b.envelope).eligible,true);
  const changed = structuredClone(current);
  changed.provenance.identity_version = "different-source-id-rule";
  assert.equal(evaluateSnapshotPair(a.envelope,bind(changed).envelope).eligible,false);
  const legacy = { ...a.envelope, schema_version: "legacy" };
  assert.equal(evaluateSnapshotPair(legacy,b.envelope).eligible,false);
});

test("real feed gate refuses baseline and comparison even if supplied inputs claim approval", () => {
  const f = structuredClone(current);
  f.provenance.customer_visibility = "approved";
  f.provenance.rights_evidence_ref = "not-accepted";
  f.normalizationReceipt.customer_visibility = "approved";
  const first = feed({previous:null,current:f});
  const next = feed({previous,current:f});
  for (const r of [first,next]) {
    assert.equal(r.eligible,false);
    assert.deepEqual(r.events,[]);
    assert.ok(r.reasons.includes("current_rights_not_approved"));
  }
});

test("synthetic-only approved feed fixture classifies new and changed, never absence", () => {
  // Explicit test-only approval on copies, never the bound production-shaped objects.
  const adapt = b => ({ ...b.envelope, source: "synthetic:archive-join",
    customer_visibility:"approved", rights_evidence_ref:"synthetic-only-do-not-publish" });
  const a = bind(previous), b = bind(current);
  const baseline = buildFeedEvents({previousSnapshot:null,currentSnapshot:adapt(a),currentRecords:a.records});
  assert.equal(baseline.eligible,true);
  assert.deepEqual(baseline.events,[]);
  const r = buildFeedEvents({previousSnapshot:adapt(a), currentSnapshot:adapt(b),
    previousRecords:a.records,currentRecords:b.records});
  assert.equal(r.eligible,true);
  assert.deepEqual(r.events.map(x => [x.source_id,x.event_type]), [["1","changed"],["4","first_seen"]]);
  assert.ok(r.events.every(x => x.source_event_at === null && x.source_published_at === null &&
    x.snapshot_id === b.envelope.snapshot_id && x.detected_at === b.envelope.captured_at));
});
