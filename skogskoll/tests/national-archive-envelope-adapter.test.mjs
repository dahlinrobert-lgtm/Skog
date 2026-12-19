import test from "node:test";
import assert from "node:assert/strict";
import { mapNationalArchiveToSnapshotEnvelope as map } from "../src/national-archive-envelope-adapter.mjs";
import { buildFeedEvents, evaluateSnapshotPair } from "../src/change-feed-contract.mjs";

function fixture(day = "02", run = "100") {
  const snapshot = "202612" + day + "T180727Z";
  const captured = "2026-12-" + day + "T18:07:27.261546Z";
  const path = "data/national/snapshots/" + snapshot + ".json.gz";
  const source = "skogsstyrelsen.harvest_notifications", product = "skogsstyrelsen.avverkningsanmalan";
  const archiveHash = "a".repeat(64), stateHash = "b".repeat(64);
  const common = { inventory_stable: true, inventory_checks: 2, feature_count: 2,
    missing_after_retry: 0, duplicate_feature_ids: 0, unexpected_feature_ids: 0 };
  return {
    manifest: {
      schema_version: 2, source_id: source, product_id: product, snapshot_id: snapshot,
      captured_at_utc: captured, status: "complete", records: 2,
      scope: { type: "national", geography: "Sweden", query_scope: { where: "1=1", spatial_filter: false } },
      completeness: { ...common, complete_scan: true, id_count: 2 },
      diagnostics: { ...common, object_id_count: 2, batch_count: 1, transfer_limit_checks: 1, transfer_limit_exceeded: false },
      archive_snapshot: { path, format: "delta", bytes: 42, sha256: archiveHash },
      latest_complete_state: { storage: "reconstructed_from_archive_chain", head_snapshot: path, records: 2, canonical_sha256: stateHash },
      workflow: { run_id: run, run_attempt: "1" }
    },
    restoreReport: {
      status: "complete", source_snapshot_id: snapshot, source_captured_at_utc: captured,
      source_archive_path: path, record_count: 2, canonical_sha256: stateHash,
      archive_snapshot_count: 2, full_snapshot_count: 1, delta_snapshot_count: 1,
      read_only: true, source_archive_modified: false, azure_writes: 0, network_requests: 0, customer_publication: false
    },
    // Synthetic attestations only; no actual source/rights evidence is asserted.
    provenance: {
      source, product, snapshot_id: snapshot, captured_at: captured, workflow_run_id: run,
      workflow_run_attempt: "1", archive_sha256: archiveHash, state_sha256: stateHash,
      manifest_schema_version: 2, coverage_key: "national:Sweden:where=1=1;spatial_filter=false",
      endpoint: "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0/query",
      layer: "0", query_definition: "synthetic-reviewed-query-v1", schema_version: "synthetic-v1",
      identity_version: "synthetic-id-v1", evidence_ref: "synthetic-fixture-only"
    }
  };
}
function reject(mutator, reason) {
  const f = fixture();
  mutator(f);
  assert.deepEqual(map(f), { valid: false, errors: [reason], envelope: null });
}

test("complete archive receipt and exact synthetic provenance map without granting rights", () => {
  const f = fixture();
  const before = structuredClone(f);
  f.provenance.customer_visibility = "approved";
  f.provenance.rights_evidence_ref = "not-accepted";
  const input = structuredClone(f);
  const r = map(f);
  assert.equal(r.valid, true);
  assert.equal(r.envelope.status, "complete");
  assert.equal(r.envelope.captured_at, before.manifest.captured_at_utc);
  assert.equal(r.envelope.snapshot_id, "national-archive:" + before.manifest.snapshot_id);
  assert.equal(r.envelope.diagnostics.state_sha256, before.restoreReport.canonical_sha256);
  assert.equal(r.envelope.customer_visibility, "not_assessed");
  assert.equal(r.envelope.rights_evidence_ref, null);
  assert.deepEqual(f, input);
});

test("unknown scope, product, schema or extra query selector fail closed", () => {
  for (const change of [
    f => f.manifest.source_id = "other", f => f.manifest.product_id = "other",
    f => f.manifest.schema_version = 3, f => f.manifest.scope.geography = "Boden",
    f => f.manifest.scope.query_scope.spatial_filter = true,
    f => f.manifest.scope.query_scope.where = "1=0",
    f => f.manifest.scope.query_scope.extra = true
  ]) reject(change, "unsupported_archive_scope_or_schema");
});

test("invalid timestamp or run identity fails closed", () => {
  for (const change of [
    f => f.manifest.captured_at_utc = "2026-02-30T18:07:27Z",
    f => f.manifest.captured_at_utc = "2026-12-03T18:07:27Z",
    f => f.manifest.snapshot_id = "../x",
    f => f.manifest.workflow.run_id = 100,
    f => f.manifest.workflow.run_attempt = "0"
  ]) reject(change, "snapshot_identity_invalid");
});

test("incomplete unstable zero or mismatched count cannot create an envelope", () => {
  for (const change of [
    f => f.manifest.status = "partial", f => f.manifest.status = "failed",
    f => f.manifest.completeness.complete_scan = false, f => f.manifest.records = 0,
    f => f.manifest.completeness.inventory_stable = false, f => f.manifest.completeness.inventory_checks = 1,
    f => f.manifest.diagnostics.object_id_count = 3, f => f.manifest.completeness.feature_count = 1,
    f => f.manifest.diagnostics.transfer_limit_exceeded = true, f => f.manifest.diagnostics.transfer_limit_checks = 0,
    f => f.manifest.completeness.missing_after_retry = 1, f => f.manifest.diagnostics.duplicate_feature_ids = 1,
    f => delete f.manifest.diagnostics.unexpected_feature_ids
  ]) reject(change, "archive_completeness_unverified");
});

test("invalid archive path, count or digest fails closed", () => {
  for (const change of [
    f => f.manifest.archive_snapshot.path = "latest.json.gz",
    f => f.manifest.archive_snapshot.sha256 = "bad",
    f => f.manifest.archive_snapshot.bytes = 0,
    f => f.manifest.latest_complete_state.head_snapshot = "different",
    f => f.manifest.latest_complete_state.records = 1,
    f => f.manifest.latest_complete_state.canonical_sha256 = null
  ]) reject(change, "archive_manifest_integrity_metadata_invalid");
});

test("restore receipt must match exact archive and safety flags", () => {
  for (const change of [
    f => delete f.restoreReport, f => f.restoreReport.status = "failed_closed",
    f => f.restoreReport.source_snapshot_id = "other", f => f.restoreReport.source_captured_at_utc = "other",
    f => f.restoreReport.source_archive_path = "other", f => f.restoreReport.record_count = 1,
    f => f.restoreReport.canonical_sha256 = "c".repeat(64),
    f => f.restoreReport.archive_snapshot_count = 3, f => f.restoreReport.read_only = false,
    f => f.restoreReport.source_archive_modified = true, f => f.restoreReport.azure_writes = 1,
    f => f.restoreReport.network_requests = 1, f => f.restoreReport.customer_publication = true
  ]) reject(change, "matching_read_only_restore_required");
});

test("no provenance default or borrowing from another snapshot", () => {
  for (const change of [
    f => delete f.provenance, f => f.provenance.snapshot_id = "other",
    f => f.provenance.workflow_run_attempt = "2", f => f.provenance.archive_sha256 = "c".repeat(64),
    f => f.provenance.state_sha256 = "c".repeat(64), f => f.provenance.endpoint = "https://example.invalid",
    f => f.provenance.layer = "1", f => f.provenance.product = "other",
    f => f.provenance.coverage_key = "local", f => f.provenance.identity_version = "",
    f => delete f.provenance.query_definition, f => delete f.provenance.evidence_ref
  ]) reject(change, "snapshot_specific_provenance_required");
});

test("technical pair is comparable across runs but not across query/schema/identity revisions", () => {
  const a = map(fixture()).envelope, b = map(fixture("03", "101")).envelope;
  assert.equal(evaluateSnapshotPair(a, b).eligible, true);
  for (const k of ["query_definition", "schema_version", "identity_version"]) {
    const f = fixture("03", "101");
    f.provenance[k] = "synthetic-new-version";
    assert.equal(evaluateSnapshotPair(a, map(f).envelope).eligible, false);
  }
  assert.equal(evaluateSnapshotPair(a, map(fixture("03", "100")).envelope).eligible, false);
});

test("real feed contract blocks both baseline and later pair without rights approval", () => {
  const a = map(fixture()).envelope, b = map(fixture("03", "101")).envelope;
  const records = [{ source_id: "synthetic-id", content_hash: "synthetic-hash" }];
  for (const previousSnapshot of [null, a]) {
    const result = buildFeedEvents({ previousSnapshot, currentSnapshot: b, previousRecords: [],
      currentRecords: records });
    assert.equal(result.eligible, false);
    assert.deepEqual(result.events, []);
    assert.ok(result.reasons.includes("current_rights_not_approved"));
  }
});

test("missing manifest and malformed containers never return an envelope", () => {
  assert.equal(map().envelope, null);
  assert.equal(map(null).envelope, null);
  assert.equal(map({ manifest: [] }).envelope, null);
  reject(f => f.manifest.completeness = null, "archive_completeness_unverified");
});
