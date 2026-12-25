'use strict';
// Inert PM-028-D collector. No runtime acquisition, launch, install, dispatch or upload.
// A supplied page is NOT an attestation of isolation/provenance or human acceptance.
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const path=require('node:path');
const FIXTURE='pm028-feed-mobile-preview.html';
const SHA256='8d7eec2a96c9ddb4cdcfcfe322be72b17e5edf45749f6a9cf3d2a61e618b4552';
const BYTES=10769;
const profiles=Object.freeze([
 Object.freeze({id:'mobile-360',width:360,height:800,textScale:1}),
 Object.freeze({id:'mobile-390',width:390,height:844,textScale:1}),
 Object.freeze({id:'text-stress-390',width:390,height:844,textScale:2})
]);
const normalCases=Object.freeze(['layout','leap-day','year-clear','keyboard','solid-contrast']);
const plan=()=>profiles.flatMap(p=>(p.textScale===2?['layout']:normalCases).map(id=>({profile:p.id,id})));
const acceptanceIds=Object.freeze(['M01','M02','M03','M04','R01','R02','A01','A02','A03','N01']);
const ids=Object.freeze(['flowDate','previousFeedDay','nextFeedDay','previewClearDate']);
function verifyFixture(bytes){
 assert(Buffer.isBuffer(bytes),'fixture bytes required');
 assert.equal(bytes.length,BYTES,'fixture length');
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),SHA256,'fixture hash');
 return bytes.toString('utf8');
}
function pendingAcceptance(){return acceptanceIds.map(id=>({id,status:'NOT_RUN'}));}
function preflight(bytes){
 verifyFixture(bytes);
 return {fixture:FIXTURE,sha256:SHA256,bytes:BYTES,profiles:profiles.map(p=>({...p})),cases:plan(),actualBrowserRuns:0,acceptance:pendingAcceptance(),release:'HOLD'};
}
function validateEvidence(e){
 assert(e&&e.fixtureSha256===SHA256&&typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0&&e.approvalReference.length<=160,'approval reference and fixture pin required');
 for(const k of ['disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','browserSandboxReviewed','ownerExecutionApproved'])
  assert.equal(e[k],true,'missing externally reviewed '+k);
}
// Browser functions are serialization-safe, operate only on the pinned fixture.
function layoutMeasurement(){
 const root=document.documentElement;
 const names=['flow-title','flowDate','previousFeedDay','nextFeedDay','feedSelectedDay','feedSnapshotStatus','feedDayState','previewClearDate'];
 const elements=names.map(id=>{
  const e=document.getElementById(id);
  if(!e)return {id,present:false};
  const r=e.getBoundingClientRect(),s=getComputedStyle(e);
  return {id,present:true,visible:s.display!=='none'&&s.visibility==='visible'&&Number(s.opacity)>0&&r.width>0&&r.height>0,
   left:r.left,right:r.right,width:r.width,height:r.height,clipped:e.scrollWidth>e.clientWidth+1};
 });
 return {viewport:root.clientWidth,innerWidth:innerWidth,overflow:Math.max(root.scrollWidth,document.body.scrollWidth)-root.clientWidth,elements};
}
function applyTextStress(){
 const root=document.documentElement,before=parseFloat(getComputedStyle(root).fontSize);
 root.style.fontSize='200%';
 return {before,after:parseFloat(getComputedStyle(root).fontSize)};
}
function activeFocus(){
 const e=document.activeElement,s=getComputedStyle(e);
 return {id:e.id,outlineStyle:s.outlineStyle,outlineWidth:parseFloat(s.outlineWidth)};
}
function contrastMeasurement(){
 const selectors=['label[for="flowDate"]','#previousFeedDay','#nextFeedDay','#feedSnapshotStatus','#feedSelectedDay','#feedDayState strong'];
 return selectors.map(selector=>{
  const e=document.querySelector(selector);
  if(!e)return {selector,foreground:null,background:null,reason:'missing'};
  const foreground=getComputedStyle(e).color;
  for(let n=e;n;n=n.parentElement){
   const s=getComputedStyle(n);
   if(s.backgroundImage!=='none')return {selector,foreground,background:null,reason:'background_image'};
   const color=s.backgroundColor;
   if(color==='transparent'||color==='rgba(0, 0, 0, 0)')continue;
   return {selector,foreground,background:color,reason:'solid_candidate'};
  }
  return {selector,foreground,background:null,reason:'unresolved'};
 });
}
function validateLayout(m,p){
 assert(m&&m.viewport===p.width&&m.innerWidth===p.width,'viewport mismatch');
 assert(Number.isFinite(m.overflow)&&m.overflow>=0&&m.overflow<=1,'horizontal overflow');
 const expected=['flow-title','flowDate','previousFeedDay','nextFeedDay','feedSelectedDay','feedSnapshotStatus','feedDayState','previewClearDate'];
 assert(Array.isArray(m.elements)&&m.elements.length===expected.length,'missing layout measurement');
 for(let i=0;i<expected.length;i++){
  const e=m.elements[i];
  assert(e&&e.id===expected[i]&&e.present===true&&e.visible===true&&e.clipped===false,'clipped/missing element');
  assert([e.left,e.right,e.width,e.height].every(Number.isFinite)&&e.left>=-1&&e.right<=p.width+1&&e.width>0&&e.height>0&&Math.abs(e.right-e.left-e.width)<=1,'element outside horizontal viewport');
 }
 return {viewport:m.viewport,overflow:m.overflow,checkedElements:expected.length};
}
function rgb(s){
 if(typeof s!=='string')return null;
 const m=s.match(/^rgb\(\s*(\d{1,3}),\s*(\d{1,3}),\s*(\d{1,3})\s*\)$/);
 if(!m)return null;
 const c=m.slice(1).map(Number);return c.every(n=>n>=0&&n<=255)?c:null;
}
function luminance(c){
 return c.map(n=>n/255).map(n=>n<=0.04045?n/12.92:((n+0.055)/1.055)**2.4).reduce((a,n,i)=>a+n*[0.2126,0.7152,0.0722][i],0);
}
function contrastRatio(a,b){
 const c=rgb(a),d=rgb(b);if(!c||!d)return null;
 const x=luminance(c),y=luminance(d);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05);
}
function summarizeContrast(rows){
 const expected=['label[for="flowDate"]','#previousFeedDay','#nextFeedDay','#feedSnapshotStatus','#feedSelectedDay','#feedDayState strong'];
 assert(Array.isArray(rows)&&rows.length===expected.length,'missing contrast measurements');
 return rows.map((r,i)=>{
  assert(r&&r.selector===expected[i]&&['missing','background_image','solid_candidate','unresolved'].includes(r.reason),'invalid contrast measurement');
  const ratio=r.reason==='solid_candidate'?contrastRatio(r.foreground,r.background):null;
  // 4.5 is a conservative diagnostic threshold here, not a WCAG attestation.
  return {selector:r.selector,foreground:rgb(r.foreground)?r.foreground:null,background:rgb(r.background)?r.background:null,ratio:ratio===null?null:Math.round(ratio*1000)/1000,status:ratio===null?'UNRESOLVED':ratio>=4.5?'ABOVE_DIAGNOSTIC_THRESHOLD':'BELOW_DIAGNOSTIC_THRESHOLD'};
 });
}
async function checkUnknown(page){
 assert.equal((await page.locator('#feedSnapshotStatus').innerText()).trim(),'Inte ansluten');
 assert.match(await page.locator('.snapshot-strip').innerText(),/Okänt – data saknas/);
 assert.match(await page.locator('#feedDayState').innerText(),/Flödet är inte anslutet ännu/);
}
async function checkDay(page,value){
 assert.equal(await page.locator('#flowDate').inputValue(),value);
 assert.equal((await page.locator('#feedSelectedDay').innerText()).trim(),'Snapshot för vald dag: '+value);
 await checkUnknown(page);
}
async function dateCase(page,id){
 const date=page.locator('#flowDate'),next=page.locator('#nextFeedDay'),prev=page.locator('#previousFeedDay');
 if(id==='leap-day'){
  await date.fill('2024-02-29');await checkDay(page,'2024-02-29');
  await next.click();await checkDay(page,'2024-03-01');
  await prev.click();await checkDay(page,'2024-02-29');
 }else{
  await date.fill('2026-12-31');await checkDay(page,'2026-12-31');
  await next.click();await checkDay(page,'2027-01-01');
  await prev.click();await checkDay(page,'2026-12-31');
  await page.locator('#previewClearDate').click();await checkDay(page,'2026-12-31');
 }
 return {dateAndUnknownChecks:true};
}
async function moveFocus(page,key,from,to){
 // Native date subfields may consume multiple Tab presses. Bound that sequence.
 for(let n=0;n<6;n++){
  await page.keyboard.press(key);
  const a=await page.evaluate(activeFocus);
  if(a.id===to)return a;
  assert.equal(a.id,from,'unexpected focus target');
 }
 throw Error('focus transition not reached');
}
async function keyboardCase(page){
 await page.locator('#flowDate').fill('2026-12-31');
 await page.locator('#flowDate').focus();
 assert.equal((await page.evaluate(activeFocus)).id,'flowDate');
 const seen=[];
 for(let i=1;i<ids.length;i++){
  const a=await moveFocus(page,'Tab',ids[i-1],ids[i]);
  seen.push({id:a.id,outlineCandidate:a.outlineStyle!=='none'&&Number.isFinite(a.outlineWidth)&&a.outlineWidth>0});
 }
 for(let i=ids.length-1;i>0;i--)await moveFocus(page,'Shift+Tab',ids[i],ids[i-1]);
 await moveFocus(page,'Tab','flowDate','previousFeedDay');
 await page.keyboard.press('Enter');await checkDay(page,'2026-12-30');
 await moveFocus(page,'Tab','previousFeedDay','nextFeedDay');
 await page.keyboard.press('Space');await checkDay(page,'2026-12-31');
 // Outline evidence is diagnostic; no visual focus or screen-reader verdict.
 return {tabOrder:ids.slice(),nativeActivation:true,focusCandidates:seen};
}
async function executeCase(page,p,id){
 if(id==='layout'){
  const result=validateLayout(await page.evaluate(layoutMeasurement),p);
  for(const name of ids){
   const loc=page.locator('#'+name);
   await loc.scrollIntoViewIfNeeded();
   assert.equal(await loc.isVisible(),true,'control not visible');
  }
  return {...result,textScale:p.textScale};
 }
 if(id==='leap-day'||id==='year-clear')return dateCase(page,id);
 if(id==='keyboard')return keyboardCase(page);
 if(id==='solid-contrast')return summarizeContrast(await page.evaluate(contrastMeasurement));
 throw Error('unknown case');
}
// Supplied evidence is caller-reviewed, NOT proof from this module. External
// process deadline/sandbox and actual execution approval are prerequisites.
// No runtime import, creation, browser launch or provider navigation.
async function runWithApprovedBlankPage({page,context,bytes,evidence}){
 const html=verifyFixture(bytes);validateEvidence(evidence);
 assert(page&&context&&page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'fresh isolated context required');
 assert.equal(page.url(),'about:blank','blank page required');
 let attemptedRequests=0,interceptedRequests=0,pageErrors=0,consoleErrors=0,halt=false;
 const routeGuard=async route=>{interceptedRequests++;await route.abort('blockedbyclient');};
 const requestGuard=()=>{attemptedRequests++;};
 const errorGuard=()=>{pageErrors++;};
 const consoleGuard=msg=>{if(msg.type()==='error')consoleErrors++;};
 const results=[];
 await context.route('**/*',routeGuard);
 try{
  page.on('request',requestGuard);page.on('pageerror',errorGuard);page.on('console',consoleGuard);
  page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  for(const p of profiles)for(const id of (p.textScale===2?['layout']:normalCases)){
   if(halt||attemptedRequests||interceptedRequests||pageErrors||consoleErrors){results.push({profile:p.id,id,status:'NOT_RUN',reason:'prior_boundary_deviation'});continue;}
   try{
    await page.setViewportSize({width:p.width,height:p.height});
    await page.goto('about:blank',{waitUntil:'domcontentloaded',timeout:5000});
    await page.setContent(html,{waitUntil:'domcontentloaded',timeout:5000});
    if(p.textScale===2){
     const m=await page.evaluate(applyTextStress);
     assert(m&&Number.isFinite(m.before)&&m.before>0&&Number.isFinite(m.after)&&Math.abs(m.after/m.before-2)<=0.01,'text stress not applied');
    }
    const measurement=await executeCase(page,p,id);
    if(page.url()!=='about:blank'||context.pages().length!==1||context.pages()[0]!==page){halt=true;throw Error('unexpected navigation or page');}
    assert(!(attemptedRequests||interceptedRequests||pageErrors||consoleErrors),'request/page deviation');
    const unresolved=id==='solid-contrast'&&measurement.some(r=>r.status!=='ABOVE_DIAGNOSTIC_THRESHOLD');
    const focusUnknown=id==='keyboard'&&measurement.focusCandidates.some(r=>!r.outlineCandidate);
    results.push({profile:p.id,id,status:unresolved||focusUnknown?'REVIEW':'CHECK_PASS',measurement});
   }catch{
    if(page.url()!=='about:blank'||context.pages().length!==1||context.pages()[0]!==page)halt=true;
    results.push({profile:p.id,id,status:'CHECK_FAIL',reason:'case_or_boundary_failed'});
   }
  }
  return {mode:'supplied-page-unattested',fixtureSha256:SHA256,results,actualBrowserRuns:null,acceptance:pendingAcceptance(),
   network:{attemptedRequests,interceptedRequests,pageErrors,consoleErrors},release:'HOLD',visualAcceptance:false,
   notes:['text stress is not browser zoom','page request interception is not OS egress isolation','contrast and focus diagnostics do not establish accessibility','owner mobile and screen reader cases remain unexecuted']};
 }finally{
  page.off('request',requestGuard);page.off('pageerror',errorGuard);page.off('console',consoleGuard);
  await context.unroute('**/*',routeGuard);
 }
}
module.exports={FIXTURE,SHA256,BYTES,profiles,plan,verifyFixture,preflight,validateEvidence,validateLayout,contrastRatio,summarizeContrast,runWithApprovedBlankPage};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: no browser launch entry point');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(fs.readFileSync(path.join(__dirname,FIXTURE))),null,2));}catch{console.error('HOLD: fixture pin mismatch or unavailable');process.exitCode=2;}}
}
