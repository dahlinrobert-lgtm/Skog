'use strict';
// Separate PM-035 component/font acceptance adapter. No browser launch or font acquisition.
// Only use an independently approved fresh blank page, with externally enforced isolation.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const pins=Object.freeze({
 css:Object.freeze(['pm035-design-system.css',6139,'a8d184f3feb83a28770e4a6136b17577dd914691b40afe559bc02831611086ee']),
 html:Object.freeze(['pm035-design-system.html',11731,'dcd62e7b47eb2ad3c8d4526fcf9ebbb8589a1d38eb41eb75ea4c81bec75fe3f3']),
 fontPreflight:Object.freeze(['pm035-font-local-preflight.py',6901,'74b7dd68e036275f73a6d683ab3a6492a76f63b67a0a334a9c6d02cbc26fe023']),
 oldAdapter:Object.freeze(['pm035-browser-acceptance.cjs',10768,'d6ecea4429e41a9ce43db0650d492aa4db975f1048d1211bfcb67a2cc14e3e7d']),
 jointPlan:Object.freeze(['../../../tests/fixtures/sentinel-laser-pm035-joint-review.cjs',8746,'92c269ce60a2f1acae9ee39e80a53de93286f757804e7ad3acb2862cdb481c13'])
});
const fontPins=Object.freeze({
 font:Object.freeze(['SourceSans3[wght].ttf',646340,'042fe2cc0b933e328410d7acbd0aa6a1873dca5aef81875f4bc214b08825c7b9']),
 license:Object.freeze(['OFL.txt',4579,'09746787287a289323b0ec3cff4d1a4a801331b82b7207c1e186f5d26619a392'])
});
const profiles=Object.freeze([
 {id:'mobile-320',width:320,height:640,textScale:1},
 {id:'mobile-390',width:390,height:844,textScale:1},
 {id:'tablet-768',width:768,height:1024,textScale:1},
 {id:'desktop-1440',width:1440,height:900,textScale:1},
 {id:'text-stress-390',width:390,height:844,textScale:2}
].map(Object.freeze));
const modes=Object.freeze(['forced-system-fallback','verified-private-font']);
const targets=Object.freeze(['#start-heading','#flode-heading','#bevakning-heading','#utforska-heading','#search-example','.nav']);
const checkNames=Object.freeze(['viewport-and-controls','font-family-and-weight','local-keyboard-navigation','legend-and-swedish-input']);
const plan=()=>profiles.flatMap(p=>modes.map(mode=>({profile:p.id,mode,width:p.width,height:p.height,textScale:p.textScale,checks:[...checkNames]})));
function verify(bytes,pin){
 assert(Buffer.isBuffer(bytes),'source bytes required');
 assert.equal(bytes.length,pin[1],'length: '+pin[0]);
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),pin[2],'hash: '+pin[0]);
 return bytes;
}
function exactSources(read){
 return Object.fromEntries(Object.entries(pins).map(([k,p])=>[k,verify(read(k),p)]));
}
function localRead(key){
 const p=pins[key];assert(p,'unknown source');
 const filename=path.resolve(__dirname,p[0]),info=fs.lstatSync(filename);
 assert(info.isFile()&&!info.isSymbolicLink()&&info.size===p[1],'exact-size regular source');
 return fs.readFileSync(filename);
}
function report(sources){
 const checked=exactSources(k=>sources[k]);
 const html=checked.html.toString('utf8');
 assert.equal(html.split('<style>\n')[1].split('</style>')[0],checked.css.toString('utf8'),'CSS mirror');
 return {workId:'PM-035-V1-VISUAL-PROTOTYPE',authority:'source-only-plan',
  oldMatrix:{planned:25,actualBrowserRuns:0,unchanged:true},
  componentMatrix:{planned:plan(),plannedPairs:profiles.length,actualBrowserRuns:0},
  sourcePins:pins,fontPins,privateFontBytesChecked:false,visualAcceptance:false,
  fontDistributionApproved:false,release:'HOLD'};
}
function evidenceGate(e){
 assert(e&&typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0,'explicit external approval reference required');
 assert.equal(e.fixtureSha256,pins.html[2]);assert.equal(e.fontSha256,fontPins.font[2]);assert.equal(e.licenseSha256,fontPins.license[2]);
 for(const flag of ['disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','ownerExecutionApproved','privateFontUseApproved','privateFontPreflightReviewed'])
  assert.equal(e[flag],true,'missing externally reviewed '+flag);
}
function checkMetrics(value){
 assert(value&&Number.isFinite(value.fontLoadMs)&&value.fontLoadMs>=0,'font decode timing required');
 assert.deepEqual(Object.keys(value.rects),targets);
 for(const rect of Object.values(value.rects)){
  assert.deepEqual(Object.keys(rect),['x','y','width','height']);
  assert(Object.values(rect).every(Number.isFinite)&&rect.width>0&&rect.height>0,'invalid geometry');
 }
 return value;
}
function paired(rows){
 return profiles.map(p=>{
  const fallback=rows.find(r=>r.profile===p.id&&r.mode===modes[0]&&r.status==='PASS');
  const font=rows.find(r=>r.profile===p.id&&r.mode===modes[1]&&r.status==='PASS');
  if(!fallback||!font)return {profile:p.id,status:'INCOMPLETE'};
  const a=fallback.metrics.rects,b=font.metrics.rects;
  return {profile:p.id,status:'COMPARISON_ONLY',fontDecodeMs:font.metrics.fontLoadMs,
   geometryDeltas:targets.map(target=>({target,delta:Object.fromEntries(Object.keys(a[target]).map(k=>[k,b[target][k]-a[target][k]]))}))};
 });
}
async function observeMatrix(observe,mode){
 assert.equal(typeof observe,'function');assert(['mock','browser-candidate'].includes(mode));
 const rows=[];
 for(const item of plan()){
  try {const metrics=checkMetrics(await observe(item));rows.push({...item,status:'PASS',metrics});}
  catch {rows.push({...item,status:'FAIL'});}
 }
 return {mode,planned:plan().length,passed:rows.filter(r=>r.status==='PASS').length,rows,comparisons:paired(rows),
  actualBrowserRuns:mode==='mock'?0:null,browserCandidateRows:mode==='browser-candidate'?rows.length:0,
  visualAcceptance:false,fontDistributionApproved:false,release:'HOLD'};
}
async function layout(page){
 const m=await page.evaluate(()=>{
  const root=document.documentElement;
  const controls=[...document.querySelectorAll('nav a,.primary,.secondary,input,summary')];
  return {overflow:Math.max(root.scrollWidth,document.body.scrollWidth)-root.clientWidth,
   nav:document.querySelectorAll('nav a').length,short:controls.filter(e=>{
    const r=e.getBoundingClientRect();return Math.min(r.width,r.height)<43.9;
   }).length,controls:controls.length};
 });
 assert(m.overflow<=1,'horizontal overflow');assert.equal(m.nav,4);assert(m.controls>=9);assert.equal(m.short,0,'short control');
}
async function fontMode(page,item,font){
 const alias='PM035PrivateSourceSans3';
 const encoded=item.mode===modes[1]?font.toString('base64'):null;
 const result=await page.evaluate(async({alias,encoded,scale})=>{
  document.documentElement.style.fontSize=scale===2?'200%':'100%';
  document.documentElement.style.setProperty('--skog-font','system-ui,sans-serif');
  let loadMs=0,loaded=false;
  if(encoded!==null){
   const raw=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
   const start=performance.now();
   const face=new FontFace(alias,raw.buffer,{weight:'200 900',style:'normal'});
   await face.load();document.fonts.add(face);
   loadMs=performance.now()-start;
   loaded=face.status==='loaded'&&document.fonts.has(face);
   document.documentElement.style.setProperty('--skog-font','"'+alias+'",system-ui,sans-serif');
  }
  await document.fonts.ready;
  await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
  const body=getComputedStyle(document.body),heading=getComputedStyle(document.querySelector('h1'));
  return {loadMs,loaded,family:body.fontFamily,headingFamily:heading.fontFamily,weight:body.fontWeight,headingWeight:heading.fontWeight};
 },{alias,encoded,scale:item.textScale});
 assert.equal(result.weight,'400');assert.equal(result.headingWeight,'500');
 assert.equal(result.loaded,item.mode===modes[1]);
 for(const family of [result.family,result.headingFamily]){
  if(item.mode===modes[1])assert(family.includes(alias),'private alias not selected');
  else {assert(family.includes('system-ui'),'fallback not forced');assert(!family.includes('Source Sans'),'unexpected named font');}
 }
 return result.loadMs;
}
async function measure(page,fontLoadMs){
 const rects=await page.evaluate(selectors=>Object.fromEntries(selectors.map(s=>{
  const element=document.querySelector(s),r=element.getBoundingClientRect();return [s,{x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height}];
 })),targets);
 return checkMetrics({fontLoadMs,rects});
}
async function keyboardAndLegend(page){
 await page.keyboard.press('Tab');
 assert.equal(await page.evaluate(()=>document.activeElement?.getAttribute('href')),'#start');
 const focus=await page.locator('nav a').first().evaluate(e=>({style:getComputedStyle(e).outlineStyle,width:parseFloat(getComputedStyle(e).outlineWidth)}));
 assert(focus.style!=='none'&&focus.width>=2,'keyboard outline');
 for(const href of ['#start','#flode','#bevakning','#utforska']){
  const a=page.locator('nav a[href="'+href+'"]');await a.focus();await a.press('Enter');
  assert.equal(await page.evaluate(()=>location.hash),href,'fragment navigation');
 }
 const input=page.locator('#search-example');await input.fill('ÅÄÖ åäö');assert.equal(await input.inputValue(),'ÅÄÖ åäö');
 const summary=page.locator('details summary');await summary.focus();await summary.press('Enter');
 assert.equal(await page.locator('details').evaluate(e=>e.open),false);
 await summary.press('Enter');assert.equal(await page.locator('details').evaluate(e=>e.open),true);
 const entries=await page.locator('.legend li').allTextContents();
 assert.deepEqual(entries.map(s=>s.trim()),['Anmälan – utförande ej verifierat','Osäker observation','Utförd enligt fiktiv uppgift','Fiktiv områdesgräns','Provbevakning']);
 const styles=await page.locator('.legend .symbol').evaluateAll(es=>es.map(e=>getComputedStyle(e).borderTopStyle));
 assert.deepEqual(styles,['dashed','dotted','solid','dashed','double']);
 await layout(page);
}
async function runWithApprovedBlankPage({page,context,sources,font,license,evidence}){
 report(sources);evidenceGate(evidence);font=Buffer.from(verify(font,fontPins.font));verify(license,fontPins.license);
 assert(page&&context&&page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'fresh isolated context required');
 assert.equal(page.url(),'about:blank','blank page required');
 const html=sources.html.toString('utf8'),attempts=[],errors=[],screenshots=[];
 const guard=async route=>{attempts.push('request');await route.abort('blockedbyclient');};
 const onError=()=>errors.push('pageerror');
 await context.route('**/*',guard);page.on('pageerror',onError);
 try{
  page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  const result=await observeMatrix(async item=>{
   assert.equal(attempts.length+errors.length,0,'earlier egress or page error, remaining cases withheld');
   assert.equal(context.pages().length,1,'unexpected page, remaining cases withheld');
   await page.setViewportSize({width:item.width,height:item.height});
   await page.goto('about:blank',{waitUntil:'domcontentloaded',timeout:5000});
   await page.setContent(html,{waitUntil:'domcontentloaded',timeout:5000});
   const fontLoadMs=await fontMode(page,item,font);
   await layout(page);
   const metrics=await measure(page,fontLoadMs);
   const capture=async name=>{
    assert(screenshots.length<20,'capture ceiling');
    const png=await page.screenshot({fullPage:false,animations:'disabled',timeout:5000});
    assert(Buffer.isBuffer(png)&&png.length<=2*1024*1024,'capture size ceiling');
    screenshots.push({profile:item.profile,mode:item.mode,name,png});
   };
   await capture('start');await keyboardAndLegend(page);await capture('legend');
   assert.equal(attempts.length+errors.length,0,'egress or page error');
   assert.equal(context.pages().length,1,'unexpected page');
   return metrics;
  },'browser-candidate');
  // Private evidence remains in memory. Geometry comparisons are not CLS or network timings.
  return {...result,networkAttempts:attempts.length,pageErrors:errors.length,screenshots,requiresHumanVisualReview:true};
 }finally{page.off('pageerror',onError);await context.unroute('**/*',guard);}
}
module.exports={pins,fontPins,profiles,modes,targets,plan,exactSources,localRead,report,evidenceGate,observeMatrix,runWithApprovedBlankPage};
if(require.main===module){
 try{
  assert(process.argv.length===3&&process.argv[2]==='--preflight','closed source-only CLI');
  console.log(JSON.stringify(report(exactSources(localRead)),null,2));
 }catch{console.error('HOLD: source-only plan rejected; no browser launch.');process.exitCode=2;}
}
