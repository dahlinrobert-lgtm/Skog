'use strict';
// V3-only declared mock trace. No browser acquisition, network, server, persistence or release authority.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const PORTAL_SHA='bfff140fd0b3cdd2c2bd135b905be4989ddb76a6357122c97c434208f2c7e8ac';
const MATRIX_SHA='06dec00dde69363b6ffd63f62b9a248a05bfd9efc82bd77f46dd603c49a96dcc';
for(const [file,sha] of [['pm035-status-portal.cjs',PORTAL_SHA],['pm035-entry-acceptance.cjs',MATRIX_SHA]])
 assert.equal(hash(fs.readFileSync(path.join(__dirname,file))),sha,'reviewed dependency drift');
const P=require('./pm035-status-portal.cjs'),M=require('./pm035-entry-acceptance.cjs');
const SCHEMA='pm035-status-measurement-mock-v1',PORTAL_REVISION='1b145caff9601c101af871ee23b0601148ce84b6';
const MAX_MS=900000,MAX_INPUT_BYTES=4*1024*1024,MAX_REPORT_BYTES=65536;
const hold=()=>({actualBrowserRuns:0,actualStatusFaultBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'});
const exact=(o,k)=>{assert(o&&typeof o==='object'&&!Array.isArray(o));assert.deepEqual(Object.keys(o).sort(),[...k].sort(),'exact keys');};
const relative=v=>'./'+path.posix.basename(P.DOC[v]),url=v=>P.ORIGIN+'/'+P.DOC[v];
const newLinks=[relative('app'),relative('web')],oldLinks=['./pm035-shell-candidate.html','./pm035-web-candidate.html'];
const isStatus=t=>['app-status','web-status','status-cross-parity'].includes(t);
const idFor=r=>r.profile+':'+r.test;
function caseSpec(row){
 const r=P.plan().find(x=>x.profile===row?.profile&&x.test===row?.test);
 assert(r,'unplanned row');
 const variants=r.test==='portal'?['portal']:['cross-parity','status-cross-parity'].includes(r.test)?['app','web']:[r.test.split('-')[0]];
 const profile=M.profiles.find(p=>p.id===r.profile);
 return {id:idFor(r),profile:{...profile},test:r.test,variants,controlledFaultSeam:isStatus(r.test)};
}
function binding(){return {schema:SCHEMA,portalRevision:PORTAL_REVISION,assetSourceRevision:P.SOURCE_REVISION,portalContractSha256:PORTAL_SHA,matrixSha256:MATRIX_SHA,manifestSha256:P.MANIFEST_SHA};}
function preflight(files){
 const p=P.preflight(files),cases=P.plan().map(caseSpec);
 assert.equal(p.planned,45);assert.equal(cases.filter(c=>c.controlledFaultSeam).length,12);
 return {...binding(),mode:'PLANNED_ONLY',planned:45,cases:cases.map(c=>({...c,status:'NOT_RUN'})),
  proposedCeilings:{maxRuns:1,maxSeconds:MAX_MS/1000,maxReportBytes:MAX_REPORT_BYTES,maxCaptures:0,maxRequestsPerContext:P.MAX_REQUESTS,maxMediaBytesPerContext:P.MAX_MEDIA_BYTES},
  collectorParityVerified:false,qualificationRebound:false,statusFaultBrowserSeamQualified:false,...hold()};
}
const contextId=(c,v)=>c.id+':'+v;
function nav(c,v){return v==='portal'?[url('portal'),url('app'),url('portal'),url('web'),url('portal')]:c.controlledFaultSeam?Array(4).fill(url(v)):[url(v)];}
function surfaceBinding(c,v){return {contextId:contextId(c,v),variant:v,initialURL:url(v),returnHref:v==='web'?relative('portal'):null,observedNavigation:nav(c,v)};}
function checkedBinding(c,v,b){exact(b,['contextId','variant','initialURL','returnHref','observedNavigation']);assert.deepEqual(b,surfaceBinding(c,v));}
function statusControl(o,expected,name){
 exact(o,['visible','disabled','label']);assert.equal(o.visible,expected);assert.equal(o.disabled,!expected);assert.equal(o.label,name);
}
function target(o,p,expected){
 exact(o,['control','rect','focused','focusVisible','hit']);assert.equal(o.control,expected);
 exact(o.rect,['left','top','right','bottom']);assert(Object.values(o.rect).every(Number.isFinite));
 const {left,top,right,bottom}=o.rect;assert(right-left>=43.9&&bottom-top>=43.9&&left>=-1&&top>=-1&&right<=p.width+1&&bottom<=p.height+1);
 assert.equal(o.focused,true);assert.equal(o.focusVisible,true);assert.equal(o.hit,true);
}
function events(a){
 assert(Array.isArray(a)&&a.length<=3);
 const normalized=a.map(e=>{exact(e,['id','label','type']);assert(typeof e.id==='string'&&/^[a-f0-9]{64}$/.test(e.id));assert(['changed','first_seen'].includes(e.type));assert(['Ändrad yta','Ny yta'].includes(e.label));return {...e};});
 assert.equal(new Set(normalized.map(e=>e.id)).size,normalized.length);
 if(normalized.length)assert.deepEqual(normalized.map(e=>e.label+' · '+e.type).sort(),['Ny yta · first_seen','Ändrad yta · changed'].sort());
 return normalized.sort((a,b)=>a.id.localeCompare(b.id));
}
function snapshots(x,p){
 exact(x,['kind','areaId','active','paused','renamed','resumed','focus','pending']);
 assert(['radius','polygon'].includes(x.kind));assert(typeof x.areaId==='string'&&/^A:[a-zA-Z0-9_-]{1,80}$/.test(x.areaId));
 const initial='Min testskog',renamed='Nytt namn';
 function state(o,name,on,n,detail){
  exact(o,['selected','areaText','optionText','watchStatus','status','pause','resume','feedback','map','feed','history','detailVisible']);
  const label=on?'Aktiv':'Pausad';
  assert.equal(o.selected,x.areaId);assert.equal(o.areaText,name+' · '+label);assert.equal(o.optionText,name+' · '+label);
  assert.equal(o.watchStatus,label);assert.equal(o.status,on?'ready':'paused');
  statusControl(o.pause,on,'Pausa bevakning: '+name);statusControl(o.resume,!on,'Återaktivera bevakning: '+name);
  assert.equal(o.detailVisible,detail);const f=events(o.feed);assert.equal(f.length,n);assert.deepEqual(events(o.map),f);assert.deepEqual(events(o.history),f);return f;
 }
 const original=state(x.active,initial,true,2,true);assert.equal(x.active.feedback,'');
 state(x.paused,initial,false,0,false);assert.equal(x.paused.feedback,'Bevakningsstatus bekräftad.');
 state(x.renamed,renamed,false,0,false); // ordinary rename must not convert paused to active
 assert.equal(x.renamed.feedback,'');
 assert.deepEqual(state(x.resumed,renamed,true,2,false),original);assert.equal(x.resumed.feedback,'Bevakningsstatus bekräftad.');
 exact(x.pending,['pauseDisabled','resumeDisabled','projectionCount']);assert.deepEqual(x.pending,{pauseDisabled:true,resumeDisabled:true,projectionCount:0});
 assert(Array.isArray(x.focus)&&x.focus.length===2);target(x.focus[0],p,'resume');target(x.focus[1],p,'pause');
 return {kind:x.kind,areaId:x.areaId,events:original};
}
function receiptRows(rows){
 assert(Array.isArray(rows)&&rows.length<=3);
 const keys=[];for(const r of rows){
  exact(r,['label','read']);assert(['Ändrad yta · inom','Avlägsen yta · inom','Ny yta · nära'].includes(r.label)&&typeof r.read==='boolean');keys.push(r.label);
 }
 assert.equal(new Set(keys).size,keys.length);return [...rows].sort((a,b)=>a.label.localeCompare(b.label));
}
function receiptHistory(x){
 exact(x,['initialDays','beforePause','whilePaused','afterResume','repeatCompleteDay','pausedThroughCompleteDay','afterReactivation']);
 assert.deepEqual(x.initialDays,[0,0,3]);
 const prior=receiptRows(x.beforePause);assert.equal(prior.length,3);assert.equal(prior.filter(r=>r.read).length,1);
 assert.deepEqual(x.whilePaused,[]);assert.deepEqual(receiptRows(x.afterResume),prior);assert.deepEqual(receiptRows(x.repeatCompleteDay),prior);
 assert.deepEqual(x.pausedThroughCompleteDay,[]);assert.deepEqual(x.afterReactivation,[]);return prior;
}
function sessionIsolation(x,area){
 exact(x,['signedOut','otherAccount','sameAccountRelogin']);
 assert.deepEqual(x.signedOut,{account:null,areaIds:[],projectionCount:0,inboxCount:0,detailVisible:false});
 assert.deepEqual(x.otherAccount,{account:'B',areaIds:[],projectionCount:0,inboxCount:0,detailVisible:false});
 assert.deepEqual(x.sameAccountRelogin,{account:'A',areaIds:[area],selected:null,areaStatus:'Pausad',projectionCount:0,inboxCount:0,detailVisible:false});
}
// Only an explicitly labelled controlled repository/workspace mock receipt. No fault injection in reviewed HTML.
function validateFaultReceipt(x){
 exact(x,['kind','preWriteFailure','ackLost','retryWhileUnknown','refreshRecovery']);
 assert.equal(x.kind,'SYNTHETIC_REPOSITORY_SEAM_ONLY');
 assert.deepEqual(x.preWriteFailure,{status:'status-unknown',enabled:null,writes:0,projectionCount:0,inboxCount:0,feedback:'unknown'});
 assert.deepEqual(x.ackLost,{status:'status-unknown',enabled:null,writes:1,projectionCount:0,inboxCount:0,feedback:'unknown'});
 assert.deepEqual(x.retryWhileUnknown,{status:'status-unknown',writes:1,projectionCount:0,inboxCount:0});
 assert.deepEqual(x.refreshRecovery,{status:'paused',enabled:false,writes:1,projectionCount:0,inboxCount:0,feedback:'refreshed'});
 return true;
}
function validateStatus(o,p){
 exact(o,['width','height','lifecycles','receipts','sessions','fault','networkAttempts','pageErrors']);
 assert.equal(o.width,p.width);assert.equal(o.height,p.height);assert.equal(o.networkAttempts,0);assert.equal(o.pageErrors,0);
 assert(Array.isArray(o.lifecycles)&&o.lifecycles.length===2);
 const life=o.lifecycles.map(x=>snapshots(x,p));assert.deepEqual(life.map(x=>x.kind),['radius','polygon']);
 // Four fresh document initializations in one reviewed context: radius/session, polygon, property receipts, no-backfill. IDs may coincide.
 const histories=receiptHistory(o.receipts);sessionIsolation(o.sessions,life[0].areaId);validateFaultReceipt(o.fault);
 return {lifecycles:life.map(x=>({kind:x.kind,events:x.events})),histories,sessions:o.sessions,fault:o.fault};
}
function validateObservation(row,o){
 const c=caseSpec(row);exact(o,['surfaces','data']);
 assert(Array.isArray(o.surfaces)&&o.surfaces.length===c.variants.length);
 c.variants.forEach((v,i)=>checkedBinding(c,v,o.surfaces[i]));
 if(isStatus(c.test)){
  if(c.test==='status-cross-parity'){
   exact(o.data,['app','web']);const a=validateStatus(o.data.app,c.profile),b=validateStatus(o.data.web,c.profile);assert.deepEqual(a,b,'semantic status parity');
  }else validateStatus(o.data,c.profile);
 }else if(c.test==='portal'){
  for(const field of ['links','keyboardOrder','destinations'])assert.deepEqual(o.data[field],newLinks,'V3 exact relative navigation');
  // Only after actual V3 paths checked: normalize for unchanged historical dimension/semantic invariants.
  M.validate(row,{...o.data,links:oldLinks,keyboardOrder:oldLinks,destinations:oldLinks});
 }else M.validate(row,o.data);
 return true;
}
// A supplied trace is a declaration, not a capture, process clock, context identity proof or browser receipt.
function replay(files,packet){
 preflight(files);const bind=binding();exact(packet,[...Object.keys(bind),'records']);
 for(const [k,v] of Object.entries(bind))assert.equal(packet[k],v,'revision binding');
 assert(Array.isArray(packet.records)&&packet.records.length<=45);
 assert(Buffer.byteLength(JSON.stringify(packet))<=MAX_INPUT_BYTES,'input ceiling');
 let stop=false,elapsed=0;const rows=[];
 for(const [i,row] of P.plan().entries()){
  const c=caseSpec(row),result={profile:row.profile,test:row.test};
  if(stop||i>=packet.records.length){rows.push({...result,status:'NOT_RUN'});stop=true;continue;}
  let stage='CASE_CONTRACT';const media=[];
  try{
   const r=packet.records[i];exact(r,['id','profile','test','contexts','observation']);assert.equal(r.id,c.id);assert.equal(r.profile,row.profile);assert.equal(r.test,row.test);
   assert(Array.isArray(r.contexts)&&r.contexts.length===c.variants.length);
   for(const [j,ctx] of r.contexts.entries()){
    stage='CONTEXT_CONTRACT';exact(ctx,['id','variant','elapsedMs','pageErrors','timedOut','requests']);const v=c.variants[j];assert.equal(ctx.id,contextId(c,v));assert.equal(ctx.variant,v);
    stage='DEADLINE';assert(Number.isSafeInteger(ctx.elapsedMs)&&ctx.elapsedMs>=0&&ctx.elapsedMs<=MAX_MS);elapsed+=ctx.elapsedMs;assert(elapsed<=MAX_MS&&ctx.timedOut===false);
    stage='PAGE_ERROR';assert.equal(ctx.pageErrors,0);
    stage='MEDIA';assert(Array.isArray(ctx.requests)&&ctx.requests.length<=P.MAX_REQUESTS);
    const session=P.createMediaSession(files,v);let success=true;
    for(const req of ctx.requests){if(session.request(req).decision!=='FULFILL_IN_MEMORY'){success=false;break;}}
    const receipt=session.close();media.push(receipt);assert(success&&receipt.complete);
    const docs=ctx.requests.filter(req=>req.resourceType==='document').map(req=>req.url);
    if(v==='portal'){assert.equal(docs[0],url('portal'));assert.deepEqual(docs.filter(x=>x!==url('portal')),[url('app'),url('web')]);}
    else assert.deepEqual(docs,nav(c,v));
   }
   stage='OBSERVATION';validateObservation(row,r.observation);rows.push({...result,status:'MOCK_PASS',media});
  }catch{rows.push({...result,status:'MOCK_FAIL',stage,media});stop=true;}
 }
 const counts=Object.fromEntries(['MOCK_PASS','MOCK_FAIL','NOT_RUN'].map(s=>[s,rows.filter(r=>r.status===s).length]));
 const report={...bind,mode:'MOCK_TRACE_ONLY',planned:45,counts,rows,declaredElapsedMs:elapsed,statusFaultBrowserSeamQualified:false,...hold()};
 assert(Buffer.byteLength(JSON.stringify(report))<=MAX_REPORT_BYTES);return report;
}
module.exports={SCHEMA,PORTAL_REVISION,PORTAL_SHA,MATRIX_SHA,MAX_MS,MAX_INPUT_BYTES,MAX_REPORT_BYTES,binding,caseSpec,surfaceBinding,contextId,preflight,validateObservation,validateFaultReceipt,replay};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No browser, server or outbound transport.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(P.loadAssets()),null,2));}catch{console.error('HOLD: exact V3 preflight failed.');process.exitCode=2;}}
}
