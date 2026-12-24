'use strict';
// In-memory media and observation adapter rehearsal. No browser, socket, server, capture or runtime entrypoint.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const MATRIX_SHA='06dec00dde69363b6ffd63f62b9a248a05bfd9efc82bd77f46dd603c49a96dcc';
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(digest(fs.readFileSync(path.join(__dirname,'pm035-entry-acceptance.cjs'))),MATRIX_SHA,'matrix drift');
const M=require('./pm035-entry-acceptance.cjs');
const SOURCE_REVISION='6f0a8627282adcf0d1365c2ef2f98121ff2527c2';
const SCHEMA='pm035-entry-media-trace-mock-1',ORIGIN='https://pm035-review.fixture.invalid';
const PREFIX='skogskoll/tests/browser/customer-journey/';
const DOC=Object.freeze({portal:PREFIX+'pm035-entry.html',app:PREFIX+'pm035-shell-candidate.html',web:PREFIX+'pm035-web-candidate.html'});
const SHARED_CSS=[PREFIX+'journey.css',PREFIX+'pm035-shell-candidate.css'];
const WEB_CSS=PREFIX+'pm035-web-entry.css';
const MAX_REQUESTS=192,MAX_MEDIA_BYTES=1024*1024,MAX_MS=900000,MAX_REPORT_BYTES=65536,MAX_INPUT_BYTES=4*1024*1024;
const modules=M.assets.filter(a=>a.path.endsWith('.mjs')).map(a=>a.path);
const mime=p=>p.endsWith('.html')?'text/html; charset=utf-8':p.endsWith('.css')?'text/css; charset=utf-8':'text/javascript; charset=utf-8';
const kind=p=>p.endsWith('.html')?'document':p.endsWith('.css')?'stylesheet':'script';
const keys=(o,k)=>{assert(o&&typeof o==='object'&&!Array.isArray(o));assert.deepEqual(Object.keys(o).sort(),[...k].sort());};
const validVariant=v=>typeof v==='string'&&Object.hasOwn(DOC,v);
function contextSpec(variant){
 assert(validVariant(variant),'unknown context');
 const paths=variant==='portal'?M.assets.map(a=>a.path):[DOC[variant],...SHARED_CSS,...(variant==='web'?[WEB_CSS]:[]),...modules];
 return {variant,initialURL:ORIGIN+'/'+DOC[variant],allowed:paths.map(p=>({url:ORIGIN+'/'+p,resourceType:kind(p),contentType:mime(p),path:p}))};
}
function caseSpec(row){
 assert(M.plan().some(c=>c.profile===row.profile&&c.test===row.test),'unplanned case');
 const variants=row.test==='portal'?['portal']:row.test==='cross-parity'?['app','web']:[row.test.split('-')[0]];
 return {...row,contexts:variants.map(contextSpec)};
}
// Copies are private to the media session. Returning bytes never exposes a mutable stored buffer.
function createMediaSession(files,variant){
 const spec=contextSpec(variant);
 M.verifyAssets(files);
 const owned=new Map([...files].map(([p,b])=>{assert(Buffer.isBuffer(b));return [p,Buffer.from(b)];}));
 M.verifyAssets(owned);
 const allowed=new Map(spec.allowed.map(x=>[x.url,x]));
 const seen=new Set();let served=0,bytes=0,denied=0,closed=false,failed=false,firstFailure=null;
 const deny=reason=>{if(!closed&&!failed){denied++;failed=true;firstFailure=reason;}return {decision:'DENY',reason};};
 function request(q){
  if(closed)return deny('SESSION_CLOSED');if(failed)return deny('SESSION_HELD');
  try{keys(q,['url','method','resourceType','isMainFrame','redirected','hasBody','hasRange','hasAuthorization','hasCookie']);}
  catch{return deny('REQUEST_SHAPE');}
  if(typeof q.url!=='string'||q.url.length>512||q.method!=='GET')return deny('REQUEST_SCOPE');
  if(q.isMainFrame!==true)return deny('FRAME_SCOPE');
  if(['redirected','hasBody','hasRange','hasAuthorization','hasCookie'].some(k=>q[k]!==false))return deny('REQUEST_FLAGS');
  const a=allowed.get(q.url);if(!a)return deny('URL_NOT_PINNED');
  if(q.resourceType!==a.resourceType)return deny('RESOURCE_TYPE');
  if(served===0&&q.url!==spec.initialURL)return deny('INITIAL_DOCUMENT');
  const b=owned.get(a.path);
  if(served>=MAX_REQUESTS||bytes+b.length>MAX_MEDIA_BYTES)return deny('MEDIA_CEILING');
  served++;bytes+=b.length;seen.add(a.path);
  return {decision:'FULFILL_IN_MEMORY',status:200,headers:{'content-type':a.contentType,'cache-control':'no-store','x-content-type-options':'nosniff'},body:Buffer.from(b)};
 }
 function close(){
  closed=true;const missing=spec.allowed.length-seen.size;
  return {variant,served,bytes,denied,missing,firstFailure,complete:!failed&&missing===0&&served>0};
 }
 const fault=()=>deny('BRIDGE_ERROR');
 return Object.freeze({request,close,fault});
}
// Future caller attaches this to an externally reviewed isolated context's intercept.
// It has no context/browser acquisition, no route.continue/fallback/fetch and no launch API.
// Actual browser wiring and OS isolation are not verified by this mockable adapter.
function makeRouteHandler(media,mainFrame){
 assert(media&&typeof media.request==='function'&&typeof media.fault==='function'&&mainFrame&&typeof mainFrame==='object','bound main frame required');
 return async route=>{
  let result;
  try{
   const req=route.request(),headers=await req.allHeaders();
   assert(headers&&typeof headers==='object'&&!Array.isArray(headers));
   const names=Object.keys(headers).map(k=>k.toLowerCase());
   const has=(...keys)=>keys.some(k=>names.includes(k));
   result=media.request({url:req.url(),method:req.method(),resourceType:req.resourceType(),isMainFrame:req.frame()===mainFrame,
    redirected:req.redirectedFrom()!==null,hasBody:req.postData()!==null,hasRange:has('range','if-range'),
    hasAuthorization:has('authorization','proxy-authorization'),hasCookie:has('cookie','cookie2')});
  }catch{media.fault();result={decision:'DENY',reason:'BRIDGE_ERROR'};}
  if(result.decision==='FULFILL_IN_MEMORY'){
   try{await route.fulfill({status:result.status,headers:result.headers,body:result.body});return {decision:'FULFILLED'};}
   catch{media.fault();return {decision:'HOLD_FULFILL_FAILED'};}
  }
  try{await route.abort('blockedbyclient');return {decision:'ABORTED'};}
  catch{media.fault();return {decision:'HOLD_ABORT_FAILED'};}
 };
}
function preflight(files){
 const p=M.preflight(files);
 return {schema:SCHEMA,sourceRevision:SOURCE_REVISION,matrixSourceRevision:M.BASE,matrixSha256:MATRIX_SHA,manifestSha256:M.MANIFEST_SHA,
  planned:p.planned,assets:p.assetCount,origin:ORIGIN,contexts:['portal','app','web'].map(contextSpec),
  cases:M.plan().map(caseSpec).map(({profile,test,contexts})=>({profile,test,variants:contexts.map(x=>x.variant)})),
  proposedCeilings:{maxRuns:1,maxSeconds:MAX_MS/1000,maxReportBytes:MAX_REPORT_BYTES,maxCaptures:0,maxRequestsPerContext:MAX_REQUESTS,maxMediaBytesPerContext:MAX_MEDIA_BYTES},
  actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
function runMockTrace(files,packet){
 preflight(files);
 keys(packet,['schema','sourceRevision','matrixSha256','manifestSha256','records']);
 assert.equal(packet.schema,SCHEMA);assert.equal(packet.sourceRevision,SOURCE_REVISION);assert.equal(packet.matrixSha256,MATRIX_SHA);assert.equal(packet.manifestSha256,M.MANIFEST_SHA);
 assert(Array.isArray(packet.records)&&packet.records.length<=M.plan().length,'trace count');
 // Declared/synthetic input only. Bound serialized data, not a trusted process clock or captured log.
 assert(Buffer.byteLength(JSON.stringify(packet))<=MAX_INPUT_BYTES,'trace input ceiling');
 let stopped=false,elapsed=0;const rows=[];
 for(const [i,row] of M.plan().entries()){
  if(stopped||i>=packet.records.length){rows.push({...row,status:'NOT_RUN'});stopped=true;continue;}
  let stage='CASE_CONTRACT';const receipts=[];
  try{
   const r=packet.records[i];keys(r,['profile','test','contexts','observation']);assert.equal(r.profile,row.profile);assert.equal(r.test,row.test);
   const spec=caseSpec(row);assert(Array.isArray(r.contexts)&&r.contexts.length===spec.contexts.length);
   for(const [j,c] of r.contexts.entries()){
    stage='CONTEXT_CONTRACT';
    keys(c,['variant','elapsedMs','pageErrors','timedOut','requests']);assert.equal(c.variant,spec.contexts[j].variant);
    assert(Number.isSafeInteger(c.elapsedMs)&&c.elapsedMs>=0&&c.elapsedMs<=MAX_MS);
    elapsed+=c.elapsedMs;
    stage='DEADLINE';assert(elapsed<=MAX_MS&&c.timedOut===false);
    stage='PAGE_ERROR';assert.equal(c.pageErrors,0);
    stage='MEDIA';assert(Array.isArray(c.requests)&&c.requests.length<=MAX_REQUESTS);
    const media=createMediaSession(files,c.variant);
    let ok=true;for(const q of c.requests){const out=media.request(q);if(out.decision!=='FULFILL_IN_MEMORY'){ok=false;break;}}
    const receipt=media.close();receipts.push(receipt);assert(ok&&receipt.complete);
   }
   stage='OBSERVATION';M.validate(row,r.observation);
   rows.push({...row,status:'MOCK_PASS',media:receipts});
  }catch{rows.push({...row,status:'MOCK_FAIL',stage,media:receipts});stopped=true;}
 }
 const counts=Object.fromEntries(['MOCK_PASS','MOCK_FAIL','NOT_RUN'].map(s=>[s,rows.filter(r=>r.status===s).length]));
 const report={mode:'MOCK_TRACE_ONLY',sourceRevision:SOURCE_REVISION,planned:rows.length,counts,declaredElapsedMs:elapsed,rows,actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
 assert(Buffer.byteLength(JSON.stringify(report))<=MAX_REPORT_BYTES,'report ceiling');
 return report;
}
module.exports={SCHEMA,SOURCE_REVISION,MATRIX_SHA,ORIGIN,MAX_REQUESTS,MAX_MEDIA_BYTES,MAX_MS,MAX_REPORT_BYTES,contextSpec,caseSpec,createMediaSession,makeRouteHandler,preflight,runMockTrace};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No browser, server or outbound transport.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(M.loadAssets()),null,2));}catch{console.error('HOLD: exact matrix/assets unavailable or changed.');process.exitCode=2;}}
}
