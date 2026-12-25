'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),{EventEmitter}=require('node:events'),child=require('node:child_process'),path=require('node:path');
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs'),D=require('./pm035-status-layout-dom.cjs');
const files=P.loadAssets(),primary=['overview','feed','watch','map'],secondary=['history','inbox'],views=[...primary,...secondary];
const evidence=(row=D.CASES()[0])=>{const c=A.caseSpec(row),variant=c.variants[0];return {...A.binding(),collectorSourceRevision:D.SOURCE_REVISION,collectorSha256:D.COLLECTOR_SHA,bridgeSha256:D.BRIDGE_SHA,caseId:c.id,contextId:A.contextId(c,variant),
 approvalReference:'FAKE-LAYOUT-ONLY',ownerExecutionApproved:true,exactRevisionReviewed:true,runtimeProvenanceReviewed:true,externalNoEgressReviewed:true,freshDisposableContextReviewed:true,routeOwnershipReviewed:true,externalDeadlineReviewed:true,captureCustodyReviewed:true};};
const rect=(left,top,right,bottom)=>({left,top,right,bottom,width:right-left,height:bottom-top});
function element(text='',box=rect(12,12,100,64),attrs={},options={}){
 const e={textContent:text,clientWidth:box.width,clientHeight:box.height,scrollWidth:box.width,scrollHeight:box.height,disabled:false,hidden:false,
  getBoundingClientRect:()=>({...box}),getClientRects:()=>options.invisible?[]:[box],getAttribute:k=>attrs[k]??null,
  matches:s=>s===':focus-visible'?options.ring!==false:s==='.pm035-primary button[data-view], .pm035-secondary button[data-view]'?Object.hasOwn(attrs,'data-view'):false,
  contains:x=>x===e,closest:s=>s==='[hidden]'&&(e.hidden||options.invisible)?e:null,querySelector:()=>null,
  style:{},computed:{display:options.invisible?'none':'block',visibility:'visible',opacity:'1',outlineStyle:options.ring===false?'none':'solid',outlineWidth:'3px'},...options};return e;
}
// Runs serialized collector functions against fictional DOM state; geometry is test input, not a rendered layout.
function fakeDom(state,opts={}){
 const {width:w,height:h,view,web,account,selected}=state,wide=w>=1024&&!opts.noSidebar,split=web&&w>=1280&&!opts.noSplit;
 const root=element('',rect(0,0,w,h));root.style={set fontSize(v){state.rootPx=v==='200%'?32:16;},get fontSize(){return state.rootPx+'px';}};root.computed.fontSize=state.rootPx+'px';
 root.scrollWidth=opts.overflow&&view==='feed'?w+3:w;
 const body=element('',rect(0,0,w,h));body.classList={contains:c=>c==='pm035-web'&&(opts.wrongSurface?!web:web)};
 const ws=element('',rect(12,120,w-12,h),{}, {invisible:!account});ws.hidden=!account;ws.computed.display=wide?'grid':'block';
 const login=element('Välj testkonto',rect(12,120,w-12,230),{}, {invisible:!!account});login.hidden=!!account;
 const acct=element(account?'Testkonto '+account:'');const error=element(opts.errorText&&selected?'Fel':'');
 const status=element('status',rect(12,100,150,144),{'data-status':state.status});
 const header=element(opts.badMarker&&account?'Fel':opts.oldMarker?'Syntetisk testmiljö · inga riktiga konton, foton eller kartdata':'Statusprov · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata',rect(12,70,Math.min(w-12,310),110));
 const cells=Array.from({length:opts.badLogo?21:22},()=>element('',rect(12,12,30,30),{width:'17.5',height:opts.nonsquare?'16':'17.5'}));
 const navBox=wide?rect(12,150,232,375):rect(12,h-70,w-12,h-10);
 const nav=element('',navBox);nav.computed.position=opts.badPosition?'fixed':wide?'static':'sticky';
 const left=wide?(opts.overlap?220:244):12,right=w-12,top=160;
 const content=rect(left,top,right,top+440);
 const selectedPane=view==='watch'?'watch':view==='inbox'?'inbox-panel':'results';
 const panes=Object.fromEntries(['watch','results','inbox-panel'].map(id=>[id,element('',content,{}, {invisible:!account||id!==selectedPane||(opts.hiddenPanel&&view==='map')})]));
 if(opts.extraPanel&&view==='feed')panes.watch=element('',content);
 const subs=view==='overview'?['map-panel','event-panel','history-panel']:view==='map'?['map-panel']:['feed','history'].includes(view)?['event-panel']:[];
 const mid=left+(right-left)/2,boxes=split?
  {'map-panel':rect(left,220,mid-6,370),'event-panel':rect(mid+6,220,right,370),'history-panel':rect(left,382,opts.shortHistory?mid:right,550)}:
  {'map-panel':rect(left,220,right,320),'event-panel':rect(left,330,right,430),'history-panel':rect(left,440,right,550)};
 const sub=Object.fromEntries(Object.keys(boxes).map(id=>[id,element('',boxes[id],{}, {invisible:!subs.includes(id)||(opts.hideHistory&&id==='history-panel')})]));
 sub['history-panel'].computed.gridColumnStart=split?'1':'auto';sub['history-panel'].computed.gridColumnEnd=split?'-1':'auto';
 const grid=element();grid.computed.display='grid';
 const reserve=element('Naturfoto reserverat för separat privat bildprov',rect(left,120,right,200),{}, {invisible:view!=='overview'&&!opts.leakedReserve});
 const back=web?element('Till ingångssidan',rect(12,112,180,158),{href:opts.badReturn?'./bad.html':'./pm035-status-entry.html'}):null;
 const navButtons=Object.fromEntries(views.map((v,i)=>{
  const x=wide?20:12+(i%4)*Math.floor((w-24)/4),y=wide?155+i*46:h-65;
  const b=element(v,rect(x,y,x+(opts.tiny&&v==='overview'?30:50),y+46),{'data-view':v,...(view===v?{'aria-current':'page'}:{})},{ring:!opts.noRing});
  return [v,b];
 }));
 const area=element();area.value=selected?(opts.selectionDrift&&view==='feed'?'A:other':'A:fixture-1'):'';
 const areaText='Min testbevakning · Aktiv';
 area.options=[{value:'',textContent:'Välj bevakning',disabled:true},...(selected?[{value:area.value,textContent:opts.badOption?'Min testbevakning':areaText,disabled:!!opts.disabledOption}]:[])];
 const watch=account&&view==='watch';
 const chosen=selected?[element(opts.badAreaLabel?'Min testbevakning':areaText,rect(left,240,right,284),{}, {invisible:!watch,disabled:!!opts.disabledArea})]:[];
 const watchStatus=element(selected?(opts.badWatchStatus?'Pausad':'Aktiv'):'Välj en bevakning',rect(left,284,right,328),{role:opts.badStatusRole?'none':'status'},{invisible:!watch});
 const feedback=element(opts.badFeedback?'Bevakningsstatus bekräftad.':'',rect(left,328,right,348),{role:'status'},{invisible:!watch});
 const pause=element('Pausa bevakning',rect(left,350,Math.min(right,left+(opts.tinyPause?30:140)),396),{'aria-label':opts.badPauseLabel?'Pausa bevakning':'Pausa bevakning: Min testbevakning'},
  {tagName:'BUTTON',hidden:!selected,invisible:!watch||!selected,disabled:!selected&&!opts.activeSignedOut||!!opts.disabledPause&&selected});
 const resume=element('Återaktivera bevakning',rect(left,400,Math.min(right,left+150),446),{'aria-label':'Återaktivera bevakning: Min testbevakning'},
  {tagName:'BUTTON',hidden:!opts.leakedResume,invisible:!watch||!opts.leakedResume,disabled:!opts.enabledResume});
 const refresh=element('Uppdatera bevakningar',rect(left,450,Math.min(right,left+160),496),{},
  {tagName:'BUTTON',hidden:false,invisible:!watch,disabled:!account||!!opts.disabledRefresh});

 const focus=state.focus===null?body:navButtons[state.focus]??body;
 const visibleText=[header,acct,watchStatus,feedback,pause,resume,refresh,...Object.values(navButtons),...Object.values(panes),...Object.values(sub),reserve,...(back?[back]:[])];
 const clipped=element('lång text',rect(12,12,100,60));if(opts.clipped&&view==='history')clipped.scrollHeight+=4;visibleText.push(clipped);
 const current=account?[navButtons[opts.wrongCurrent&&view==='feed'?'watch':view]]:[];if(opts.extraCurrent&&view==='feed')current.push(navButtons.map);
 const ones={'#workspace':ws,'#login':login,'#account':acct,'#error':error,'#status':status,'#active-area':area,'#watch-status':watchStatus,'#watch-feedback':feedback,'#pause':pause,'#resume':resume,'#refresh-areas':refresh,'header p':header,'.pm035-primary':nav,'.result-grid':grid,'header .pm035-return':back,
  ...Object.fromEntries([...Object.entries(panes),...Object.entries(sub)].map(([k,v])=>['#'+k,v]))};
 const lists={'.pm035-brand svg g rect':cells,'.pm035-primary [data-view]':(opts.badOrder?[...primary].reverse():primary).map(v=>navButtons[v]),'.pm035-secondary [data-view]':secondary.map(v=>navButtons[v]),
  '[data-view][aria-current="page"]':current,'.pm035-photo-reserve':opts.noReserve?[]:[reserve],'header .pm035-return':back?[back]:[],
  '#areas button[aria-pressed="true"]':chosen,'#areas button':opts.extraArea&&selected?[...chosen,element('Fel område')]:chosen,
  '#map-grid button[data-event-id]':selected&&!opts.emptyOverview&&view==='overview'?[element()]:[],
  '#events button[data-event-id]':selected&&!opts.emptyOverview&&view==='overview'?[element()]:[],
  '#history-list button[data-event-id]':selected&&!opts.emptyOverview&&view==='overview'?[element()]:[],
  'header h1, header p, header .pm035-return, #workspace h2, #workspace h3, #workspace p, #workspace label, #workspace button, #workspace select, #workspace li, #workspace .pm035-photo-reserve':visibleText};
 const document={documentElement:root,body,activeElement:focus,querySelectorAll:s=>lists[s]??[],querySelector:s=>ones[s]??null,
  elementFromPoint:()=>opts.covered?body:focus};
 return {document,window:{innerWidth:w,innerHeight:h,scrollTo:()=>{}},getComputedStyle:e=>e.computed};
}
function executeDom(fn,arg,state,opts={}){
 const out=vm.runInNewContext('('+fn.toString()+')(arg)',{...fakeDom(state,opts),arg});
 return out===undefined?undefined:JSON.parse(JSON.stringify(out));
}
function fakeBrowser(profile,variant,opts={}){
 const calls=[],state={url:'about:blank',width:profile.width,height:profile.height,rootPx:16,web:variant==='web',account:null,selected:false,view:'watch',status:'signed-out',focus:null},
 ctx=new EventEmitter(),page=new EventEmitter();let closed=false,routeFn=null,tab=0;
 const frame={url:()=>state.url};
 ctx.pages=()=>closed?[]:opts.extraPage?[page,{}]:[page];let cookieReads=0;ctx.cookies=async()=>opts.cookies||(opts.lateCookie&&++cookieReads>1)?[{}]:[];ctx.serviceWorkers=()=>opts.worker?[{}]:[];
 ctx.route=async(pattern,h)=>{assert.equal(pattern,'**/*');assert.equal(routeFn,null);calls.push('route');routeFn=h;};
 ctx.close=async()=>{calls.push('close');if(opts.disposeFailure)throw Error('fake');closed=true;page.emit('close');};
 page.context=()=>ctx;page.frames=()=>opts.frameEscape?[frame,{}]:[frame];page.mainFrame=()=>frame;page.url=()=>state.url;
 page.setDefaultTimeout=()=>{};page.setDefaultNavigationTimeout=()=>{};page.setViewportSize=async p=>{calls.push('viewport');state.width=p.width;state.height=p.height;};
 page.goto=async url=>{
  assert(routeFn);calls.push('nav');state.url=url;const spec=P.contextSpec(files,variant);assert.equal(url,spec.initialURL);
  const initial=spec.allowed.find(a=>a.url===spec.initialURL),ordered=[initial,...spec.allowed.filter(a=>a!==initial)];
  for(const a of ordered){
   if(opts.missingResource&&a===ordered.at(-1))continue;
   const req={url:()=>opts.network&&a===initial?'https://outside.invalid/secret':a.url,method:()=> 'GET',resourceType:()=>a.resourceType,frame:()=>frame,redirectedFrom:()=>null,postData:()=>null,allHeaders:async()=>({})};
   await routeFn({request:()=>req,fulfill:async x=>{assert.equal(x.status,200);assert.deepEqual(x.body,files.get(a.path));},abort:async()=>{calls.push('abort');page.emit('requestfailed');}});
  }
  page.emit('framenavigated',frame);if(opts.transientFrame)page.emit('frameattached',{});if(opts.workerEvent)ctx.emit('serviceworker',{});if(opts.download)page.emit('download',{});if(opts.pageError)page.emit('pageerror',Error('fake'));
 };
 page.evaluate=async(fn,arg)=>executeDom(fn,arg,state,opts);
 page.waitForFunction=async(fn,arg,settings)=>{assert.equal(settings.timeout,2500);assert(executeDom(fn,arg,state,opts),'fictional wait not settled');return {dispose:async()=>{}};};
 page.locator=sel=>({click:async()=>{
  calls.push('click:'+sel);if(sel==='#login-a'){state.account=opts.wrongAccount?'B':'A';state.status='choose-area';}
  else if(sel==='#add'){assert.equal(state.account,'A');state.selected=!opts.noSelection;state.status=opts.noSelection?'choose-area':'ready';}
  else throw Error('unexpected selector');state.focus=null;
 }});
 // Secondary precedes primary in actual HTML; interleave fictional non-nav focus targets.
 const order=[null,'history','inbox',null,null,'overview','feed','watch','map'];
 page.keyboard={press:async key=>{
  calls.push('key:'+key);if(key==='Tab'){state.focus=opts.noTabTarget?null:order[tab++%order.length];}
  else if(key==='Enter'){assert(views.includes(state.focus));state.view=opts.wrongActivation&&state.focus==='feed'?'watch':state.focus;
   state.status=state.view==='inbox'?'inbox':'ready';if(opts.sameURLNavigation)page.emit('framenavigated',frame);
  }else throw Error('unexpected key');
 }};
 return {ctx,page,calls,state};
}
const row0=D.CASES()[0],desktopWeb=D.CASES().find(r=>r.profile==='desktop-1440'&&r.test==='web-layout'),profileFor=row=>M.profiles.find(p=>p.id===row.profile);
async function run(row=row0,opts={},e=evidence(row)){
 const f=fakeBrowser(profileFor(row),row.test.split('-')[0],opts);
 return {f,result:await D.collectLayoutCandidate({files,row,context:f.ctx,page:f.page,evidence:e})};
}
test('exact 14 layout rows, 6 app and 8 web; all preflight results HOLD',()=>{
 const p=D.preflight(files);assert.equal(p.planned,14);assert.equal(p.fullMatrixPlanned,45);assert.equal(p.cases.filter(r=>r.test==='app-layout').length,6);assert.equal(p.cases.filter(r=>r.test==='web-layout').length,8);
 assert.deepEqual(p.cases.filter(r=>r.test==='web-layout').map(r=>r.profile),['mobile-320','mobile-390','desktop-1024','desktop-1440','text-stress-390','edge-1023','edge-1279','edge-1280']);
 assert.equal(p.actualBrowserRuns,0);assert.equal(p.visualAcceptance,false);assert.equal(p.release,'HOLD');
});
test('all 14 fictional profiles execute pinned routes then actual serialized view/focus readers; no real browser acceptance',async()=>{
 for(const row of D.CASES()){
  const {f,result}=await run(row);assert.equal(result.status,'CANDIDATE_OBSERVATION_VALIDATED',JSON.stringify(result));assert.equal(result.actualBrowserRuns,null);
  assert.equal(result.visualAcceptance,false);assert.equal(result.browserAuthorized,false);assert.equal(result.publicationAuthorized,false);assert.equal(result.release,'HOLD');
  assert.equal(result.media.complete,true);assert.equal(A.validateObservation(row,result.observation),true);assert.equal(result.observation.data.focusTargets.length,6);assert.equal(result.statusLayout.length,6);assert.equal(result.statusLayout.filter(x=>x.pauseVisible).length,1);assert.equal(result.statusLayout.filter(x=>x.refreshVisible).length,1);assert(result.statusLayout.every(x=>x.statusText==='Aktiv'&&x.resumeDisabled&&!x.resumeVisible));
  assert.deepEqual(result.observation.data.views.map(x=>x.view),views);assert.deepEqual(f.calls.filter(x=>x.startsWith('click:')),['click:#login-a','click:#add']);
  assert.equal(f.calls[0],'route');assert.equal(f.calls.at(-1),'close');assert.equal(f.calls.filter(x=>x==='key:Enter').length,6);
  assert(f.calls.filter(x=>x==='key:Tab').length>=6);
 }
});
test('exact owner evidence and layout scope refused before context mutation',async()=>{
 for(const mutate of [e=>e.ownerExecutionApproved=false,e=>e.collectorSourceRevision='bad',e=>e.collectorSha256='bad',e=>e.matrixSha256='bad',e=>e.externalNoEgressReviewed=false,e=>e.approvalReference='',e=>e.portalRevision='old',e=>e.manifestSha256=M.MANIFEST_SHA,e=>e.contextId='other',e=>e.caseId='other',e=>e.extra=true,e=>e.externalDeadlineReviewed=false]){
  const e=evidence();mutate(e);const f=fakeBrowser(profileFor(row0),'app');await assert.rejects(D.collectLayoutCandidate({files,row:row0,context:f.ctx,page:f.page,evidence:e}));assert.deepEqual(f.calls,[]);
 }
 const f=fakeBrowser(profileFor(row0),'app');await assert.rejects(D.collectLayoutCandidate({files,row:{...row0,test:'portal'},context:f.ctx,page:f.page,evidence:evidence()}));assert.deepEqual(f.calls,[]);
});
test('exclusive blank context denies cookies, worker, extra page and frame before route',async()=>{
 for(const opts of [{cookies:true},{worker:true},{extraPage:true},{frameEscape:true}]){
  const f=fakeBrowser(profileFor(row0),'app',opts);await assert.rejects(D.collectLayoutCandidate({files,row:row0,context:f.ctx,page:f.page,evidence:evidence()}));assert.deepEqual(f.calls,[]);
 }
});
test('synthetic login/setup is observed, not declared',async()=>{
 for(const opts of [{wrongAccount:true},{noSelection:true},{errorText:true}]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'SYNTHETIC_SETUP');assert.equal(f.calls.at(-1),'close');
 }
});
test('focus must be genuinely reached via bounded Tab, visible ring and measured hit/size',async()=>{
 for(const opts of [{noTabTarget:true},{noRing:true},{covered:true},{tiny:true}]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'KEYBOARD_overview');assert(!f.calls.includes('key:Enter'));assert.equal(f.calls.at(-1),'close');
  if(opts.noTabTarget)assert.equal(f.calls.filter(x=>x==='key:Tab').length,D.MAX_TABS_PER_TARGET);
 }
});
test('asserted nav activation and visible view/panel state fail closed',async()=>{
 for(const opts of [{wrongActivation:true},{wrongCurrent:true},{extraCurrent:true},{extraPanel:true},{hiddenPanel:true}]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.match(result.stage,/^VIEW_(feed|map)$/);assert.equal(f.calls.at(-1),'close');
 }
});
test('logo marker, geometry, reserve and every visible view text/overflow are observed',async()=>{
 for(const opts of [{badLogo:true},{nonsquare:true},{badMarker:true},{badOrder:true},{badPosition:true},{noReserve:true},{emptyOverview:true},{hideHistory:true}]){
  const {result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'VIEW_overview');
 }
 for(const [opts,stage] of [[{leakedReserve:true},'VIEW_feed'],[{overflow:true},'VIEW_feed'],[{clipped:true},'VIEW_history']]){
  const {result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,stage);
 }
});
test('desktop sidebar and explicit web map/flow/history split use measured geometry',async()=>{
 for(const opts of [{noSidebar:true},{overlap:true},{noSplit:true},{shortHistory:true},{badReturn:true}]){
  const {result}=await run(desktopWeb,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'VIEW_overview');
 }
 const {result}=await run(desktopWeb,{wrongSurface:true});assert.equal(result.status,'HOLD');assert.equal(result.stage,'INITIAL');
});
test('network/page errors, repeated document navigation, missing asset and failed disposal are terminal',async()=>{
 for(const [opts,stage] of [[{network:true},'INITIAL'],[{transientFrame:true},'INITIAL'],[{workerEvent:true},'INITIAL'],[{download:true},'INITIAL'],[{lateCookie:true},'OBSERVATION'],[{pageError:true},'INITIAL'],[{sameURLNavigation:true},'VIEW_overview'],[{missingResource:true},'MEDIA_SEAL'],[{disposeFailure:true},'DISPOSAL']]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,stage);assert(!Object.hasOwn(result,'observation'));assert.equal(f.calls.at(-1),'close');assert(!JSON.stringify(result).includes('outside.invalid'));
 }
});
test('existing in-memory model actually yields populated default synthetic layout setup',async()=>{
 const {createStatusWorkspace}=await import('../browser/customer-journey/pm035-status-workspace.mjs');const w=createStatusWorkspace();
 let s=await w.login('A');assert.equal(s.status,'choose-area');assert.equal(s.view,'watch');assert.equal(s.areas.length,0);
 s=await w.addArea('Min testbevakning','radius');assert.equal(s.areas.length,1);assert.equal(s.areas[0].name,'Min testbevakning');assert.equal(s.areas[0].enabled,true);assert.equal(s.status,'ready');assert.equal(s.feed.length,2);
 for(const view of views){s=await w.navigate(view);assert.equal(s.view,view);assert.equal(s.status,view==='inbox'?'inbox':'ready');if(view==='overview')assert.equal(s.map.length+s.feed.length+s.history.length,6);}
});
test('V3 status-aware labels, selection, ARIA and visible control dimensions measured independently',async()=>{
 for(const [opts,stage] of [[{badOption:true},'VIEW_overview'],[{extraArea:true},'VIEW_overview'],[{badAreaLabel:true},'VIEW_overview'],[{disabledOption:true},'VIEW_overview'],[{disabledArea:true},'VIEW_overview'],[{badWatchStatus:true},'VIEW_overview'],[{badStatusRole:true},'VIEW_overview'],[{badFeedback:true},'VIEW_overview'],[{badPauseLabel:true},'VIEW_overview'],[{disabledPause:true},'VIEW_overview'],[{enabledResume:true},'INITIAL'],[{leakedResume:true},'VIEW_overview'],[{disabledRefresh:true},'VIEW_overview'],[{tinyPause:true},'VIEW_watch'],[{selectionDrift:true},'VIEW_feed'],[{activeSignedOut:true},'INITIAL'],[{oldMarker:true},'INITIAL']]){
  const {f,result}=await run(row0,opts);assert.equal(result.status,'HOLD',JSON.stringify(opts));assert.equal(result.stage,stage,JSON.stringify(opts));assert.equal(f.calls.at(-1),'close');assert(!Object.hasOwn(result,'observation'));
 }
});
test('CLI preflight only; launch/serve/run/capture rejected',()=>{
 const script=path.join(__dirname,'pm035-status-layout-dom.cjs'),run=a=>child.spawnSync(process.execPath,[script,a],{encoding:'utf8'});
 const pre=run('--preflight');assert.equal(pre.status,0);assert.equal(JSON.parse(pre.stdout).planned,14);
 for(const a of ['--browser','--run','--serve','--capture']){const r=run(a);assert.equal(r.status,2);assert.match(r.stderr,/HOLD/);}
});
