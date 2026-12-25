import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createContext,runInContext} from 'node:vm';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import h from './fixtures/pm021-customer-view-acceptance.cjs';
const bytes=readFileSync(new URL('./fixtures/'+h.FIXTURE,import.meta.url));
const gates=['disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','browserSandboxReviewed','ownerExecutionApproved','blankContextRouteOwnershipReviewed','reportCustodyReviewed'];
const evidence={fixtureSha256:h.SHA256,approvalReference:'SYNTHETIC-ONLY',...Object.fromEntries(gates.map(k=>[k,true]))};
const fixed=['area','day','availability','status','feed','map','history','detail'];
const origins=['feed','map','history'];
function fakePage(opts={}){
 let viewport={width:360,height:800},doc,ctx,nodes,active,route,otherPage=false,url=opts.badUrl?'https://example.invalid':'about:blank';
 const stats={loads:0,gotos:0,routes:0,unroutes:0,aborts:0,keys:0};
 const listenersP=new Map(),listenersC=new Map();
 function init(html){
  class El{
   constructor(tag,id=''){this.tag=tag;this.id=id;this.dataset={};this.attrs={};this.handlers={};this.children=[];this.value='';this.textContent='';this.parentElement=null;this.clientWidth=100;this.scrollWidth=100;}
   append(...children){for(const c of children){c.parentElement=this;this.children.push(c);}}
   replaceChildren(...children){if(this.children.includes(active))active=nodes.body;this.children=[];this.append(...children);}
   setAttribute(k,v){this.attrs[k]=v;}
   getAttribute(k){return this.attrs[k]??null;}
   addEventListener(k,f){this.handlers[k]=f;}
   async fire(k){assert.equal(typeof this.handlers[k],'function');await this.handlers[k]();}
   focus(){active=this;}
   querySelectorAll(s){assert.equal(s,'button');return this.children.filter(c=>c.tag==='button');}
   getBoundingClientRect(){
    const idx=fixed.indexOf(this.id),dynamic=idx<0&&this.tag==='button';
    const parentIndex=dynamic?fixed.indexOf(this.dataset.origin):idx;
    const top=30+160*parentIndex+(dynamic?10+45*this.parentElement.children.indexOf(this):0);
    const left=16,right=opts.clipped&&this.id==='day'?viewport.width+10:116,height=dynamic?44:origins.includes(this.id)?145:44;
    return {left,right,top:opts.overlap&&this.id==='day'?30:top,bottom:(opts.overlap&&this.id==='day'?30:top)+height,width:right-left,height};
   }
  }
  nodes=Object.fromEntries([...fixed,'root','body'].map(k=>[k,new El(k==='area'||k==='day'?'select':k==='availability'?'button':'div',k)]));
  for(const id of fixed)nodes[id].parentElement=nodes.body;
  nodes.body.parentElement=nodes.root;
  nodes.root.clientWidth=viewport.width;nodes.root.scrollWidth=viewport.width+(opts.overflow?10:0);nodes.body.scrollWidth=viewport.width;
  active=nodes.body;
  function query(s){
   if(s==='.schematic')return nodes.map;
   const m=s.match(/^#(feed|map|history) button(?:\[aria-pressed="(true|false)"\])?$/);
   if(m)return nodes[m[1]].querySelectorAll('button').find(b=>!m[2]||b.getAttribute('aria-pressed')===m[2]);
   return nodes[s.slice(1)];
  }
  doc={getElementById:id=>nodes[id],querySelector:query,createElement:t=>new El(t),documentElement:nodes.root,body:nodes.body,get activeElement(){return active;}};
  const getComputedStyle=e=>({display:'block',visibility:'visible',opacity:'1',outlineStyle:opts.noOutline?'none':'solid',outlineWidth:'3px',
   color:opts.lowContrast?'rgb(180, 180, 180)':'rgb(0, 0, 0)',backgroundColor:e===nodes.map?'rgba(0, 0, 0, 0)':'rgb(255, 255, 255)',backgroundImage:e===nodes.map?'linear-gradient(...)':'none'});
  ctx=createContext({document:doc,innerWidth:viewport.width,getComputedStyle});
  runInContext('globalThis.structuredClone=v=>JSON.parse(JSON.stringify(v));',ctx);
  runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],ctx,{timeout:1000});
  return runInContext('ready',ctx);
 }
 const evalFn=(fn,arg)=>{ctx.argument=arg;return JSON.parse(JSON.stringify(runInContext('('+fn.toString()+')(argument)',ctx,{timeout:1000})));};
 let page,context,frame={url:()=>url};
 const emitter=map=>({on(e,f){assert(!map.has(e));map.set(e,f);},off(e,f){assert.equal(map.get(e),f);map.delete(e);}});
 context={...emitter(listenersC),pages:()=>otherPage?[page,{}]:[page],async route(pattern,fn){assert.equal(pattern,'**/*');stats.routes++;route=fn;},
  async unroute(pattern,fn){assert.equal(pattern,'**/*');assert.equal(fn,route);stats.unroutes++;route=null;}};
 page={...emitter(listenersP),context:()=>context,url:()=>url,frames:()=>opts.extraFrame?[frame,{}]:[frame],mainFrame:()=>frame,
  setDefaultTimeout(n){assert.equal(n,2500);},setDefaultNavigationTimeout(n){assert.equal(n,5000);},
  async setViewportSize(v){viewport=v;},async goto(u,config){assert.equal(u,'about:blank');assert.equal(config.timeout,5000);stats.gotos++;url=u;listenersP.get('framenavigated')(frame);},
  async setContent(html){assert.equal(html,bytes.toString('utf8'));stats.loads++;await init(html);
   if(stats.loads===1){
    if(opts.request){listenersC.get('request')();await route({async abort(reason){assert.equal(reason,'blockedbyclient');stats.aborts++;}});}
    if(opts.console)listenersP.get('console')({type:()=> 'error'});
    if(opts.pageerror)listenersP.get('pageerror')();
    if(opts.popup){otherPage=true;listenersC.get('page')();}
    if(opts.navigation){url='https://example.invalid';listenersP.get('framenavigated')(frame);}
    if(opts.badParity)nodes.history.children[0].dataset.eventId='wrong';
   }
  },
  async evaluate(fn){return evalFn(fn);},
  async waitForFunction(fn,value,config){assert.equal(config.timeout,2500);assert.equal(evalFn(fn,value),true,'not settled');return {async dispose(){}};},
  locator(s){
   const el=i=>{const m=s.match(/^#(feed|map|history) button$/);return m?nodes[m[1]].querySelectorAll('button')[i??0]:nodes[s.slice(1)];};
   const loc=i=>({nth:j=>loc(j),async click(){const e=el(i);e.focus();await e.fire('click');},
    async selectOption(v){const e=el(i);e.focus();e.value=v;await e.fire('change');},
    async focus(){el(i).focus();},async scrollIntoViewIfNeeded(){assert(el(i));},async isVisible(){return true;}});
   return loc();
  },
  keyboard:{async press(key){
   stats.keys++;const order=[nodes.area,nodes.day,nodes.availability,...origins.flatMap(o=>nodes[o].querySelectorAll('button'))];
   if(key==='Tab'||key==='Shift+Tab'){if(!opts.trap)active=order[order.indexOf(active)+(key==='Tab'?1:-1)]??nodes.body;}
   else if(key==='Enter'||key==='Space'){if(!(opts.noSpace&&key==='Space'))await active.fire('click');if(opts.loseFocus)active=nodes.body;}
   else throw Error('unexpected key');
  }}
 };
 return {page,context,stats,remaining:()=>listenersC.size+listenersP.size};
}
async function run(opts={}){const f=fakePage(opts);const r=await h.runWithApprovedBlankPage({...f,bytes,evidence});return {f,r};}
test('PM-021 collector pins exact preview and six cases, no acceptance authority',()=>{
 const p=h.preflight(bytes);assert.equal(p.cases.length,6);assert.equal(new Set(p.cases.map(x=>x.profile+'/'+x.id)).size,6);
 assert.equal(p.acceptance.length,10);assert(p.acceptance.every(x=>x.status==='NOT_RUN'));assert.equal(p.actualBrowserRuns,0);assert.equal(p.release,'HOLD');
 const bad=Buffer.from(bytes);bad[0]^=1;assert.throws(()=>h.verifyFixture(bad),/hash/);assert.throws(()=>h.verifyFixture(bytes.subarray(1)),/length/);
});
test('PM-021 collector refuses gates and nonblank/extra-frame page before route',async()=>{
 for(const key of gates){let touched=false;await assert.rejects(h.runWithApprovedBlankPage({bytes,evidence:{...evidence,[key]:false},page:{context(){touched=true;throw Error();}}}),/missing/);assert.equal(touched,false);}
 for(const opts of [{badUrl:true},{extraFrame:true}]){const f=fakePage(opts);await assert.rejects(h.runWithApprovedBlankPage({...f,bytes,evidence}),/blank page/);assert.equal(f.stats.routes,0);}
});
test('PM-021 exact embedded script simulated six diagnostics; all acceptance NOT_RUN',async()=>{
 const {f,r}=await run();assert.equal(r.results.length,6);assert.deepEqual(r.results.map(x=>x.status),['CHECK_PASS','CHECK_PASS','REVIEW','CHECK_PASS','CHECK_PASS','REVIEW']);
 assert.equal(r.results[0].measurement.measurements.length,5);assert.equal(r.results[1].measurement.nativeActivation,true);
 assert.equal(r.results[2].measurement.at(-1).status,'UNRESOLVED');
 assert.equal(r.actualBrowserRuns,null);assert.equal(r.release,'HOLD');assert.equal(r.visualAcceptance,false);assert(r.acceptance.every(x=>x.status==='NOT_RUN'));
 assert.equal(f.stats.loads,6);assert.equal(f.stats.gotos,6);assert.equal(f.stats.unroutes,1);assert.equal(f.remaining(),0);
 assert(!JSON.stringify(r).match(/[a-f0-9]{64}/g).some(x=>x!==h.SHA256)); // no event IDs in report
});
test('PM-021 failure stops remaining cases for overflow, clipping, overlap and parity mismatch',async()=>{
 for(const opts of [{overflow:true},{clipped:true},{overlap:true},{badParity:true}]){
  const {f,r}=await run(opts);assert.equal(r.results[0].status,'CHECK_FAIL');assert(r.results.slice(1).every(x=>x.status==='NOT_RUN'));assert.equal(f.stats.loads,1);assert.equal(f.remaining(),0);
 }
});
test('PM-021 keyboard detects trap, lost focus and missing Space activation',async()=>{
 for(const opts of [{trap:true},{loseFocus:true},{noSpace:true}]){
  const {f,r}=await run(opts);assert.equal(r.results[0].status,'CHECK_PASS');assert.equal(r.results[1].status,'CHECK_FAIL');assert(r.results.slice(2).every(x=>x.status==='NOT_RUN'));assert.equal(f.stats.loads,2);
 }
});
test('PM-021 unresolved outline and low contrast remain review, never accessibility PASS',async()=>{
 const {r}=await run({noOutline:true,lowContrast:true});
 assert.equal(r.results[1].status,'REVIEW');assert.equal(r.results[2].status,'REVIEW');
 assert(r.results[2].measurement.some(x=>x.status==='BELOW_DIAGNOSTIC_THRESHOLD'));assert(r.acceptance.every(x=>x.status==='NOT_RUN'));
});
test('PM-021 any request, console/page error, popup or navigation stops all remaining cases',async()=>{
 for(const opts of [{request:true},{console:true},{pageerror:true},{popup:true},{navigation:true}]){
  const {f,r}=await run(opts);assert.equal(r.results[0].status,'CHECK_FAIL');assert(r.results.slice(1).every(x=>x.status==='NOT_RUN'));assert.equal(f.stats.loads,1);assert.equal(f.stats.unroutes,1);assert.equal(f.remaining(),0);
  assert(Object.values(r.network).some(x=>x>0));if(opts.request)assert.equal(f.stats.aborts,1);
 }
});
test('PM-021 collector CLI preflight only, no launch path',()=>{
 const file=fileURLToPath(new URL('./fixtures/pm021-customer-view-acceptance.cjs',import.meta.url));
 const p=spawnSync(process.execPath,[file,'--preflight'],{encoding:'utf8'});assert.equal(p.status,0);assert.equal(JSON.parse(p.stdout).actualBrowserRuns,0);
 const b=spawnSync(process.execPath,[file,'--run'],{encoding:'utf8'});assert.equal(b.status,2);assert.match(b.stderr,/HOLD/);
});
