export function archiveFixture(day = "02", run = "100") {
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
