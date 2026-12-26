'use strict';
// Inert proposal only. No execution, network, workflow, provider or owner authority.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const ROOT=path.resolve(__dirname,'../../..');
const BASE='8d1e3330030aa3c7a22c95d7ae3915874652d822';
const PORTAL_PLAN='93b932023b7e65fa76e6546c432813cb12d236f3070752e439c19cc1548375d2';
const REPO='dahlinrobert-lgtm/Skog',OWNER='dahlinrobert-lgtm';
const PROPOSED_PATH='.github/workflows/pm035-consolidated-metadata-01.yml';
const PROPOSED_REF='refs/heads/ci/pm035-consolidated-metadata-01';
const PIN=Object.freeze({
 'skogskoll/tests/fixtures/pm035-status-qualification.cjs':'de4cc0fe036647e03884951e857a080e6fd45aca2d48bd718eac582021c56952',
 'skogskoll/tests/fixtures/pm035-playwright-metadata-preflight.py':'fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d',
 'skogskoll/tests/fixtures/pm035-playwright-metadata-transport.py':'33856a270a5efc2d54997049d340b94d4f47ee10181a6e4b749ea92f2e66c3d2',
 '.github/workflows/pm035-metadata-offline-rehearsal.yml':'8bc085eb2e4d3d3f3f909f8c3a9cea1d9d594e42395643057ef7ebb118f96ffb',
 '.github/workflows/pm035-v3-host-census.yml':'a0a1570910f00580a32deee6ad26595ff4e3935ac17ea7eb3e6037862063d0d4',
 '.github/workflows/pm035-frozen-host-census-01.yml':'30c638426c3dae0bfc6fe19d9caafaf9b3670f933c26b113777a464632a6a653'
});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const hex=(s,n)=>typeof s==='string'&&new RegExp('^[a-f0-9]{'+n+'}$').test(s);
const positive=s=>typeof s==='string'&&/^[1-9][0-9]{0,15}$/.test(s);
const exact=(o,keys)=>{assert(o&&Object.getPrototypeOf(o)===Object.prototype);assert.deepEqual(Object.keys(o).sort(),[...keys].sort(),'exact fields');};
const hold=()=>({ownerDecisionVerified:false,externalControlsVerified:false,hostQualified:false,runtimeQualified:false,
 noEgressVerified:false,metadataAuthorized:false,acquisitionAuthorized:false,browserAuthorized:false,dispatchAuthorized:false,
 hostingAuthorized:false,publicationAuthorized:false,actualBrowserRuns:0,release:'HOLD'});
function pinnedInputs(){
 for(const [p,h] of Object.entries(PIN)){
  const bytes=fs.readFileSync(path.join(ROOT,p));assert.equal(sha(bytes),h,'pinned input drift: '+p);
  if(p.endsWith('.yml'))assert.equal((bytes.toString('utf8').match(/^    if: \$\{\{ false && /gm)||[]).length,1,'retired guard');
 }
 assert(!fs.existsSync(path.join(ROOT,PROPOSED_PATH)),'proposal must not be activated');
 return {Q:require('./pm035-status-qualification.cjs'),P:require('./pm035-status-portal.cjs')};
}
function plan(files){
 const {Q}=pinnedInputs(),v=Q.plan(files),s=v.firstSeven;
 assert.equal(v.planSha256,PORTAL_PLAN);assert.equal(s.caseIds.length,7);assert.equal(s.contexts,7);assert.equal(s.documents,35);
 assert(v.cases.every(c=>c.status==='NOT_RUN')&&s.gates.every(g=>g.status==='MISSING'));
 const body={schema:'pm035-consolidated-qualification-proposal-v1',reviewedMain:BASE,portalPlanSha256:PORTAL_PLAN,pins:{...PIN},
  retired:[{workflowId:'468173982',runs:[{id:'51807273712',number:1,attempt:1,conclusion:'success',scope:'OFFLINE_ONLY'}]},
   {workflowId:'468529558',runs:[{id:'51965741410',number:1,attempt:2,conclusion:'skipped'}, {id:'51966666410',number:2,attempt:1,conclusion:'skipped'}]},
   {workflowId:'469320990',runs:[{id:'51976357557',number:1,attempt:1,conclusion:'skipped',reason:'WRONG_REF'},
    {id:'51976896961',number:2,attempt:1,conclusion:'skipped',reason:'RUN_NUMBER_NOT_ONE'}]}],
  hostPolicy:{standaloneHostOnlyRunRequired:false,reason:'DISPOSABLE_HOST_IS_NOT_TRANSFERABLE',
   sameJobCensusBeforeEveryApprovedLivePhase:true,recheckIsolationInBrowserJob:true,
   separateIsolationRehearsalRetained:true,proposalNeedsOwnerReview:true},
  phases:[
   {id:'A_METADATA_ONLY',state:'HOLD',candidateVersion:'1.66.0',needs:['fresh-support-origin-review','owner-choice-of-custody-and-environment','separate-metadata-approval','exact-reviewed-transport-and-gate','same-job-host-check'],
    custody:{publicLog:'SANITIZED_SUMMARY_ONLY',publicRawArtifacts:false,privateRawCustody:'MISSING'},ceilings:{maxRuns:1,maxSeconds:300,parentSeconds:120,maxGets:5,maxBytesEach:2097152,packageLayerBinaryGets:0,browserStarts:0}},
   {id:'B_RUNTIME_BYTE_LOCK',state:'HOLD',needs:['reviewed-metadata-and-independent-origin-support','exact-complete-byte-lock-and-licenses','separate-acquisition-approval','same-job-host-check'],browserStarts:0},
   {id:'C_ISOLATION_REHEARSAL',state:'HOLD',needs:['new-separate-approval','exact-runtime-lock','same-job-host-check','verified-no-egress-nonroot-sandbox','external-supervisor-deadline-cleanup','private-receipt-custody'],browserStarts:0},
   {id:'D_FIRST_SEVEN_PORTAL',state:'HOLD',needs:['separately-reviewed-isolation-receipt','all-eight-external-gates-reviewed','new-separate-owner-execution-decision','same-job-host-and-isolation-recheck','blank-context-route-ownership','external-supervisor-and-private-receipt-custody'],ceilings:{...s.proposedCeilings},cases:[...s.caseIds],contexts:s.contexts,documents:s.documents},
   {id:'E_PRIVATE_BETA',state:'HOLD',needs:['actual-browser-results-reviewed','separate-human-visual-review','separate-private-hosting-access-cost-and-rights-decision']}
  ],
  proposedInvocation:{workflowPath:PROPOSED_PATH,ref:PROPOSED_REF,exists:false,mode:'FIXED_REF_SINGLE_COPY_FIELD',
   confirmationFormat:'RUN-METADATA-ONLY:<reviewed-revision>',default:'DO-NOT-RUN',permissions:{},
   runNumber:1,runAttempt:1,maxRuns:1,reviewMaxSeconds:300,
   screenshotBeforeSubmit:true,connectorDispatchAvailable:false,externalBindingAuthenticated:false},
  firstSeven:{caseIds:[...s.caseIds],contexts:s.contexts,documents:s.documents,gates:s.gates.map(g=>({...g})),counts:{...v.counts}},
  ...hold()};
 return {...body,planSha256:sha(Buffer.from(JSON.stringify(body)))};
}
function inspect(files,index){
 const expected=plan(files);assert.deepEqual(index,expected,'exact proposal required');
 return {status:'STATIC_PROPOSAL_MATCH',planSha256:expected.planSha256,firstSeven:expected.firstSeven,...hold()};
}
// Purely compares a hypothetical reviewed future candidate and a declared UI preview.
// A match is NOT authentication, owner approval, an instruction to submit, or an execution gate.
// Do not use for old workflows; no actual new workflow/ref is created by this proposal.
function compareInvocation(expected,observed,now){
 exact(expected,['workflowId','workflowPath','ref','revision','workflowSha256']);
 exact(observed,['workflowId','workflowPath','selectedRef','reviewedRevision','workflowSha256','owner','confirmation','runCount','runCensusComplete','reviewedAt']);
 assert(positive(expected.workflowId)&&!['468173982','468529558','469320990'].includes(expected.workflowId));
 assert.equal(expected.workflowPath,PROPOSED_PATH);assert.equal(expected.ref,PROPOSED_REF);
 assert(hex(expected.revision,40)&&hex(expected.workflowSha256,64));
 for(const [k,v] of Object.entries({workflowId:expected.workflowId,workflowPath:expected.workflowPath,selectedRef:expected.ref,
  reviewedRevision:expected.revision,workflowSha256:expected.workflowSha256,owner:OWNER,
  confirmation:'RUN-METADATA-ONLY:'+expected.revision,runCount:0,runCensusComplete:true}))assert.equal(observed[k],v,k);
 assert(Number.isSafeInteger(now)&&Number.isSafeInteger(observed.reviewedAt)&&now>=observed.reviewedAt&&now-observed.reviewedAt<=300,'fresh review');
 return {status:'DECLARED_UI_MATCH_UNATTESTED',externalBindingAuthenticated:false,...hold()};
}
module.exports={BASE,PIN,PORTAL_PLAN,PROPOSED_PATH,PROPOSED_REF,plan,inspect,compareInvocation};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No execution.');process.exitCode=2;}
 else{try{const {P}=pinnedInputs(),f=P.loadAssets(),i=plan(f);console.log(JSON.stringify({index:i,result:inspect(f,i)},null,2));}catch{console.error('HOLD: exact reviewed inputs unavailable.');process.exitCode=2;}}
}
