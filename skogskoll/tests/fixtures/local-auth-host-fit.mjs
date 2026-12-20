// Inert planning reducer. No host inspection, subprocess, network or credentials.
export const limits = Object.freeze({
  logicalCpu: 4, totalRamMiB: 16384, availableRamMiB: 12288,
  freeDiskMiB: 81920, stackRamMiB: 8192, stackCpu: 4,
  rehearsalMinutes: 20,
});
const fields = [
  "architecture", "logicalCpu", "totalRamMiB", "availableRamMiB", "freeDiskMiB",
  "privateOwnerHost", "virtualizationAvailable", "linuxContainerRuntimeReady",
  "dedicatedLocalWorkdir", "isolatedNetworkPlanReviewed", "noExistingProjectBinding",
];
const bools = fields.slice(5);
const nums = fields.slice(1,5);

export function assessHostFit(observation) {
  const unknown = [], incompatible = [];
  if (!observation || typeof observation !== "object" || Array.isArray(observation) ||
      Object.keys(observation).some(key => !fields.includes(key))) {
    return { hostFit: "UNKNOWN", unknown: ["invalid-report"], incompatible: [],
      release: "HOLD", executionAuthorized: false };
  }
  const own = key => Object.hasOwn(observation, key) ? observation[key] : undefined;
  const arch = own("architecture");
  if (arch !== "x86_64" && arch !== "arm64") unknown.push("architecture");
  else if (arch !== "x86_64") incompatible.push("architecture");
  for (const key of nums) {
    const value = own(key);
    if (!Number.isSafeInteger(value) || value < 0) unknown.push(key);
    else if (value < limits[key]) incompatible.push(key);
  }
  if (Number.isSafeInteger(own("totalRamMiB")) && Number.isSafeInteger(own("availableRamMiB")) &&
      own("availableRamMiB") > own("totalRamMiB")) unknown.push("ram-inconsistent");
  for (const key of bools) {
    if (own(key) === false) incompatible.push(key);
    else if (own(key) !== true) unknown.push(key);
  }
  return {
    hostFit: incompatible.length ? "NOT_FIT" : unknown.length ? "UNKNOWN" : "CANDIDATE_FIT",
    unknown, incompatible, release: "HOLD", executionAuthorized: false,
  };
}
