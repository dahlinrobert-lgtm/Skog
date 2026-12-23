'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
const h=require('./pm035-browser-acceptance.cjs');
const bytes=fs.readFileSync(path.join(__dirname,h.FIXTURE));
(async()=>{
 const p=h.preflight(bytes);assert.equal(p.cases.length,25);assert.equal(p.actualBrowserRuns,0);assert.equal(p.release,'HOLD');
 assert.equal(new Set(p.cases.map(x=>x.profile+'/'+x.id)).size,25);assert.equal(p.profiles.filter(x=>x.textScale===2).length,1);
 const bad=Buffer.from(bytes);bad[0]^=1;assert.throws(()=>h.verifyFixture(bad),/hash/);assert.throws(()=>h.verifyFixture(bytes.subarray(1)),/length/);
 assert.throws(()=>h.validateEvidence({}),/approval/);const good={fixtureSha256:h.SHA256,approvalReference:'SYNTHETIC-TEST-ONLY',disposableEnvironmentReviewed:true,browserProvenanceReviewed:true,externalNoEgressReviewed:true,processDeadlineReviewed:true,ownerExecutionApproved:true};
 for(const k of ['disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','ownerExecutionApproved'])assert.throws(()=>h.validateEvidence({...good,[k]:false}),/missing/);
 let touched=false;const unopened={context(){touched=true;throw Error('must not inspect page');}};await assert.rejects(h.runWithApprovedBlankPage({bytes,evidence:{},page:unopened}),/approval/);assert.equal(touched,false);
 let calls=0;const result=await h.executeMatrix(async(p,id)=>{calls++;return !(p.id==='mobile-320'&&id==='map-watch-layer');},'mock');
 assert.equal(calls,25);assert.equal(result.passed,24);assert.equal(result.failed,1);assert.equal(result.actualBrowserRuns,0);assert.equal(result.visualAcceptance,false);assert.equal(result.release,'HOLD');
 const none=await h.executeMatrix(async()=>undefined,'mock');assert.equal(none.failed,25);
 const all=await h.executeMatrix(async()=>true,'mock');assert.equal(all.passed,25);assert.equal(all.actualBrowserRuns,0);assert.equal(all.release,'HOLD');
 const cli=cp.spawnSync(process.execPath,[path.join(__dirname,'pm035-browser-acceptance.cjs'),'--preflight'],{encoding:'utf8'});assert.equal(cli.status,0);assert.equal(JSON.parse(cli.stdout).actualBrowserRuns,0);
 const refused=cp.spawnSync(process.execPath,[path.join(__dirname,'pm035-browser-acceptance.cjs'),'--run'],{encoding:'utf8'});assert.equal(refused.status,2);assert.match(refused.stderr,/no browser launch/);
 console.log('PASS: fixed 25-case plan, fixture tamper/truncation rejection, approval gates, mock-only success/failure, no real browser runs, CLI launch refused.');
})().catch(e=>{console.error(e);process.exitCode=1;});
