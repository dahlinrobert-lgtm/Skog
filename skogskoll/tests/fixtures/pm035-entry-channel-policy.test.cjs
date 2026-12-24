'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),crypto=require('node:crypto'),path=require('node:path'),{spawnSync}=require('node:child_process');
const P=require('./pm035-entry-channel-policy.cjs'),M=require('./pm035-entry-acceptance.cjs');
const candidate=()=>({surface:'web',sourceRevision:'1'.repeat(40),artifactSha256:'2'.repeat(64),targetConfigSha256:'3'.repeat(64),rcConfigSha256:'4'.repeat(64),betaConfigSha256:'5'.repeat(64),targetRelease:'1.0.0'});
const packet=c=>{const candidateSha256=P.candidateIdentity(c);return {sourceChannel:'beta',reviewChannel:'rc',targetChannel:'production',candidateSha256,mode:'SYNTHETIC_REHEARSAL',
 evidence:P.GATES.map(gate=>({gate,candidateSha256,result:'MOCK_PASS',syntheticReceiptSha256:crypto.createHash('sha256').update(gate).digest('hex')}))};};
const blocked=o=>{assert.equal(o.release,'HOLD');assert.equal(o.deploymentAuthorized,false);assert.equal(o.publicationAuthorized,false);assert.equal(o.browserAuthorized,false);};
test('current prototype: four entries; exactly two allowed local beta fixture links',()=>{
 const x=P.preflight(M.loadAssets());assert.equal(x.unchangedBrowserCases,33);assert.equal(x.actualBrowserRuns,0);
 assert.equal(x.current.rows.length,4);assert.deepEqual(x.current.rows.filter(r=>r.enabled).map(r=>[r.channel,r.href]),[['beta','./pm035-shell-candidate.html'],['beta','./pm035-web-candidate.html']]);
 for(const r of x.current.rows.filter(r=>r.channel==='production'))assert.equal(r.href,null);blocked(x);
});
test('optional RC adds two private placeholders, not actual routes',()=>{
 const x=P.portalProjection({audience:'internal_design',includeRc:true});assert.equal(x.rows.length,6);
 assert.deepEqual(x.rows.filter(r=>r.channel==='rc').map(r=>[r.surface,r.href,r.enabled,r.access]),[['app',null,false,'future_reviewer_only'],['web',null,false,'future_reviewer_only']]);blocked(x);
});
test('future public design has no RC or beta links even when option selected',()=>{
 for(const includeRc of [false,true]){const x=P.portalProjection({audience:'public_design',includeRc});assert.equal(x.rows.length,2);assert(x.rows.every(r=>r.channel==='production'&&!r.enabled&&r.href===null));blocked(x);}
});
test('unknown audience or nonboolean RC fails closed',()=>{
 for(const x of [{audience:'admin',includeRc:true},{audience:'internal_design',includeRc:'true'},{audience:'public_design'},{audience:'internal_design',includeRc:true,ownerApproved:true}])assert.throws(()=>P.portalProjection(x));
});
test('complete packet for each surface is still synthetic HOLD',()=>{
 for(const surface of P.SURFACES){const c={...candidate(),surface};const x=P.checkReview(c,packet(c));assert.equal(x.status,'SYNTHETIC_REVIEW_PACKET_COMPLETE');assert.equal(x.gateCount,8);blocked(x);}
});
test('no skipped RC, direct beta promotion, channel substitution or real evidence claims',()=>{
 const c=candidate();for(const [k,v] of [['reviewChannel','beta'],['reviewChannel',null],['sourceChannel','production'],['targetChannel','beta'],['mode','LIVE'],['mode','APPROVED']]){
 const p=packet(c);p[k]=v;assert.equal(P.checkReview(c,p).status,'HOLD_INVALID_OR_INCOMPLETE');blocked(P.checkReview(c,p));}
});
test('build, surface, product version and any environment config change invalidates prior receipts',()=>{
 const c=candidate(),p=packet(c);
 for(const [k,v] of [['surface','app'],['sourceRevision','6'.repeat(40)],['artifactSha256','6'.repeat(64)],['targetRelease','1.0.1'],['targetConfigSha256','6'.repeat(64)],['rcConfigSha256','6'.repeat(64)],['betaConfigSha256','6'.repeat(64)]]){
 const z={...c,[k]:v};assert.notEqual(P.candidateIdentity(z),P.candidateIdentity(c));assert.equal(P.checkReview(z,p).status,'HOLD_INVALID_OR_INCOMPLETE');}
});
test('shared environment config or malformed/extra candidate rejected',()=>{
 const c=candidate(),p=packet(c);
 for(const z of [{...c,rcConfigSha256:c.betaConfigSha256},{...c,targetConfigSha256:c.rcConfigSha256},{...c,artifactSha256:'latest'},{...c,targetRelease:'latest'},{...c,url:'https://example.invalid'},{...c,surface:'combined'}])assert.equal(P.checkReview(z,p).status,'HOLD_INVALID_OR_INCOMPLETE');
});
test('missing, duplicate, reordered, failed, unbound, spoofed or replayed gate cannot complete',()=>{
 const c=candidate();const mutate=[p=>p.evidence.pop(),p=>p.evidence.push(p.evidence[0]),p=>p.evidence.reverse(),p=>p.evidence[0].result='FAIL',p=>p.evidence[0].result='PASS',p=>p.evidence[0].candidateSha256='f'.repeat(64),p=>p.evidence[0].syntheticReceiptSha256='unverified',p=>p.evidence[1].syntheticReceiptSha256=p.evidence[0].syntheticReceiptSha256,p=>p.evidence[0].ownerApproved=true,p=>p.deploy=true];
 for(const m of mutate){const p=packet(c);m(p);const x=P.checkReview(c,p);assert.equal(x.status,'HOLD_INVALID_OR_INCOMPLETE');blocked(x);}
});
test('pinned original portal and existing 33-case matrix not silently changed',()=>{
 const files=M.loadAssets(),key='skogskoll/tests/browser/customer-journey/pm035-entry.html';const b=Buffer.from(files.get(key));b[0]^=1;files.set(key,b);assert.throws(()=>P.preflight(files));
});
test('CLI preflight only; promotion, deploy, browser and serve rejected',()=>{
 const f=path.join(__dirname,'pm035-entry-channel-policy.cjs');const run=(...a)=>spawnSync(process.execPath,[f,...a],{encoding:'utf8'});
 const x=run('--preflight');assert.equal(x.status,0);blocked(JSON.parse(x.stdout));
 for(const a of [[],['--promote'],['--deploy'],['--browser'],['--serve'],['--preflight','--deploy']])assert.equal(run(...a).status,2);
});
