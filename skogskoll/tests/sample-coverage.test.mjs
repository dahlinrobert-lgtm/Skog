import test from "node:test";
import assert from "node:assert/strict";
import { boundedSampleCoverage } from "../src/sample-coverage.mjs";

test("bounded sample coverage uses every fetched page, not only page one", () => {
  assert.equal(boundedSampleCoverage(132594, 300), 300 / 132594);
  assert.equal(boundedSampleCoverage(133654, 300), 300 / 133654);
});

test("bounded sample coverage is null when source total is unavailable or zero", () => {
  assert.equal(boundedSampleCoverage(0, 300), null);
  assert.equal(boundedSampleCoverage(null, 300), null);
  assert.equal(boundedSampleCoverage(1000, -1), null);
});
