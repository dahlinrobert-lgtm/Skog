'use strict';
const {test}=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process');
const m=require('./pm035-integrated-acceptance.cjs');
const bytes=fs.readFileSync(path.join(__dirname,m.FIXTURE));
const flags=['ownerExecutionApproved','approvedExecutionEnvironmentReviewed','disposableEnvironmentReviewed','browserProvenanceReviewed','externalNoEgressReviewed','processDeadlineReviewed','captureCustodyReviewed'];
const evidence={fixtureSha256:m.SHA256,approvalReference:'fictional-unit-test',...Object.fromEntries(flags.map(k=>[k,true]))};
const rect=(left,top,width,height)=>({left,right:left+width,top,bottom:top+height,width,height});
function mockShell(p){
 const e=m.expected(p),w=p.width,h=p.height,main=e.sidebar?rect(250,80,w-260,700):rect(8,70,w-16,700);
 const navBox=e.sidebar?rect(16,100,220,240):rect(0,h-80,w,80);
 const nav=['start','flow','watch','explore'].map((id,i)=>({id,current:i===0,hit:true,rect:e.sidebar?rect(24,108+i*55,204,48):rect(i*w/4,h-70,w/4,60)}));
 const photo=rect(main.left+8,150,e.split?350:Math.min(main.width-16,500),e.split?175:Math.min(main.width-16,500)/2+(p.textScale===2?30:0));
 const credit=rect(photo.left,photo.bottom,photo.width,50),photoCard=rect(photo.left,photo.top,photo.width,photo.height+50);
 const feedHead=rect(e.split?photo.right+20:photo.left,e.split?photo.top:photoCard.bottom+12,e.split?300:photo.width,40);
 return {innerWidth:w,innerHeight:h,clientWidth:w,rootPx:e.rootPx,sidebar:e.sidebar,split:e.split,overflow:0,header:rect(0,0,w,64),main,navBox,nav,visibleViews:['start'],photo,credit,photoCard,feedHead,feedList:rect(feedHead.left,feedHead.bottom+5,feedHead.width,180),photoTextFits:true};
}
test('exact pinned fixture and fixed independent matrix, no browser/approval',()=>{
 const r=m.preflight(bytes);a.equal(r.cases.length,24);a.equal(new Set(r.cases.map(x=>x.profile+'/'+x.id)).size,24);
 a.equal(r.profiles.length,9);a.equal(r.plannedCaptures,39);a.equal(r.actualBrowserRuns,0);a.equal(r.visualAcceptance,false);a.equal(r.release,'HOLD');
 const x=Buffer.from(bytes);x[0]^=1;a.throws(()=>m.preflight(x),/hash/);a.throws(()=>m.preflight(bytes.subarray(1)),/length/);
 a.deepEqual(m.boundaries.map(p=>[p.width,m.expected(p).sidebar,m.expected(p).split]),[[1023,false,false],[1024,true,false],[1151,true,false],[1152,true,true]]);
});
test('fictional geometry all nine profiles; all four active views',()=>{
 for(const p of [...m.baseline,...m.boundaries]){
  a.equal(m.validateShell(mockShell(p),p),true);
  for(const id of ['flow','watch','explore']){
   const x=mockShell(p);x.visibleViews=[id];x.nav.forEach(n=>n.current=n.id===id);a.equal(m.validateShell(x,p,id),true);
  }
 }
});
const mutations=[
 ['width',x=>x.innerWidth++],['height',x=>x.innerHeight++],['client',x=>x.clientWidth=0],
 ['text',x=>x.rootPx=32],['sidebar',x=>x.sidebar=!x.sidebar],['split',x=>x.split=!x.split],
 ['overflow',x=>x.overflow=2],['negative overflow',x=>x.overflow=-2],['NaN',x=>x.main.width=NaN],
 ['bad rect',x=>x.main.right+=20],['wrong nav order',x=>x.nav.reverse()],['multiple current',x=>x.nav[1].current=true],
 ['multiple views',x=>x.visibleViews.push('flow')],['undersized',x=>x.nav[0].rect=rect(0,700,43,43)],
 ['covered',x=>x.nav[0].hit=false],['offscreen',x=>x.nav[0].rect=rect(-20,700,44,44)],
 ['bottom',x=>x.navBox=rect(0,400,390,80)],['row',x=>x.nav[1].rect=rect(98,700,98,60)],
 ['credit overlay',x=>x.credit=rect(x.credit.left,x.photo.top,x.credit.width,50)],
 ['photo ratio',x=>x.photo=rect(x.photo.left,x.photo.top,x.photo.width,20)],
 ['photo clipping',x=>x.photoTextFits=false],['stack order',x=>x.feedHead=rect(x.feedHead.left,x.photoCard.top,200,40)],
 ['feed overlap',x=>x.feedList=rect(x.feedHead.left,x.feedHead.top,200,180)]
];
for(const [name,mutate] of mutations)test('reject fictional geometry '+name,()=>{const p=m.baseline[1],x=mockShell(p);mutate(x);a.throws(()=>m.validateShell(x,p));});
test('reject desktop sidebar overlap, desktop columns overlap, and misalignment',()=>{
 const p=m.baseline[3];
 for(const mutate of [x=>x.navBox=rect(16,100,300,240),x=>x.feedHead=rect(x.photoCard.left,x.feedHead.top,300,40),x=>x.feedHead=rect(x.feedHead.left,x.feedHead.top+20,300,40)]){
  const x=mockShell(p);mutate(x);a.throws(()=>m.validateShell(x,p));
 }
});
test('gate rejects missing independent declarations before page access',async()=>{
 m.evidenceGate(evidence);
 for(const key of flags){const e={...evidence,[key]:false};a.throws(()=>m.evidenceGate(e),/missing/);await a.rejects(m.runWithApprovedBlankPage({bytes,evidence:e}),/missing/);}
 a.throws(()=>m.evidenceGate({...evidence,fixtureSha256:'unknown'}));a.throws(()=>m.evidenceGate({...evidence,approvalReference:' '}));
 await a.rejects(m.runWithApprovedBlankPage({bytes,evidence}),/fresh isolated/);
});
test('mock matrix pass never implies browser or visual acceptance',async()=>{
 const r=await m.executeMatrix(async()=>true,'mock');a.equal(r.passed,24);a.equal(r.actualBrowserRuns,0);a.equal(r.visualAcceptance,false);a.equal(r.release,'HOLD');
});
test('mock matrix fail-fast, undefined is not PASS',async()=>{
 for(const fail of [0,11,23]){
  let calls=0;const r=await m.executeMatrix(async()=>calls++===fail?undefined:true,'mock');a.equal(calls,fail+1);a.equal(r.passed,fail);a.equal(r.failed,1);a.equal(r.notRun,23-fail);a.equal(r.actualBrowserRuns,0);
 }
});
const signature=Buffer.from([137,80,78,71,13,10,26,10]);
test('bounded in-memory buffer rejects unplanned, invalid, duplicate, oversize and cumulative captures',()=>{
 const c=m.makeCaptureBuffer();c.add('mobile-320','start-shell','start',signature);a.equal(c.bytes(),8);
 a.throws(()=>c.add('unknown','start-shell','start',signature),/unplanned/);a.throws(()=>c.add('edge-1023','four-view-keyboard','flow',signature),/unplanned/);
 a.throws(()=>c.add('mobile-320','start-shell','start',signature),/duplicate/);a.throws(()=>c.add('mobile-390','start-shell','wrong',signature),/name/);
 a.throws(()=>c.add('mobile-390','start-shell','start',Buffer.alloc(8)),/signature/);
 a.throws(()=>c.add('mobile-390','start-shell','start',Buffer.alloc(2097153)),/ceiling/);
 const large=Buffer.alloc(2097152);signature.copy(large);
 const c2=m.makeCaptureBuffer(),names={'start-shell':'start','four-view-keyboard':'flow','map-watch-layer':'map-selected','scroll-focus-dialog':'settings'};
 const plan=m.plan();for(const x of plan.slice(0,16))c2.add(x.profile,x.id,names[x.id],large);
 a.equal(c2.bytes(),33554432);const x=plan[16];a.throws(()=>c2.add(x.profile,x.id,names[x.id],signature),/total/);
});
test('CLI preflight only; launch flags rejected',()=>{
 const cmd=path.join(__dirname,'pm035-integrated-acceptance.cjs');
 for(const args of [[],['--run'],['--preflight','--run']])a.equal(cp.spawnSync(process.execPath,[cmd,...args]).status,2);
 const r=cp.spawnSync(process.execPath,[cmd,'--preflight'],{encoding:'utf8'});a.equal(r.status,0);a.equal(JSON.parse(r.stdout).actualBrowserRuns,0);
});
