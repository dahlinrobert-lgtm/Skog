'use strict';
// Inert, caller-supplied-page candidate. No runtime import, acquisition, browser launch or capture.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const SOURCE_REVISION='fac005c33017b8cd4f0a3acf378c21d4b48e3864';
const BRIDGE_SHA='3bcd7c340d6514356dabfdd85b3d8102359f26dd8ffeeef4e23f94b87350c4be';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(hash(fs.readFileSync(path.join(__dirname,'pm035-status-measurement.cjs'))),BRIDGE_SHA,'bridge drift');
const COLLECTOR_SHA=hash(fs.readFileSync(__filename));
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs');
const PORTAL=P.ORIGIN+'/'+P.DOC.portal,APP=P.ORIGIN+'/'+P.DOC.app,WEB=P.ORIGIN+'/'+P.DOC.web;
const ROUTES=[APP,WEB],rel=url=>'./'+url.slice(url.lastIndexOf('/')+1);
const CASES=()=>P.plan().filter(c=>c.test==='portal').map(({profile,test})=>({profile,test}));
const REQUIRED=['ownerExecutionApproved','exactRevisionReviewed','runtimeProvenanceReviewed','externalNoEgressReviewed','freshDisposableContextReviewed','routeOwnershipReviewed','externalDeadlineReviewed','captureCustodyReviewed'];
function evidenceGate(e,row){
 const binding=A.binding(),spec=A.caseSpec(row);
 const expected={...binding,collectorSourceRevision:SOURCE_REVISION,collectorSha256:COLLECTOR_SHA,bridgeSha256:BRIDGE_SHA,caseId:spec.id,contextId:A.contextId(spec,'portal')};
 assert(e&&typeof e==='object'&&!Array.isArray(e));
 assert.deepEqual(Object.keys(e).sort(),[...Object.keys(expected),'approvalReference',...REQUIRED].sort(),'exact declaration keys');
 for(const [k,v] of Object.entries(expected))assert.equal(e[k],v,'exact candidate evidence required');
 assert(typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0&&e.approvalReference.length<=256,'bounded separate approval reference');
 for(const k of REQUIRED)assert.equal(e[k],true,'missing declared external review');
}
function preflight(files){
 A.preflight(files);
 return {...A.binding(),collectorSourceRevision:SOURCE_REVISION,collectorSha256:COLLECTOR_SHA,bridgeSha256:BRIDGE_SHA,cases:CASES().map(r=>({...r,status:'NOT_RUN'})),planned:CASES().length,
  fullMatrixPlanned:P.plan().length,actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
// Self-contained functions serialized by a future, externally reviewed page API. No page content injection except the specified root text stress.
function readPortalDom(){
 const all=s=>Array.from(document.querySelectorAll(s)),get=s=>document.querySelector(s),root=document.documentElement;
 const rect=e=>e.getBoundingClientRect();
 const visible=e=>!!e&&!e.closest('[hidden]')&&e.getClientRects().length>0&&rect(e).width>0&&rect(e).height>0&&getComputedStyle(e).display!=='none'&&getComputedStyle(e).visibility==='visible'&&getComputedStyle(e).opacity!=='0';
 const fits=e=>visible(e)&&e.clientWidth>0&&e.clientHeight>0&&e.scrollWidth<=e.clientWidth+1&&e.scrollHeight<=e.clientHeight+1;
 const groups=all('.entry-grid > .entry-group'),cols=getComputedStyle(get('.entry-grid')).gridTemplateColumns.trim().split(/\s+/).length;
 let columns=0;
 if(groups.length===2){
  const [a,b]=groups.map(rect);
  if(cols===1&&Math.abs(a.left-b.left)<=2&&b.top>=a.bottom-1)columns=1;
  if(cols===2&&Math.abs(a.top-b.top)<=2&&a.right<=b.left+1)columns=2;
 }
 const intro=get('.entry-intro'),cells=all('.entry-brand svg g rect');
 const logoCells=cells.every(e=>Number(e.getAttribute('width'))>0&&Number(e.getAttribute('width'))===Number(e.getAttribute('height')))?cells.length:-1;
 const ir=rect(intro);
 return {common:{
  innerWidth:window.innerWidth,innerHeight:window.innerHeight,clientWidth:root.clientWidth,
  scrollWidth:Math.max(root.scrollWidth,document.body.scrollWidth),rootPx:parseFloat(getComputedStyle(root).fontSize),
  testStatusVisible:visible(intro)&&ir.top>=-1&&ir.bottom<=window.innerHeight+1&&/lokalt syntetiskt beta-underlag/.test(intro.textContent)&&/inte en publicerad betaversion/.test(intro.textContent)&&/Skarpa versioner öppnas först/.test(intro.textContent),
  logoCells},
  headings:all('.entry-card h3').map(e=>e.textContent.trim()),links:all('main a[href]').map(e=>e.getAttribute('href')),
  disabled:all('main button').map(e=>({name:e.closest('.entry-card').querySelector('h3').textContent.trim(),disabled:e.disabled===true,
   hasHref:e.hasAttribute('href')||e.hasAttribute('formaction')||!!e.closest('.entry-card').querySelector('a[href]')})),
  sharpLabels:all('main button').map(e=>e.textContent.trim()),portalReturnHref:get('header .pm035-return')?.getAttribute('href')??null,
  columns,textFits:all('.entry-card, .entry-card h3, .entry-card p, .entry-card a, .entry-card button, .entry-intro, .entry-group h2, .entry-brand h1').every(fits),
  initialFocus:document.activeElement===document.body||document.activeElement===root};
}
function readFocus(){
 const e=document.activeElement,r=e.getBoundingClientRect(),s=getComputedStyle(e),hit=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);
 return {href:e.getAttribute('href'),target:{rect:{left:r.left,top:r.top,right:r.right,bottom:r.bottom},focused:e===document.activeElement&&e.matches('main a[href]'),
  focusVisible:e.matches(':focus-visible')&&s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>=2,hit:!!hit&&e.contains(hit)}};
}
function readDisabledTarget(i){
 const e=document.querySelectorAll('main button')[i],r=e.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;
 const hit=document.elementFromPoint(x,y);
 return {x,y,disabled:e.disabled===true&&e.matches(':disabled'),inside:r.left>=-1&&r.right<=document.documentElement.clientWidth+1&&r.top>=-1&&r.bottom<=window.innerHeight+1,hit:!!hit&&e.contains(hit)};
}
function readDestination(){
 const login=document.querySelector('#login'),workspace=document.querySelector('#workspace'),status=document.querySelector('header p'),back=document.querySelector('header .pm035-return');
 const pause=document.querySelector('#pause'),resume=document.querySelector('#resume'),refresh=document.querySelector('#refresh-areas');
 const visible=e=>!!e&&!e.closest('[hidden]')&&e.getClientRects().length>0&&getComputedStyle(e).display!=='none'&&getComputedStyle(e).visibility==='visible'&&getComputedStyle(e).opacity!=='0';
 return {web:document.body.classList.contains('pm035-web'),testStatus:visible(status)&&/Statusprov · Syntetisk testmiljö/.test(status.textContent)&&/inga riktiga konton, foton eller kartdata/.test(status.textContent),
  loginVisible:visible(login),workspaceHidden:!!workspace&&workspace.hidden===true,
  statusControlsPresent:!!pause&&!!resume&&!!refresh,mutationControlsInert:!!pause&&!!resume&&pause.disabled===true&&resume.disabled===true&&!visible(pause)&&!visible(resume),
  returnHref:back?.getAttribute('href')??null,returnVisible:visible(back)};
}
function applyProfile(p){
 if(p.textScale===2)document.documentElement.style.fontSize='200%';
 // Do not change DOM/tab order, and do not simulate browser zoom.
 window.scrollTo(0,0);
}
function checkedStatic(s,p){
 assert.equal(s.initialFocus,true,'fresh tab start');
 assert.deepEqual(s.headings,['App-prototyp','Skarp app','Webb-prototyp','Skarp webb']);
 assert.deepEqual(s.links,ROUTES.map(rel));
 assert.deepEqual(s.disabled,[{name:'Skarp app',disabled:true,hasHref:false},{name:'Skarp webb',disabled:true,hasHref:false}]);
 assert.deepEqual(s.sharpLabels,['Skarp app – inte tillgänglig','Skarp webb – inte tillgänglig']);assert.equal(s.portalReturnHref,null);
 const c=s.common;assert.equal(c.innerWidth,p.width);assert.equal(c.innerHeight,p.height);assert(Number.isInteger(c.clientWidth)&&c.clientWidth>0&&c.clientWidth<=p.width);assert(Number.isInteger(c.scrollWidth)&&c.scrollWidth>=c.clientWidth&&c.scrollWidth-c.clientWidth<=1);
 assert(Number.isFinite(c.rootPx)&&Math.abs(c.rootPx-M.expected(p).rootPx)<=.5);assert(c.testStatusVisible&&c.logoCells===22&&s.textFits);assert.equal(s.columns,M.expected(p).portalColumns);
}
const hold=()=>({actualBrowserRuns:null,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'});
// Caller must externally establish the evidence before invoking; boolean declarations do not establish provenance or authorization.
// This candidate owns ONLY a preexisting, expressly disposable blank context with its single page. It never creates or launches one.
async function collectPortalCandidate({files,row,context,page,evidence}){
 preflight(files);assert(CASES().some(c=>c.profile===row?.profile&&c.test===row?.test),'portal case only');evidenceGate(evidence,row);
 const spec=A.caseSpec(row),profile=spec.profile,frame=page.mainFrame();
 assert(page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'one bound blank page');
 assert.equal(page.url(),'about:blank');assert.deepEqual(page.frames(),[frame]);assert.deepEqual(await context.cookies(),[]);assert.deepEqual(context.serviceWorkers(),[]);
 const media=P.createMediaSession(files,'portal'),routeHandler=P.makeRouteHandler(media,frame);
 const navigation=[],documentRequests=[],expectedNavigation=[PORTAL,APP,PORTAL,WEB,PORTAL];
 let stage='ATTACH',pageErrors=0,netFailures=0,unexpected=0,closing=false,observation=null,receipt=null,result=null;
 const onPage=()=>{unexpected++;},onError=()=>{pageErrors++;},onFailed=()=>{netFailures++;},onClose=()=>{if(!closing)unexpected++;};
 const onFrame=f=>{if(f!==frame||f.url()!==expectedNavigation[navigation.length]){unexpected++;return;}navigation.push(f.url());};
 const route=async r=>{try{const req=r.request(),out=await routeHandler(r);if(out.decision!=='FULFILLED')netFailures++;else if(req.resourceType()==='document')documentRequests.push(req.url());}catch{media.fault();netFailures++;}};
 const alive=()=>{
  assert.equal(pageErrors+netFailures+unexpected,0,'unexpected browser event');
  assert(context.pages().length===1&&context.pages()[0]===page&&page.frames().length===1&&page.frames()[0]===frame,'context escaped');
  assert.deepEqual(context.serviceWorkers(),[]);
 };
 const exactURL=url=>{assert.equal(page.url(),url,'unexpected location');alive();};
 const ready=async url=>{await page.waitForURL(url,{waitUntil:'load',timeout:5000});exactURL(url);};
 const resetPortal=async()=>{await page.evaluate(applyProfile,profile);exactURL(PORTAL);const s=await page.evaluate(readPortalDom);checkedStatic(s,profile);return s;};
 const tab=async (key,href)=>{await page.keyboard.press(key);exactURL(PORTAL);const x=await page.evaluate(readFocus);assert.equal(x.href,href);assert(x.target.focused&&x.target.focusVisible&&x.target.hit);const r=x.target.rect;assert(Object.values(r).every(Number.isFinite)&&r.right-r.left>=43.9&&r.bottom-r.top>=43.9&&r.left>=-1&&r.top>=-1&&r.right<=profile.width+1&&r.bottom<=profile.height+1);return x;};
 const checkDestination=async web=>{
  const d=await page.evaluate(readDestination);assert.equal(d.web,web);assert(d.testStatus&&d.loginVisible&&d.workspaceHidden&&d.statusControlsPresent&&d.mutationControlsInert,'not signed-out status test journey');
  assert.equal(d.returnHref,web?rel(PORTAL):null);assert.equal(d.returnVisible,web);
 };
 try{
  context.on('page',onPage);context.on('serviceworker',onPage);page.on('frameattached',onPage);page.on('framedetached',onPage);page.on('download',onPage);page.on('pageerror',onError);page.on('crash',onError);page.on('requestfailed',onFailed);page.on('framenavigated',onFrame);page.on('close',onClose);
  await context.route('**/*',route);page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  await page.setViewportSize({width:profile.width,height:profile.height});alive();
  stage='PORTAL_DOM';await page.goto(PORTAL,{waitUntil:'load',timeout:5000});exactURL(PORTAL);
  const initial=await resetPortal(),initialURL=page.url();
  stage='TAB_ORDER';const first=await tab('Tab',initial.links[0]),second=await tab('Tab',initial.links[1]);await tab('Shift+Tab',first.href);
  stage='APP_LINK';await page.keyboard.press('Enter');await ready(APP);const appDest=rel(page.url());await checkDestination(false);
  stage='APP_RETURN';await page.goBack({waitUntil:'load',timeout:5000});await ready(PORTAL);
  // Actual pointer activation of both native disabled buttons, no force-click or DOM event injection.
  stage='SHARP_CONTROLS';await page.evaluate(applyProfile,profile);const navBefore=navigation.length;
  for(let i=0;i<2;i++){
   await page.locator('main button').nth(i).scrollIntoViewIfNeeded({timeout:2500});
   const t=await page.evaluate(readDisabledTarget,i);assert(t.disabled&&t.inside&&t.hit);
   await page.mouse.click(t.x,t.y);exactURL(PORTAL);
  }
  const sharpNavigationCount=navigation.length-navBefore;assert.equal(sharpNavigationCount,0);
  // The keyboard order has been measured on the initial visit. After browser-back,
  // focus restoration is browser-dependent: use the already verified exact visible web link,
  // not a reload or synthetic focus reset. This preserves the five-step navigation contract.
  stage='WEB_LINK';const again=await page.evaluate(readPortalDom);assert.deepEqual(again.headings,initial.headings);assert.deepEqual(again.links,initial.links);
  await page.locator('main a[href="'+rel(WEB)+'"]').click({timeout:2500});await ready(WEB);const webDest=rel(page.url());await checkDestination(true);
  stage='WEB_RETURN';await page.locator('header .pm035-return').click({timeout:2500});await ready(PORTAL);
  // After following the link, its exact destination and portal marker must both be observed.
  await page.evaluate(applyProfile,profile);const returned=await page.evaluate(readPortalDom);assert.deepEqual(returned.headings,initial.headings);assert.equal(returned.common.testStatusVisible,true);
  stage='OBSERVATION';alive();assert.deepEqual(navigation,expectedNavigation);assert.deepEqual(await context.cookies(),[]);
  // BFCache may omit return-document requests; committed frame sequence is checked separately.
  assert.equal(documentRequests[0],PORTAL);assert.deepEqual(documentRequests.filter(x=>x!==PORTAL),[APP,WEB]);
  const data={common:{...initial.common,networkAttempts:netFailures,pageErrors},headings:initial.headings,links:initial.links,disabled:initial.disabled,columns:initial.columns,
   keyboardOrder:[first.href,second.href],destinations:[appDest,webDest],returnPaths:['browser-back','visible-local-link'],targets:[first.target,second.target],textFits:initial.textFits,sharpNavigationCount};
  observation={surfaces:[{contextId:A.contextId(spec,'portal'),variant:'portal',initialURL,returnHref:initial.portalReturnHref,observedNavigation:[...navigation]}],data};
  A.validateObservation(row,observation);
  stage='MEDIA_SEAL';receipt=media.close();assert(receipt.complete);
  result={status:'CANDIDATE_OBSERVATION_VALIDATED',profile:row.profile,test:row.test,observation,media:receipt,...hold()};
 }catch{
  receipt=media.close();result={status:'HOLD',profile:row.profile,test:row.test,stage,media:receipt,...hold()};
 }finally{
  // Never unroute a still-running page. Context is an explicitly disposable caller-supplied sandbox.
  closing=true;
  try{await context.close();assert.equal(context.pages().length,0);if(result?.status==='CANDIDATE_OBSERVATION_VALIDATED')assert.equal(pageErrors+netFailures+unexpected,0);}catch{result={status:'HOLD',profile:row.profile,test:row.test,stage:'DISPOSAL',media:receipt,...hold()};}
 }
 return result;
}
module.exports={SOURCE_REVISION,COLLECTOR_SHA,BRIDGE_SHA,CASES,evidenceGate,preflight,readPortalDom,readFocus,readDisabledTarget,readDestination,applyProfile,collectPortalCandidate};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No browser launch or portal publication.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(P.loadAssets()),null,2));}catch{console.error('HOLD: exact sources unavailable or changed.');process.exitCode=2;}}
}
