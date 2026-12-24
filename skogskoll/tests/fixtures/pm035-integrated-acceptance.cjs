'use strict';
// Separate acceptance adapter for #2220's integrated candidate only.
// It never loads Playwright, acquires a runtime, launches a browser or writes captures.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const FIXTURE='pm035-integrated-layout.html', SHA256='dbe1926df0abc7f3a06fe119dee114b6d1dc1c8093e9b58422449b897c9fce6c', BYTES=43554;
const baseline=Object.freeze([
 {id:'mobile-320',width:320,height:640,textScale:1},
 {id:'mobile-390',width:390,height:844,textScale:1},
 {id:'tablet-768',width:768,height:1024,textScale:1},
 {id:'desktop-1440',width:1440,height:900,textScale:1},
 {id:'text-stress-390',width:390,height:844,textScale:2}
].map(Object.freeze));
const boundaries=Object.freeze([1023,1024,1151,1152].map(width=>Object.freeze({id:'edge-'+width,width,height:900,textScale:1})));
const ids=Object.freeze(['start-shell','four-view-keyboard','map-watch-layer','scroll-focus-dialog']);
const views=Object.freeze(['start','flow','watch','explore']);
const plan=()=>[...baseline.flatMap(p=>ids.map(id=>({profile:p.id,id}))),...boundaries.map(p=>({profile:p.id,id:'start-shell'}))];
const profileById=id=>[...baseline,...boundaries].find(p=>p.id===id);
const expected=p=>({sidebar:p.width>=1024,split:p.width>=1152,rootPx:16*p.textScale});
const MAX_CAPTURE_BYTES=2*1024*1024, MAX_TOTAL_BYTES=32*1024*1024, MAX_CAPTURES=40;
const captureNames={
 'start-shell':['start'],
 'four-view-keyboard':['flow','watch','explore'],
 'map-watch-layer':['map-selected','watch-populated'],
 'scroll-focus-dialog':['settings']
};
function verifyFixture(bytes){
 assert(Buffer.isBuffer(bytes),'fixture bytes required');
 assert.equal(bytes.length,BYTES,'fixture length');
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),SHA256,'fixture hash');
 return bytes.toString('utf8');
}
function preflight(bytes){
 verifyFixture(bytes);
 return {fixture:FIXTURE,sha256:SHA256,bytes:BYTES,profiles:[...baseline,...boundaries].map(p=>({...p,...expected(p)})),
  cases:plan(),plannedCaptures:plan().reduce((n,c)=>n+captureNames[c.id].length,0),
  captureCeilings:{count:MAX_CAPTURES,bytesEach:MAX_CAPTURE_BYTES,bytesTotal:MAX_TOTAL_BYTES},
  actualBrowserRuns:0,visualAcceptance:false,release:'HOLD'};
}
function evidenceGate(e){
 assert(e&&e.fixtureSha256===SHA256&&typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0,'exact fixture and separate approval reference required');
 for(const k of ['ownerExecutionApproved','approvedExecutionEnvironmentReviewed','disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','captureCustodyReviewed'])
  assert.equal(e[k],true,'missing externally reviewed '+k);
}
// Caller flags are declarations only; no local assertion can establish provenance or OS egress.
async function executeMatrix(runCase,mode){
 assert.equal(typeof runCase,'function');assert(['mock','browser-candidate'].includes(mode));
 let stopped=false;const rows=[];
 for(const item of plan()){
  if(stopped){rows.push({...item,status:'NOT_RUN'});continue;}
  try{assert.equal(await runCase(profileById(item.profile),item.id),true,'explicit PASS required');rows.push({...item,status:'PASS'});}
  catch{stopped=true;rows.push({...item,status:'FAIL'});}
 }
 const count=status=>rows.filter(r=>r.status===status).length;
 return {mode,planned:rows.length,passed:count('PASS'),failed:count('FAIL'),notRun:count('NOT_RUN'),results:rows,
  actualBrowserRuns:mode==='mock'?0:null,browserCaseAttemptsReported:mode==='browser-candidate'?count('PASS')+count('FAIL'):0,
  visualAcceptance:false,release:'HOLD'};
}
function finiteRect(r){
 assert(r&&['left','right','top','bottom','width','height'].every(k=>Number.isFinite(r[k]))&&r.width>0&&r.height>0&&Math.abs(r.right-r.left-r.width)<=1&&Math.abs(r.bottom-r.top-r.height)<=1,'invalid geometry');
}
function withinViewport(r,w,h){
 finiteRect(r);
 return r.left>=-1&&r.right<=w+1&&r.top>=-1&&r.bottom<=h+1;
}
// Pure geometry reducer; unit tests use fictional measurements, never a browser.
function validateShell(m,p,view='start'){
 const e=expected(p);
 assert.equal(m.innerWidth,p.width,'viewport width');
 assert.equal(m.innerHeight,p.height,'viewport height');
 assert(Number.isFinite(m.clientWidth)&&m.clientWidth>0&&m.clientWidth<=m.innerWidth,'client width');
 assert(Number.isFinite(m.rootPx)&&Math.abs(m.rootPx-e.rootPx)<=.5,'root font size');
 assert.equal(m.sidebar,e.sidebar,'64rem breakpoint');
 assert.equal(m.split,e.split,'72rem breakpoint');
 assert(Number.isFinite(m.overflow)&&m.overflow>=0&&m.overflow<=1,'horizontal overflow');
 assert.deepEqual(m.nav.map(n=>n.id),views,'four navigation targets in order');
 assert.deepEqual(m.nav.filter(n=>n.current).map(n=>n.id),[view],'one current destination');
 assert.deepEqual(m.visibleViews,[view],'one visible destination');
 finiteRect(m.header);finiteRect(m.main);finiteRect(m.navBox);
 assert(m.nav.every(n=>withinViewport(n.rect,m.clientWidth,m.innerHeight)&&n.rect.width>=43.9&&n.rect.height>=43.9&&n.hit===true),'navigation target hidden, undersized, or covered');
 if(e.sidebar){
  assert(m.navBox.right<=m.main.left+1,'desktop sidebar overlaps content');
 }else{
  assert(Math.abs(m.navBox.bottom-m.innerHeight)<=2,'mobile navigation not at viewport bottom');
  assert(m.nav.every(n=>Math.abs(n.rect.top-m.nav[0].rect.top)<=2),'mobile navigation is not one row');
 }
 if(view==='start'){
  for(const r of [m.photo,m.photoCard,m.credit,m.feedHead,m.feedList])finiteRect(r);
  assert(m.credit.top>=m.photo.bottom-1,'credit overlays photograph');
  assert(m.photo.height>=m.photo.width/2-2,'photo reserve shorter than proposed flexible 2:1');
  if(p.textScale===1)assert(Math.abs(m.photo.height-m.photo.width/2)<=2,'normal text photo reserve not 2:1');
  assert.equal(m.photoTextFits,true,'photo text clipped');
  if(e.split){
   assert(m.photoCard.right<=m.feedHead.left+1&&m.photoCard.right<=m.feedList.left+1,'desktop photo/feed overlap');
   assert(Math.abs(m.photoCard.top-m.feedHead.top)<=4,'desktop photo/feed not aligned');
  }else{
   assert(m.feedHead.top>=m.photoCard.bottom-1,'stacked photo/feed order');
  }
  assert(m.feedList.top>=m.feedHead.bottom-1,'feed heading overlaps list');
 }
 return true;
}
async function shell(page,p,view='start'){
 const m=await page.evaluate(()=>{
  const rect=e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};};
  const get=s=>document.querySelector(s);
  const visible=e=>e&&!e.closest('[hidden]')&&e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden';
  const hit=e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));};
  const photo=get('#photo-stage'),root=document.documentElement;
  return {innerWidth,innerHeight,clientWidth:root.clientWidth,rootPx:parseFloat(getComputedStyle(root).fontSize),
   sidebar:matchMedia('(min-width:64rem)').matches,split:matchMedia('(min-width:72rem)').matches,
   overflow:Math.max(root.scrollWidth,document.body.scrollWidth)-root.clientWidth,
   header:rect(get('header')),main:rect(get('main')),navBox:rect(get('nav.tabs')),
   nav:[...document.querySelectorAll('nav [data-go]')].map(e=>({id:e.dataset.go,current:e.getAttribute('aria-current')==='page',rect:rect(e),hit:hit(e)})),
   visibleViews:[...document.querySelectorAll('[data-view]')].filter(visible).map(e=>e.id),
   photo:rect(photo),photoCard:rect(get('.photo-card')),credit:rect(get('.photo-caption')),
   feedHead:rect(get('.feed-head')),feedList:rect(get('.start-event-list')),
   photoTextFits:photo.scrollHeight<=photo.clientHeight+1&&photo.scrollWidth<=photo.clientWidth+1};
 });
 return validateShell(m,p,view);
}
async function visible(page,selector,yes=true){assert.equal(await page.locator(selector).isVisible(),yes,selector);}
async function textHas(page,selector,re){assert.match(await page.locator(selector).innerText(),re);}
async function active(page,view){
 assert.equal(await page.locator('nav [aria-current=page]').count(),1);
 assert.equal(await page.locator('nav [aria-current=page]').getAttribute('data-go'),view);
 for(const id of views)await visible(page,'section#'+id,id===view);
}
async function focusVisible(page,selector,outline=false){
 const result=await page.locator(selector).evaluate(e=>{
  const r=e.getBoundingClientRect(),s=getComputedStyle(e),hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
  return {focused:document.activeElement===e,inside:r.top>=-1&&r.bottom<=innerHeight+1&&r.left>=-1&&r.right<=document.documentElement.clientWidth+1,hit:e.contains(hit),
   outline:s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>=2};
 });
 assert(result.focused&&result.inside&&result.hit,'focus target not visible and unobscured: '+selector);
 if(outline)assert(result.outline,'focus outline absent');
}
async function go(page,p,view){
 const b=page.locator('nav [data-go="'+view+'"]');await b.focus();await b.press('Enter');
 await active(page,view);await shell(page,p,view);await focusVisible(page,'#'+view+' h1');
}
async function caseOnPage(page,p,id,capture){
 await active(page,'start');
 if(id==='start-shell'){
  await shell(page,p);assert.equal(await page.locator('#tree rect').count(),22);
  await visible(page,'#photo-profile',false);await textHas(page,'#photo-note',/Ingen godkänd bild/);await capture('start');
 }else if(id==='four-view-keyboard'){
  for(const v of ['flow','watch','explore','start']){await go(page,p,v);if(v!=='start')await capture(v);}
 }else if(id==='map-watch-layer'){
  await go(page,p,'flow');await page.locator('#flow [data-open-area=c]').click();await active(page,'explore');
  await textHas(page,'#area-title',/Exempelområde C/);assert.equal(await page.locator('#map-c').getAttribute('aria-pressed'),'true');
  await focusVisible(page,'#area-title');await capture('map-selected');
  await page.locator('#add-watch').click();await visible(page,'#watch-overlay-c');
  await page.locator('#layer-done').uncheck();await visible(page,'#map-c',false);await visible(page,'#area-detail',false);await visible(page,'#watch-overlay-c');
  await go(page,p,'watch');await visible(page,'#watch-c');await capture('watch-populated');
  await page.locator('#watch-c [data-open-area=c]').click();assert.equal(await page.locator('#layer-done').isChecked(),true);
  await go(page,p,'watch');await page.locator('#watch-c [data-remove-area=c]').click();await visible(page,'#watch-empty');
  await focusVisible(page,'#watch h1');
 }else if(id==='scroll-focus-dialog'){
  await page.locator('#home').focus();await page.keyboard.press('Tab');await focusVisible(page,'#account',true);
  await page.keyboard.press('Enter');await visible(page,'#settings');
  const box=await page.locator('#settings').boundingBox();
  assert(box&&box.x>=-1&&box.y>=-1&&box.x+box.width<=p.width+1&&box.y+box.height<=p.height+1,'settings does not fit viewport');
  await capture('settings');await page.keyboard.press('Escape');await visible(page,'#settings',false);await focusVisible(page,'#account');
  await go(page,p,'flow');await page.locator('#flow [data-open-area=c]').focus();await focusVisible(page,'#flow [data-open-area=c]');
  await page.keyboard.press('Tab');await focusVisible(page,'nav [data-go=start]',true);
 }else throw Error('unknown case');
 return true;
}
function makeCaptureBuffer(){
 let total=0;const items=[];
 return {add(profile,id,name,png){
  assert(plan().some(c=>c.profile===profile&&c.id===id),'unplanned capture');
  assert(captureNames[id]?.includes(name),'capture name');
  assert(!items.some(x=>x.profile===profile&&x.id===id&&x.name===name),'duplicate capture');
  assert(items.length<MAX_CAPTURES&&Buffer.isBuffer(png)&&png.length>0&&png.length<=MAX_CAPTURE_BYTES,'capture ceiling');
  assert(total+png.length<=MAX_TOTAL_BYTES,'total capture ceiling');
  assert(png.length>=8&&png.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])),'PNG signature required');
  total+=png.length;items.push({profile,id,name,png});
 },items,bytes:()=>total};
}
// No launch entry point. The caller must independently verify a fresh isolated external runtime.
async function runWithApprovedBlankPage({page,context,bytes,evidence}){
 const html=verifyFixture(bytes);evidenceGate(evidence);
 assert(page&&context&&page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'fresh isolated context required');
 assert.equal(page.url(),'about:blank','blank page required');
 let networkAttempts=0,pageErrors=0;const captures=makeCaptureBuffer();
 const guard=async route=>{networkAttempts++;await route.abort('blockedbyclient');};
 const onError=()=>pageErrors++;
 await context.route('**/*',guard);page.on('pageerror',onError);
 try{
  page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  const result=await executeMatrix(async(p,id)=>{
   assert.equal(networkAttempts+pageErrors,0,'network or page error');
   await page.setViewportSize({width:p.width,height:p.height});
   await page.goto('about:blank',{waitUntil:'domcontentloaded',timeout:5000});
   await page.setContent(html,{waitUntil:'domcontentloaded',timeout:5000});
   if(p.textScale===2)await page.evaluate(()=>{document.documentElement.style.fontSize='200%';});
   const capture=async name=>captures.add(p.id,id,name,await page.screenshot({fullPage:false,animations:'disabled',timeout:5000}));
   await caseOnPage(page,p,id,capture);
   assert.equal(networkAttempts+pageErrors,0,'network or page error');
   return true;
  },'browser-candidate');
  // No persistence or upload; human review and external custody remain separate.
  return {...result,networkAttempts,pageErrors,captureBytes:captures.bytes(),screenshots:captures.items,requiresHumanVisualReview:true,
   automatedCandidatePass:result.passed===result.planned&&networkAttempts===0&&pageErrors===0&&captures.items.length===preflight(bytes).plannedCaptures};
 }finally{page.off('pageerror',onError);await context.unroute('**/*',guard);}
}
module.exports={FIXTURE,SHA256,BYTES,baseline,boundaries,ids,plan,expected,preflight,verifyFixture,evidenceGate,executeMatrix,validateShell,makeCaptureBuffer,runWithApprovedBlankPage};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: only --preflight is enabled; no browser launch.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(fs.readFileSync(path.join(__dirname,FIXTURE))),null,2));}catch{console.error('HOLD: fixture pin mismatch or unavailable.');process.exitCode=2;}}
}
