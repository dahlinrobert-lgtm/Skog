'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),{EventEmitter}=require('node:events'),child=require('node:child_process'),path=require('node:path');
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs'),D=require('./pm035-status-portal-dom.cjs');
const files=P.loadAssets(),portal=P.ORIGIN+'/'+P.DOC.portal,app=P.ORIGIN+'/'+P.DOC.app,web=P.ORIGIN+'/'+P.DOC.web;
const urls=['./pm035-status-app-candidate.html','./pm035-status-portal-web.html'];
const evidence=(row=D.CASES()[0])=>{const c=A.caseSpec(row);return {...A.binding(),collectorSourceRevision:D.SOURCE_REVISION,collectorSha256:D.COLLECTOR_SHA,bridgeSha256:D.BRIDGE_SHA,caseId:c.id,contextId:A.contextId(c,'portal'),
 approvalReference:'FAKE-ONLY-TEST',ownerExecutionApproved:true,exactRevisionReviewed:true,runtimeProvenanceReviewed:true,externalNoEgressReviewed:true,freshDisposableContextReviewed:true,routeOwnershipReviewed:true,externalDeadlineReviewed:true,captureCustodyReviewed:true};};
const rect=(left,top,right,bottom)=>({left,top,right,bottom,width:right-left,height:bottom-top});
function element(text='',box=rect(12,12,100,64),attrs={},options={}){
 const e={textContent:text,clientWidth:box.width,clientHeight:box.height,scrollWidth:box.width,scrollHeight:box.height,disabled:false,hidden:false,
  getBoundingClientRect:()=>({...box}),getClientRects:()=>options.invisible?[]:[box],getAttribute:k=>attrs[k]??null,hasAttribute:k=>Object.hasOwn(attrs,k),
  matches:s=>s===':disabled'?e.disabled:s==='main a[href]'?Object.hasOwn(attrs,'href'):s===':focus-visible'?options.focusVisible!==false:false,
  contains:x=>x===e,closest:s=>s==='[hidden]'?(e.hidden?e:null):null,querySelector:()=>null,
  style:{},computed:{display:'block',visibility:options.invisible?'hidden':'visible',outlineStyle:options.focusVisible===false?'none':'solid',outlineWidth:'3px'},...options};return e;
}
// Runs the exact serialized browser functions with deterministic, explicitly fictional DOM objects, not a browser.
function fakeDom(state,opts={}){
 const {width:w,height:h}=state,cols=w<=640?1:2;
 const root=element('',rect(0,0,w,h));root.style={set fontSize(v){state.rootPx=v==='200%'?32:16;},get fontSize(){return state.rootPx+'px';}};root.computed.fontSize=state.rootPx+'px';
 root.scrollWidth=opts.overflow?w+3:w;
 const body=element('',rect(0,0,w,h));body.classList={contains:c=>c==='pm035-web'&&state.url===web};
 const heads=['App-prototyp','Skarp app','Webb-prototyp','Skarp webb'].map((x,i)=>element(opts.badHeading&&i===0?'Fel':x));
 const links=urls.map((href,i)=>element('Öppna',rect(12,130+i*76,132,180+i*76),{href:opts.badHref&&i===0?'./wrong.html':href},{focusVisible:!opts.noFocusRing}));
 const buttons=[element(opts.badSharpLabel?'Skarp app':'Skarp app – inte tillgänglig',rect(148,130,248,180)),element('Skarp webb – inte tillgänglig',rect(148,206,248,256))];
 for(const [i,b] of buttons.entries()){b.disabled=!(opts.enabledSharp&&i===0);b.closest=s=>s==='.entry-card'?{querySelector:t=>t==='h3'?heads[2*i+1]:null}:null;}
 const groups=cols===1?[element('',rect(12,100,w-12,300)),element('',rect(12,320,w-12,530))]:[element('',rect(12,100,w/2-8,350)),element('',rect(w/2+8,100,w-12,350))];
 const grid=element();grid.computed.gridTemplateColumns=opts.badColumns?'100px 100px 100px':cols===1?'300px':'250px 250px';
 const intro=element(opts.badStatus?'Välkommen':opts.oldIntro?'Prototyperna använder endast syntetiska testdata. Skarpa versioner öppnas först':'Välj app eller webb. Detta är ett lokalt syntetiskt beta-underlag med paus och återaktivering av bevakningar, inte en publicerad betaversion. Skarpa versioner öppnas först efter separat lanseringsbeslut.',rect(12,12,280,112),{}, {invisible:!!opts.hiddenIntro});
 const cells=Array.from({length:opts.badLogo?21:22},()=>element('',rect(12,12,30,30),{width:'17.5',height:'17.5'}));
 const cards=Array.from({length:4},()=>element());if(opts.clipped)cards[0].scrollHeight=cards[0].clientHeight+3;
 const login=element('Välj testkonto'),workspace=element();workspace.hidden=!opts.workspaceVisible;
 const status=element(opts.badDestinationStatus?'Skogssikt':'Statusprov · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata');
 const pause=element('Pausa bevakning'),resume=element('Återaktivera bevakning'),refresh=element('Uppdatera bevakningar');
 pause.hidden=resume.hidden=true;pause.disabled=!opts.activeMutation;resume.disabled=true;
 const back=state.url===web?element('Till ingångssidan',rect(12,120,190,170),{href:opts.oldReturn?'./pm035-entry.html':'./pm035-status-entry.html'}):null;
 const lists={'.entry-card h3':heads,'main a[href]':links,'main button':buttons,'.entry-grid > .entry-group':groups,'.entry-brand svg g rect':cells,
  '.entry-card, .entry-card h3, .entry-card p, .entry-card a, .entry-card button, .entry-intro, .entry-group h2, .entry-brand h1':[...cards,...heads,...links,...buttons,intro]};
 const ones={'.entry-grid':grid,'.entry-intro':intro,'#login':login,'#workspace':workspace,'#pause':opts.missingStatusControls?null:pause,'#resume':resume,'#refresh-areas':refresh,'header p':status,'header .pm035-return':back};
 const document={documentElement:root,body,activeElement:state.focus===-1?body:links[state.focus]??body,querySelectorAll:s=>lists[s]??[],querySelector:s=>ones[s]??null,
  elementFromPoint:(x,y)=>opts.covered?body:[...buttons,...links].find(e=>{const r=e.getBoundingClientRect();return x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom;})??body};
 const window={innerWidth:w,innerHeight:h,scrollTo:()=>{}};
 return {document,window,getComputedStyle:e=>e.computed};
}
function executeDom(fn,arg,state,opts={}){
 const sandbox={...fakeDom(state,opts),arg};
 const out=vm.runInNewContext('('+fn.toString()+')(arg)',sandbox);
 return out===undefined?undefined:JSON.parse(JSON.stringify(out)); // serialization boundary emulates page.evaluate only.
}
function fakeBrowser(profile,opts={}){
 const calls=[],state={url:'about:blank',width:profile.width,height:profile.height,rootPx:16,focus:-1},ctx=new EventEmitter(),page=new EventEmitter();
 let closed=false,routeFn=null;
 const frame={url:()=>state.url};
 ctx.pages=()=>closed?[]:[page];let cookieReads=0;ctx.cookies=async()=>opts.cookies||(opts.lateCookie&&++cookieReads>1)?[{name:'not-empty'}]:[];ctx.serviceWorkers=()=>opts.worker?[{}]:[];
 ctx.route=async(pattern,h)=>{assert.equal(pattern,'**/*');assert.equal(routeFn,null);calls.push('route');routeFn=h;};
 ctx.close=async()=>{calls.push('close');if(opts.disposeFailure)throw Error('fake');closed=true;page.emit('close');};
 page.context=()=>ctx;page.frames=()=>opts.frameEscape?[frame,{}]:[frame];page.mainFrame=()=>frame;page.url=()=>state.url;
 page.setDefaultTimeout=()=>{};page.setDefaultNavigationTimeout=()=>{};page.setViewportSize=async p=>{calls.push('viewport');state.width=p.width;state.height=p.height;};
 async function nav(url){
  assert(routeFn,'must attach before navigation');calls.push('nav:'+url.split('/').pop());state.url=url;state.focus=-1;state.rootPx=16;
  const variant=url===portal?'portal':url===app?'app':url===web?'web':null;
  if(!variant)throw Error('fake scope');
  const spec=P.contextSpec(files,variant),requested=variant==='portal'?(opts.cachedBack&&calls.includes('back')?[]:spec.allowed.filter(a=>a.url===portal||a.path.endsWith('pm035-web-entry.css'))):spec.allowed;
  for(const a of requested){
   const req={url:()=>opts.network&&a===requested[0]?'https://outside.invalid/secret':a.url,method:()=> 'GET',resourceType:()=>a.resourceType,frame:()=>frame,redirectedFrom:()=>null,postData:()=>null,allHeaders:async()=>({})};
   const r={request:()=>req,fulfill:async x=>{assert.equal(x.status,200);assert.deepEqual(x.body,files.get(a.path));},abort:async()=>{calls.push('abort');page.emit('requestfailed');}};
   await routeFn(r);
  }
  page.emit('framenavigated',frame);if(opts.transientFrame)page.emit('frameattached',{});if(opts.workerEvent)ctx.emit('serviceworker',{});if(opts.download)page.emit('download',{});if(opts.extraNav)page.emit('framenavigated',frame);if(opts.pageError)page.emit('pageerror',Error('fake'));
 }
 page.goto=async url=>nav(url);page.waitForURL=async url=>assert.equal(state.url,url);page.goBack=async()=>{calls.push('back');await nav(opts.wrongBack?web:portal);};
 page.reload=async()=>{throw Error('reload not permitted in V3 sequence');};
 page.evaluate=async(fn,arg)=>executeDom(fn,arg,state,opts);
 page.keyboard={press:async key=>{
  calls.push('key:'+key);
  if(key==='Tab')state.focus=opts.badTab?1:state.focus+1;
  else if(key==='Shift+Tab')state.focus--;
  else if(key==='Enter'){assert(state.focus===0||state.focus===1);await nav(opts.wrongDestination?web:state.focus===0?app:web);}
 }};
 page.locator=selector=>selector==='main button'?{nth:i=>({scrollIntoViewIfNeeded:async()=>{calls.push('scroll:'+i);}})}:
  {click:async()=>{if(selector==='main a[href="'+urls[1]+'"]'){calls.push('web-link');await nav(opts.wrongWeb?app:web);}else{assert.equal(selector,'header .pm035-return');calls.push('return-link');await nav(opts.wrongReturn?app:portal);}}};
 page.mouse={click:async()=>{calls.push('disabled-pointer');if(opts.sharpNav)await nav(app);}};
 return {ctx,page,calls,state};
}
const row0=D.CASES()[0],profileFor=row=>M.profiles.find(p=>p.id===row.profile);
async function run(row=row0,opts={},e=evidence(row)){
 const f=fakeBrowser(profileFor(row),opts);
 return {f,result:await D.collectPortalCandidate({files,row,context:f.ctx,page:f.page,evidence:e})};
}
test('exact seven portal rows and pins, no actual execution in preflight',()=>{
 const p=D.preflight(files);assert.equal(p.planned,7);assert.equal(p.fullMatrixPlanned,45);assert.deepEqual(p.cases.map(x=>x.profile),['mobile-320','mobile-390','desktop-1024','desktop-1440','text-stress-390','edge-640','edge-641']);
 assert.equal(p.actualBrowserRuns,0);assert.equal(p.browserAuthorized,false);assert.equal(p.publicationAuthorized,false);assert.equal(p.release,'HOLD');
});
test('all seven candidate sequences through fake DOM/page, route and media; never real acceptance',async()=>{
 for(const row of D.CASES()){
  const {f,result}=await run(row);assert.equal(result.status,'CANDIDATE_OBSERVATION_VALIDATED',JSON.stringify(result));assert.equal(result.actualBrowserRuns,null);
  assert.equal(result.visualAcceptance,false);assert.equal(result.browserAuthorized,false);assert.equal(result.publicationAuthorized,false);assert.equal(result.release,'HOLD');
  assert.equal(result.media.complete,true);assert.equal(result.media.missing,0);assert.equal(result.media.denied,0);assert.equal(A.validateObservation(row,result.observation),true);assert.deepEqual(result.observation.surfaces[0].observedNavigation,[portal,app,portal,web,portal]);
  assert.equal(f.calls[0],'route');assert.equal(f.calls.at(-1),'close');assert.equal(f.calls.filter(x=>x==='disabled-pointer').length,2);
  assert(f.calls.includes('back')&&f.calls.includes('return-link'));assert.equal(f.calls.filter(x=>x==='key:Enter').length,1);assert(f.calls.includes('web-link'));
 }
});
test('cached return can omit document GET while preserving exact observed five-step navigation',async()=>{
 const {result}=await run(row0,{cachedBack:true});assert.equal(result.status,'CANDIDATE_OBSERVATION_VALIDATED');assert.deepEqual(result.observation.surfaces[0].observedNavigation,[portal,app,portal,web,portal]);assert.equal(result.media.complete,true);
});
test('gate rejects missing owner/scope evidence and nonportal cases before route or page mutation',async()=>{
 for(const mutate of [e=>e.ownerExecutionApproved=false,e=>e.collectorSha256='bad',e=>e.bridgeSha256='bad',e=>e.runtimeProvenanceReviewed=false,e=>e.approvalReference='',e=>e.externalNoEgressReviewed=false,e=>e.manifestSha256=M.MANIFEST_SHA,e=>e.portalRevision='old',e=>e.caseId='other',e=>e.contextId='other',e=>e.extra=true]){
  const e=evidence();mutate(e);const f=fakeBrowser(profileFor(row0));await assert.rejects(D.collectPortalCandidate({files,row:row0,context:f.ctx,page:f.page,evidence:e}));assert.deepEqual(f.calls,[]);
 }
 const f=fakeBrowser(profileFor(row0));await assert.rejects(D.collectPortalCandidate({files,row:{...row0,test:'app-layout'},context:f.ctx,page:f.page,evidence:evidence()}));assert.deepEqual(f.calls,[]);
});
test('blank exclusive context checks refuse cookies, extra frame or service worker',async()=>{
 for(const opts of [{cookies:true},{frameEscape:true},{worker:true}]){
  const f=fakeBrowser(profileFor(row0),opts);await assert.rejects(D.collectPortalCandidate({files,row:row0,context:f.ctx,page:f.page,evidence:evidence()}));assert.deepEqual(f.calls,[]);
 }
});
test('serialized DOM reader derives headings, raw href, disabled, square counts, geometry and text overflow',()=>{
 const state={url:portal,width:390,height:844,rootPx:16,focus:-1};
 const o=executeDom(D.readPortalDom,null,state);assert.deepEqual(o.headings,['App-prototyp','Skarp app','Webb-prototyp','Skarp webb']);assert.deepEqual(o.links,urls);
 assert.equal(o.common.logoCells,22);assert.equal(o.columns,1);assert.equal(o.textFits,true);assert.equal(o.initialFocus,true);
 for(const [opts,pred] of [[{badLogo:true},x=>x.common.logoCells===21],[{clipped:true},x=>!x.textFits],[{badColumns:true},x=>x.columns===0],[{badStatus:true},x=>!x.common.testStatusVisible],[{overflow:true},x=>x.common.scrollWidth===393],[{enabledSharp:true},x=>!x.disabled[0].disabled]]){
  assert(pred(executeDom(D.readPortalDom,null,state,opts)));
 }
 state.focus=0;assert.equal(executeDom(D.readFocus,null,state).href,urls[0]);assert.equal(executeDom(D.readFocus,null,state,{noFocusRing:true}).target.focusVisible,false);assert.equal(executeDom(D.readFocus,null,state,{covered:true}).target.hit,false);
});
test('wrong static portal data stops before either navigation click and disposes bound context',async()=>{
 for(const opts of [{badHeading:true},{badHref:true},{enabledSharp:true},{badSharpLabel:true},{badLogo:true},{badColumns:true},{clipped:true},{badStatus:true},{oldIntro:true},{hiddenIntro:true},{overflow:true}]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'PORTAL_DOM');assert(!f.calls.includes('key:Enter'));assert.equal(f.calls.at(-1),'close');
 }
});
test('focus order, focus ring and hit-test are measured, not inferred',async()=>{
 for(const opts of [{badTab:true},{noFocusRing:true},{covered:true}]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'TAB_ORDER');assert(!f.calls.includes('key:Enter'));assert.equal(f.calls.at(-1),'close');
 }
});
test('actual asserted navigation sequence refuses wrong destination, missing status, wrong return or sharp transition',async()=>{
 for(const [opts,stage] of [[{wrongDestination:true},'APP_LINK'],[{missingStatusControls:true},'APP_LINK'],[{activeMutation:true},'APP_LINK'],[{oldReturn:true},'WEB_LINK'],[{wrongWeb:true},'WEB_LINK'],[{badDestinationStatus:true},'APP_LINK'],[{workspaceVisible:true},'APP_LINK'],[{wrongBack:true},'APP_RETURN'],[{sharpNav:true},'SHARP_CONTROLS'],[{wrongReturn:true},'WEB_RETURN']]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,stage);assert(!Object.hasOwn(result,'observation'));assert.equal(f.calls.at(-1),'close');
 }
});
test('network/page errors terminal; disposal failure never claims valid candidate',async()=>{
 for(const [opts,stage] of [[{network:true},'PORTAL_DOM'],[{extraNav:true},'PORTAL_DOM'],[{transientFrame:true},'PORTAL_DOM'],[{workerEvent:true},'PORTAL_DOM'],[{download:true},'PORTAL_DOM'],[{lateCookie:true},'OBSERVATION'],[{pageError:true},'PORTAL_DOM'],[{disposeFailure:true},'DISPOSAL']]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,stage);assert.equal(f.calls.at(-1),'close');assert(!JSON.stringify(result).includes('outside.invalid'));
 }
});
test('CLI preflight only; no launch/serve/run/capture entrypoint',()=>{
 const script=path.join(__dirname,'pm035-status-portal-dom.cjs'),run=a=>child.spawnSync(process.execPath,[script,a],{encoding:'utf8'});
 const pre=run('--preflight');assert.equal(pre.status,0);assert.equal(JSON.parse(pre.stdout).planned,7);
 for(const a of ['--browser','--run','--serve','--capture']){const r=run(a);assert.equal(r.status,2);assert.match(r.stderr,/HOLD/);}
});
