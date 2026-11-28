import test from "node:test";
import assert from "node:assert/strict";
import { summarizeLayerMetadata, validateIdInventory } from "../skogskoll/scripts/diagnose-planned-harvest-service.mjs";

test("metadata summary retains edit tracking and query capabilities without feature payload", () => {
  const result = summarizeLayerMetadata({
    name: "planned", objectIdField: "OBJECTID",
    editFieldsInfo: { editDateField: "last_edited" },
    advancedQueryCapabilities: { supportsPagination: true, supportsOrderBy: true },
    fields: [{ name: "OBJECTID", type: "esriFieldTypeOID" }, { name: "last_edited", type: "esriFieldTypeDate" }],
  });
  assert.equal(result.objectIdField, "OBJECTID");
  assert.equal(result.editFieldsInfo.editDateField, "last_edited");
  assert.equal(result.advancedQueryCapabilities.supportsPagination, true);
  assert.deepEqual(result.fields.map(field => field.name), ["OBJECTID", "last_edited"]);
  assert.equal(Object.hasOwn(result, "features"), false);
});

test("stable complete ID-only inventory reconciles count and unique IDs", () => {
  const result = validateIdInventory({ countBefore: 3, countAfter: 3, objectIds: [10, 20, 30] });
  assert.equal(result.valid, true);
  assert.equal(result.object_id_count, 3);
  assert.equal(result.unique_object_id_count, 3);
  assert.match(result.ids_sha256_sorted, /^[a-f0-9]{64}$/);
});

test("duplicate IDs fail closed", () => {
  const result = validateIdInventory({ countBefore: 3, countAfter: 3, objectIds: [10, 10, 30] });
  assert.equal(result.valid, false);
  assert.equal(result.duplicate_object_id_count, 1);
  assert.equal(result.ids_sha256_sorted, null);
});

test("count drift during inventory fails closed", () => {
  assert.equal(validateIdInventory({ countBefore: 3, countAfter: 4, objectIds: [10, 20, 30] }).valid, false);
});

test("missing IDs and absent objectIds fail closed", () => {
  assert.equal(validateIdInventory({ countBefore: 2, countAfter: 2, objectIds: [1, null] }).valid, false);
  assert.equal(validateIdInventory({ countBefore: 0, countAfter: 0, objectIds: undefined }).valid, false);
});
