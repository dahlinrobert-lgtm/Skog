import { buildComparabilityKey } from "./snapshot-envelope-adapter.mjs";

const SOURCE = "skogsstyrelsen.harvest_notifications";
const PRODUCT = "skogsstyrelsen.avverkningsanmalan";
const ENDPOINT = "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0/query";
const COVERAGE = "national:Sweden:where=1=1;spatial_filter=false";
const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
const positive = value => Number.isSafeInteger(value) && value > 0;
const digest = value => typeof value === "string" && /^[a-f0-9]{64}$/.test(value);
const decimal = value => typeof value === "string" && /^[1-9][0-9]*$/.test(value);
const label = value => typeof value === "string" && value.trim() === value && value.length > 0 && value.length <= 2048;

function captureMatchesId(time, id) {
  if (typeof time !== "string" || typeof id !== "string" ||
      !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z$/.test(time) ||
      !/^\d{8}T\d{6}Z$/.test(id)) return false;
  const ms = Date.parse(time);
  return Number.isFinite(ms) && new Date(ms).toISOString().slice(0, 19) === time.slice(0, 19) &&
    time.slice(0, 19).replace(/[-:]/g, "") + "Z" === id;
}

/**
 * Offline contract candidate only. The caller must supply a trusted receipt
 * from the existing Python restore_state audit and independently reviewed,
 * snapshot-specific provenance. Matching fields are not authentication or
 * a re-hash of the archive. No current-source metadata defaults, I/O, customer
 * approval, record mapping or runtime wiring.
 */
export function mapNationalArchiveToSnapshotEnvelope(input) {
  const hold = (...errors) => ({ valid: false, errors, envelope: null });
  if (!object(input)) return hold("manifest_missing");
  const { manifest, restoreReport, provenance } = input;
  if (!object(manifest)) return hold("manifest_missing");
  const m = manifest;
  if (m.schema_version !== 2 || m.source_id !== SOURCE || m.product_id !== PRODUCT ||
      m.scope?.type !== "national" || m.scope?.geography !== "Sweden" ||
      m.scope?.query_scope?.where !== "1=1" || m.scope?.query_scope?.spatial_filter !== false ||
      Object.keys(m.scope).length !== 3 || Object.keys(m.scope.query_scope).length !== 2) {
    return hold("unsupported_archive_scope_or_schema");
  }
  if (!captureMatchesId(m.captured_at_utc, m.snapshot_id) ||
      !decimal(m.workflow?.run_id) || !decimal(m.workflow?.run_attempt)) {
    return hold("snapshot_identity_invalid");
  }
  const c = m.completeness, d = m.diagnostics, a = m.archive_snapshot, s = m.latest_complete_state;
  const n = m.records;
  if (m.status !== "complete" || !positive(n) || !object(c) || !object(d) ||
      c.complete_scan !== true || c.inventory_stable !== true || c.inventory_checks !== 2 ||
      c.id_count !== n || c.feature_count !== n ||
      d.object_id_count !== n || d.feature_count !== n || d.inventory_stable !== true ||
      d.inventory_checks !== 2 || d.transfer_limit_exceeded !== false ||
      !positive(d.batch_count) || d.transfer_limit_checks !== d.batch_count ||
      ["missing_after_retry", "duplicate_feature_ids", "unexpected_feature_ids"].some(k => c[k] !== 0 || d[k] !== 0)) {
    return hold("archive_completeness_unverified");
  }
  const path = "data/national/snapshots/" + m.snapshot_id + ".json.gz";
  if (!object(a) || !object(s) || a.path !== path || !["full", "delta"].includes(a.format) ||
      !positive(a.bytes) || !digest(a.sha256) || s.storage !== "reconstructed_from_archive_chain" ||
      s.head_snapshot !== path || s.records !== n || !digest(s.canonical_sha256)) {
    return hold("archive_manifest_integrity_metadata_invalid");
  }
  const r = restoreReport;
  if (!object(r) || r.status !== "complete" || r.source_snapshot_id !== m.snapshot_id ||
      r.source_captured_at_utc !== m.captured_at_utc || r.source_archive_path !== path ||
      r.record_count !== n || r.canonical_sha256 !== s.canonical_sha256 ||
      !positive(r.archive_snapshot_count) || !positive(r.full_snapshot_count) ||
      !Number.isSafeInteger(r.delta_snapshot_count) || r.delta_snapshot_count < 0 ||
      r.full_snapshot_count + r.delta_snapshot_count !== r.archive_snapshot_count ||
      r.read_only !== true || r.source_archive_modified !== false ||
      r.azure_writes !== 0 || r.network_requests !== 0 || r.customer_publication !== false) {
    return hold("matching_read_only_restore_required");
  }
  const p = provenance;
  if (!object(p) || p.source !== SOURCE || p.product !== PRODUCT || p.snapshot_id !== m.snapshot_id ||
      p.captured_at !== m.captured_at_utc || p.workflow_run_id !== m.workflow.run_id ||
      p.workflow_run_attempt !== m.workflow.run_attempt || p.archive_sha256 !== a.sha256 ||
      p.state_sha256 !== s.canonical_sha256 || p.manifest_schema_version !== m.schema_version ||
      p.coverage_key !== COVERAGE || p.endpoint !== ENDPOINT || p.layer !== "0" ||
      !label(p.query_definition) || !label(p.schema_version) || !label(p.identity_version) ||
      !label(p.evidence_ref)) {
    return hold("snapshot_specific_provenance_required");
  }
  const metadata = {
    product: PRODUCT, endpoint: p.endpoint, layer: p.layer, query_definition: p.query_definition,
    coverage_key: COVERAGE, schema_version: "national-archive:" + p.schema_version,
    identity_version: p.identity_version
  };
  return {
    valid: true, errors: [], envelope: {
      snapshot_id: "national-archive:" + m.snapshot_id,
      // Retries of the same acquisition run cannot masquerade as independent runs.
      run_id: "national-archive:" + m.workflow.run_id,
      source: SOURCE, ...metadata, captured_at: m.captured_at_utc, status: "complete",
      comparability_key: buildComparabilityKey({ source: SOURCE, metadata }),
      customer_visibility: "not_assessed", rights_evidence_ref: null,
      diagnostics: {
        archive_snapshot_id: m.snapshot_id, archive_path: path, archive_sha256: a.sha256,
        state_sha256: s.canonical_sha256, record_count: n, run_attempt: m.workflow.run_attempt,
        provenance_evidence_ref: p.evidence_ref
      }
    }
  };
}
