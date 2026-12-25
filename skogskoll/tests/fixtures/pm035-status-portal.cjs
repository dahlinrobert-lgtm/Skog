'use strict';
// Status-revised portal candidate only. No server, runtime, browser launch, provider or release authority.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const sha=(b,alg='sha256')=>crypto.createHash(alg).update(b).digest('hex');
const V1_MATRIX_SHA='06dec00dde69363b6ffd63f62b9a248a05bfd9efc82bd77f46dd603c49a96dcc';
const V2_CONTRACT_SHA='872ec4e2297b0828a8c081c0f43a33d484104d05a3697395230be38234452821';
assert.equal(sha(fs.readFileSync(path.join(__dirname,'pm035-entry-acceptance.cjs'))),V1_MATRIX_SHA);
assert.equal(sha(fs.readFileSync(path.join(__dirname,'pm035-entry-requalification.cjs'))),V2_CONTRACT_SHA);
const V1=require('./pm035-entry-acceptance.cjs'),V2=require('./pm035-entry-requalification.cjs');
const SOURCE_REVISION='8a6e4c619f306e84e114d91b699f080d8a2bdb5d';
const MANIFEST_SHA='db324509c87bdb96d185f9f4c4f357b74826e3ed7d4bb6278d0a8999f600d9e7';
const SCHEMA='pm035-status-portal-candidate-v3',ORIGIN='https://pm035-status-review.fixture.invalid';
const PREFIX='skogskoll/tests/browser/customer-journey/';
const DOC=Object.freeze({portal:PREFIX+'pm035-status-entry.html',app:PREFIX+'pm035-status-app-candidate.html',web:PREFIX+'pm035-status-portal-web.html'});
const REPLACEMENTS=Object.freeze(Object.fromEntries(Object.entries({
 'pm035-entry.html':'pm035-status-entry.html',
 'pm035-shell-candidate.html':'pm035-status-app-candidate.html',
 'pm035-web-candidate.html':'pm035-status-portal-web.html',
 'ui.mjs':'pm035-status-ui.mjs','workspace.mjs':'pm035-status-workspace.mjs','model.mjs':'pm035-status-model.mjs'
}).map(([a,b])=>[PREFIX+a,PREFIX+b])));
const raw=fs.readFileSync(path.join(__dirname,'pm035-status-portal-assets.json'));
assert.equal(sha(raw),MANIFEST_SHA,'status manifest drift');
const assets=Object.freeze(JSON.parse(raw).map(Object.freeze)),root=path.resolve(__dirname,'../../..');
const MAX_REQUESTS=192,MAX_MEDIA_BYTES=1024*1024;
const exact=(o,keys)=>{assert(o&&typeof o==='object'&&!Array.isArray(o));assert.deepEqual(Object.keys(o).sort(),[...keys].sort(),'exact keys');};
const sorted=a=>[...a].sort();
function revisionDelta(candidate=assets){
 assert(Array.isArray(candidate)&&candidate.length===V2.assets.length);
 const changes=[];
 for(const [i,a] of candidate.entries()){
  const b=V2.assets[i];exact(a,['path','bytes','sha256','blob']);
  assert(Number.isSafeInteger(a.bytes)&&a.bytes>0&&a.bytes<=16*1024);
  assert(/^[a-f0-9]{64}$/.test(a.sha256)&&/^[a-f0-9]{40}$/.test(a.blob));
  const next=REPLACEMENTS[b.path];
  if(next){assert.equal(a.path,next);assert.notEqual(a.sha256,b.sha256);assert.notEqual(a.blob,b.blob);changes.push({from:b.path,to:a.path});}
  else assert.deepEqual(a,b,'unchanged asset drift');
 }
 assert.equal(changes.length,6);
 assert.equal(new Set(candidate.map(a=>a.path)).size,18);
 return changes;
}
function verifyAssets(files){
 revisionDelta();
 assert(files instanceof Map);assert.deepEqual(sorted(files.keys()),sorted(assets.map(a=>a.path)),'exact asset membership');
 for(const a of assets){
  const b=files.get(a.path);assert(Buffer.isBuffer(b));assert.equal(b.length,a.bytes,a.path);assert.equal(sha(b),a.sha256,a.path);
  assert.equal(sha(Buffer.concat([Buffer.from('blob '+b.length+'\0'),b]),'sha1'),a.blob,a.path);
 }
 return true;
}
function loadAssets(){return new Map(assets.map(a=>[a.path,fs.readFileSync(path.join(root,a.path))]));}
// Source inspection of the exact reviewed HTML/CSS and static single-line imports only, not a general parser.
function graph(files){
 verifyAssets(files);
 const routes=new Map(),resources=new Map(),resolve=(owner,ref)=>{
  assert(/^\.\.?\/[a-zA-Z0-9._/-]+$/.test(ref),'local relative reference required');
  const p=path.posix.normalize(path.posix.join(path.posix.dirname(owner),ref));
  assert(files.has(p),'unlisted dependency');return p;
 };
 for(const [p,b] of files){
  const text=b.toString('utf8');
  if(p.endsWith('.html')){
   const links=[...text.matchAll(/<a\b[^>]*\bhref="([^"]+)"/g)].map(m=>resolve(p,m[1]));
   const styles=[...text.matchAll(/<link\b[^>]*\bhref="([^"]+)"/g)].map(m=>resolve(p,m[1]));
   const scripts=[...text.matchAll(/<script\b[^>]*\bsrc="([^"]+)"/g)].map(m=>resolve(p,m[1]));
   assert.equal((text.match(/<script\b/g)??[]).length,scripts.length);
   routes.set(p,links);resources.set(p,[...styles,...scripts]);
  }else if(p.endsWith('.mjs')){
   assert(!/\bimport\s*\(/.test(text),'dynamic import not in reviewed closure');
   const imports=[...text.matchAll(/^import\s+[^\n]*?\sfrom\s+"([^"]+)";\s*$/gm)].map(m=>resolve(p,m[1]));
   assert.equal((text.match(/^import\s/gm)??[]).length,imports.length,'unexpected import shape');
   assert(!/^export\s+.*\sfrom\s/m.test(text),'unexpected re-export');
   resources.set(p,imports);
  }else{
   assert(p.endsWith('.css'));assert(!/\burl\s*\(|@import\b/i.test(text),'unreviewed style dependency');resources.set(p,[]);
  }
 }
 assert.deepEqual(routes.get(DOC.portal),[DOC.app,DOC.web]);
 assert.deepEqual(routes.get(DOC.app),[]);assert.deepEqual(routes.get(DOC.web),[DOC.portal]);
 const portal=files.get(DOC.portal).toString('utf8');
 assert.equal((portal.match(/<button type="button" disabled>/g)||[]).length,2);
 assert.equal((portal.match(/<button\b/g)||[]).length,2);
 assert.match(portal,/script-src 'none'; style-src 'self'; connect-src 'none'/);
 assert.match(portal,/inte en publicerad betaversion/);
 const svg=p=>files.get(p).toString('utf8').match(/<svg[\s\S]*?<\/svg>/)?.[0];
 for(const p of [DOC.app,DOC.web]){
  assert.equal(svg(p),svg(DOC.portal));assert.equal((svg(p).match(/width="17.5" height="17.5"/g)||[]).length,22);
  const html=files.get(p).toString('utf8');
  assert.match(html,/script-src 'self'; style-src 'self'; connect-src 'none'/);
  assert.match(html,/src="\.\/pm035-status-ui\.mjs"/);
 }
 const closure=(start,includeNavigation)=>{
  const seen=new Set(),visit=p=>{if(seen.has(p))return;seen.add(p);for(const q of resources.get(p)??[])visit(q);if(includeNavigation)for(const q of routes.get(p)??[])visit(q);};
  visit(start);return sorted(seen);
 };
 const contexts={portal:closure(DOC.portal,true),app:closure(DOC.app,false),web:closure(DOC.web,false)};
 assert.deepEqual(contexts.portal,sorted(files.keys()),'unreachable asset');
 assert.equal(contexts.app.length,15);assert.equal(contexts.web.length,16);
 return {routes:Object.fromEntries(routes),resources:Object.fromEntries(resources),contexts};
}
const statusChecks=Object.freeze(['pause-clears-views','resume-current-selection','rename-preserves-pause','owner-and-session-isolation','unknown-list-refresh-no-optimism','receipt-history-no-backfill','keyboard-focus-and-target']);
function plan(){
 const previous=V1.plan().map(x=>({...x,revision:SCHEMA,status:'NOT_RUN'}));
 const extra=V1.profiles.slice(0,4).flatMap(p=>['app-status','web-status','status-cross-parity'].map(test=>({profile:p.id,test,revision:SCHEMA,status:'NOT_RUN',checks:[...statusChecks],controlledFailureSeamRequired:true})));
 return [...previous,...extra];
}
const type=p=>p.endsWith('.html')?'document':p.endsWith('.css')?'stylesheet':'script';
const mime=p=>p.endsWith('.html')?'text/html; charset=utf-8':p.endsWith('.css')?'text/css; charset=utf-8':'text/javascript; charset=utf-8';
function contextSpec(files,variant){
 assert(Object.hasOwn(DOC,variant),'unknown context');
 return {variant,initialURL:ORIGIN+'/'+DOC[variant],allowed:graph(files).contexts[variant].map(p=>({path:p,url:ORIGIN+'/'+p,resourceType:type(p),contentType:mime(p)}))};
}
function createMediaSession(files,variant){
 verifyAssets(files);
 const owned=new Map([...files].map(([p,b])=>[p,Buffer.from(b)]));
 const spec=contextSpec(owned,variant),allowed=new Map(spec.allowed.map(x=>[x.url,x]));
 const seen=new Set();let served=0,bytes=0,denied=0,closed=false,failed=false,firstFailure=null;
 const deny=reason=>{if(!closed&&!failed){denied++;failed=true;firstFailure=reason;}return {decision:'DENY',reason};};
 function request(q){
  if(closed)return deny('SESSION_CLOSED');if(failed)return deny('SESSION_HELD');
  try{exact(q,['url','method','resourceType','isMainFrame','redirected','hasBody','hasRange','hasAuthorization','hasCookie']);}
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
 function close(){closed=true;const missing=spec.allowed.length-seen.size;return {variant,served,bytes,denied,missing,firstFailure,complete:!failed&&missing===0&&served>0};}
 return Object.freeze({request,close,fault:()=>deny('BRIDGE_ERROR')});
}
// Explicitly injected mockable route only; no browser/context acquisition. Real isolation and actual wiring remain unverified.
function makeRouteHandler(media,mainFrame){
 assert(media&&typeof media.request==='function'&&typeof media.fault==='function'&&mainFrame&&typeof mainFrame==='object');
 return async route=>{
  let result;
  try{
   const req=route.request(),headers=await req.allHeaders();
   assert(headers&&typeof headers==='object'&&!Array.isArray(headers));
   const names=Object.keys(headers).map(k=>k.toLowerCase()),has=(...keys)=>keys.some(k=>names.includes(k));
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
 const g=graph(files);const cases=plan();
 return {schema:SCHEMA,sourceRevision:SOURCE_REVISION,manifestSha256:MANIFEST_SHA,previousManifestSha256:V2.MANIFEST_SHA,
  assets:assets.length,assetBytes:assets.reduce((n,a)=>n+a.bytes,0),changed:revisionDelta(),unchanged:12,
  routes:g.routes,contexts:Object.fromEntries(Object.entries(g.contexts).map(([v,paths])=>[v,paths.length])),
  planned:cases.length,priorCaseShapes:33,newStatusCases:12,cases,actualBrowserRuns:0,collectorParityVerified:false,qualificationRebound:false,
  visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
module.exports={SOURCE_REVISION,MANIFEST_SHA,SCHEMA,ORIGIN,DOC,REPLACEMENTS,assets,revisionDelta,verifyAssets,loadAssets,graph,plan,contextSpec,createMediaSession,makeRouteHandler,preflight,MAX_REQUESTS,MAX_MEDIA_BYTES};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(loadAssets()),null,2));}catch{console.error('HOLD: pinned status-portal preflight failed.');process.exitCode=2;}}
}
