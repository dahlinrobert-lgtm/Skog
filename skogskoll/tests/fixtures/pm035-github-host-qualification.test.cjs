'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),crypto=require('node:crypto'),path=require('node:path'),{spawnSync}=require('node:child_process');
const H=require('./pm035-github-host-qualification.cjs'),P=require('./pm035-status-portal.cjs'),files=P.loadAssets(),plan=H.plan(files);
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),canonical=o=>Array.isArray(o)?o.map(canonical):o&&typeof o==='object'?Object.fromEntries(Object.keys(o).sort().map(k=>[k,canonical(o[k])])):o,
 encode=r=>Buffer.from(JSON.stringify(canonical(r))+'\n');
const main='a'.repeat(40),runId='999999999',jobId='999999998';
const fixture=()=>({schema:H.CENSUS,scope:H.SCOPE,portalPlanSha256:H.PORTAL_PLAN,
 identity:{repository:'dahlinrobert-lgtm/Skog',ref:'refs/heads/main',event:'workflow_dispatch',actor:'dahlinrobert-lgtm',triggeringActor:'dahlinrobert-lgtm',runNumber:1,runAttempt:1,runId,reviewedMain:main,workflowPath:H.WORKFLOW,workflowCommit:main,runnerEnvironment:'github-hosted',runnerOS:'Linux',runnerArch:'X64',imageOS:'ubuntu24',imageVersion:'20261225.1.1'},
 facts:{machine:'x86_64',uidClass:'nonroot',pythonVersion:'3.12.16',nodeExecutablePresent:true,dockerExecutablePresent:true,timeoutExecutablePresent:true},
 explicitProviderCalls:0,browserStarts:0,installations:0,containerStarts:0,captures:0,rawArtifactUploads:0,isolationVerified:false,runtimeQualified:false,browserAuthorized:false,acquisitionAuthorized:false,release:'HOLD'});
const binding=b=>({hostPlanSha256:plan.hostPlanSha256,portalPlanSha256:H.PORTAL_PLAN,reviewedMain:main,workflowBlobSha256:'c'.repeat(64),runId,jobId,receiptSha256:sha(b)});
const hold=r=>{assert.equal(r.release,'HOLD');assert.equal(r.actualBrowserRuns,0);for(const k of ['runtimeQualified','hostQualified','osNoEgressVerified','ownerDecisionVerified','browserAuthorized','metadataAuthorized','acquisitionAuthorized','hostingAuthorized','publicationAuthorized'])assert.equal(r[k],false,k);};
const inspect=f=>{const b=encode(f);return H.inspectCensus(files,plan,binding(b),b);};
test('deterministic V3-only plan, exact portal subset and historical consumed one-shot',()=>{
 assert.deepEqual(H.plan(files),plan);assert.equal(plan.firstSeven.caseIds.length,7);assert.equal(plan.firstSeven.contexts,7);assert.equal(plan.firstSeven.documents,35);
 assert.deepEqual(plan.observedHistoricalOffline,H.HIST);assert(H.HIST.consumed&&H.HIST.retired);assert.equal(H.HIST.providerPhase,false);
 assert.equal(plan.next.workflowPresent,false);assert.equal(plan.next.maxSeconds,180);assert.equal(plan.next.maxRuns,1);assert.equal(plan.next.ownerApproval,'MISSING');
 assert.equal(plan.stages[1].ceilings.maxGets,5);assert(plan.stages.slice(1).every(s=>s.status==='HOLD'));
 hold(plan);hold(H.inspectCensus(files,plan));assert.equal(H.inspectCensus(files,plan).status,'MISSING_CENSUS');
});
test('all-present fake host census is unreviewed, no external gate or approval discharged',()=>{
 const r=inspect(fixture());assert.equal(r.status,'CENSUS_BYTES_MATCH_UNREVIEWED');assert.deepEqual(r.missing,[]);
 assert.equal(r.externalBindingAuthenticated,false);assert(r.gates.every(g=>g.status==='MISSING'));hold(r);
 assert(!Object.hasOwn(r,'facts'));assert(!Object.hasOwn(r,'identity'));
});
test('host tool absence and root host observation stay HOLD without optimistic qualification',()=>{
 const r=fixture();r.facts.dockerExecutablePresent=false;r.facts.uidClass='root';
 const a=inspect(r);assert.equal(a.status,'HOST_REQUIREMENTS_MISSING_UNREVIEWED');assert.deepEqual(a.missing,['dockerExecutablePresent','nonroot_host_uid']);hold(a);
});
test('identity mismatch, wrong scope, old workflow, wrong runner, rerun rejected',()=>{
 for(const [k,v] of [['repository','foreign/repo'],['ref','refs/heads/other'],['event','push'],['actor','other'],['triggeringActor','other'],['runNumber',2],['runAttempt',2],['runId','123'],['reviewedMain','b'.repeat(40)],['workflowPath','.github/workflows/pm035-metadata-offline-rehearsal.yml'],['workflowCommit','b'.repeat(40)],['runnerEnvironment','self-hosted'],['runnerOS','Windows'],['runnerArch','ARM64'],['imageOS','ubuntu22'],['imageVersion','unknown']]){
  const r=fixture();r.identity[k]=v;assert.throws(()=>inspect(r),k);
 }
 const r=fixture();r.scope='RUN-BROWSER';assert.throws(()=>inspect(r));
});
test('consumed old run or job cannot be reused even with exact rehashed metadata',()=>{
 const r=fixture();r.identity.runId=String(H.HIST.runId);const b=encode(r),a=binding(b);a.runId=r.identity.runId;assert.throws(()=>H.inspectCensus(files,plan,a,b));
 const bytes=encode(fixture());assert.throws(()=>H.inspectCensus(files,plan,{...binding(bytes),jobId:String(H.HIST.jobId)},bytes));
});
test('raw or extra receipt fields, noncanonical duplicate keys and byte drift rejected',()=>{
 const f=fixture();f.extra='deny';assert.throws(()=>inspect(f));const r=fixture();r.facts.rawPath='/synthetic';assert.throws(()=>inspect(r));
 const bytes=encode(fixture());const dup=Buffer.from(bytes.toString().replace('"release":"HOLD"','"release":"HOLD","release":"HOLD"'));
 assert.throws(()=>H.inspectCensus(files,plan,binding(dup),dup));
 const altered=Buffer.from(bytes);altered[0]^=1;assert.throws(()=>H.inspectCensus(files,plan,binding(bytes),altered));
 const over=Buffer.alloc(H.RECEIPT_LIMIT+1);assert.throws(()=>H.inspectCensus(files,plan,binding(over),over));
});
test('wrong revision, mixed V1/V2, receipt binding and authority promotions rejected',()=>{
 const bytes=encode(fixture());
 for(const mutate of [p=>p.schema='pm035-portal-pilot-qualification-v1',p=>p.portalPlanSha256='0'.repeat(64),p=>p.firstSeven.caseIds.pop(),p=>p.observedHistoricalOffline.consumed=false,p=>p.stages[1].status='PASS',p=>p.next.workflowPresent=true,p=>p.browserAuthorized=true]){
  const x=JSON.parse(JSON.stringify(plan));mutate(x);assert.throws(()=>H.inspectCensus(files,x,binding(bytes),bytes));
 }
 for(const [k,v] of [['hostPlanSha256','0'.repeat(64)],['portalPlanSha256','0'.repeat(64)],['reviewedMain','b'.repeat(40)],['workflowBlobSha256','wrong'],['runId','bad'],['jobId','bad'],['receiptSha256','0'.repeat(64)]])assert.throws(()=>H.inspectCensus(files,plan,{...binding(bytes),[k]:v},bytes));
 for(const k of ['explicitProviderCalls','browserStarts','installations','containerStarts','captures','rawArtifactUploads']){const f=fixture();f[k]=1;assert.throws(()=>inspect(f));}
 for(const k of ['isolationVerified','runtimeQualified','browserAuthorized','acquisitionAuthorized']){const f=fixture();f[k]=true;assert.throws(()=>inspect(f));}
});
test('Python synthetic injected host receipt parses byte-exact in Node without actual census',()=>{
 const script=path.join(__dirname,'pm035-github-host-census.test.py');
 const out=spawnSync('python3',['-B','-c','import runpy,sys; t=runpy.run_path(sys.argv[1]); m=t["M"]; r=m.collect(t["env"](),t["MAIN"],m.SCOPE,t["facts"]); sys.stdout.buffer.write(m.encode(r))',script],{encoding:null,maxBuffer:16384,timeout:5000});
 assert.equal(out.status,0,out.stderr?.toString());assert.deepEqual(out.stdout,encode(fixture()));hold(H.inspectCensus(files,plan,binding(out.stdout),out.stdout));
});
test('CLI preflight only, no browser/host activation flag',()=>{
 const file=path.join(__dirname,'pm035-github-host-qualification.cjs'),ok=spawnSync(process.execPath,[file,'--preflight'],{encoding:'utf8',timeout:5000,maxBuffer:1024*1024});
 assert.equal(ok.status,0,ok.stderr);hold(JSON.parse(ok.stdout).result);
 for(const args of [[],['--run'],['--preflight','--launch']]){const r=spawnSync(process.execPath,[file,...args],{encoding:'utf8',timeout:5000});assert.equal(r.status,2);assert.equal(r.stdout,'');}
});
