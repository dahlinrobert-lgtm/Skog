'use strict';
// V3 first-seven: offline host plan, receipt schema, never an execution gate.
// No provider, workflow activation, acquisition, container/browser launch, or network.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const BASE='08ce98b99ee29ea39e042874ff90d66ceb644e7d';
const SCHEMA='pm035-github-host-qualification-v3',CENSUS='pm035-github-host-census-v3',SCOPE='PM035-HOST-CENSUS-ONLY-V3';
const REPO='dahlinrobert-lgtm/Skog',OWNER='dahlinrobert-lgtm',WORKFLOW='.github/workflows/pm035-v3-host-census.yml';
const PORTAL_PLAN='93b932023b7e65fa76e6546c432813cb12d236f3070752e439c19cc1548375d2';
const RECEIPT_LIMIT=8192,root=path.resolve(__dirname,'../../..');
const PIN=Object.freeze({
 'skogskoll/tests/fixtures/pm035-status-qualification.cjs':'de4cc0fe036647e03884951e857a080e6fd45aca2d48bd718eac582021c56952',
 'skogskoll/tests/fixtures/pm035-status-qualification.test.cjs':'380c0a959d4c96ca74e6f462c676d2c796f68d10b716501391ead519737b9ad9',
 'skogskoll/tests/fixtures/pm035-playwright-metadata-preflight.py':'fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d',
 'skogskoll/tests/fixtures/pm035-playwright-metadata-transport.py':'33856a270a5efc2d54997049d340b94d4f47ee10181a6e4b749ea92f2e66c3d2',
 '.github/workflows/pm035-metadata-offline-rehearsal.yml':'8bc085eb2e4d3d3f3f909f8c3a9cea1d9d594e42395643057ef7ebb118f96ffb',
 'skogskoll/tests/fixtures/pm035-github-host-census.py':'d7d5392cfa891a5134d063a220f0b43a09436e9bca3b7cdf6e8baf31d071127d',
 'skogskoll/tests/fixtures/pm035-github-host-census.test.py':'90c73e6d76fda80f68c79402ce63c690632dac06883af1de1153b0677520ee1b'
});
const HIST=Object.freeze({workflowId:468173982,runId:51807273712,jobId:160163926944,runNumber:1,runAttempt:1,
 head:'7351f320c74f6714f521bd89325658732dac1417',event:'workflow_dispatch',conclusion:'success',retired:true,consumed:true,
 providerPhase:false,actualBrowserRuns:0});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const hex=(s,n)=>typeof s==='string'&&new RegExp('^[a-f0-9]{'+n+'}$').test(s);
const positive=s=>typeof s==='string'&&/^[1-9][0-9]{0,15}$/.test(s);
const exact=(o,keys)=>{assert(o&&Object.getPrototypeOf(o)===Object.prototype);assert.deepEqual(Object.keys(o).sort(),[...keys].sort(),'exact fields');};
const hold=()=>({runtimeQualified:false,hostQualified:false,osNoEgressVerified:false,ownerDecisionVerified:false,
 browserAuthorized:false,metadataAuthorized:false,acquisitionAuthorized:false,hostingAuthorized:false,publicationAuthorized:false,
 actualBrowserRuns:0,release:'HOLD'});
function pinnedInputs(){
 for(const [p,h] of Object.entries(PIN))assert.equal(sha(fs.readFileSync(path.join(root,p))),h,'reviewed input drift: '+p);
 const retired=fs.readFileSync(path.join(root,'.github/workflows/pm035-metadata-offline-rehearsal.yml'),'utf8');
 assert.equal((retired.match(/^    if: \$\{\{ false && /gm)||[]).length,1,'retirement guard');
 assert(!fs.existsSync(path.join(root,WORKFLOW)),'host-census workflow must remain absent in this candidate');
 return {Q:require('./pm035-status-qualification.cjs'),P:require('./pm035-status-portal.cjs')};
}
function plan(files){
 const {Q}=pinnedInputs(),v3=Q.plan(files);assert.equal(v3.planSha256,PORTAL_PLAN);
 const pilot=v3.firstSeven;assert.equal(pilot.caseIds.length,7);assert.equal(pilot.contexts,7);assert.equal(pilot.documents,35);
 assert(pilot.gates.every(g=>g.status==='MISSING'));
 const body={schema:SCHEMA,reviewedMain:BASE,portalPlanSha256:PORTAL_PLAN,pins:{...PIN},
  observedHistoricalOffline:{...HIST},hostCandidate:{repository:REPO,visibility:'public',runnerLabel:'ubuntu-24.04',
   runnerEnvironment:'github-hosted',architecture:'linux/amd64',freshness:'NEW_JOB_REQUIRED',historicalRunnerIsNotCurrent:true},
  next:{stage:'HOST_CENSUS_ONLY',scope:SCOPE,proposedWorkflowPath:WORKFLOW,workflowPresent:false,
   trigger:'workflow_dispatch',ref:'refs/heads/main',actor:OWNER,triggeringActor:OWNER,runNumber:1,runAttempt:1,
   default:'DO-NOT-RUN',permissions:{},maxRuns:1,maxSeconds:180,maxReceiptBytes:RECEIPT_LIMIT,
   maxProviderCalls:0,maxBrowserStarts:0,maxInstallations:0,maxContainerStarts:0,maxCaptures:0,maxRawArtifactUploads:0,
   noCheckout:true,noThirdPartyActions:true,noSecrets:true,noOIDC:true,noRetry:true,ownerApproval:'MISSING',
   receiptOnly:'PUBLIC_SANITIZED_CATEGORIES',censusIsNotIsolationProof:true},
  stages:[
   {id:'HOST_CENSUS_ONLY',status:'MISSING',needs:['new-separate-approval','sealed-disabled-workflow-review','fresh-public-repo-standard-runner','run-census-zero','sanitized-receipt-custody'],result:'UNREVIEWED_HOST_METADATA_ONLY'},
   {id:'PROVIDER_METADATA_ONLY',status:'HOLD',candidateVersion:'1.66.0',candidateImage:'mcr.microsoft.com/playwright:v1.66.0-noble',
    ceilings:{maxGets:5,maxBytesEach:2097152,parentSeconds:120,maxJobSeconds:300,packageLayerBinaryGets:0,browserStarts:0},
    needs:['new-explicit-approval','bounded-exact-GET-transport','private-raw-public-metadata-custody','HTTPS-provenance-and-freshness-review'],
    result:'METADATA_NOT_RUNTIME_LOCK'},
   {id:'RUNTIME_BYTE_LOCK',status:'HOLD',needs:['supported-current-version-review','signed-or-independent-origin-verification','pinned-linux-amd64-image-digest','complete-Node-package-and-browser-engine-closure','exact-bytes-digests-licenses','separate-acquisition-approval'],result:'NO_AUTOMATIC_VERSION_FALLBACK'},
   {id:'ISOLATION_REHEARSAL',status:'HOLD',needs:['new-disposable-standard-host','pinned-image-and-runtime-lock','network-none-and-no-host-network','independent-OS-network-namespace-and-denial-observation','nonroot-uid-and-Chromium-sandbox-evidence','reviewed-seccomp-profile','no-privileged-mode-host-PID-IPC-Docker-socket-or-secrets','read-only-source-and-rootfs-bounded-tmp-and-shm','external-deadline-kill-and-cleanup-evidence','no-captures-or-raw-artifacts'],result:'NO_BROWSER_WITHOUT_SEPARATE_APPROVAL'},
   {id:'FIRST_SEVEN_PORTAL',status:'HOLD',needs:['all-eight-external-gates-reviewed','new-owner-execution-decision','exact-reviewed-wrapper-runner-and-lock','disposable-empty-contexts','serviceWorkers-block','route-ownership-no-fallback','outside-context-egress-denial','external-supervisor-and-private-sanitary-receipt'],result:'ONLY_SEVEN_PORTAL_CASES'},
   {id:'VISUAL_AND_PRIVATE_BETA',status:'HOLD',needs:['separate-visual-review','separate-private-hosting-access-and-cost-decision'],result:'NOT_A_PUBLICATION'}
  ],firstSeven:{caseIds:[...pilot.caseIds],contexts:pilot.contexts,documents:pilot.documents,ceilings:{...pilot.proposedCeilings},
   gates:pilot.gates.map(g=>({...g}))},...hold()};
 return {...body,hostPlanSha256:sha(Buffer.from(JSON.stringify(body)))};
}
const canonical=o=>Array.isArray(o)?o.map(canonical):o&&typeof o==='object'?Object.fromEntries(Object.keys(o).sort().map(k=>[k,canonical(o[k])])):o;
// Supplied binding is a future reviewer-provided declaration, not authentication.
// All-present host report remains unreviewed and cannot discharge any of the eight gates.
function inspectCensus(files,index,binding,bytes){
 const expected=plan(files);assert.deepEqual(index,expected,'exact V3 qualification plan');
 if(binding===undefined&&bytes===undefined)return {schema:SCHEMA,hostPlanSha256:expected.hostPlanSha256,status:'MISSING_CENSUS',gates:expected.firstSeven.gates,...hold()};
 exact(binding,['hostPlanSha256','portalPlanSha256','reviewedMain','workflowBlobSha256','runId','jobId','receiptSha256']);
 assert.equal(binding.hostPlanSha256,expected.hostPlanSha256);assert.equal(binding.portalPlanSha256,PORTAL_PLAN);
 assert(hex(binding.reviewedMain,40)&&hex(binding.workflowBlobSha256,64)&&hex(binding.receiptSha256,64));
 assert(positive(binding.runId)&&positive(binding.jobId)&&binding.runId!==String(HIST.runId)&&binding.jobId!==String(HIST.jobId));
 assert(Buffer.isBuffer(bytes)&&bytes.length>0&&bytes.length<=RECEIPT_LIMIT);assert.equal(sha(bytes),binding.receiptSha256);
 const r=JSON.parse(bytes.toString('utf8'));assert.deepEqual(bytes,Buffer.from(JSON.stringify(canonical(r))+'\n'),'canonical ASCII receipt; duplicate/extra bytes denied');
 exact(r,['schema','scope','portalPlanSha256','identity','facts','explicitProviderCalls','browserStarts','installations','containerStarts','captures','rawArtifactUploads','isolationVerified','runtimeQualified','browserAuthorized','acquisitionAuthorized','release']);
 assert.equal(r.schema,CENSUS);assert.equal(r.scope,SCOPE);assert.equal(r.portalPlanSha256,PORTAL_PLAN);
 const i=r.identity;
 exact(i,['repository','ref','event','actor','triggeringActor','runNumber','runAttempt','runId','reviewedMain','workflowPath','workflowCommit','runnerEnvironment','runnerOS','runnerArch','imageOS','imageVersion']);
 for(const [k,v] of Object.entries({repository:REPO,ref:'refs/heads/main',event:'workflow_dispatch',actor:OWNER,triggeringActor:OWNER,
  runNumber:1,runAttempt:1,runId:binding.runId,reviewedMain:binding.reviewedMain,workflowPath:WORKFLOW,workflowCommit:binding.reviewedMain,
  runnerEnvironment:'github-hosted',runnerOS:'Linux',runnerArch:'X64',imageOS:'ubuntu24'}))assert.equal(i[k],v);
 assert(typeof i.imageVersion==='string'&&/^[0-9]{8}\.[0-9]{1,6}\.[0-9]{1,6}$/.test(i.imageVersion));
 const f=r.facts;exact(f,['machine','uidClass','pythonVersion','nodeExecutablePresent','dockerExecutablePresent','timeoutExecutablePresent']);
 assert.equal(f.machine,'x86_64');assert(['root','nonroot'].includes(f.uidClass));assert(typeof f.pythonVersion==='string'&&/^3\.[0-9]{1,2}\.[0-9]{1,3}$/.test(f.pythonVersion));
 for(const k of ['nodeExecutablePresent','dockerExecutablePresent','timeoutExecutablePresent'])assert.equal(typeof f[k],'boolean');
 for(const k of ['explicitProviderCalls','browserStarts','installations','containerStarts','captures','rawArtifactUploads'])assert.equal(r[k],0);
 for(const k of ['isolationVerified','runtimeQualified','browserAuthorized','acquisitionAuthorized'])assert.equal(r[k],false);
 assert.equal(r.release,'HOLD');
 const missing=['nodeExecutablePresent','dockerExecutablePresent','timeoutExecutablePresent'].filter(k=>!f[k]);
 if(f.uidClass!=='nonroot')missing.push('nonroot_host_uid');
 return {schema:SCHEMA,hostPlanSha256:expected.hostPlanSha256,status:missing.length?'HOST_REQUIREMENTS_MISSING_UNREVIEWED':'CENSUS_BYTES_MATCH_UNREVIEWED',
  missing,receiptSha256:binding.receiptSha256,receiptBytes:bytes.length,runId:binding.runId,jobId:binding.jobId,
  externalBindingAuthenticated:false,gates:expected.firstSeven.gates,...hold()};
}
module.exports={BASE,SCHEMA,CENSUS,SCOPE,PORTAL_PLAN,WORKFLOW,HIST,PIN,RECEIPT_LIMIT,plan,inspectCensus};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No execution or acquisition.');process.exitCode=2;}
 else{try{const {P}=pinnedInputs(),f=P.loadAssets(),p=plan(f);console.log(JSON.stringify({plan:p,result:inspectCensus(f,p)},null,2));}catch{console.error('HOLD: pinned qualification inputs unavailable.');process.exitCode=2;}}
}
