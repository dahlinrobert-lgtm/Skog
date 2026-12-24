'use strict';
// Inert, caller-supplied-page candidate. No runtime import, acquisition, browser launch or capture.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const SOURCE_REVISION='a28aa93a24ca0557682c00b862bfd7c2c7a56548';
const BRIDGE_SHA='c33be97c4ea5c6c63a572b784dfd9b21a8aa3298fea61d1163477da6aeb8ebd6';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(hash(fs.readFileSync(path.join(__dirname,'pm035-entry-measurement.cjs'))),BRIDGE_SHA,'bridge drift');
const COLLECTOR_SHA=hash(fs.readFileSync(__filename));
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-entry-measurement.cjs');
const PORTAL=A.contextSpec('portal').initialURL,APP=A.contextSpec('app').initialURL,WEB=A.contextSpec('web').initialURL;
const ROUTES=[APP,WEB],rel=url=>'./'+url.slice(url.lastIndexOf('/')+1);
const CASES=()=>M.plan().filter(c=>c.test==='portal');
const REQUIRED=['ownerExecutionApproved','exactRevisionReviewed','runtimeProvenanceReviewed','externalNoEgressReviewed','freshDisposableContextReviewed','routeOwnershipReviewed','externalDeadlineReviewed','captureCustodyReviewed'];
function evidenceGate(e){
 assert(e&&e.sourceRevision===SOURCE_REVISION&&e.collectorSha256===COLLECTOR_SHA&&e.bridgeSha256===BRIDGE_SHA&&e.matrixSha256===A.MATRIX_SHA&&e.manifestSha256===M.MANIFEST_SHA,'exact candidate evidence required');
 assert(typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0,'separate approval reference');
 for(const k of REQUIRED)assert.equal(e[k],true,'missing declared external review');
}
function preflight(files){
 A.preflight(files);
 return {sourceRevision:SOURCE_REVISION,collectorSha256:COLLECTOR_SHA,bridgeSha256:BRIDGE_SHA,matrixSha256:A.MATRIX_SHA,manifestSha256:M.MANIFEST_SHA,cases:CASES(),planned:CASES().length,
  fullMatrixPlanned:M.plan().length,actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
// Self-contained functions serialized by a future, externally reviewed page API. No page content injection except the specified root text stress.
function readPortalDom(){
 const all=s=>Array.from(document.querySelectorAll(s)),get=s=>document.querySelector(s),root=document.documentElement;
 const rect=e=>e.getBoundingClientRect();
 const visible=e=>!!e&&e.getClientRects().length>0&&rect(e).width>0&&rect(e).height>0&&getComputedStyle(e).display!=='none'&&getComputedStyle(e).visibility==='visible';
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
  testStatusVisible:visible(intro)&&ir.top>=-1&&ir.bottom<=window.innerHeight+1&&/syntetiska testdata/.test(intro.textContent)&&/Skarpa versioner öppnas först/.test(intro.textContent),
  logoCells},
  headings:all('.entry-card h3').map(e=>e.textContent.trim()),links:all('main a[href]').map(e=>e.getAttribute('href')),
  disabled:all('main button').map(e=>({name:e.closest('.entry-card').querySelector('h3').textContent.trim(),disabled:e.disabled===true,
   hasHref:e.hasAttribute('href')||e.hasAttribute('formaction')||!!e.closest('.entry-card').querySelector('a[href]')})),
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
 const visible=e=>!!e&&!e.closest('[hidden]')&&e.getClientRects().length>0&&getComputedStyle(e).visibility==='visible';
 return {web:document.body.classList.contains('pm035-web'),testStatus:visible(status)&&/Syntetisk testmiljö/.test(status.textContent),
  loginVisible:visible(login),workspaceHidden:!!workspace&&workspace.hidden===true,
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
 const c=s.common;assert.equal(c.innerWidth,p.width);assert.equal(c.innerHeight,p.height);assert(Number.isInteger(c.clientWidth)&&c.clientWidth>0&&c.clientWidth<=p.width);assert(Number.isInteger(c.scrollWidth)&&c.scrollWidth>=c.clientWidth&&c.scrollWidth-c.clientWidth<=1);
 assert(Number.isFinite(c.rootPx)&&Math.abs(c.rootPx-M.expected(p).rootPx)<=.5);assert(c.testStatusVisible&&c.logoCells===22&&s.textFits);assert.equal(s.columns,M.expected(p).portalColumns);
}
const hold=()=>({actualBrowserRuns:null,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'});
// Caller must externally establish the evidence before invoking; boolean declarations do not establish provenance or authorization.
// This candidate owns ONLY a preexisting, expressly disposable blank context with its single page. It never creates or launches one.
async function collectPortalCandidate({files,row,context,page,evidence}){
 preflight(files);evidenceGate(evidence);
 assert(CASES().some(c=>c.profile===row?.profile&&c.test===row?.test),'portal case only');
 const profile=M.profiles.find(p=>p.id===row.profile),frame=page.mainFrame();
 assert(page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'one bound blank page');
 assert.equal(page.url(),'about:blank');assert.deepEqual(page.frames(),[frame]);assert.deepEqual(await context.cookies(),[]);assert.deepEqual(context.serviceWorkers(),[]);
 const media=A.createMediaSession(files,'portal'),routeHandler=A.makeRouteHandler(media,frame);
 let stage='ATTACH',pageErrors=0,netFailures=0,unexpected=0,navigations=0,closing=false,observation=null,receipt=null,result=null;
 const onPage=()=>{unexpected++;},onError=()=>{pageErrors++;},onFailed=()=>{netFailures++;},onClose=()=>{if(!closing)unexpected++;};
 const onFrame=f=>{if(f!==frame||![PORTAL,APP,WEB].includes(f.url()))unexpected++;else navigations++;};
 const route=async r=>{try{const out=await routeHandler(r);if(out.decision!=='FULFILLED')netFailures++;}catch{media.fault();netFailures++;}};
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
  const d=await page.evaluate(readDestination);assert.equal(d.web,web);assert(d.testStatus&&d.loginVisible&&d.workspaceHidden,'not signed-out test journey');
  assert.equal(d.returnHref,web?rel(PORTAL):null);assert.equal(d.returnVisible,web);
 };
 try{
  context.on('page',onPage);page.on('pageerror',onError);page.on('crash',onError);page.on('requestfailed',onFailed);page.on('framenavigated',onFrame);page.on('close',onClose);
  await context.route('**/*',route);page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  await page.setViewportSize({width:profile.width,height:profile.height});alive();
  stage='PORTAL_DOM';await page.goto(PORTAL,{waitUntil:'load',timeout:5000});exactURL(PORTAL);
  const initial=await resetPortal();
  stage='TAB_ORDER';const first=await tab('Tab',initial.links[0]),second=await tab('Tab',initial.links[1]);await tab('Shift+Tab',first.href);
  stage='APP_LINK';await page.keyboard.press('Enter');await ready(APP);const appDest=rel(page.url());await checkDestination(false);
  stage='APP_RETURN';await page.goBack({waitUntil:'load',timeout:5000});await ready(PORTAL);
  // Actual pointer activation of both native disabled buttons, no force-click or DOM event injection.
  stage='SHARP_CONTROLS';await page.evaluate(applyProfile,profile);const navBefore=navigations;
  for(let i=0;i<2;i++){
   await page.locator('main button').nth(i).scrollIntoViewIfNeeded({timeout:2500});
   const t=await page.evaluate(readDisabledTarget,i);assert(t.disabled&&t.inside&&t.hit);
   await page.mouse.click(t.x,t.y);exactURL(PORTAL);
  }
  const sharpNavigationCount=navigations-navBefore;assert.equal(sharpNavigationCount,0);
  stage='WEB_TAB';await page.reload({waitUntil:'load',timeout:5000});exactURL(PORTAL);
  const again=await resetPortal();assert.deepEqual(again.headings,initial.headings);assert.deepEqual(again.links,initial.links);
  await tab('Tab',first.href);await tab('Tab',second.href);
  stage='WEB_LINK';await page.keyboard.press('Enter');await ready(WEB);const webDest=rel(page.url());await checkDestination(true);
  stage='WEB_RETURN';await page.locator('header .pm035-return').click({timeout:2500});await ready(PORTAL);
  // After following the link, its exact destination and portal marker must both be observed.
  await page.evaluate(applyProfile,profile);const returned=await page.evaluate(readPortalDom);assert.deepEqual(returned.headings,initial.headings);assert.equal(returned.common.testStatusVisible,true);
  stage='OBSERVATION';alive();
  observation={common:{...initial.common,networkAttempts:netFailures,pageErrors},headings:initial.headings,links:initial.links,disabled:initial.disabled,columns:initial.columns,
   keyboardOrder:[first.href,second.href],destinations:[appDest,webDest],returnPaths:['browser-back','visible-local-link'],targets:[first.target,second.target],textFits:initial.textFits,sharpNavigationCount};
  M.validate(row,observation);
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
 else{try{console.log(JSON.stringify(preflight(M.loadAssets()),null,2));}catch{console.error('HOLD: exact sources unavailable or changed.');process.exitCode=2;}}
}
