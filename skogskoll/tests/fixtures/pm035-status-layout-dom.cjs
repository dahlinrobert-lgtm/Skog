'use strict';
// Inert layout collector candidate; a caller must separately provide a reviewed disposable context.
// No runtime import, acquisition, browser launch, server, captures, or actual release authority.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const SOURCE_REVISION='e4437434acb7a7d4b9044fba99608b5282ad43ae';
const BRIDGE_SHA='3bcd7c340d6514356dabfdd85b3d8102359f26dd8ffeeef4e23f94b87350c4be';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(hash(fs.readFileSync(path.join(__dirname,'pm035-status-measurement.cjs'))),BRIDGE_SHA,'bridge drift');
const COLLECTOR_SHA=hash(fs.readFileSync(__filename));
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs');
const CASES=()=>P.plan().filter(c=>['app-layout','web-layout'].includes(c.test)).map(({profile,test})=>({profile,test}));
const PRIMARY=Object.freeze(['overview','feed','watch','map']),SECONDARY=Object.freeze(['history','inbox']);
const VIEWS=Object.freeze([...PRIMARY,...SECONDARY]);
const MAX_TABS_PER_TARGET=64;
const REQUIRED=['ownerExecutionApproved','exactRevisionReviewed','runtimeProvenanceReviewed','externalNoEgressReviewed','freshDisposableContextReviewed','routeOwnershipReviewed','externalDeadlineReviewed','captureCustodyReviewed'];
function evidenceGate(e,row){
 const binding=A.binding(),spec=A.caseSpec(row),variant=row.test.split('-')[0];
 const expected={...binding,collectorSourceRevision:SOURCE_REVISION,collectorSha256:COLLECTOR_SHA,bridgeSha256:BRIDGE_SHA,caseId:spec.id,contextId:A.contextId(spec,variant)};
 assert(e&&typeof e==='object'&&!Array.isArray(e));
 assert.deepEqual(Object.keys(e).sort(),[...Object.keys(expected),'approvalReference',...REQUIRED].sort(),'exact declaration keys');
 for(const [k,v] of Object.entries(expected))assert.equal(e[k],v,'exact candidate evidence required');
 assert(typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0&&e.approvalReference.length<=256,'bounded separate approval reference');
 for(const k of REQUIRED)assert.equal(e[k],true,'missing declared external review');
}
function preflight(files){
 A.preflight(files);
 return {...A.binding(),collectorSourceRevision:SOURCE_REVISION,collectorSha256:COLLECTOR_SHA,bridgeSha256:BRIDGE_SHA,
  cases:CASES().map(r=>({...r,status:'NOT_RUN'})),planned:CASES().length,fullMatrixPlanned:P.plan().length,maxTabsPerTarget:MAX_TABS_PER_TARGET,
  actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
// All page.evaluate / waitForFunction callbacks are self-contained and serializable.
// Only approved root text stress and scrolling are written to the DOM; no focus/event/model injection.
function applyProfile(p){if(p.textScale===2)document.documentElement.style.fontSize='200%';window.scrollTo(0,0);}
function scrollTop(){window.scrollTo(0,0);}
function initialState(){
 const get=s=>document.querySelector(s),visible=e=>!!e&&!e.closest('[hidden]')&&e.getClientRects().length>0&&getComputedStyle(e).visibility==='visible'&&getComputedStyle(e).display!=='none'&&getComputedStyle(e).opacity!=='0';
 return {login:visible(get('#login')),workspace:visible(get('#workspace')),account:get('#account')?.textContent.trim(),error:get('#error')?.textContent.trim(),
  web:document.body.classList.contains('pm035-web'),pauseInert:get('#pause')?.disabled===true&&!visible(get('#pause')),resumeInert:get('#resume')?.disabled===true&&!visible(get('#resume')),
  statusMarker:/Statusprov · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata/.test(get('header p')?.textContent??'')};
}
function settled(want){
 const get=s=>document.querySelector(s);
 const active=Array.from(document.querySelectorAll('[data-view][aria-current="page"]')).map(e=>e.getAttribute('data-view'));
 const workspace=get('#workspace'),status=get('#status'),area=get('#active-area');
 return !!workspace&&!workspace.hidden&&get('#login')?.hidden===true&&get('#account')?.textContent.trim()==='Testkonto A'&&
  get('#error')?.textContent.trim()===''&&active.length===1&&active[0]===want.view&&status?.getAttribute('data-status')===want.status&&
  (want.selected?!!area?.value&&document.querySelectorAll('#areas button[aria-pressed="true"]').length===1:!area?.value);
}
function readLayoutDom(){
 const all=s=>Array.from(document.querySelectorAll(s)),get=s=>document.querySelector(s),root=document.documentElement;
 const rect=e=>e?.getBoundingClientRect();
 const box=e=>{const r=rect(e);return r?{left:r.left,top:r.top,right:r.right,bottom:r.bottom}:null;};
 const visible=e=>!!e&&!e.closest('[hidden]')&&e.getClientRects().length>0&&rect(e).width>0&&rect(e).height>0&&getComputedStyle(e).display!=='none'&&getComputedStyle(e).visibility==='visible'&&getComputedStyle(e).opacity!=='0';
 const fits=e=>e.clientWidth>0&&e.clientHeight>0&&e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1;
 const visibleText=all('header h1, header p, header .pm035-return, #workspace h2, #workspace h3, #workspace p, #workspace label, #workspace button, #workspace select, #workspace li, #workspace .pm035-photo-reserve').filter(visible);
 const workspace=get('#workspace'),nav=get('.pm035-primary'),status=get('header p'),sr=rect(status),cells=all('.pm035-brand svg g rect');
 const panes=['watch','results','inbox-panel'].filter(id=>visible(get('#'+id)));
 const subpanes=['map-panel','event-panel','history-panel'].filter(id=>visible(get('#'+id)));
 const map=get('#map-panel'),flow=get('#event-panel'),history=get('#history-panel');
 const m=box(map),f=box(flow),h=box(history),n=box(nav),c=panes.length===1?box(get('#'+panes[0])):null;
 const ns=getComputedStyle(nav),hs=getComputedStyle(history),gs=getComputedStyle(get('.result-grid'));
 const sidebar=getComputedStyle(workspace).display==='grid'&&ns.position==='static'&&!!c&&n.right<=c.left+1;
 // Explicit history grid span distinguishes the desktop web arrangement from generic auto-fit.
 const webSplit=subpanes.length===3&&gs.display==='grid'&&hs.gridColumnStart==='1'&&hs.gridColumnEnd==='-1'&&m.right<=f.left+1&&Math.abs(m.top-f.top)<=2&&h.top>=Math.max(m.bottom,f.bottom)-1&&h.left<=m.left+1&&h.right>=f.right-1;
 const reserve=all('.pm035-photo-reserve');
 const back=get('header .pm035-return'),selected=get('#active-area'),pause=get('#pause'),resume=get('#resume'),refresh=get('#refresh-areas');
 const statusLabel=get('#watch-status'),feedback=get('#watch-feedback');
 const control=e=>e?{tag:e.tagName,text:e.textContent.trim(),label:e.getAttribute('aria-label'),visible:visible(e),disabled:e.disabled===true,hidden:e.hidden===true,rect:box(e)}:null;
 return {common:{
  innerWidth:window.innerWidth,innerHeight:window.innerHeight,clientWidth:root.clientWidth,
  scrollWidth:Math.max(root.scrollWidth,document.body.scrollWidth),rootPx:parseFloat(getComputedStyle(root).fontSize),
  testStatusVisible:visible(status)&&sr.top>=-1&&sr.bottom<=window.innerHeight+1&&/Statusprov · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata/.test(status.textContent),
  logoCells:cells.every(e=>Number(e.getAttribute('width'))>0&&Number(e.getAttribute('width'))===Number(e.getAttribute('height')))?cells.length:-1},
  sidebar,navPosition:ns.position,navOrder:all('.pm035-primary [data-view]').map(e=>e.getAttribute('data-view')),
  secondaryOrder:all('.pm035-secondary [data-view]').map(e=>e.getAttribute('data-view')),
  current:all('[data-view][aria-current="page"]').map(e=>e.getAttribute('data-view')),panes,subpanes,
  navBox:n,contentBox:c,mapPanel:m,flowPanel:f,historyPanel:h,webSplit,
  explicitHistorySpan:hs.gridColumnStart==='1'&&hs.gridColumnEnd==='-1',
  reserveCount:reserve.length,reserveVisible:reserve.filter(visible).length,
  reserveText:reserve.length===1&&/Naturfoto reserverat för separat privat bildprov/.test(reserve[0].textContent)&&!reserve[0].querySelector('img, picture, video, canvas'),
  textFits:visibleText.length>0&&visibleText.every(fits),
  web:document.body.classList.contains('pm035-web'),returnLink:visible(back)&&back.getAttribute('href')==='./pm035-status-entry.html',rawReturnHref:back?.getAttribute('href')??null,
  returnLinkCount:all('header .pm035-return').length,marker:visible(workspace)&&get('#account').textContent.trim()==='Testkonto A'&&get('#error').textContent.trim()==='',
  populatedOverview:all('#map-grid button[data-event-id]').length>0&&all('#events button[data-event-id]').length>0&&all('#history-list button[data-event-id]').length>0,
  statusLayout:{selectedId:selected?.value??null,statusCode:get('#status')?.getAttribute('data-status')??null,areaButtonCount:all('#areas button').length,optionRows:Array.from(selected?.options??[]).map(o=>({value:o.value,text:o.textContent.trim(),disabled:o.disabled===true})),
   chosen:all('#areas button[aria-pressed="true"]').map(b=>({text:b.textContent.trim(),visible:visible(b),disabled:b.disabled===true})),
   statusText:statusLabel?.textContent.trim()??null,statusVisible:visible(statusLabel),statusRole:statusLabel?.getAttribute('role')??null,
   feedbackText:feedback?.textContent.trim()??null,feedbackRole:feedback?.getAttribute('role')??null,
   pause:control(pause),resume:control(resume),refresh:control(refresh)}};

}
function readNavFocus(){
 const e=document.activeElement,root=document.documentElement;
 if(!e||!e.matches('.pm035-primary button[data-view], .pm035-secondary button[data-view]'))return null;
 const r=e.getBoundingClientRect(),s=getComputedStyle(e),hit=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);
 return {view:e.getAttribute('data-view'),clientWidth:root.clientWidth,innerHeight:window.innerHeight,
  target:{rect:{left:r.left,top:r.top,right:r.right,bottom:r.bottom},focused:e===document.activeElement&&!e.disabled,
   focusVisible:e.matches(':focus-visible')&&!['none','hidden'].includes(s.outlineStyle)&&parseFloat(s.outlineWidth)>=2,
   hit:!!hit&&e.contains(hit)}};
}
const hold=()=>({actualBrowserRuns:null,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'});
const expectedPanel=v=>v==='watch'?'watch':v==='inbox'?'inbox-panel':'results';
const expectedSub=v=>v==='overview'?['map-panel','event-panel','history-panel']:v==='map'?['map-panel']:['feed','history'].includes(v)?['event-panel']:[];
function checkedView(s,p,variant,view){
 const c=s.common;assert.equal(c.innerWidth,p.width);assert.equal(c.innerHeight,p.height);assert(Number.isInteger(c.clientWidth)&&c.clientWidth>0&&c.clientWidth<=p.width);
 assert(Number.isInteger(c.scrollWidth)&&c.scrollWidth>=c.clientWidth&&c.scrollWidth-c.clientWidth<=1);
 assert(Number.isFinite(c.rootPx)&&Math.abs(c.rootPx-M.expected(p).rootPx)<=.5);assert(c.testStatusVisible&&c.logoCells===22&&s.marker&&s.textFits);
 assert.deepEqual(s.navOrder,PRIMARY);assert.deepEqual(s.secondaryOrder,SECONDARY);assert.deepEqual(s.current,[view]);assert.deepEqual(s.panes,[expectedPanel(view)]);assert.deepEqual(s.subpanes,expectedSub(view));
 assert.equal(s.sidebar,M.expected(p).sidebar);assert.equal(s.navPosition,s.sidebar?'static':'sticky');
 if(s.sidebar)assert(s.navBox.right<=s.contentBox.left+1);
 assert.equal(s.reserveCount,1);assert(s.reserveText);assert.equal(s.reserveVisible,view==='overview'?1:0);
 assert.equal(s.web,variant==='web');assert.equal(s.returnLink,variant==='web');assert.equal(s.returnLinkCount,variant==='web'?1:0);assert.equal(s.rawReturnHref,variant==='web'?'./pm035-status-entry.html':null);
 if(view==='overview'){
  const split=variant==='web'&&M.expected(p).webSplit;
  assert.equal(s.explicitHistorySpan,split);assert.equal(s.webSplit,split);assert(s.populatedOverview,'layout requires populated synthetic overview');
 }
}
// Orthogonal active-state layout diagnostics; never substitutes for the 12 later pause/fault/status journeys.
function checkedStatusLayout(s,view,selection){
 const w=s.statusLayout,watch=view==='watch',name='Min testbevakning',label=name+' · Aktiv';
 assert(typeof w.selectedId==='string'&&/^A:[a-zA-Z0-9_-]{1,80}$/.test(w.selectedId));
 if(selection!==null)assert.equal(w.selectedId,selection,'selected area changed across views');
 assert.deepEqual(w.optionRows,[{value:'',text:'Välj bevakning',disabled:true},{value:w.selectedId,text:label,disabled:false}]);
 assert.equal(w.statusCode,view==='inbox'?'inbox':'ready');assert.equal(w.areaButtonCount,1);assert.deepEqual(w.chosen,[{text:label,visible:watch,disabled:false}]);
 assert.equal(w.statusText,'Aktiv');assert.equal(w.statusVisible,watch);assert.equal(w.statusRole,'status');
 assert.equal(w.feedbackText,'');assert.equal(w.feedbackRole,'status');
 function control(c,{text,label,visible,disabled,hidden}){
  assert(c);assert.equal(c.tag,'BUTTON');assert.equal(c.text,text);assert.equal(c.label,label);assert.equal(c.visible,visible);assert.equal(c.disabled,disabled);assert.equal(c.hidden,hidden);
  if(visible){const r=c.rect;assert(r&&Object.values(r).every(Number.isFinite)&&r.right-r.left>=43.9&&r.bottom-r.top>=43.9,'visible status target <44 CSS px');
   // Vertical position may be below the fold. Horizontal clipping is not allowed.
   assert(r.left>=-1&&r.right<=s.common.clientWidth+1);}
 }
 control(w.pause,{text:'Pausa bevakning',label:'Pausa bevakning: '+name,visible:watch,disabled:false,hidden:false});
 control(w.resume,{text:'Återaktivera bevakning',label:'Återaktivera bevakning: '+name,visible:false,disabled:true,hidden:true});
 control(w.refresh,{text:'Uppdatera bevakningar',label:null,visible:watch,disabled:false,hidden:false});
 return {view,selectedId:w.selectedId,statusCode:w.statusCode,areaLabel:w.chosen[0].text,optionLabel:w.optionRows[1].text,statusText:w.statusText,
  pauseVisible:w.pause.visible,resumeVisible:w.resume.visible,resumeDisabled:w.resume.disabled,refreshVisible:w.refresh.visible,
  pauseRect:watch?w.pause.rect:null,refreshRect:watch?w.refresh.rect:null};
}
function checkFocus(x,p){
 const {rect:r,focused,focusVisible,hit}=x.target;assert(focused&&focusVisible&&hit);
 assert(Number.isInteger(x.clientWidth)&&x.clientWidth>0&&x.clientWidth<=p.width&&x.innerHeight===p.height);
 assert(Object.values(r).every(Number.isFinite)&&r.right-r.left>=43.9&&r.bottom-r.top>=43.9&&r.left>=-1&&r.right<=x.clientWidth+1&&r.top>=-1&&r.bottom<=x.innerHeight+1);
}
// Caller-supplied attestation references are declarations, not proof of actual isolation or authorization.
// No context creation; route installed once before first navigation; no unroute/fallback/retry.
async function collectLayoutCandidate({files,row,context,page,evidence}){
 preflight(files);assert(CASES().some(c=>c.profile===row?.profile&&c.test===row?.test),'layout case only');evidenceGate(evidence,row);
 const spec=A.caseSpec(row),profile=spec.profile,variant=spec.variants[0],url=P.ORIGIN+'/'+P.DOC[variant],frame=page.mainFrame();
 assert(page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'one bound blank page');
 assert.equal(page.url(),'about:blank');assert.deepEqual(page.frames(),[frame]);assert.deepEqual(await context.cookies(),[]);assert.deepEqual(context.serviceWorkers(),[]);
 const media=P.createMediaSession(files,variant),routeHandler=P.makeRouteHandler(media,frame);
 const navigation=[],documentRequests=[];
 let stage='ATTACH',pageErrors=0,netFailures=0,unexpected=0,closing=false,result=null,receipt=null;
 const onPage=()=>{unexpected++;},onError=()=>{pageErrors++;},onFailed=()=>{netFailures++;},onClose=()=>{if(!closing)unexpected++;};
 const onFrame=f=>{if(f!==frame||f.url()!==url||navigation.length!==0){unexpected++;return;}navigation.push(f.url());};
 const route=async r=>{try{const req=r.request(),out=await routeHandler(r);if(out.decision!=='FULFILLED')netFailures++;else if(req.resourceType()==='document')documentRequests.push(req.url());}catch{media.fault();netFailures++;}};
 const alive=()=>{assert.equal(pageErrors+netFailures+unexpected,0,'unexpected browser event');assert(context.pages().length===1&&context.pages()[0]===page&&page.frames().length===1&&page.frames()[0]===frame,'context escaped');assert.deepEqual(context.serviceWorkers(),[]);};
 const exactURL=()=>{assert.equal(page.url(),url,'unexpected location');assert.deepEqual(navigation,[url],'unexpected document navigation');alive();};
 const wait=async want=>{const handle=await page.waitForFunction(settled,want,{timeout:2500,polling:'raf'});await handle.dispose();exactURL();};
 try{
  context.on('page',onPage);context.on('serviceworker',onPage);page.on('frameattached',onPage);page.on('framedetached',onPage);page.on('download',onPage);page.on('pageerror',onError);page.on('crash',onError);page.on('requestfailed',onFailed);page.on('framenavigated',onFrame);page.on('close',onClose);
  await context.route('**/*',route);page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  await page.setViewportSize({width:profile.width,height:profile.height});alive();
  stage='INITIAL';await page.goto(url,{waitUntil:'load',timeout:5000});exactURL();await page.evaluate(applyProfile,profile);
  const initial=await page.evaluate(initialState);assert(initial.login&&!initial.workspace&&initial.account===''&&initial.error===''&&initial.pauseInert&&initial.resumeInert&&initial.statusMarker);const initialURL=page.url();assert.equal(initial.web,variant==='web');
  stage='SYNTHETIC_SETUP';await page.locator('#login-a').click({timeout:2500});await wait({view:'watch',status:'choose-area',selected:false});
  // Default in-memory test area, never a real account or data source.
  await page.locator('#add').click({timeout:2500});await wait({view:'watch',status:'ready',selected:true});
  const focusTargets=[],views=[],statusLayout=[];let overview=null,photoReserveOnlyStart=true,textFits=true,selection=null;
  for(const view of VIEWS){
   stage='KEYBOARD_'+view;
   let selected=null;
   for(let i=0;i<MAX_TABS_PER_TARGET;i++){
    await page.keyboard.press('Tab');exactURL();const x=await page.evaluate(readNavFocus);
    if(x?.view===view){checkFocus(x,profile);selected=x;break;}
   }
   assert(selected,'nav target not reached by bounded Tab traversal');focusTargets.push(selected.target);
   stage='VIEW_'+view;await page.keyboard.press('Enter');await wait({view,status:view==='inbox'?'inbox':'ready',selected:true});
   await page.evaluate(scrollTop);exactURL();const s=await page.evaluate(readLayoutDom);checkedView(s,profile,variant,view);const snapshot=checkedStatusLayout(s,view,selection);selection=snapshot.selectedId;statusLayout.push(snapshot);
   views.push({view:s.current[0],current:s.current,panel:s.panes[0]});photoReserveOnlyStart=photoReserveOnlyStart&&s.reserveVisible===(view==='overview'?1:0);textFits=textFits&&s.textFits;
   if(view==='overview')overview=s;
  }
  stage='OBSERVATION';exactURL();assert.deepEqual(documentRequests,[url]);assert.deepEqual(await context.cookies(),[]);
  const data={common:{...overview.common,networkAttempts:netFailures,pageErrors},sidebar:overview.sidebar,navOrder:overview.navOrder,secondaryOrder:overview.secondaryOrder,views,
   navBox:overview.navBox,contentBox:overview.contentBox,mapPanel:overview.mapPanel,flowPanel:overview.flowPanel,historyPanel:overview.historyPanel,webSplit:overview.webSplit,
   photoReserveOnlyStart,textFits,focusTargets,returnLink:overview.returnLink};
  const observation={surfaces:[{contextId:A.contextId(spec,variant),variant,initialURL,returnHref:overview.rawReturnHref,observedNavigation:[...navigation]}],data};
  A.validateObservation(row,observation);stage='MEDIA_SEAL';receipt=media.close();assert(receipt.complete);
  result={status:'CANDIDATE_OBSERVATION_VALIDATED',profile:row.profile,test:row.test,observation,statusLayout,media:receipt,...hold()};
 }catch{
  receipt=media.close();result={status:'HOLD',profile:row.profile,test:row.test,stage,media:receipt,...hold()};
 }finally{
  closing=true;try{await context.close();assert.equal(context.pages().length,0);if(result?.status==='CANDIDATE_OBSERVATION_VALIDATED')assert.equal(pageErrors+netFailures+unexpected,0);}
  catch{result={status:'HOLD',profile:row.profile,test:row.test,stage:'DISPOSAL',media:receipt,...hold()};}
 }
 return result;
}
module.exports={SOURCE_REVISION,COLLECTOR_SHA,BRIDGE_SHA,CASES,MAX_TABS_PER_TARGET,evidenceGate,preflight,applyProfile,scrollTop,initialState,settled,readLayoutDom,readNavFocus,checkedStatusLayout,collectLayoutCandidate};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No browser launch or publication.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(P.loadAssets()),null,2));}catch{console.error('HOLD: exact sources unavailable or changed.');process.exitCode=2;}}
}
