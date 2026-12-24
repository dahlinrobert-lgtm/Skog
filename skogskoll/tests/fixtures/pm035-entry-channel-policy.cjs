'use strict';
// Offline design rehearsal only. No router, auth, hosting, promotion, deploy, or real release authority.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const M=require('./pm035-entry-acceptance.cjs');
const SOURCE_REVISION='aa9499f3f0261ab6920500e0eab4725d99997d97';
const MATRIX_SHA='06dec00dde69363b6ffd63f62b9a248a05bfd9efc82bd77f46dd603c49a96dcc';
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(sha(fs.readFileSync(path.join(__dirname,'pm035-entry-acceptance.cjs'))),MATRIX_SHA);
const SURFACES=Object.freeze(['app','web']);
const CHANNELS=Object.freeze(['beta','rc','production']);
const LABELS=Object.freeze({beta:'Beta',rc:'Releasekandidat',production:'Skarp'});
const ROUTES=Object.freeze({app:'./pm035-shell-candidate.html',web:'./pm035-web-candidate.html'});
const GATES=Object.freeze(['build_ci','responsive_customer_journey','security_access_isolation','data_quality_and_rights','visual_asset_rights','independent_review','target_config_and_migrations','rollback_and_restore']);
const hold=()=>({mode:'OFFLINE_DESIGN_ONLY',deploymentAuthorized:false,publicationAuthorized:false,browserAuthorized:false,release:'HOLD'});
const hex=(v,n)=>typeof v==='string'&&v.length===n&&/^[0-9a-f]+$/.test(v);
function exact(o,keys){assert(o&&Object.getPrototypeOf(o)===Object.prototype);assert.deepEqual(Object.keys(o).sort(),[...keys].sort());}
// Audience is a view-design selector, NOT authentication. No real URLs, even in a hypothetical approved future.
function portalProjection(options){
 exact(options,['audience','includeRc']);const {audience,includeRc}=options;
 assert(['internal_design','public_design'].includes(audience));assert.equal(typeof includeRc,'boolean');
 const rows=[];
 for(const surface of SURFACES){
  for(const channel of CHANNELS){
   if(channel==='rc'&&(!includeRc||audience!=='internal_design'))continue;
   if(channel==='beta'&&audience==='public_design')continue;
   const local=audience==='internal_design'&&channel==='beta';
   rows.push({surface,channel,label:LABELS[channel],state:local?'local_synthetic_prototype':channel==='rc'?'optional_private_reserved':'not_launched',
    href:local?ROUTES[surface]:null,enabled:local,access:local?'offline_fixture_only':channel==='rc'?'future_reviewer_only':'not_available'});
  }
 }
 return {audience,rows,...hold()};
}
// A future release must promote an exact immutable build, not whatever beta happens to contain later.
// RC is a logical review step; its own deployment is optional. This three-configuration rehearsal is only a target-model proposal.
// The following only validates synthetic metadata. References/status are NOT authenticated evidence or isolation proof.
function candidateIdentity(o){
 exact(o,['surface','sourceRevision','artifactSha256','targetConfigSha256','rcConfigSha256','betaConfigSha256','targetRelease']);
 assert(SURFACES.includes(o.surface));assert(hex(o.sourceRevision,40));assert(hex(o.artifactSha256,64));
 for(const k of ['targetConfigSha256','rcConfigSha256','betaConfigSha256'])assert(hex(o[k],64));
 assert.equal(new Set([o.targetConfigSha256,o.rcConfigSha256,o.betaConfigSha256]).size,3,'separate channel configurations');
 assert(typeof o.targetRelease==='string'&&o.targetRelease.length<=32&&/^\d+\.\d+\.\d+$/.test(o.targetRelease),'fixed product version');
 return sha(JSON.stringify([o.surface,o.sourceRevision,o.artifactSha256,o.targetConfigSha256,o.rcConfigSha256,o.betaConfigSha256,o.targetRelease]));
}
function checkReview(candidate,packet){
 try{
  const candidateSha256=candidateIdentity(candidate);
  exact(packet,['sourceChannel','reviewChannel','targetChannel','candidateSha256','mode','evidence']);
  assert.equal(packet.mode,'SYNTHETIC_REHEARSAL');assert.equal(packet.sourceChannel,'beta');assert.equal(packet.reviewChannel,'rc');assert.equal(packet.targetChannel,'production');
  assert.equal(packet.candidateSha256,candidateSha256);
  assert(Array.isArray(packet.evidence)&&packet.evidence.length===GATES.length);
  for(const [i,row] of packet.evidence.entries()){
   exact(row,['gate','candidateSha256','result','syntheticReceiptSha256']);
   assert.equal(row.gate,GATES[i]);assert.equal(row.candidateSha256,candidateSha256);
   assert.equal(row.result,'MOCK_PASS');assert(hex(row.syntheticReceiptSha256,64));
  }
  assert.equal(new Set(packet.evidence.map(x=>x.syntheticReceiptSha256)).size,GATES.length,'distinct synthetic receipts');
  return {status:'SYNTHETIC_REVIEW_PACKET_COMPLETE',candidateSha256,gateCount:GATES.length,...hold()};
 }catch{return {status:'HOLD_INVALID_OR_INCOMPLETE',...hold()};}
}
function preflight(files){
 M.verifyAssets(files);
 const portal=files.get('skogskoll/tests/browser/customer-journey/pm035-entry.html').toString('utf8');
 // Pin via existing manifest, then establish that the current immutable portal has exactly two local links and two native disabled controls.
 assert.deepEqual([...portal.matchAll(/<a href="([^"]+)"/g)].map(m=>m[1]),SURFACES.map(s=>ROUTES[s]));
 assert.equal((portal.match(/<button type="button" disabled>/g)||[]).length,2);
 return {sourceRevision:SOURCE_REVISION,manifestSha256:M.MANIFEST_SHA,matrixSha256:MATRIX_SHA,unchangedBrowserCases:M.plan().length,
  current:portalProjection({audience:'internal_design',includeRc:false}),optionalRc:portalProjection({audience:'internal_design',includeRc:true}),
  publicProposal:portalProjection({audience:'public_design',includeRc:true}),requiredReviewGates:GATES,actualBrowserRuns:0,...hold()};
}
module.exports={SOURCE_REVISION,SURFACES,CHANNELS,GATES,portalProjection,candidateIdentity,checkReview,preflight};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No release operation.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(M.loadAssets()),null,2));}catch{console.error('HOLD: pinned design preflight failed.');process.exitCode=2;}}
}
