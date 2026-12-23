'use strict';
// Browser acceptance adapter only. Does not launch, install or acquire a browser.
// Caller must supply an independently approved, disposable, isolated blank page.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const FIXTURE='pm035-map-layers-rehearsal.html';
const SHA256='e2279910538b2200ad18938e989c9fe51b8aa9fd7830ba651975d5b0013d25ea';
const BYTES=36703;
const profiles=Object.freeze([
 Object.freeze({id:'mobile-320',width:320,height:640,textScale:1}),
 Object.freeze({id:'mobile-390',width:390,height:844,textScale:1}),
 Object.freeze({id:'tablet-768',width:768,height:1024,textScale:1}),
 Object.freeze({id:'desktop-1440',width:1440,height:900,textScale:1}),
 Object.freeze({id:'text-stress-390',width:390,height:844,textScale:2})
]);
const caseIds=Object.freeze(['start-layout','four-view-keyboard','map-watch-layer','photo-settings','focus-controls']);
const plan=()=>profiles.flatMap(profile=>caseIds.map(id=>({profile:profile.id,id})));
function verifyFixture(bytes){assert(Buffer.isBuffer(bytes),'fixture bytes required');assert.equal(bytes.length,BYTES,'fixture length');assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),SHA256,'fixture hash');return bytes.toString('utf8');}
function preflight(bytes){verifyFixture(bytes);return {fixture:FIXTURE,sha256:SHA256,bytes:BYTES,profiles:profiles.map(p=>({...p})),cases:plan(),actualBrowserRuns:0,visualAcceptance:false,release:'HOLD',reason:'browser execution requires independently approved isolated environment'};}
function validateEvidence(e){assert(e&&e.fixtureSha256===SHA256&&e.approvalReference&&typeof e.approvalReference==='string','approval reference and fixture pin required');for(const k of ['disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','ownerExecutionApproved'])assert.equal(e[k],true,'missing externally reviewed '+k);}
// The supplied evidence flags are a caller assertion, not a local audit or attestation.
async function executeMatrix(runCase,mode){
 assert.equal(typeof runCase,'function');assert(['mock','browser-candidate'].includes(mode));
 const results=[];
 for(const profile of profiles)for(const id of caseIds){
  try{const passed=await runCase(profile,id);assert.equal(passed,true,'case did not explicitly pass');results.push({profile:profile.id,id,status:'PASS'});}
  catch{results.push({profile:profile.id,id,status:'FAIL'});}
 }
 const passed=results.filter(r=>r.status==='PASS').length;
 return {mode,planned:plan().length,passed,failed:results.length-passed,results,actualBrowserRuns:mode==='mock'?0:null,browserCaseAttemptsReported:mode==='browser-candidate'?results.length:0,visualAcceptance:false,release:'HOLD'};
}
async function checkLayout(page){
 const m=await page.evaluate(()=>{
  const visible=e=>!!(e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).display!=='none'&&!e.closest('[hidden]'));
  const root=document.documentElement;
  const nav=[...document.querySelectorAll('nav [data-go]')].filter(visible);
  const reach=nav.map(e=>{const r=e.getBoundingClientRect();return r.left>=-1&&r.right<=root.clientWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1&&r.height>=43.9;});
  const controls=[...document.querySelectorAll('button,input:not([type=checkbox]),select,summary,.layer-control')].filter(visible).filter(e=>!e.disabled);
  const small=controls.filter(e=>Math.min(e.getBoundingClientRect().height,e.getBoundingClientRect().width)<43.9).length;
  return {horizontalOverflow:Math.max(root.scrollWidth,document.body.scrollWidth)-root.clientWidth,navCount:nav.length,navReachable:reach.every(Boolean),small};
 });
 assert(m.horizontalOverflow<=1,'horizontal overflow');assert.equal(m.navCount,4,'four nav items');assert(m.navReachable,'navigation outside viewport');assert.equal(m.small,0,'short control');
}
async function visible(page,selector,expected=true){assert.equal(await page.locator(selector).isVisible(),expected,selector);}
async function textHas(page,selector,re){assert.match(await page.locator(selector).innerText(),re);}
async function active(page,view){
 assert.equal(await page.locator('nav [aria-current=page]').count(),1);
 assert.equal(await page.locator('nav [aria-current=page]').getAttribute('data-go'),view);
 for(const id of ['start','flow','watch','explore'])await visible(page,'section#'+id,id===view);
}
async function keyboardGo(page,view){const locator=page.locator('nav [data-go="'+view+'"]');await locator.focus();await locator.press('Enter');await active(page,view);assert.equal(await page.evaluate(()=>document.activeElement?.textContent?.trim()),await page.locator('#'+view+' h1').innerText());await checkLayout(page);}
async function caseOnPage(page,id,capture){
 await active(page,'start');
 if(id==='start-layout'){
  await checkLayout(page);assert.equal(await page.locator('#tree rect').count(),22);
  await visible(page,'#photo-profile',false);await textHas(page,'#photo-note',/Ingen godkänd bild/);
 }else if(id==='four-view-keyboard'){
  for(const view of ['flow','watch','explore','start']){await keyboardGo(page,view);await capture('view-'+view);}
 }else if(id==='map-watch-layer'){
  await keyboardGo(page,'flow');await page.locator('#flow [data-open-area=c]').click();await active(page,'explore');
  await textHas(page,'#area-title',/Exempelområde C/);assert.equal(await page.locator('#map-c').getAttribute('aria-pressed'),'true');
  await checkLayout(page);await capture('map-selected');await page.locator('#add-watch').click();await visible(page,'#watch-overlay-c');
  await page.locator('#layer-done').uncheck();await visible(page,'#map-c',false);await visible(page,'#area-detail',false);await visible(page,'#watch-overlay-c');
  await keyboardGo(page,'watch');await visible(page,'#watch-c');await capture('watch-populated');await page.locator('#watch-c [data-open-area=c]').click();assert.equal(await page.locator('#layer-done').isChecked(),true);await visible(page,'#area-detail');await keyboardGo(page,'watch');
  await page.locator('#watch-c [data-remove-area=c]').click();await visible(page,'#watch-empty');await keyboardGo(page,'explore');
  await page.locator('#query').fill('okänd fastighet');await page.locator('#search button').click();await visible(page,'#area-detail',false);await textHas(page,'#result',/Inget exempel hittades/);
 }else if(id==='photo-settings'){
  await page.locator('#account').click();await visible(page,'#settings');await page.locator('#season').selectOption('winter');await page.locator('#photo-mode').selectOption('profile');
  const dialog=await page.locator('#settings').boundingBox();const viewport=page.viewportSize();assert(dialog&&dialog.x>=-1&&dialog.y>=-1&&dialog.x+dialog.width<=viewport.width+1&&dialog.y+dialog.height<=viewport.height+1,'settings does not fit viewport');await capture('settings');
  await page.locator('#settings form button').click();await visible(page,'#settings',false);await visible(page,'#photo-profile');await page.locator('#photo-profile').click();await visible(page,'#photo-dialog');await textHas(page,'#photo-dialog-text',/Ingen extern profil/);await capture('photo-dialog');await page.locator('#photo-dialog form button').click();await visible(page,'#photo-dialog',false);
 }else if(id==='focus-controls'){
  await page.locator('#home').focus();await page.keyboard.press('Tab');assert.equal(await page.evaluate(()=>document.activeElement.id),'account');
  const focus=await page.locator('#account').evaluate(e=>({style:getComputedStyle(e).outlineStyle,width:parseFloat(getComputedStyle(e).outlineWidth)}));assert(focus.style!=='none'&&focus.width>=2,'keyboard focus outline');
  await page.keyboard.press('Enter');await visible(page,'#settings');await page.keyboard.press('Escape');await visible(page,'#settings',false);assert.equal(await page.evaluate(()=>document.activeElement.id),'account');await checkLayout(page);
 }else throw Error('unknown case');
 return true;
}
// No browser launch entry point. Call only in the separately authorized external runner.
// Page/context route interception is defense-in-depth; it cannot prove OS level egress denial.
async function runWithApprovedBlankPage({page,context,bytes,evidence}){
 const html=verifyFixture(bytes);validateEvidence(evidence);
 assert(page&&context&&page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'fresh isolated context required');
 assert.equal(page.url(),'about:blank','blank page required');
 const attempts=[];const errors=[];const screenshots=[];
 const guard=async route=>{attempts.push('request');await route.abort('blockedbyclient');};
 const onError=()=>errors.push('pageerror');
 await context.route('**/*',guard);page.on('pageerror',onError);
 try{
  page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  const result=await executeMatrix(async(profile,id)=>{
   const a=attempts.length,e=errors.length;
   await page.setViewportSize({width:profile.width,height:profile.height});
   await page.goto('about:blank',{waitUntil:'domcontentloaded',timeout:5000}); // fresh document/lexical state; never external navigation
   await page.setContent(html,{waitUntil:'domcontentloaded',timeout:5000});
   if(profile.textScale===2)await page.evaluate(()=>{document.documentElement.style.fontSize='200%';});
   const capture=async name=>{assert(screenshots.length<40,'capture ceiling');const png=await page.screenshot({fullPage:false,animations:'disabled',timeout:5000});assert(Buffer.isBuffer(png)&&png.length<=2*1024*1024,'capture size ceiling');screenshots.push({profile:profile.id,id,name,png});};
   await caseOnPage(page,id,capture);
   assert.equal(attempts.length,a,'resource attempt');
   assert.equal(errors.length,e,'page error');
   assert.equal(attempts.length,a,'resource attempt after capture');assert.equal(errors.length,e,'page error after capture');
   return true;
  },'browser-candidate');
  // Evidence stays in memory; no upload, no local file written by this module.
  return {...result,networkAttempts:attempts.length,pageErrors:errors.length,screenshots,requiresHumanVisualReview:true};
 }finally{page.off('pageerror',onError);await context.unroute('**/*',guard);}
}
module.exports={FIXTURE,SHA256,BYTES,profiles,caseIds,plan,verifyFixture,preflight,validateEvidence,executeMatrix,runWithApprovedBlankPage};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: only --preflight is enabled; no browser launch.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(fs.readFileSync(path.join(__dirname,FIXTURE))),null,2));}catch{console.error('HOLD: fixture pin mismatch or unavailable.');process.exitCode=2;}}
}
