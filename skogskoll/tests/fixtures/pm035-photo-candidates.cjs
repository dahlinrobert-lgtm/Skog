'use strict';
// Manual offline contract check; not a production publisher.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const catalog = JSON.parse(fs.readFileSync(path.join(__dirname, 'pm035-photo-candidates.json'), 'utf8'));
const licenses = {"CC-BY-4.0":"https://creativecommons.org/licenses/by/4.0/","CC-BY-SA-4.0":"https://creativecommons.org/licenses/by-sa/4.0/","CC-BY-SA-3.0":"https://creativecommons.org/licenses/by-sa/3.0/"};
function validate(c) {
  assert.equal(c.schemaVersion, 1);
  assert.equal(c.workId, 'PM-035-V1-VISUAL-PROTOTYPE');
  assert.match(c.checkedOn, /^\d{4}-\d{2}-\d{2}$/);
  assert.equal(c.candidates.length, 5);
  const seen = new Set(), seasons = new Set();
  for (const row of c.candidates) {
    for (const name of ['id','title','photographerCredit','capturedDate','region','subject','sourceFileRevisionDisplayed','notes']) assert.ok(typeof row[name] === 'string' && row[name].trim(), name);
    assert.ok(!seen.has(row.id)); seen.add(row.id);
    assert.ok(['spring','summer','autumn','winter'].includes(row.season)); seasons.add(row.season);
    const src = new URL(row.source), rev = new URL(row.sourceRevision);
    assert.equal(src.origin, 'https://commons.wikimedia.org');
    assert.ok(src.pathname.startsWith('/wiki/File:'));
    assert.equal(rev.origin, src.origin);
    assert.equal(rev.pathname, '/w/index.php');
    assert.equal(rev.searchParams.get('title'), decodeURIComponent(src.pathname.slice('/wiki/'.length)));
    assert.match(rev.searchParams.get('oldid'), /^\d+$/);
    assert.match(row.capturedDate, /^\d{4}-\d{2}-\d{2}$/);
    assert.ok(Number.isInteger(row.width) && row.width > 0 && Number.isInteger(row.height) && row.height > 0);
    assert.ok(Object.hasOwn(licenses,row.license));
    assert.equal(row.licenseUrl, licenses[row.license]);
    assert.equal(row.shareAlike, row.license.includes('-SA-'));
    for (const key of ['sourceDeclaresOwnWork','commercialUseUnderLicense','adaptationUnderLicense','sourceLicenseReviewed']) assert.equal(row[key],true,key);
    for (const key of ['imageBytesVerified','visualReviewComplete','otherRightsReviewed','ownerApproved','publicationAllowed','photographerParticipationConfirmed']) assert.equal(row[key],false,key);
    assert.equal(row.derivativeAsset,null);
  }
  assert.equal(seasons.size,4);
}
validate(catalog);
const mutations = [
  row=>row.publicationAllowed=true, row=>row.ownerApproved=true, row=>row.imageBytesVerified=true,
  row=>row.photographerCredit='', row=>row.license='CC-BY-NC-4.0', row=>row.licenseUrl='https://example.com/',
  row=>row.shareAlike=false, row=>row.source='https://example.com/photo', row=>row.sourceRevision='https://commons.wikimedia.org/w/index.php?title=File:other.jpg&oldid=123',
  row=>row.derivativeAsset='photo.jpg', row=>row.photographerParticipationConfirmed=true, row=>row.visualReviewComplete=true
];
for(const mutate of mutations){const copy=structuredClone(catalog);mutate(copy.candidates[0]);assert.throws(()=>validate(copy));}
console.log('PASS: 5 candidate metadata records, 4 seasons, 0 permitted publications; 12/12 rejection mutations.');
