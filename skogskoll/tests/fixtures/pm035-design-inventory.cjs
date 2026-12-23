'use strict';
// Fixed offline design inventory. Not an approval or a release gate implementation.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');
const pins = Object.freeze({
  "pm035-browser-acceptance.cjs": "d6ecea4429e41a9ce43db0650d492aa4db975f1048d1211bfcb67a2cc14e3e7d",
  "pm035-browser-acceptance.test.cjs": "400ea220496cf3e917d3baf7781d87ebda6b9bf063b1bd435edf737f24d8a732",
  "pm035-font-comparison.svg": "ba852a555e7bd8a8c28438e2d3a47d7b57a8a356510a8f4c608a1944053e5f26",
  "pm035-map-layers-rehearsal.cjs": "64098a990c6165bcabfc55c5b0b2e74b6713a603066de66fbfc106a292211aeb",
  "pm035-map-layers-rehearsal.html": "e2279910538b2200ad18938e989c9fe51b8aa9fd7830ba651975d5b0013d25ea",
  "pm035-photo-candidates.cjs": "6a10920b02a9acffa8a54518dd5aab24aff1bee8acc51a9c377d97729ef4f0e0",
  "pm035-photo-candidates.json": "b845de2e487918d630ca9175ce848738fc1702b8613f997eab0f07f1559a5fd9",
  "pm035-pixel-tree-reference.svg": "dfb315d8701e25508451ab9cb1d01500c9d8cf06bfbf532d51875c6de525b59e"
});
function inventory(read) {
  const sources = {};
  for (const [name, expected] of Object.entries(pins)) {
    const bytes = read(name);
    assert.ok(Buffer.isBuffer(bytes), 'bytes required: ' + name);
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), expected, 'pin mismatch: ' + name);
    sources[name] = bytes;
  }
  const photos = JSON.parse(sources['pm035-photo-candidates.json'].toString('utf8')).candidates;
  assert.equal(photos.length, 5);
  assert.equal(new Set(photos.map(p => p.season)).size, 4);
  for (const p of photos) {
    for (const field of ['imageBytesVerified','visualReviewComplete','otherRightsReviewed','ownerApproved','publicationAllowed','photographerParticipationConfirmed']) assert.equal(p[field], false, field);
    assert.equal(p.derivativeAsset, null);
  }
  // These are a pinned documentary snapshot, not inferred permissions or live status.
  return {
    workId: 'PM-035-V1-VISUAL-PROTOTYPE',
    evidenceType: 'fixed-offline-inventory',
    verifiedFilePins: Object.keys(pins).length,
    ownerSelected: ['square pixel tree geometry', 'soft Nordic direction A', 'four primary views'],
    pendingOwnerDecision: ['exact font family (Source Sans 3 recommended)', 'core slogan (Se skogen med nya ögon proposed)'],
    fontDistribution: 'not approved',
    photo: {metadataCandidates: photos.length, seasons: 4, originalBytesVerified: 0, publicationAllowed: 0},
    browser: {plannedCases: 25, actualBrowserCases: 0, humanVisualAcceptance: false},
    integration: 'not performed',
    release: 'HOLD'
  };
}
module.exports = {pins, inventory};
if (require.main === module) {
  try {
    assert.equal(process.argv.length, 2, 'no arguments accepted');
    console.log(JSON.stringify(inventory(name => fs.readFileSync(path.join(__dirname, name))), null, 2));
  } catch (e) { console.error('HOLD: ' + e.message); process.exitCode = 2; }
}
