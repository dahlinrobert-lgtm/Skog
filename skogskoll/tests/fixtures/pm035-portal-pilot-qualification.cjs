'use strict';
// Inert qualification index: never launches, installs, acquires, approves or promotes anything.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const BASE='2dd77e91e982d467af3cc9c138f58dd3eaffabe5';
const PIN=Object.freeze({
 'pm035-entry-portal-dom.cjs':'c9c1936bee502d22ef6d85eb6e57af5915f9a433bd0ccf5382f307232c6e9815',
 'pm035-entry-measurement.cjs':'c33be97c4ea5c6c63a572b784dfd9b21a8aa3298fea61d1163477da6aeb8ebd6',
 'pm035-entry-acceptance.cjs':'06dec00dde69363b6ffd63f62b9a248a05bfd9efc82bd77f46dd603c49a96dcc',
 'pm035-entry-acceptance-assets.json':'2d1c98521ad94fbfc16514a3808a86dca3af02ac8d3358156c79ce599fa6faa5'
});
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const hashJSON=o=>sha(Buffer.from(JSON.stringify(o),'utf8'));
const exact=(o,k)=>{assert(o&&Object.getPrototypeOf(o)===Object.prototype);assert.deepEqual(Object.keys(o).sort(),[...k].sort());};
const digest=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);
const SCHEMA='pm035-portal-pilot-qualification-v1';
const REQUIREMENTS=Object.freeze([
 'runtime_origin_and_support','dependency_and_engine_byte_lock','private_disposable_host',
 'nonroot_sandbox_and_os_no_egress','external_supervisor_deadline_and_cleanup',
 'blank_context_route_ownership','capture_free_private_report_custody','separate_owner_execution_decision'
]);
// Bounds only on receipt index inputs, not an actual process, filesystem or wire budget.
const MAX_RECEIPT=64*1024,MAX_TOTAL=512*1024;
function pinnedInputs(){
 for(const [name,hash] of Object.entries(PIN))assert.equal(sha(fs.readFileSync(path.join(__dirname,name))),hash,'pinned input drift');
 const M=require('./pm035-entry-acceptance.cjs'),P=require('./pm035-entry-portal-dom.cjs');
 return {M,P};
}
function plan(files){
 const {M,P}=pinnedInputs();const p=P.preflight(files);
 assert.equal(p.planned,7);assert.equal(p.fullMatrixPlanned,33);assert.equal(p.collectorSha256,PIN['pm035-entry-portal-dom.cjs']);
 const body={schema:SCHEMA,scope:'FIRST_SEVEN_PORTAL_PROFILES_ONLY',reviewedMain:BASE,collectorSourceRevision:p.sourceRevision,
 pins:{...PIN},assetCount:M.assets.length,profiles:p.cases.map(row=>({...row,viewport:M.profiles.find(x=>x.id===row.profile)})),
 proposedCeilings:{maxRuns:1,maxSeconds:900,maxContexts:7,maxReportBytes:65536,maxCaptures:0,maxExternalRequests:0},
 requirements:[...REQUIREMENTS],excluded:['runtime-acquisition','installation','layout-and-journey','private-photo-font','production','hosting','job-computer','automatic-retry']};
 return {...body,planSha256:hashJSON(body)};
}
function missingIndex(p){
 return {schema:SCHEMA,planSha256:p.planSha256,reviewedMain:p.reviewedMain,receipts:REQUIREMENTS.map(kind=>({kind,status:'MISSING'}))};
}
const hold=()=>({browserAuthorized:false,acquisitionAuthorized:false,publicationAuthorized:false,release:'HOLD',actualBrowserRuns:0,visualAcceptance:false});
function inspectIndex(files,index,receiptBytes){
 const p=plan(files);exact(index,['schema','planSha256','reviewedMain','receipts']);
 assert.equal(index.schema,SCHEMA);assert.equal(index.planSha256,p.planSha256);assert.equal(index.reviewedMain,BASE);
 assert(Array.isArray(index.receipts));assert.equal(index.receipts.length,REQUIREMENTS.length);
 assert(receiptBytes instanceof Map);assert(receiptBytes.size<=REQUIREMENTS.length);
 const seen=new Set(),matched=[],missing=[];let total=0;
 for(let i=0;i<REQUIREMENTS.length;i++){
  const r=index.receipts[i];assert(r&&r.kind===REQUIREMENTS[i],'ordered required receipt');
  if(r.status==='MISSING'){exact(r,['kind','status']);assert(!receiptBytes.has(r.kind),'unexpected bytes');missing.push(r.kind);continue;}
  exact(r,['kind','status','sha256','bytes']);assert.equal(r.status,'PRESENTED_UNREVIEWED');
  assert(digest(r.sha256));assert(Number.isSafeInteger(r.bytes)&&r.bytes>0&&r.bytes<=MAX_RECEIPT);
  assert(!seen.has(r.sha256),'receipt cannot discharge several gates');seen.add(r.sha256);
  const bytes=receiptBytes.get(r.kind);assert(Buffer.isBuffer(bytes)&&bytes.length===r.bytes,'receipt byte count');
  assert.equal(sha(bytes),r.sha256,'receipt digest');total+=bytes.length;assert(total<=MAX_TOTAL);
  matched.push(r.kind);
 }
 assert.deepEqual([...receiptBytes.keys()].sort(),[...matched].sort(),'exact receipt set');
 // Byte matching is NOT origin, signature, contents, role, time, isolation or consent verification.
 // Even all presented receipts are unreviewed and the result cannot be passed to collector evidenceGate.
 return {schema:SCHEMA,planSha256:p.planSha256,status:missing.length?'MISSING_EVIDENCE':'INDEX_BYTES_MATCH_UNREVIEWED',
  matched,missing,matchedBytes:total,contentAuthenticated:false,externalControlsVerified:false,ownerDecisionVerified:false,...hold()};
}
module.exports={BASE,PIN,REQUIREMENTS,SCHEMA,plan,missingIndex,inspectIndex};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only; no runtime or execution action');process.exitCode=2;}
 else{try{const {M}=pinnedInputs(),files=M.loadAssets(),p=plan(files);console.log(JSON.stringify({plan:p,index:missingIndex(p),result:inspectIndex(files,missingIndex(p),new Map())},null,2));}catch{console.error('HOLD: pinned qualification inputs unavailable');process.exitCode=2;}}
}
