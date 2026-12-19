const REQUIRED = [
  "snapshot_id", "run_id", "source", "product", "layer", "captured_at",
  "status", "coverage_key", "schema_version", "identity_version"
];

function nonEmpty(value) {
  return typeof value === "string" && value.trim().length > 0;
}

function validTime(value) {
  return typeof value === "string" && Number.isFinite(Date.parse(value));
}

function validateSnapshot(snapshot, label) {
  if (!snapshot || typeof snapshot !== "object" || Array.isArray(snapshot)) {
    return [label + "_snapshot_missing"];
  }
  const reasons = [];
  for (const field of REQUIRED) {
    if (!nonEmpty(snapshot[field])) reasons.push(label + "_missing_" + field);
  }
  if (snapshot.status !== "complete") reasons.push(label + "_snapshot_not_complete");
  if (!validTime(snapshot.captured_at)) reasons.push(label + "_invalid_captured_at");
  for (const field of ["comparability_key", "endpoint", "query_definition"]) {
    if (Object.hasOwn(snapshot, field) && !nonEmpty(snapshot[field])) reasons.push(label + "_invalid_" + field);
  }
  return reasons;
}

function validateRecords(records, label) {
  if (!Array.isArray(records)) return [label + "_records_missing"];
  const reasons = new Set();
  const ids = new Set();
  for (const record of records) {
    if (!nonEmpty(record?.source_id) || !nonEmpty(record?.content_hash)) {
      reasons.add(label + "_invalid_record");
      continue;
    }
    if (ids.has(record.source_id)) reasons.add(label + "_duplicate_source_id");
    ids.add(record.source_id);
  }
  return [...reasons];
}

function validateRights(snapshot, label) {
  return snapshot?.customer_visibility === "approved" &&
    nonEmpty(snapshot?.rights_evidence_ref) ? [] : [label + "_rights_not_approved"];
}

/**
 * Fail-closed comparison gate for immutable snapshot envelopes.
 * This function creates no disappearance events and performs no persistence.
 */
export function evaluateSnapshotPair(previous, current) {
  const reasons = [];
  reasons.push(...validateSnapshot(previous, "previous"), ...validateSnapshot(current, "current"));
  if (reasons.length) return { eligible: false, reasons: [...new Set(reasons)] };

  for (const field of ["source", "product", "layer", "coverage_key", "schema_version", "identity_version"]) {
    if (previous[field] !== current[field]) reasons.push("incompatible_" + field);
  }
  // Worker envelopes bind endpoint and query definition beyond the legacy fields.
  // Legacy envelopes lacking this key on both sides retain their existing contract.
  for (const field of ["comparability_key", "endpoint", "query_definition"]) {
    if (Object.hasOwn(previous, field) || Object.hasOwn(current, field)) {
      if (!nonEmpty(previous[field]) || !nonEmpty(current[field]) || previous[field] !== current[field]) {
        reasons.push("incompatible_" + field);
      }
    }
  }
  if (previous.snapshot_id === current.snapshot_id) reasons.push("snapshot_id_not_distinct");
  if (previous.run_id === current.run_id) reasons.push("run_id_not_distinct");
  if (Date.parse(current.captured_at) <= Date.parse(previous.captured_at)) reasons.push("current_snapshot_not_later");

  return { eligible: reasons.length === 0, reasons };
}

/**
 * Classify records only after a comparable pair has passed the gate.
 * A null previous snapshot is the silent first baseline.
 * Missing IDs in the current snapshot never become removal events.
 */
export function buildFeedEvents({ previousSnapshot, currentSnapshot, previousRecords, currentRecords }) {
  const baseline = previousSnapshot === null;
  const reasons = [
    ...validateSnapshot(currentSnapshot, "current"),
    ...validateRights(currentSnapshot, "current"),
    ...validateRecords(currentRecords, "current")
  ];
  if (!baseline) {
    reasons.push(...evaluateSnapshotPair(previousSnapshot, currentSnapshot).reasons,
      ...validateRights(previousSnapshot, "previous"),
      ...validateRecords(previousRecords, "previous"));
  }
  if (reasons.length || baseline) {
    return { eligible: reasons.length === 0, baseline, events: [], reasons: [...new Set(reasons)] };
  }

  const prior = new Map(previousRecords.map(record => [record.source_id, record]));
  const events = [];
  for (const record of currentRecords) {
    const before = prior.get(record.source_id);
    const event_type = !before ? "first_seen" :
      before.content_hash !== record.content_hash ? "changed" : null;
    if (!event_type) continue;
    events.push({
      event_type,
      detected_at: currentSnapshot.captured_at,
      source_event_at: record.source_event_at ?? null,
      source_published_at: record.source_published_at ?? null,
      snapshot_captured_at: currentSnapshot.captured_at,
      source: currentSnapshot.source,
      product: currentSnapshot.product,
      layer: currentSnapshot.layer,
      source_id: record.source_id,
      snapshot_id: currentSnapshot.snapshot_id,
      run_id: currentSnapshot.run_id,
      content_hash: record.content_hash,
      rights_evidence_ref: currentSnapshot.rights_evidence_ref
    });
  }
  return { eligible: true, baseline: false, events, reasons: [] };
}
