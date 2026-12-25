'use strict';
// Inert, test-only PM-021 collector. Supplied page is not proof of isolation.
// No runtime import, installation, launch, provider navigation, dispatch or upload.
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const {contrastRatio}=require('./pm028-feed-acceptance.cjs');
const FIXTURE='pm021-customer-view-preview.html';
const SHA256='d8f4c60aa5af948e59082330b0710148e5d318d47693d7e0f00862629ae11e9b';
const BYTES=20878;
const profiles=Object.freeze([{id:'mobile-360',width:360,height:800},{id:'mobile-390',width:390,height:844}].map(Object.freeze));
const caseIds=Object.freeze(['layout-sequence','keyboard','solid-contrast']);
const plan=()=>profiles.flatMap(p=>caseIds.map(id=>({profile:p.id,id})));
const acceptance=()=>Array.from({length:10},(_,i)=>({id:'C'+String(i+1).padStart(2,'0'),status:'NOT_RUN'}));
const gateKeys=['disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','browserSandboxReviewed','ownerExecutionApproved','blankContextRouteOwnershipReviewed','reportCustodyReviewed'];
function verifyFixture(bytes){
 assert(Buffer.isBuffer(bytes),'fixture bytes required');
 assert.equal(bytes.length,BYTES,'fixture length');
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),SHA256,'fixture hash');
 return bytes.toString('utf8');
}
function preflight(bytes){
 verifyFixture(bytes);
 return {fixture:FIXTURE,sha256:SHA256,bytes:BYTES,profiles:profiles.map(p=>({...p})),cases:plan(),actualBrowserRuns:0,acceptance:acceptance(),release:'HOLD'};
}
function validateEvidence(e){
 assert(e&&e.fixtureSha256===SHA256&&typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0&&e.approvalReference.length<=160,'fixture pin and approval reference required');
 for(const k of gateKeys)assert.equal(e[k],true,'missing externally reviewed '+k);
}
// These callbacks can be serialized into the supplied page; no outside closure.
function observe(){
 const el=id=>document.getElementById(id);
 const panes=['feed','map','history'].map(origin=>({origin,rows:Array.from(el(origin).querySelectorAll('button')).map(b=>({id:b.dataset.eventId,origin:b.dataset.origin,pressed:b.getAttribute('aria-pressed')}))}));
 return {area:el('area').value,day:el('day').value,status:el('status').textContent,detail:el('detail').textContent,panes};
}
function settled(expected){
 const status=document.getElementById('status')?.textContent;
 const detail=document.getElementById('detail')?.textContent;
 return status===expected&&typeof detail==='string'&&!detail.startsWith('Laddar');
}
function layoutMeasurement(){
 const root=document.documentElement;
 const nodes=[...['area','day','availability','status','feed','map','history','detail'].map(id=>[id,document.getElementById(id)]),
  ...['feed','map','history'].flatMap(id=>Array.from(document.getElementById(id).querySelectorAll('button')).map((b,i)=>[id+'-'+i,b]))];
 return {innerWidth,viewport:root.clientWidth,overflow:Math.max(root.scrollWidth,document.body.scrollWidth)-root.clientWidth,
  elements:nodes.map(([id,e])=>{if(!e)return {id,present:false};const r=e.getBoundingClientRect(),s=getComputedStyle(e);
   return {id,present:true,visible:s.display!=='none'&&s.visibility==='visible'&&Number(s.opacity)>0&&r.width>0&&r.height>0,
    left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height,clipped:e.scrollWidth>e.clientWidth+1};})};
}
function focusMeasurement(){
 const e=document.activeElement,s=getComputedStyle(e);
 return {id:e.id,origin:e.dataset.origin??null,eventId:e.dataset.eventId??null,outlineStyle:s.outlineStyle,outlineWidth:parseFloat(s.outlineWidth)};
}
function contrastMeasurement(){
 const selectors=['#area','#day','#availability','#status','#detail','#feed button[aria-pressed="true"]','#feed button[aria-pressed="false"]','#map button[aria-pressed="true"]','#history button[aria-pressed="true"]','.schematic'];
 return selectors.map(selector=>{
  const e=document.querySelector(selector);
  if(!e)return {selector,foreground:null,background:null,reason:'missing'};
  const foreground=getComputedStyle(e).color;
  // Do not guess through gradients, opacity, translucent layers, or absent solid background.
  for(let n=e;n;n=n.parentElement){const s=getComputedStyle(n);if(Number(s.opacity)!==1)return {selector,foreground,background:null,reason:'opacity'};}
  for(let n=e;n;n=n.parentElement){
   const s=getComputedStyle(n);if(s.backgroundImage!=='none')return {selector,foreground,background:null,reason:'background_image'};
   if(s.backgroundColor==='transparent'||s.backgroundColor==='rgba(0, 0, 0, 0)')continue;
   return {selector,foreground,background:s.backgroundColor,reason:'solid_candidate'};
  }
  return {selector,foreground,background:null,reason:'unresolved'};
 });
}
const READY=n=>'Syntetiskt urval: '+n+' händelser.';
const EMPTY='Syntetiskt urval: inga händelser.';
const UNKNOWN='Okänt – testdata otillgängliga.';
const NONE='Ingen händelse vald.';
const origins=['feed','map','history'];
async function state(page,area,day,count,status,selected=null){
 const h=await page.waitForFunction(settled,status,{timeout:2500});await h.dispose();
 const s=await page.evaluate(observe);
 assert.equal(s.area,area);assert.equal(s.day,day);assert.equal(s.status,status);
 assert.deepEqual(s.panes.map(p=>p.origin),origins);
 const ids=s.panes[0].rows.map(r=>r.id);
 assert.equal(ids.length,count);assert.equal(new Set(ids).size,count);
 assert(ids.every(id=>typeof id==='string'&&/^[a-f0-9]{64}$/.test(id)));
 for(const p of s.panes){
  assert.deepEqual(p.rows.map(r=>r.id),ids,'pane event parity');
  assert(p.rows.every(r=>r.origin===p.origin&&['true','false'].includes(r.pressed)));
  assert.deepEqual(p.rows.filter(r=>r.pressed==='true').map(r=>r.id),selected?[selected]:[],'selection parity');
 }
 if(selected===null)assert.equal(s.detail,NONE);
 else {assert(ids.includes(selected));assert(s.detail.endsWith('Test-ID '+selected.slice(0,12)));assert(s.detail.includes(day));assert(s.detail.includes(area==='area-a'?'Område A':'Område B'));}
 return ids;
}
function validateLayout(m,p,n){
 assert.equal(m.innerWidth,p.width);assert.equal(m.viewport,p.width);
 assert(Number.isFinite(m.overflow)&&m.overflow>=0&&m.overflow<=1,'horizontal overflow');
 const fixed=['area','day','availability','status','feed','map','history','detail'];
 const expected=[...fixed,...origins.flatMap(id=>Array.from({length:n},(_,i)=>id+'-'+i))];
 assert.deepEqual(m.elements.map(e=>e.id),expected,'layout membership');
 for(const e of m.elements){
  assert(e.present&&e.visible&&!e.clipped,'element missing or clipped');
  assert([e.left,e.right,e.top,e.bottom,e.width,e.height].every(Number.isFinite)&&e.left>=-1&&e.right<=p.width+1&&e.width>0&&e.height>0&&Math.abs(e.right-e.left-e.width)<=1&&Math.abs(e.bottom-e.top-e.height)<=1,'invalid geometry');
  if(['area','day','availability'].includes(e.id)||/^(feed|map|history)-\d+$/.test(e.id))assert(e.height>=43.9&&e.width>=43.9,'small control');
 }
 const topLevel=m.elements.filter(e=>fixed.includes(e.id));
 for(let i=0;i<topLevel.length;i++)for(let j=i+1;j<topLevel.length;j++){
  const a=topLevel[i],b=topLevel[j];
  assert(Math.min(a.right,b.right)-Math.max(a.left,b.left)<=1||Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)<=1,'overlapping measured elements');
 }
 return {viewport:m.viewport,overflow:m.overflow,checkedElements:m.elements.length};
}
async function layout(page,p,n){
 const result=validateLayout(await page.evaluate(layoutMeasurement),p,n);
 for(const selector of ['#area','#day','#availability',...origins.flatMap(o=>Array.from({length:n},(_,i)=>'#'+o+' button').map((s,i)=>[s,i]))]){
  const loc=Array.isArray(selector)?page.locator(selector[0]).nth(selector[1]):page.locator(selector);
  await loc.scrollIntoViewIfNeeded();assert.equal(await loc.isVisible(),true,'control not visible');
 }
 return result;
}
async function select(page,origin,index,id,area='area-a',day='2026-01-02',count=2){
 await page.locator('#'+origin+' button').nth(index).click();
 await state(page,area,day,count,READY(count),id);
}
async function sequence(page,p,boundary){
 let ids=await state(page,'area-a','2026-01-02',2,READY(2));
 const measurements=[await layout(page,p,2)];
 for(const [origin,index] of [['map',1],['feed',0],['history',1]]){
  boundary();await select(page,origin,index,ids[index]);
 }
 boundary();await page.locator('#day').selectOption('2026-01-01');await state(page,'area-a','2026-01-01',0,EMPTY);measurements.push(await layout(page,p,0));
 boundary();await page.locator('#day').selectOption('2026-01-03');await state(page,'area-a','2026-01-03',0,EMPTY);
 boundary();await page.locator('#area').selectOption('area-b');ids=await state(page,'area-b','2026-01-03',1,READY(1));measurements.push(await layout(page,p,1));
 await select(page,'history',0,ids[0],'area-b','2026-01-03',1);
 boundary();await page.locator('#availability').click();await state(page,'area-b','2026-01-03',0,UNKNOWN);measurements.push(await layout(page,p,0));
 boundary();await page.locator('#availability').click();await state(page,'area-b','2026-01-03',1,READY(1));measurements.push(await layout(page,p,1));
 return {scopeSelectionAndUnavailable:true,measurements};
}
async function keyboard(page,boundary){
 const ids=await state(page,'area-a','2026-01-02',2,READY(2)),seen=[];
 await page.locator('#area').focus();
 const target=(a,id,origin=null,eventId=null)=>a.id===id&&a.origin===origin&&a.eventId===eventId;
 assert(target(await page.evaluate(focusMeasurement),'area'));
 async function step(key,id,origin=null,eventId=null){
  boundary();await page.keyboard.press(key);
  const a=await page.evaluate(focusMeasurement);assert(target(a,id,origin,eventId),'unexpected keyboard focus');
  const outlineCandidate=a.outlineStyle!=='none'&&Number.isFinite(a.outlineWidth)&&a.outlineWidth>0;
  seen.push({target:origin?origin+'-event':id,outlineCandidate});
 }
 await step('Tab','day');await step('Tab','availability');await step('Tab','','feed',ids[0]);
 boundary();await page.keyboard.press('Enter');await state(page,'area-a','2026-01-02',2,READY(2),ids[0]);
 assert(target(await page.evaluate(focusMeasurement),'','feed',ids[0]),'focus after rerender');
 await step('Tab','','feed',ids[1]);await step('Tab','','map',ids[0]);await step('Tab','','map',ids[1]);
 boundary();await page.keyboard.press('Space');await state(page,'area-a','2026-01-02',2,READY(2),ids[1]);
 assert(target(await page.evaluate(focusMeasurement),'','map',ids[1]),'focus after native activation');
 await step('Shift+Tab','','map',ids[0]);await step('Shift+Tab','','feed',ids[1]);await step('Shift+Tab','','feed',ids[0]);await step('Shift+Tab','availability');
 return {nativeActivation:true,focusCandidates:seen};
}
async function contrast(page,boundary){
 const ids=await state(page,'area-a','2026-01-02',2,READY(2));boundary();await select(page,'feed',0,ids[0]);
 const rows=await page.evaluate(contrastMeasurement);
 const expected=['#area','#day','#availability','#status','#detail','#feed button[aria-pressed="true"]','#feed button[aria-pressed="false"]','#map button[aria-pressed="true"]','#history button[aria-pressed="true"]','.schematic'];
 assert.deepEqual(rows.map(r=>r.selector),expected);
 return rows.map(r=>{
  assert(['missing','opacity','background_image','solid_candidate','unresolved'].includes(r.reason));
  const ratio=r.reason==='solid_candidate'?contrastRatio(r.foreground,r.background):null;
  return {selector:r.selector,ratio:ratio===null?null:Math.round(ratio*1000)/1000,status:ratio===null?'UNRESOLVED':ratio>=4.5?'ABOVE_DIAGNOSTIC_THRESHOLD':'BELOW_DIAGNOSTIC_THRESHOLD'};
 });
}
// No authority is conferred by caller flags. External exclusive route ownership,
// actual sandbox/no-egress, deadline and process-tree cleanup are prerequisites.
async function runWithApprovedBlankPage({page,context,bytes,evidence}){
 const html=verifyFixture(bytes);validateEvidence(evidence);
 const sole=()=>page.context()===context&&context.pages().length===1&&context.pages()[0]===page&&page.frames().length===1&&page.url()==='about:blank';
 assert(page&&context&&sole(),'sole blank page required');
 let attemptedRequests=0,interceptedRequests=0,pageErrors=0,consoleErrors=0,unexpectedPages=0,unexpectedNavigations=0,halt=false;
 const boundary=()=>assert(sole()&&!(attemptedRequests||interceptedRequests||pageErrors||consoleErrors||unexpectedPages||unexpectedNavigations),'boundary deviation');
 const routeGuard=async route=>{interceptedRequests++;await route.abort('blockedbyclient');};
 const listeners=[[context,'request',()=>{attemptedRequests++;}],[context,'page',()=>{unexpectedPages++;}],
  [page,'pageerror',()=>{pageErrors++;}],[page,'console',m=>{if(m.type()==='error')consoleErrors++;}],
  [page,'framenavigated',f=>{if(f!==page.mainFrame()||f.url()!=='about:blank')unexpectedNavigations++;}]];
 const attached=[];let routed=false;
 const results=[];
 try{
  for(const [emitter,event,fn] of listeners){emitter.on(event,fn);attached.push([emitter,event,fn]);}
  await context.route('**/*',routeGuard);routed=true;
  page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  for(const p of profiles)for(const id of caseIds){
   if(halt){results.push({profile:p.id,id,status:'NOT_RUN',reason:'prior_failure_or_boundary_deviation'});continue;}
   try{
    boundary();await page.setViewportSize({width:p.width,height:p.height});boundary();
    await page.goto('about:blank',{waitUntil:'domcontentloaded',timeout:5000});boundary();
    await page.setContent(html,{waitUntil:'domcontentloaded',timeout:5000});boundary();
    const measurement=id==='layout-sequence'?await sequence(page,p,boundary):id==='keyboard'?await keyboard(page,boundary):await contrast(page,boundary);
    boundary();
    const review=id==='keyboard'?measurement.focusCandidates.some(x=>!x.outlineCandidate):id==='solid-contrast'&&measurement.some(x=>x.status!=='ABOVE_DIAGNOSTIC_THRESHOLD');
    results.push({profile:p.id,id,status:review?'REVIEW':'CHECK_PASS',measurement});
   }catch{halt=true;results.push({profile:p.id,id,status:'CHECK_FAIL',reason:'case_or_boundary_failed'});}
  }
  return {mode:'supplied-page-unattested',fixtureSha256:SHA256,results,actualBrowserRuns:null,acceptance:acceptance(),
   network:{attemptedRequests,interceptedRequests,pageErrors,consoleErrors,unexpectedPages,unexpectedNavigations},
   release:'HOLD',visualAcceptance:false,notes:['diagnostics only','no actual browser zoom/touch/screen reader or visual focus/contrast attestation','route interception is not OS egress isolation','external supervisor must dispose context and process tree']};
 }finally{
  // Fail closed on cleanup failure; external supervisor owns disposal.
  try{if(routed)await context.unroute('**/*',routeGuard);}
  finally{for(const [emitter,event,fn] of attached)emitter.off(event,fn);}
 }
}
module.exports={FIXTURE,SHA256,BYTES,profiles,plan,verifyFixture,preflight,validateEvidence,validateLayout,runWithApprovedBlankPage};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: no browser launch entry point');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(fs.readFileSync(path.join(__dirname,FIXTURE))),null,2));}catch{console.error('HOLD: fixture pin mismatch or unavailable');process.exitCode=2;}}
}
