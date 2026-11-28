#!/usr/bin/env node
/** Read-only metadata and OBJECTID diagnostic for Skogsstyrelsen's planned-harvest layer. */
import { createHash } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import { pathToFileURL } from "node:url";

export const SERVICE_URL = "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer";
export const LAYER_URL = `${SERVICE_URL}/0`;

export function summarizeLayerMetadata(layer) {
  const fields = Array.isArray(layer?.fields) ? layer.fields : [];
  return {
    name: layer?.name ?? null,
    objectIdField: layer?.objectIdField ?? fields.find(field => field.type === "esriFieldTypeOID")?.name ?? null,
    globalIdField: layer?.globalIdField ?? null,
    geometryType: layer?.geometryType ?? null,
    maxRecordCount: layer?.maxRecordCount ?? null,
    standardMaxRecordCount: layer?.standardMaxRecordCount ?? null,
    capabilities: layer?.capabilities ?? null,
    advancedQueryCapabilities: layer?.advancedQueryCapabilities ?? null,
    editFieldsInfo: layer?.editFieldsInfo ?? null,
    editingInfo: layer?.editingInfo ?? null,
    timeInfo: layer?.timeInfo ?? null,
    dateFieldsTimeReference: layer?.dateFieldsTimeReference ?? null,
    datesInUnknownTimezone: layer?.datesInUnknownTimezone ?? null,
    supportsStatistics: layer?.supportsStatistics ?? null,
    supportsAdvancedQueries: layer?.supportsAdvancedQueries ?? null,
    hasAttachments: layer?.hasAttachments ?? null,
    fields: fields.map(({ name, type, alias }) => ({ name, type, alias: alias ?? null })),
  };
}

export function validateIdInventory({ countBefore, countAfter, objectIds }) {
  const validArray = Array.isArray(objectIds);
  const ids = validArray ? objectIds.filter(value => value !== null && value !== undefined).map(value => String(value)).filter(value => value.trim() !== "") : [];
  const unique = new Set(ids);
  const duplicates = ids.length - unique.size;
  const stableCount = Number.isInteger(countBefore) && countBefore >= 0 && countBefore === countAfter;
  const valid = stableCount && ids.length === countBefore && validArray &&
    ids.length === objectIds.length && duplicates === 0;
  return {
    valid,
    count_before: countBefore,
    count_after: countAfter,
    object_id_count: ids.length,
    unique_object_id_count: unique.size,
    duplicate_object_id_count: duplicates,
    missing_or_empty_object_id_count: validArray ? objectIds.length - ids.length : null,
    ids_sha256_sorted: valid ? createHash("sha256").update([...ids].sort().join("\n")).digest("hex") : null,
  };
}

async function getJson(url) {
  const response = await fetch(url, {
    headers: { "user-agent": "Skogskoll-planned-harvest-diagnostics/1.0 (read-only)" },
    signal: AbortSignal.timeout(45000),
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new Error(`HTTP ${response.status} from ${url}`);
  if (!body || typeof body !== "object") throw new Error("Invalid JSON response");
  if (body.error) throw new Error(body.error.message ?? JSON.stringify(body.error));
  return body;
}

async function queryCount() {
  const url = new URL(`${LAYER_URL}/query`);
  url.search = new URLSearchParams({ where: "1=1", returnCountOnly: "true", f: "json" });
  const result = await getJson(url);
  if (!Number.isInteger(result.count) || result.count < 0) throw new Error("ArcGIS did not return a valid count");
  return result.count;
}

export async function collectDiagnostic() {
  const [service, layer] = await Promise.all([
    getJson(`${SERVICE_URL}?f=pjson`),
    getJson(`${LAYER_URL}?f=pjson`),
  ]);
  const metadata = summarizeLayerMetadata(layer);
  if (!metadata.objectIdField) throw new Error("Layer metadata has no object ID field");
  const countBefore = await queryCount();
  const idsUrl = new URL(`${LAYER_URL}/query`);
  idsUrl.search = new URLSearchParams({ where: "1=1", returnIdsOnly: "true", returnGeometry: "false", f: "json" });
  const idsResult = await getJson(idsUrl);
  const countAfter = await queryCount();
  const idInventory = validateIdInventory({ countBefore, countAfter, objectIds: idsResult.objectIds });
  return {
    schema_version: 1,
    mode: "read_only_metadata_and_object_ids_only",
    checked_at: new Date().toISOString(),
    service_url: SERVICE_URL,
    layer_url: LAYER_URL,
    service_metadata: {
      currentVersion: service.currentVersion ?? null,
      serviceDescription: service.serviceDescription ?? null,
      layer_count: Array.isArray(service.layers) ? service.layers.length : null,
    },
    layer_metadata: metadata,
    id_inventory: idInventory,
    interpretation: [
      "No feature attributes or geometries were downloaded.",
      "An ID-only inventory is not a complete feature snapshot and cannot be used for customer alerts.",
      "A matching count and ID list is a point-in-time consistency check; it does not prove stable IDs across runs.",
      "Inkomdatum remains a received-date field unless source documentation proves another meaning.",
    ],
  };
}

async function main() {
  const outputPath = process.env.REPORT_PATH ?? "skogskoll/reports/planned-harvest-service-diagnostics.json";
  let report;
  try {
    report = await collectDiagnostic();
    report.status = report.id_inventory.valid ? "complete" : "inconsistent";
    if (!report.id_inventory.valid) report.error = "Count and ID-only inventory did not reconcile in a stable observation window";
  } catch (error) {
    report = {
      schema_version: 1, mode: "read_only_metadata_and_object_ids_only",
      checked_at: new Date().toISOString(), service_url: SERVICE_URL, layer_url: LAYER_URL,
      status: "failed", error: String(error?.stack ?? error),
    };
  }
  await mkdir(dirname(outputPath), { recursive: true });
  await writeFile(outputPath, JSON.stringify(report, null, 2) + "\n", "utf8");
  console.log(JSON.stringify({ report_path: outputPath, status: report.status,
    id_inventory: report.id_inventory ?? null, error: report.error ?? null }, null, 2));
  if (report.status !== "complete") process.exitCode = 1;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main();
