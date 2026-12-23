'use strict';
// Manual offline design rehearsal, no HTTP, actual social profiles or production route.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const catalog = JSON.parse(fs.readFileSync(path.join(__dirname, 'pm035-photo-candidates.json'), 'utf8'));

// Deliberately narrower than platform capabilities. Only exact canonical profile URL
// shapes; verification and consent are separate from syntactic validity.
const reserved = new Set(['accounts','about','developer','directory','explore','p','reel','reels','stories','direct','tv','web','api','challenge','oauth','login','privacy','terms','help','share']);
function canonicalInstagram(value) {
  if (typeof value !== 'string') return null;
  const m = /^https:\/\/www\.instagram\.com\/([a-z0-9_][a-z0-9_.]{0,29})\/$/.exec(value);
  if (!m || m[0] !== value || reserved.has(m[1]) || m[1].endsWith('.') || m[1].includes('..')) return null;
  return value;
}
function socialLink(photo, profile) {
  if (!photo || !profile) return null;
  for (const key of ['sourceLicenseReviewed','imageBytesVerified','visualReviewComplete','otherRightsReviewed','ownerApproved','publicationAllowed']) {
    if (photo[key] !== true) return null;
  }
  if (profile.photoId !== photo.id || profile.photographerCredit !== photo.photographerCredit || profile.platform !== 'instagram') return null;
  for (const key of ['identityVerified','photographerOptIn','ownerApproved']) if (profile[key] !== true) return null;
  if (profile.revoked !== false || profile.identityVerifiedAt !== profile.reviewedAt || typeof profile.reviewedAt !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(profile.reviewedAt)) return null;
  const day = new Date(profile.reviewedAt+'T00:00:00Z');
  if (!Number.isFinite(day.valueOf()) || day.toISOString().slice(0,10) !== profile.reviewedAt) return null;
  const url = canonicalInstagram(profile.url);
  if (!url || profile.verifiedUrl !== url || profile.consentedUrl !== url || profile.approvedUrl !== url) return null;
  return {label:'Instagram',url,rel:'noopener noreferrer',referrerPolicy:'no-referrer'};
}
// An empty registry: no real account has been verified or supplied.
let realLinks = 0;
for (const photo of catalog.candidates) if (socialLink(photo,null)) realLinks++;
assert.equal(realLinks,0);
const syntheticPhoto = {...catalog.candidates[0],id:'synthetic-photo',photographerCredit:'Fiktiv fotograf',sourceLicenseReviewed:true,imageBytesVerified:true,visualReviewComplete:true,otherRightsReviewed:true,ownerApproved:true,publicationAllowed:true};
// Syntactically illustrative URL only. Never dereferenced or presented as a real profile.
const url = 'https://www.instagram.com/synthetic_pm035_fixture/';
const syntheticProfile = {photoId:syntheticPhoto.id,photographerCredit:syntheticPhoto.photographerCredit,platform:'instagram',url,verifiedUrl:url,consentedUrl:url,approvedUrl:url,identityVerified:true,photographerOptIn:true,ownerApproved:true,revoked:false,reviewedAt:'2026-12-23',identityVerifiedAt:'2026-12-23'};
assert.deepEqual(socialLink(syntheticPhoto,syntheticProfile), {label:'Instagram',url,rel:'noopener noreferrer',referrerPolicy:'no-referrer'});
for (const photo of catalog.candidates) assert.equal(socialLink(photo,{...syntheticProfile,photoId:photo.id,photographerCredit:photo.photographerCredit}),null);
const negativeProfiles=[
  {photographerOptIn:false},{identityVerified:false},{ownerApproved:false},{revoked:true},{revoked:undefined},{photoId:'other-photo'},{photographerCredit:'Annat kreditnamn'},
  {platform:'other'},{verifiedUrl:null},{consentedUrl:null},{approvedUrl:null},{reviewedAt:''},{identityVerifiedAt:'2026-12-22'},{reviewedAt:'2026-99-99',identityVerifiedAt:'2026-99-99'},
  ...['http://www.instagram.com/synthetic_pm035_fixture/','https://instagram.com/synthetic_pm035_fixture/','https://www.instagram.com.evil.example/synthetic_pm035_fixture/','https://www.instagram.com@evil.example/synthetic_pm035_fixture/','https://www.instagram.com:443/synthetic_pm035_fixture/','https://www.instagram.com/p/','https://www.instagram.com/reels/','https://www.instagram.com/synthetic_pm035_fixture/?utm_source=x','https://www.instagram.com/synthetic_pm035_fixture/#anchor','https://www.instagram.com/synthetic_pm035_fixture/\n','https://www.instagram.com/synthetic_pm035_fixture/other/','https://www.instagram.com/%73ynthetic_pm035_fixture/','javascript:alert(1)','https://www.instagram.com/a..b/','https://www.instagram.com/a./'].map(url=>({url,verifiedUrl:url,consentedUrl:url,approvedUrl:url}))
];
for (const mutation of negativeProfiles) assert.equal(socialLink(syntheticPhoto,{...syntheticProfile,...mutation}),null,JSON.stringify(mutation));
const negativePhotos=['sourceLicenseReviewed','imageBytesVerified','visualReviewComplete','otherRightsReviewed','ownerApproved','publicationAllowed'];
for(const key of negativePhotos) assert.equal(socialLink({...syntheticPhoto,[key]:false},syntheticProfile),null,key);
// Exact URL change must invalidate the old identity/consent/approval binding.
assert.equal(socialLink(syntheticPhoto,{...syntheticProfile,url:'https://www.instagram.com/another_synthetic_fixture/'}),null);
console.log(`PASS: ${catalog.candidates.length} real candidates / ${realLinks} live links, 1 synthetic positive, ${negativeProfiles.length+negativePhotos.length+1} negative cases.`);
