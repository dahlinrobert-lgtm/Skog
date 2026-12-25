import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import h from './fixtures/pm028-feed-acceptance.cjs';
const bytes=readFileSync(new URL('./fixtures/'+h.FIXTURE,import.meta.url));
const approved={fixtureSha256:h.SHA256,approvalReference:'SYNTHETIC-TEST-ONLY',disposableEnvironmentReviewed:true,browserProvenanceReviewed:true,externalNoEgressReviewed:true,processDeadlineReviewed:true,browserSandboxReviewed:true,ownerExecutionApproved:true};
const ids=['flowDate','previousFeedDay','nextFeedDay','previewClearDate'];
function fakePage(options={}){
 let viewport={width:360,height:800},listeners=new Map(),route,env,elements,active,loads=0,gotoCount=0,cleanup=0,tabCount=0,otherPage=false;
 const counters={route:0,unroute:0};
 function init(html){
  const handlers=new Map();
  class El{
   constructor(id,textContent=''){this.id=id;this.textContent=textContent;this.value='';this.disabled=false;this.clientWidth=100;this.scrollWidth=100;this.style={};this.parentElement=null;}
   addEventListener(event,fn){handlers.set(this.id+':'+event,fn);}
   dispatchEvent(event){handlers.get(this.id+':'+event.type)?.();}
   getBoundingClientRect(){return {left:16,right:options.clipped&&this.id==='flowDate'?viewport.width+10:116,width:100,height:44};}
  }
  elements=Object.fromEntries(['flow-title','flowDate','previousFeedDay','nextFeedDay','feedSelectedDay','feedSnapshotStatus','feedDayState','previewClearDate','label','strip','stateStrong','root','body','gradient'].map(id=>[id,new El(id)]));
  elements.feedSnapshotStatus.textContent='Inte ansluten';
  elements.strip.textContent=options.falseZero?'0 verifierade händelser':'Okänt – data saknas';
  elements.feedDayState.textContent='Flödet är inte anslutet ännu';
  elements.root.clientWidth=viewport.width;elements.root.scrollWidth=viewport.width+(options.overflow?10:0);
  elements.body.scrollWidth=viewport.width;elements.label.parentElement=elements.gradient;
  active=elements.body;
  const selectors={'label[for="flowDate"]':elements.label,'.snapshot-strip':elements.strip,'#feedDayState strong':elements.stateStrong};
  const document={documentElement:elements.root,body:elements.body,get activeElement(){return active;},getElementById:id=>elements[id],querySelector:s=>selectors[s]??elements[s.slice(1)]};
  function style(e){return {display:'block',visibility:'visible',opacity:'1',outlineStyle:options.noOutline?'none':'solid',outlineWidth:'2px',color:options.lowContrast?'rgb(180, 180, 180)':'rgb(0, 0, 0)',backgroundColor:e===elements.label?'rgba(0, 0, 0, 0)':'rgb(255, 255, 255)',backgroundImage:e===elements.gradient?'linear-gradient(...)':'none',fontSize:e===elements.root&&e.style.fontSize==='200%'?(options.noTextScale?'16px':'32px'):'16px'};}
  env={document,innerWidth:viewport.width,getComputedStyle:style,Date,Event:class{constructor(type){this.type=type;}}};
  runInNewContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],env,{timeout:1000});
 }
 let page,context;
 context={pages:()=>otherPage?[page,{}]:[page],async route(pattern,fn){assert.equal(pattern,'**/*');route=fn;counters.route++;},async unroute(pattern,fn){assert.equal(fn,route);counters.unroute++;route=null;}};
 page={
  context:()=>context,url:()=>options.badUrl?'https://example.invalid/':'about:blank',
  on(event,fn){listeners.set(event,fn);},off(event,fn){assert.equal(listeners.get(event),fn);listeners.delete(event);cleanup++;},
  setDefaultTimeout(n){assert.equal(n,2500);},setDefaultNavigationTimeout(n){assert.equal(n,5000);},
  async setViewportSize(v){viewport=v;},
  async goto(url,config){assert.equal(url,'about:blank');assert.equal(config.timeout,5000);gotoCount++;},
  async setContent(html){assert.equal(html,bytes.toString('utf8'));loads++;init(html);
   if(options.request&&loads===1){listeners.get('request')();await route({async abort(reason){assert.equal(reason,'blockedbyclient');}});}
   if(options.consoleError&&loads===1)listeners.get('console')({type:()=> 'error'});
   if(options.popup&&loads===1)otherPage=true;
  },
  async evaluate(fn){return runInNewContext('('+fn.toString()+')()',env,{timeout:1000});},
  locator(s){
   const el=()=>env.document.querySelector(s);
   return {async fill(value){const e=el();active=e;e.value=value;e.dispatchEvent({type:'change'});},async click(){const e=el();active=e;e.dispatchEvent({type:'click'});},async focus(){active=el();},async inputValue(){return el().value;},async innerText(){return el().textContent;},async scrollIntoViewIfNeeded(){assert(el());},async isVisible(){return true;}};
  },
  keyboard:{async press(key){
   const i=ids.indexOf(active.id);
   if(key==='Tab'||key==='Shift+Tab'){
    tabCount++;if(options.trap)return;
    const j=i+(key==='Tab'?1:-1);active=elements[ids[j]]??elements.body;
   }else if(key==='Enter'||key==='Space'){if(!options.noActivation)active.dispatchEvent({type:'click'});}
   else throw Error('unexpected key');
  }}
 };
 return {page,context,counters,stats:()=>({loads,gotoCount,cleanup,tabCount,listeners:listeners.size})};
}
async function run(options={}){const f=fakePage(options);const r=await h.runWithApprovedBlankPage({...f,bytes,evidence:approved});return {f,r};}
const status=(r,id)=>r.results.filter(x=>x.id===id).map(x=>x.status);
test('PM-028 collector pins fixture, fixes scope and leaves all ten acceptance cases unexecuted',()=>{
 const p=h.preflight(bytes);assert.equal(p.cases.length,11);assert.equal(new Set(p.cases.map(x=>x.profile+'/'+x.id)).size,11);
 assert.equal(p.cases.filter(x=>x.profile==='text-stress-390').length,1);assert.equal(p.actualBrowserRuns,0);
 assert.equal(p.acceptance.length,10);assert(p.acceptance.every(x=>x.status==='NOT_RUN'));assert.equal(p.release,'HOLD');
 const bad=Buffer.from(bytes);bad[0]^=1;assert.throws(()=>h.verifyFixture(bad),/hash/);assert.throws(()=>h.verifyFixture(bytes.subarray(1)),/length/);
});
test('PM-028 collector refuses missing review gates without touching page',async()=>{
 for(const key of ['disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','browserSandboxReviewed','ownerExecutionApproved']){
  let touched=false;await assert.rejects(h.runWithApprovedBlankPage({bytes,evidence:{...approved,[key]:false},page:{context(){touched=true;throw Error();}}}),/missing/);assert.equal(touched,false);
 }
 await assert.rejects(h.runWithApprovedBlankPage({bytes,evidence:{...approved,approvalReference:''}}),/approval/);
 const f=fakePage({badUrl:true});await assert.rejects(h.runWithApprovedBlankPage({...f,bytes,evidence:approved}),/blank page/);assert.equal(f.counters.route,0);
});
test('PM-028 collector runs exact pinned date script in simulated page and returns HOLD',async()=>{
 const {f,r}=await run();
 assert.equal(r.results.length,11);assert.equal(r.results.filter(x=>x.status==='CHECK_PASS').length,9);
 assert.deepEqual(status(r,'solid-contrast'),['REVIEW','REVIEW']); // gradient is not falsely resolved
 assert.deepEqual(status(r,'layout'),['CHECK_PASS','CHECK_PASS','CHECK_PASS']);
 assert.equal(r.results.at(-1).measurement.textScale,2);
 assert.equal(r.actualBrowserRuns,null);assert.equal(r.visualAcceptance,false);assert.equal(r.release,'HOLD');
 assert(r.acceptance.every(x=>x.status==='NOT_RUN'));assert.deepEqual(r.network,{attemptedRequests:0,interceptedRequests:0,pageErrors:0,consoleErrors:0});
 assert.equal(f.stats().loads,11);assert.equal(f.stats().gotoCount,11);assert.equal(f.stats().cleanup,3);assert.equal(f.stats().listeners,0);assert.equal(f.counters.unroute,1);
});
test('PM-028 collector rejects overflow, clipped geometry and fake text stress',async()=>{
 for(const opt of [{overflow:true},{clipped:true}]){
  const {r}=await run(opt);assert.deepEqual(status(r,'layout'),['CHECK_FAIL','CHECK_FAIL','CHECK_FAIL']);
 }
 const {r}=await run({noTextScale:true});assert.deepEqual(status(r,'layout'),['CHECK_PASS','CHECK_PASS','CHECK_FAIL']);
});
test('PM-028 collector rejects false-zero state and failed native activation',async()=>{
 const {r}=await run({falseZero:true});assert.deepEqual(status(r,'leap-day'),['CHECK_FAIL','CHECK_FAIL']);assert.deepEqual(status(r,'year-clear'),['CHECK_FAIL','CHECK_FAIL']);
 const a=await run({noActivation:true});assert.deepEqual(status(a.r,'keyboard'),['CHECK_FAIL','CHECK_FAIL']);
});
test('PM-028 collector bounds trapped focus and preserves unresolved focus visibility',async()=>{
 const {f,r}=await run({trap:true});assert.deepEqual(status(r,'keyboard'),['CHECK_FAIL','CHECK_FAIL']);assert.equal(f.stats().tabCount,12);
 const a=await run({noOutline:true});assert.deepEqual(status(a.r,'keyboard'),['REVIEW','REVIEW']);
});
test('PM-028 collector contrast diagnostics reject unsupported colors and do not round into threshold',async()=>{
 assert.equal(h.contrastRatio('rgb(0, 0, 0)','rgb(255, 255, 255)'),21);
 assert.equal(h.contrastRatio('rgba(0, 0, 0, 0.5)','rgb(255, 255, 255)'),null);
 assert.equal(h.contrastRatio('rgb(300, 0, 0)','rgb(255, 255, 255)'),null);
 const {r}=await run({lowContrast:true});
 const rows=r.results.find(x=>x.id==='solid-contrast').measurement;
 assert(rows.some(x=>x.status==='BELOW_DIAGNOSTIC_THRESHOLD'));assert(rows.some(x=>x.status==='UNRESOLVED'));
 assert.equal(r.acceptance.find(x=>x.id==='A03').status,'NOT_RUN');
 assert.throws(()=>h.summarizeContrast([]),/missing/);
});
test('PM-028 collector stops subsequent cases on request, console error, or extra page',async()=>{
 for(const opt of [{request:true},{consoleError:true},{popup:true}]){
  const {f,r}=await run(opt);assert.equal(r.results[0].status,'CHECK_FAIL');assert(r.results.slice(1).every(x=>x.status==='NOT_RUN'));assert.equal(f.stats().loads,1);assert.equal(f.counters.unroute,1);
 }
 const {r}=await run({request:true});assert.equal(r.network.attemptedRequests,1);assert.equal(r.network.interceptedRequests,1);
});
test('PM-028 collector CLI supports preflight only; no launch mode',()=>{
 const script=fileURLToPath(new URL('./fixtures/pm028-feed-acceptance.cjs',import.meta.url));
 let p=spawnSync(process.execPath,[script,'--preflight'],{encoding:'utf8'});assert.equal(p.status,0);assert.equal(JSON.parse(p.stdout).actualBrowserRuns,0);
 p=spawnSync(process.execPath,[script,'--run'],{encoding:'utf8'});assert.equal(p.status,2);assert.match(p.stderr,/no browser launch/);
});
