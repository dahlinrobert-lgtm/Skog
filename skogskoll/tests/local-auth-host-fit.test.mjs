import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { assessHostFit, limits } from "./fixtures/local-auth-host-fit.mjs";
const candidate = JSON.parse(readFileSync(new URL("./fixtures/local-auth-stack-candidate.json", import.meta.url)));
const fit = () => ({
  architecture: "x86_64", logicalCpu: 8, totalRamMiB: 32768,
  availableRamMiB: 16384, freeDiskMiB: 102400, privateOwnerHost: true,
  virtualizationAvailable: true, linuxContainerRuntimeReady: true,
  dedicatedLocalWorkdir: true, isolatedNetworkPlanReviewed: true,
  noExistingProjectBinding: true,
});
test("candidate pins are documentary tags, no resolved digest or executable bundle", () => {
  assert.deepEqual(candidate.images.map(x => x.service), ["api-gw","auth","rest","db"]);
  assert.ok(candidate.images.every(x => x.digest === null));
  assert.equal(candidate.upstream.tagSignatureVerified, false);
  assert.equal(candidate.appReleaseSha, null);
  assert.equal(candidate.adaptedBundleSha256, null);
  for (const key of ["dependencyClosureVerified","provenanceVerified",
    "postgisCompatibilityVerified","localEndpointAssetClosureVerified"]) assert.equal(candidate[key], false);
});
test("positive synthetic report is only candidate-fit, never authorization", () => {
  assert.deepEqual(assessHostFit(fit()), {hostFit:"CANDIDATE_FIT",unknown:[],
    incompatible:[],release:"HOLD",executionAuthorized:false});
});
test("empty, malformed and omitted observations remain unknown", () => {
  for (const input of [{},null,[],true,{...fit(),architecture:undefined}])
    assert.equal(assessHostFit(input).hostFit,"UNKNOWN");
});
test("every low capacity threshold blocks independently", () => {
  for (const key of ["logicalCpu","totalRamMiB","availableRamMiB","freeDiskMiB"]) {
    const report=assessHostFit({...fit(),[key]:limits[key]-1});
    assert.equal(report.hostFit,"NOT_FIT"); assert.ok(report.incompatible.includes(key));
  }
});
test("runtime, isolation, ownership and project binding must be affirmative", () => {
  for (const key of ["privateOwnerHost","virtualizationAvailable","linuxContainerRuntimeReady",
    "dedicatedLocalWorkdir","isolatedNetworkPlanReviewed","noExistingProjectBinding"]) {
    assert.equal(assessHostFit({...fit(),[key]:false}).hostFit,"NOT_FIT");
    assert.equal(assessHostFit({...fit(),[key]:null}).hostFit,"UNKNOWN");
  }
});
test("arm64 requires a separate candidate, unknown architecture is not fit", () => {
  assert.equal(assessHostFit({...fit(),architecture:"arm64"}).hostFit,"NOT_FIT");
  assert.equal(assessHostFit({...fit(),architecture:"other"}).hostFit,"UNKNOWN");
});
test("numeric types, impossible RAM and extra fields cannot silently pass", () => {
  for (const input of [{...fit(),logicalCpu:"8"},{...fit(),freeDiskMiB:Infinity},
    {...fit(),availableRamMiB:65536},{...fit(),unreviewedExtra:"not echoed"}]) {
    const report=assessHostFit(input);
    assert.equal(report.hostFit,"UNKNOWN");
    assert.equal(report.executionAuthorized,false);
    assert.ok(!JSON.stringify(report).includes("not echoed"));
  }
});
test("incompatible dominates unknown; release gate never changes", () => {
  const report=assessHostFit({...fit(),privateOwnerHost:false,freeDiskMiB:null});
  assert.equal(report.hostFit,"NOT_FIT"); assert.ok(report.unknown.includes("freeDiskMiB"));
  assert.equal(report.release,"HOLD"); assert.equal(report.executionAuthorized,false);
});
