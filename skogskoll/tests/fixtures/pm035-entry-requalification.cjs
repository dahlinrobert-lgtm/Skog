'use strict';
// Separate offline candidate. Historical matrix, bridge, collectors and preview remain pinned to V1.
// No mutation, browser, runtime acquisition, provider, server or deployment path.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const crypto=require('node:crypto');
const V1=require('./pm035-entry-acceptance.cjs');
const SOURCE_REVISION='ec3a04e5963cb4b522771e8723a8167b11ea6e67';
const MANIFEST_SHA='ee226b1ed582e8cf6d9a35ce5d196a62767c8cd7d7b42f02a9ff398648e7c65a';
const CHANGED=Object.freeze([
 'skogskoll/tests/browser/supabase-fixture.mjs',
 'skogskoll/src/watch-area-preview.mjs',
 'skogskoll/src/watch-area-repository.mjs'
]);
const digest=(bytes,algorithm='sha256')=>crypto.createHash(algorithm).update(bytes).digest('hex');
const original=V1.assets;
const raw=fs.readFileSync(path.join(__dirname,'pm035-entry-requalification-assets.json'));
assert.equal(digest(raw),MANIFEST_SHA,'candidate manifest changed');
const assets=Object.freeze(JSON.parse(raw).map(Object.freeze));
const root=path.resolve(__dirname,'../../..');
function revisionDelta(candidate=assets){
 assert(Array.isArray(candidate));
 assert.equal(candidate.length,original.length,'exact asset count');
 assert.deepEqual(candidate.map(x=>x.path),original.map(x=>x.path),'exact ordered membership');
 const changes=[];
 for(const [i,next] of candidate.entries()){
  const previous=original[i];
  assert.deepEqual(Object.keys(next).sort(),['blob','bytes','path','sha256']);
  assert(Number.isSafeInteger(next.bytes)&&next.bytes>0&&next.bytes<=128*1024);
  assert(/^[a-f0-9]{64}$/.test(next.sha256)&&/^[a-f0-9]{40}$/.test(next.blob));
  if(CHANGED.includes(next.path)){
   assert.notEqual(next.sha256,previous.sha256,'stale source digest');
   assert.notEqual(next.blob,previous.blob,'stale source blob');
   changes.push(next.path);
  }else assert.deepEqual(next,previous,'unexpected manifest drift');
 }
 assert.deepEqual(changes,CHANGED);
 return changes;
}
function verifyAssets(files){
 revisionDelta();
 assert(files instanceof Map);
 assert.deepEqual([...files.keys()].sort(),assets.map(x=>x.path).sort(),'exact asset membership');
 for(const a of assets){
  const b=files.get(a.path);
  assert(Buffer.isBuffer(b),a.path);
  assert.equal(b.length,a.bytes,a.path);
  assert.equal(digest(b),a.sha256,a.path);
  const git=Buffer.concat([Buffer.from('blob '+b.length+'\0'),b]);
  assert.equal(digest(git,'sha1'),a.blob,a.path);
 }
 return true;
}
function loadAssets(){
 // Only fixed pinned paths. Caller must supply a trusted checkout.
 return new Map(assets.map(a=>[a.path,fs.readFileSync(path.join(root,a.path))]));
}
function preflight(files){
 verifyAssets(files);
 return {schema:'pm035-entry-requalification-candidate-v2',sourceRevision:SOURCE_REVISION,
  historicalManifestSha256:V1.MANIFEST_SHA,candidateManifestSha256:MANIFEST_SHA,
  assetCount:assets.length,assetBytes:assets.reduce((n,a)=>n+a.bytes,0),
  changed:revisionDelta(),unchanged:15,plannedHistoricalCases:V1.plan().length,
  historicalMatrixRebound:false,collectorParityVerified:false,qualificationRebound:false,previewRebound:false,
  actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
module.exports={SOURCE_REVISION,MANIFEST_SHA,CHANGED,assets,revisionDelta,verifyAssets,loadAssets,preflight};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(loadAssets()),null,2));}catch{console.error('HOLD: exact V2 assets unavailable or changed.');process.exitCode=2;}}
}
