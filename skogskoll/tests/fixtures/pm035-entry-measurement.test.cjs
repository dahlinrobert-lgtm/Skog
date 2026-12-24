'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),child=require('node:child_process'),path=require('node:path');
const A=require('./pm035-entry-measurement.cjs');
const M=require('./pm035-entry-acceptance.cjs');
const files=M.loadAssets(),plan=M.plan(),pFor=r=>M.profiles.find(p=>p.id===r.profile);
const r=(left,top,right,bottom)=>({left,top,right,bottom});
function target(){return {rect:r(16,16,76,60),focused:true,focusVisible:true,hit:true};}
const common=p=>({innerWidth:p.width,innerHeight:p.height,clientWidth:p.width,scrollWidth:p.width,rootPx:16*p.textScale,testStatusVisible:true,networkAttempts:0,pageErrors:0,logoCells:22});
const urls=['./pm035-shell-candidate.html','./pm035-web-candidate.html'];
const views=['overview','feed','watch','map','history','inbox'];
const labels=['Ändrad yta · inom · changed','Avlägsen yta · inom · first_seen','Ny yta · nära · first_seen'];
function journey(){return {accountA:'A',searchCount:2,beforeConfirm:0,partCount:2,bufferM:500,afterConfirm:1,
 dayStates:[{day:'2026-01-03',status:'ready',count:3},{day:'2026-01-01',status:'baseline',count:0},{day:'2026-01-02',status:'unavailable',count:0},{day:'2026-01-03',status:'ready',count:3}],
 projections:{map:[...labels],feed:[...labels],history:[...labels]},detailOpened:true,inboxCounts:[0,0,3],inboxLabels:['Ändrad yta · inom','Avlägsen yta · inom','Ny yta · nära'],
 notificationOpened:true,markedRead:1,logoutCleared:true,accountB:'B',accountBAreas:0,accountBInbox:0,accountBReadyCount:3,revokedStatus:'denied',revokedCount:0,revokeCleared:true,networkAttempts:0,pageErrors:0};}
function mock(row){
 const p=pFor(row),e=M.expected(p),base={common:common(p)};
 let observation;
 if(row.test==='portal')observation={...base,headings:['App-prototyp','Skarp app','Webb-prototyp','Skarp webb'],links:[...urls],
  disabled:[{name:'Skarp app',disabled:true,hasHref:false},{name:'Skarp webb',disabled:true,hasHref:false}],columns:e.portalColumns,keyboardOrder:[...urls],
  destinations:[...urls],returnPaths:['browser-back','visible-local-link'],targets:[target(),target()],textFits:true,sharpNavigationCount:0};
 else if(row.test.endsWith('-layout')){
  const split=row.test==='web-layout'&&e.webSplit,left=e.sidebar?280:0,right=p.width-16,mid=left+(right-left)/2;
  observation={...base,sidebar:e.sidebar,navOrder:views.slice(0,4),secondaryOrder:views.slice(4),
   views:views.map(view=>({view,current:[view],panel:view==='watch'?'watch':view==='inbox'?'inbox-panel':'results'})),
   navBox:e.sidebar?r(16,100,260,400):r(0,400,p.width,460),contentBox:r(left,100,right,800),
   mapPanel:r(left,100,split?mid-8:right,250),flowPanel:split?r(mid+8,100,right,250):r(left,260,right,410),
   historyPanel:r(left,split?260:420,right,550),webSplit:split,photoReserveOnlyStart:true,textFits:true,focusTargets:Array.from({length:6},target),returnLink:row.test==='web-layout'};
 }else if(row.test==='cross-parity')observation={app:journey(),web:journey()};
 else observation=journey();
 return {...row,observation};
}
const q=a=>({url:a.url,method:'GET',resourceType:a.resourceType,isMainFrame:true,redirected:false,hasBody:false,hasRange:false,hasAuthorization:false,hasCookie:false});
function traceContext(variant,elapsedMs=100){
 const s=A.contextSpec(variant),start=s.allowed.find(a=>a.url===s.initialURL);
 return {variant,elapsedMs,pageErrors:0,timedOut:false,requests:[q(start),...s.allowed.filter(a=>a!==start).map(q)]};
}
function record(row){return {...mock(row),contexts:A.caseSpec(row).contexts.map(x=>traceContext(x.variant))};}
function packet(records=[]){return {schema:A.SCHEMA,sourceRevision:A.SOURCE_REVISION,matrixSha256:A.MATRIX_SHA,manifestSha256:M.MANIFEST_SHA,records};}
test('exact three context scopes, 33 case order and two distinct cross-parity scopes',()=>{
 const p=A.preflight(files);assert.equal(p.assets,18);assert.equal(p.planned,33);
 assert.deepEqual(p.contexts.map(c=>[c.variant,c.allowed.length]),[['portal',18],['app',15],['web',16]]);
 assert.deepEqual(p.cases.filter(c=>c.test==='cross-parity').map(c=>c.variants),Array.from({length:4},()=>['app','web']));
 assert.equal(p.actualBrowserRuns,0);assert.equal(p.browserAuthorized,false);assert.equal(p.publicationAuthorized,false);assert.equal(p.release,'HOLD');
 assert.throws(()=>A.contextSpec('sharp'));assert.throws(()=>A.contextSpec(['app']));
});
test('all pinned bytes and exact MIME, no redirects and immutable response copy',()=>{
 for(const v of ['portal','app','web']){
  const session=A.createMediaSession(files,v),spec=A.contextSpec(v),requests=traceContext(v).requests;
  for(const request of requests){
   const a=spec.allowed.find(x=>x.url===request.url),out=session.request(request);
   assert.equal(out.decision,'FULFILL_IN_MEMORY');assert.equal(out.status,200);assert.equal(out.headers['content-type'],a.contentType);assert.equal(out.headers['cache-control'],'no-store');
   assert.equal(out.headers['x-content-type-options'],'nosniff');assert.equal(Object.hasOwn(out.headers,'location'),false);assert.deepEqual(out.body,files.get(a.path));
   out.body[0]^=1;assert.deepEqual(session.request(request).body,files.get(a.path));
  }
  const done=session.close();assert.equal(done.complete,true);assert.equal(done.missing,0);assert.equal(done.denied,0);assert.equal(done.served,requests.length*2);
  assert.equal(session.request(requests[0]).reason,'SESSION_CLOSED');assert.deepEqual(session.close(),done);
 }
});
test('copies verified local bytes before serving; source mutation and returned mutation cannot alter session',()=>{
 const cloned=new Map([...files].map(([p,b])=>[p,Buffer.from(b)])),s=A.createMediaSession(cloned,'app');
 const a=A.contextSpec('app').allowed[0],initial=Buffer.from(cloned.get(a.path));cloned.get(a.path)[0]^=1;
 assert.deepEqual(s.request(q(a)).body,initial);
 assert.throws(()=>A.createMediaSession(cloned,'app'));
});
test('asset drift including same-length changes, missing and extra rejected',()=>{
 for(const a of M.assets){const m=new Map(files),b=Buffer.from(m.get(a.path));b[0]^=1;m.set(a.path,b);assert.throws(()=>A.createMediaSession(m,'portal'));}
 const missing=new Map(files);missing.delete(M.assets[0].path);assert.throws(()=>A.createMediaSession(missing,'app'));
 assert.throws(()=>A.createMediaSession(new Map([...files,['extra',Buffer.from('x')]]),'web'));
});
test('denies path aliases, queries, prefixes, credentials, external origins, shards, sharp and methods',()=>{
 const a=A.contextSpec('portal').allowed[0];
 for(const mutate of [
  r=>r.url+='?x=1',r=>r.url+='#fragment',r=>r.url=r.url.replace('https:','http:'),r=>r.url=r.url.replace('fixture.invalid','fixture.invalid.evil.invalid'),
  r=>r.url=r.url.replace('fixture.invalid','fixture.invalid:443'),r=>r.url=r.url.replace('https://','https://user@'),r=>r.url=r.url.replace('/skogskoll/','//skogskoll/'),
  r=>r.url=r.url.replace('/skogskoll/','/a/../skogskoll/'),r=>r.url=r.url.replace('/skogskoll/','/%73kogskoll/'),r=>r.url=r.url.replace('/skogskoll/','/SKOGSKOLL/'),
  r=>r.url=A.ORIGIN+'/skogskoll/index.html',r=>r.url='https://example.invalid/',r=>r.method='POST',r=>r.method='HEAD',r=>r.method='get',
  r=>r.redirected=true,r=>r.hasBody=true,r=>r.hasRange=true,r=>r.hasAuthorization=true,r=>r.hasCookie=true,r=>r.isMainFrame=false,r=>r.resourceType='script',r=>r.extra=true
 ]){
  const media=A.createMediaSession(files,'portal'),request=q(a);mutate(request);
  assert.equal(media.request(request).decision,'DENY');assert.equal(media.request(q(a)).reason,'SESSION_HELD');const receipt=media.close();assert.equal(receipt.complete,false);assert.equal(receipt.denied,1);assert.equal(receipt.served,0);
 }
});
test('variant does not serve another document or foreign CSS; first document required; incomplete seal fails',()=>{
 const app=A.contextSpec('app'),web=A.contextSpec('web'),portal=A.contextSpec('portal');
 for(const target of [web.allowed[0],web.allowed.find(x=>x.path.endsWith('pm035-web-entry.css')),portal.allowed[0]]){
  const s=A.createMediaSession(files,'app');assert.equal(s.request(q(app.allowed[0])).decision,'FULFILL_IN_MEMORY');assert.equal(s.request(q(target)).reason,'URL_NOT_PINNED');assert.equal(s.close().complete,false);
 }
 let s=A.createMediaSession(files,'app');assert.equal(s.request(q(app.allowed[1])).reason,'INITIAL_DOCUMENT');assert.equal(s.close().complete,false);
 s=A.createMediaSession(files,'app');s.request(q(app.allowed[0]));assert.equal(s.close().missing,14);assert.equal(s.close().complete,false);
});
test('request-count and byte ceilings independently stop replay',()=>{
 const spec=A.contextSpec('app'),s=A.createMediaSession(files,'app'),small=spec.allowed.find(a=>a.path.endsWith('inbox-fixture.mjs'));
 s.request(q(spec.allowed[0]));for(let i=1;i<A.MAX_REQUESTS;i++)assert.equal(s.request(q(small)).decision,'FULFILL_IN_MEMORY');
 assert.equal(s.request(q(small)).reason,'MEDIA_CEILING');assert.equal(s.close().served,A.MAX_REQUESTS);
 const t=A.createMediaSession(files,'app'),large=spec.allowed.find(a=>a.path.endsWith('model.mjs'));
 t.request(q(spec.allowed[0]));let turns=1;while(t.request(q(large)).decision==='FULFILL_IN_MEMORY')turns++;
 const receipt=t.close();assert.equal(receipt.firstFailure,'MEDIA_CEILING');assert(turns<A.MAX_REQUESTS);assert(receipt.bytes<=A.MAX_MEDIA_BYTES);
});
test('complete fictional 33-case replay binds media and observation but stays HOLD',()=>{
 const out=A.runMockTrace(files,packet(plan.map(record)));assert.deepEqual(out.counts,{MOCK_PASS:33,MOCK_FAIL:0,NOT_RUN:0});
 assert.equal(out.rows.flatMap(r=>r.media).length,37);assert.equal(out.mode,'MOCK_TRACE_ONLY');assert.equal(out.actualBrowserRuns,0);assert.equal(out.visualAcceptance,false);assert.equal(out.browserAuthorized,false);assert.equal(out.publicationAuthorized,false);assert.equal(out.release,'HOLD');
 assert(Buffer.byteLength(JSON.stringify(out))<=A.MAX_REPORT_BYTES);assert(!JSON.stringify(out).includes(A.ORIGIN));
});
test('missing traces, wrong case order, cross-variant substitution and extra context stop',()=>{
 assert.equal(A.runMockTrace(files,packet()).counts.NOT_RUN,33);
 assert.deepEqual(A.runMockTrace(files,packet(plan.slice(0,2).map(record))).counts,{MOCK_PASS:2,MOCK_FAIL:0,NOT_RUN:31});
 let rs=plan.map(record);rs[1]=rs[2];assert.deepEqual(A.runMockTrace(files,packet(rs)).counts,{MOCK_PASS:1,MOCK_FAIL:1,NOT_RUN:31});
 rs=plan.map(record);rs[5].contexts[1]=traceContext('app');let out=A.runMockTrace(files,packet(rs));assert.equal(out.rows[5].stage,'CONTEXT_CONTRACT');assert.equal(out.counts.NOT_RUN,27);
 rs=plan.map(record);rs[0].contexts.push(traceContext('portal'));assert.equal(A.runMockTrace(files,packet(rs)).rows[0].stage,'CASE_CONTRACT');
});
test('incomplete/denied media, declared pageerror, deadline and observation stop irrespective of mock success',()=>{
 for(const [mutate,stage] of [
  [r=>r.contexts[0].requests.pop(),'MEDIA'],[r=>r.contexts[0].requests[1].url='https://outside.invalid/secret','MEDIA'],
  [r=>r.contexts[0].pageErrors=1,'PAGE_ERROR'],[r=>r.contexts[0].timedOut=true,'DEADLINE'],
  [r=>r.observation.common.logoCells=21,'OBSERVATION']
 ]){
  const rs=plan.map(record);mutate(rs[0]);const out=A.runMockTrace(files,packet(rs));assert.equal(out.rows[0].stage,stage);assert.deepEqual(out.counts,{MOCK_PASS:0,MOCK_FAIL:1,NOT_RUN:32});
  assert(!JSON.stringify(out).includes('outside.invalid'));
 }
 const rs=plan.map(record);rs[0].contexts[0].elapsedMs=899999;rs[1].contexts[0].elapsedMs=2;
 assert.equal(A.runMockTrace(files,packet(rs)).rows[1].stage,'DEADLINE');
});
test('wrong revision, schema, matrix/manifest digest, extra keys and oversized trace reject',()=>{
 for(const mutate of [p=>p.schema='live',p=>p.sourceRevision='other',p=>p.matrixSha256='other',p=>p.manifestSha256='other',p=>p.authorization=true,p=>p.records.push(...Array(34).fill({}))]){
  const p=packet();mutate(p);assert.throws(()=>A.runMockTrace(files,p));
 }
 const p=packet([record(plan[0])]);p.records[0].observation.extra='x'.repeat(4*1024*1024);assert.throws(()=>A.runMockTrace(files,p));
});
test('CLI preflight only; launch/serve/replay flags are refused',()=>{
 const script=path.join(__dirname,'pm035-entry-measurement.cjs');const run=arg=>child.spawnSync(process.execPath,[script,arg],{encoding:'utf8'});
 const pre=run('--preflight');assert.equal(pre.status,0);assert.equal(JSON.parse(pre.stdout).planned,33);
 for(const arg of ['--browser','--run','--serve','--replay']){const res=run(arg);assert.equal(res.status,2);assert.match(res.stderr,/HOLD/);}
});
function fakeRoute(asset,frame,opts={}){
 const calls=[],req={url:()=>opts.url??asset.url,method:()=>opts.method??'GET',resourceType:()=>opts.kind??asset.resourceType,
  frame:()=>opts.frame??frame,redirectedFrom:()=>opts.redirect??null,postData:()=>opts.body??null,allHeaders:async()=>{if(opts.headerFailure)throw Error('fake');return opts.headers??{};}};
 const route={request:()=>req,fulfill:async x=>{calls.push(['fulfill',x]);if(opts.fulfillFailure)throw Error('fake');},
  abort:async x=>{calls.push(['abort',x]);if(opts.abortFailure)throw Error('fake');},
  continue:()=>{throw Error('unexpected network fallback');},fetch:()=>{throw Error('unexpected network fetch');}};
 return {route,calls};
}
test('injected route bridge fulfills exact asset bytes; rejects unauthorized routes without continue/fetch',async()=>{
 const frame={},s=A.createMediaSession(files,'app'),handle=A.makeRouteHandler(s,frame),spec=A.contextSpec('app');
 for(const a of spec.allowed){
  const f=fakeRoute(a,frame),out=await handle(f.route);
  assert.equal(out.decision,'FULFILLED');assert.equal(f.calls.length,1);assert.equal(f.calls[0][0],'fulfill');assert.deepEqual(f.calls[0][1].body,files.get(a.path));
 }
 assert.equal(s.close().complete,true);
 for(const opts of [{url:'https://outside.invalid/'},{headers:{Authorization:'secret'}},{headers:{'Proxy-Authorization':'secret'}},{headers:{Cookie:'secret'}},{headers:{Range:'bytes=0-5'}},{headers:{'If-Range':'x'}},{frame:{}},{redirect:{}},{body:''},{method:'POST'},{kind:'script'},{headerFailure:true}]){
  const m=A.createMediaSession(files,'app'),h=A.makeRouteHandler(m,frame),f=fakeRoute(spec.allowed[0],frame,opts);
  assert.deepEqual(await h(f.route),{decision:'ABORTED'});assert.deepEqual(f.calls,[['abort','blockedbyclient']]);assert.equal(m.close().complete,false);
 }
});
test('route fulfill or abort failure is terminal HOLD without retry/fallback',async()=>{
 const frame={},a=A.contextSpec('app').allowed[0];
 let m=A.createMediaSession(files,'app'),h=A.makeRouteHandler(m,frame),f=fakeRoute(a,frame,{fulfillFailure:true});
 assert.deepEqual(await h(f.route),{decision:'HOLD_FULFILL_FAILED'});assert.equal(f.calls.length,1);assert.equal(m.close().complete,false);assert.equal(m.close().firstFailure,'BRIDGE_ERROR');
 m=A.createMediaSession(files,'app');h=A.makeRouteHandler(m,frame);f=fakeRoute(a,frame,{method:'HEAD',abortFailure:true});
 assert.deepEqual(await h(f.route),{decision:'HOLD_ABORT_FAILED'});assert.equal(f.calls.length,1);assert.equal(m.close().complete,false);
});
