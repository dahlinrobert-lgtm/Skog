'use strict';
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const {pins, inventory} = require('./pm035-design-inventory.cjs');
const read = name => fs.readFileSync(path.join(__dirname, name));
const result = inventory(read);
assert.equal(result.verifiedFilePins, 8);
assert.equal(result.release, 'HOLD');
assert.equal(result.browser.plannedCases, 25);
assert.equal(result.browser.actualBrowserCases, 0);
assert.equal(result.browser.humanVisualAcceptance, false);
assert.equal(result.photo.publicationAllowed, 0);
assert.equal(result.pendingOwnerDecision.length, 1);
assert.ok(result.ownerSelected.includes('Source Sans 3 font family'));
assert.equal(result.fontDistribution, 'not approved');
for (const name of Object.keys(pins)) {
  assert.throws(() => inventory(n => n === name ? Buffer.concat([read(n), Buffer.from('x')]) : read(n)), /pin mismatch/);
  assert.throws(() => inventory(n => n === name ? undefined : read(n)), /bytes required/);
}
console.log('PASS: 8 exact file pins; 16/16 drift/missing rejection tests; HOLD with zero browser and photo approvals.');
