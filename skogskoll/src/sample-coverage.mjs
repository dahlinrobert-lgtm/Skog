export function boundedSampleCoverage(totalFeatureCount, fetchedCount) {
  if (!Number.isFinite(totalFeatureCount) || totalFeatureCount <= 0) return null;
  if (!Number.isFinite(fetchedCount) || fetchedCount < 0) return null;
  return fetchedCount / totalFeatureCount;
}
