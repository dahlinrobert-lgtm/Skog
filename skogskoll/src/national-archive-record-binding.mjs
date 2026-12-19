// Node-only offline candidate; never import into the browser or runtime feed.
import { createHash } from "node:crypto";
import { mapNationalArchiveToSnapshotEnvelope } from "./national-archive-envelope-adapter.mjs";
import { buildComparabilityKey } from "./snapshot-envelope-adapter.mjs";
import { buildFeedEvents } from "./change-feed-contract.mjs";

const RECEIPT = "national-normalization-receipt-v1";
const IDENTITY = "national-objectid-strict-v1";
const CONTENT = "national-full-feature-python-canonical-v1";
const hash = value => typeof value === "string" && value.length === 64 && /^[a-f0-9]{64}$/.test(value);
const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
const hold = (...errors) => ({ valid: false, errors, envelope: null, records: null });

/**
 * Bind a trusted Python normalization receipt to the exact archive envelope.
 * Recompute the digest of the ASCII-only normalized row projection, not the
 * raw source payload. A matched digest is not receipt authentication.
 * Rights remain HOLD; no persistence or production integration.
 */
export function bindNationalArchiveRecords(input) {
  if (!object(input)) return hold("archive_input_missing");
  const mapped = mapNationalArchiveToSnapshotEnvelope(input);
  if (!mapped.valid) return hold(...mapped.errors);
  const a = mapped.envelope, d = a.diagnostics, r = input.normalizationReceipt;
  if (!object(r) || r.receipt_version !== RECEIPT ||
      r.source_snapshot_id !== d.archive_snapshot_id || r.source_captured_at_utc !== a.captured_at ||
      r.state_sha256 !== d.state_sha256 || r.record_count !== d.record_count ||
      r.identity_version !== IDENTITY || r.content_version !== CONTENT ||
      !hash(r.records_sha256) || !Array.isArray(r.records) || r.records.length !== d.record_count) {
    return hold("normalization_receipt_mismatch");
  }
  const records = [];
  let previous = null;
  for (const row of r.records) {
    if (!object(row) || Object.keys(row).length !== 4 ||
        typeof row.source_id !== "string" || row.source_id.trim() !== row.source_id || !/^[1-9][0-9]*$/.test(row.source_id) ||
        !hash(row.content_hash) || row.source_event_at !== null || row.source_published_at !== null ||
        (previous !== null && previous >= row.source_id)) {
      return hold("normalization_records_invalid");
    }
    previous = row.source_id;
    // Lexicographic key order matches Python canonical_hash. Only ASCII data.
    records.push({ content_hash: row.content_hash, source_event_at: null,
      source_id: row.source_id, source_published_at: null });
  }
  const digest = createHash("sha256").update(JSON.stringify(records), "utf8").digest("hex");
  if (digest !== r.records_sha256) return hold("normalization_records_digest_mismatch");
  const metadata = {
    ...a,
    schema_version: JSON.stringify(["national-normalized-v1", a.schema_version, CONTENT]),
    identity_version: JSON.stringify(["national-normalized-v1", a.identity_version, IDENTITY])
  };
  const envelope = {
    ...metadata, comparability_key: buildComparabilityKey({ source: a.source, metadata }),
    customer_visibility: "not_assessed", rights_evidence_ref: null,
    diagnostics: { ...d, normalization_receipt_version: RECEIPT,
      normalization_identity_version: IDENTITY, normalization_content_version: CONTENT,
      normalized_records_sha256: digest }
  };
  return { valid: true, errors: [], envelope, records };
}

/** Revalidate both inputs before invoking the existing customer feed gate. */
export function buildNationalArchiveFeed(input) {
  if (!object(input)) return { eligible: false, baseline: false, events: [], reasons: ["archive_input_missing"] };
  const { previous, current } = input;
  const b = bindNationalArchiveRecords(current);
  const baseline = previous === null;
  const a = baseline ? null : bindNationalArchiveRecords(previous);
  if (!b.valid || (a && !a.valid)) {
    return { eligible: false, baseline, events: [],
      reasons: [...(a && !a.valid ? a.errors.map(x => "previous_" + x) : []),
        ...(!b.valid ? b.errors.map(x => "current_" + x) : [])] };
  }
  return buildFeedEvents({ previousSnapshot: a?.envelope ?? null, currentSnapshot: b.envelope,
    previousRecords: a?.records, currentRecords: b.records });
}
