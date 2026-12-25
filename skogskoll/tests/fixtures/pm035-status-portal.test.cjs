'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawnSync}=require('node:child_process');
const V1=require('./pm035-entry-acceptance.cjs'),V2=require('./pm035-entry-requalification.cjs'),S=require('./pm035-status-portal.cjs');
const files=()=>S.loadAssets();
const request=a=>({url:a.url,method:'GET',resourceType:a.resourceType,isMainFrame:true,redirected:false,hasBody:false,hasRange:false,hasAuthorization:false,hasCookie:false});
const first=(f,v)=>{const s=S.contextSpec(f,v);return s.allowed.find(a=>a.url===s.initialURL);};
test('status revision replaces exactly six paths and preserves twelve V2 assets',()=>{
 const p=S.preflight(files());assert.equal(p.assets,18);assert.equal(p.assetBytes,96950);assert.equal(p.changed.length,6);assert.equal(p.unchanged,12);
 assert.deepEqual(p.contexts,{portal:18,app:15,web:16});
 for(const key of ['collectorParityVerified','qualificationRebound','visualAcceptance','browserAuthorized','publicationAuthorized'])assert.equal(p[key],false,key);
 assert.equal(p.actualBrowserRuns,0);assert.equal(p.release,'HOLD');
});
test('exact status entry links, web return, two disabled sharp choices and local dependency closure',()=>{
 const f=files(),g=S.graph(f);
 assert.deepEqual(g.routes[S.DOC.portal],[S.DOC.app,S.DOC.web]);assert.deepEqual(g.routes[S.DOC.web],[S.DOC.portal]);assert.deepEqual(g.routes[S.DOC.app],[]);
 const currentWeb=f.get(S.DOC.web).toString('utf8');
 const previousWeb=fs.readFileSync(path.resolve(__dirname,'../browser/customer-journey/pm035-status-web-candidate.html'),'utf8');
 assert.equal(currentWeb,previousWeb.replace('href="./pm035-entry.html">Till tidigare prototypportal','href="./pm035-status-entry.html">Till ingångssidan'));
 for(const v of ['app','web'])assert.ok(g.contexts[v].includes('skogskoll/tests/browser/customer-journey/pm035-status-ui.mjs'));
 assert.ok(!g.contexts.app.includes(S.DOC.web));assert.ok(!g.contexts.web.includes(S.DOC.portal));assert.equal(g.contexts.portal.length,18);
 assert.ok(g.contexts.portal.every(p=>f.has(p)));
});
test('prior pinned V2 stays valid and cross-revision substitution is denied in both directions',()=>{
 const previous=V2.loadAssets(),current=files();assert(V2.verifyAssets(previous));assert(S.verifyAssets(current));
 assert.throws(()=>V2.verifyAssets(current));assert.throws(()=>V1.verifyAssets(current));assert.throws(()=>S.verifyAssets(previous));
 for(const [from,to] of Object.entries(S.REPLACEMENTS)){
  const mixed=new Map(current);mixed.set(to,previous.get(from));assert.throws(()=>S.verifyAssets(mixed),to);
 }
 const altered=structuredClone(S.assets);altered[3].sha256='0'.repeat(64);assert.throws(()=>S.revisionDelta(altered));
});
test('mutating each of 18 assets, missing/extra member and stale revision order all fail closed',()=>{
 for(const a of S.assets){
  const f=files(),b=Buffer.from(f.get(a.path));b[0]^=1;f.set(a.path,b);assert.throws(()=>S.verifyAssets(f),a.path);
 }
 const missing=files();missing.delete(S.DOC.portal);assert.throws(()=>S.verifyAssets(missing));
 const extra=files();extra.set('unreviewed.mjs',Buffer.from(''));assert.throws(()=>S.verifyAssets(extra));
 const reordered=structuredClone(S.assets);[reordered[0],reordered[1]]=[reordered[1],reordered[0]];assert.throws(()=>S.revisionDelta(reordered));
});
test('new fixed case plan preserves 33 shapes, adds 12 status cases, no actual acceptance',()=>{
 const plan=S.plan();assert.equal(plan.length,45);
 assert.deepEqual(plan.slice(0,33).map(({profile,test})=>({profile,test})),V1.plan());
 assert.equal(new Set(plan.map(r=>r.profile+':'+r.test)).size,45);
 for(const r of plan){assert.equal(r.revision,S.SCHEMA);assert.equal(r.status,'NOT_RUN');}
 for(const r of plan.slice(33)){assert.equal(r.controlledFailureSeamRequired,true);assert.equal(r.checks.length,7);}
 assert.deepEqual([...new Set(plan.slice(33).map(r=>r.test))],['app-status','web-status','status-cross-parity']);
 assert.deepEqual([...new Set(plan.slice(33).map(r=>r.profile))],V1.profiles.slice(0,4).map(p=>p.id));
});
test('in-memory media sessions exact initial entry, all legal bytes, no mutability and complete scope',()=>{
 for(const v of ['portal','app','web']){
  const f=files(),s=S.contextSpec(f,v),media=S.createMediaSession(f,v),doc=first(f,v);
  const a=media.request(request(doc));assert.equal(a.decision,'FULFILL_IN_MEMORY');assert.deepEqual(a.body,f.get(doc.path));a.body[0]^=1;
  for(const item of s.allowed){const r=media.request(request(item));assert.equal(r.decision,'FULFILL_IN_MEMORY');assert.deepEqual(r.body,f.get(item.path));assert.equal(r.headers['cache-control'],'no-store');}
  const receipt=media.close();assert.equal(receipt.complete,true);assert.equal(receipt.missing,0);
  assert.equal(media.request(request(doc)).reason,'SESSION_CLOSED');
 }
});
test('route boundary rejects old origin/paths, non-GET, flags, wrong frame/type, wrong initial and cross-surface',()=>{
 const f=files(),portal=first(f,'portal'),app=first(f,'app');
 const bad=[
  {...request(portal),url:portal.url.replace(S.ORIGIN,'https://pm035-review.fixture.invalid')},
  {...request(portal),url:S.ORIGIN+'/skogskoll/tests/browser/customer-journey/pm035-entry.html'},
  {...request(portal),url:portal.url+'?x=1'}, {...request(portal),method:'POST'},
  {...request(portal),resourceType:'script'},{...request(portal),isMainFrame:false}, request(app),
  ...['redirected','hasBody','hasRange','hasAuthorization','hasCookie'].map(k=>({...request(portal),[k]:true}))
 ];
 for(const q of bad){const s=S.createMediaSession(f,'portal');assert.equal(s.request(q).decision,'DENY');assert.equal(s.request(request(portal)).reason,'SESSION_HELD');assert.equal(s.close().complete,false);}
 const s=S.createMediaSession(f,'app');assert.equal(s.request(request(app)).decision,'FULFILL_IN_MEMORY');
 assert.equal(s.request(request(first(f,'web'))).reason,'URL_NOT_PINNED');
});
test('media ceiling, incomplete graph and malformed shape fail closed',()=>{
 const f=files(),doc=first(f,'app');
 const incomplete=S.createMediaSession(f,'app');incomplete.request(request(doc));assert.equal(incomplete.close().complete,false);
 const malformed=S.createMediaSession(f,'app');assert.equal(malformed.request({...request(doc),extra:true}).reason,'REQUEST_SHAPE');
 const cap=S.createMediaSession(f,'app');assert.equal(cap.request(request(doc)).decision,'FULFILL_IN_MEMORY');
 const tiny=S.contextSpec(f,'app').allowed.filter(x=>x.resourceType==='script').sort((a,b)=>f.get(a.path).length-f.get(b.path).length)[0];
 for(let i=1;i<S.MAX_REQUESTS;i++)assert.equal(cap.request(request(tiny)).decision,'FULFILL_IN_MEMORY');
 assert.equal(cap.request(request(tiny)).reason,'MEDIA_CEILING');
 const bytesCap=S.createMediaSession(f,'app');let servedBytes=f.get(doc.path).length;
 assert.equal(bytesCap.request(request(doc)).decision,'FULFILL_IN_MEMORY');
 const largest=S.contextSpec(f,'app').allowed.filter(x=>x.resourceType==='script').sort((a,b)=>f.get(b.path).length-f.get(a.path).length)[0];
 const size=f.get(largest.path).length;let requests=1;
 while(servedBytes+size<=S.MAX_MEDIA_BYTES){assert.equal(bytesCap.request(request(largest)).decision,'FULFILL_IN_MEMORY');servedBytes+=size;requests++;}
 assert(requests<S.MAX_REQUESTS);assert.equal(bytesCap.request(request(largest)).reason,'MEDIA_CEILING');
});
test('mock bridge fulfills exact bytes and aborts wrong frame/credentials, never continues or fetches',async()=>{
 const f=files(),a=first(f,'portal'),frame={};
 function route({target=frame,headers={},url=a.url,failFulfill=false}={}){
  const calls=[];return {calls,request:()=>({url:()=>url,method:()=>'GET',resourceType:()=>'document',frame:()=>target,
   redirectedFrom:()=>null,postData:()=>null,allHeaders:async()=>headers}),
   fulfill:async o=>{calls.push(['fulfill',o]);if(failFulfill)throw Error('fake');},abort:async code=>calls.push(['abort',code]),
   continue:()=>assert.fail('continuation prohibited'),fallback:()=>assert.fail('fallback prohibited'),fetch:()=>assert.fail('fetch prohibited')};
 }
 const m=S.createMediaSession(f,'portal'),r=route();assert.deepEqual(await S.makeRouteHandler(m,frame)(r),{decision:'FULFILLED'});assert.deepEqual(r.calls[0][1].body,f.get(a.path));
 for(const options of [{target:{}},{headers:{Cookie:'fixture-only'}},{headers:{Authorization:'fixture-only'}},{url:'https://outside.invalid/'}]){
  const m=S.createMediaSession(f,'portal'),r=route(options);assert.deepEqual(await S.makeRouteHandler(m,frame)(r),{decision:'ABORTED'});assert.deepEqual(r.calls,[['abort','blockedbyclient']]);assert.equal(m.close().complete,false);
 }
 const broken=S.createMediaSession(f,'portal');assert.deepEqual(await S.makeRouteHandler(broken,frame)(route({failFulfill:true})),{decision:'HOLD_FULFILL_FAILED'});assert.equal(broken.close().complete,false);
});
test('CLI preflight only, no browser/serve/dispatch verb',()=>{
 const cli=path.join(__dirname,'pm035-status-portal.cjs'),good=spawnSync(process.execPath,[cli,'--preflight'],{encoding:'utf8'});
 assert.equal(good.status,0);const p=JSON.parse(good.stdout);assert.equal(p.planned,45);assert.equal(p.actualBrowserRuns,0);
 for(const verb of ['--serve','--launch','--dispatch'])assert.equal(spawnSync(process.execPath,[cli,verb]).status,2);
});
