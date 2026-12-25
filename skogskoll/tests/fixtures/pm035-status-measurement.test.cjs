'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),child=require('node:child_process'),path=require('node:path');
const A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs'),M=require('./pm035-entry-acceptance.cjs');
const files=P.loadAssets(),plan=P.plan(),pFor=r=>M.profiles.find(p=>p.id===r.profile);
const r=(left,top,right,bottom)=>({left,top,right,bottom});
function target(){return {rect:r(16,16,76,60),focused:true,focusVisible:true,hit:true};}
const common=p=>({innerWidth:p.width,innerHeight:p.height,clientWidth:p.width,scrollWidth:p.width,rootPx:16*p.textScale,testStatusVisible:true,networkAttempts:0,pageErrors:0,logoCells:22});
const urls=['./pm035-status-app-candidate.html','./pm035-status-portal-web.html'];
const views=['overview','feed','watch','map','history','inbox'];
const labels=['Ändrad yta · inom · changed','Avlägsen yta · inom · first_seen','Ny yta · nära · first_seen'];
function journey(){return {accountA:'A',searchCount:2,beforeConfirm:0,partCount:2,bufferM:500,afterConfirm:1,
 dayStates:[{day:'2026-01-03',status:'ready',count:3},{day:'2026-01-01',status:'baseline',count:0},{day:'2026-01-02',status:'unavailable',count:0},{day:'2026-01-03',status:'ready',count:3}],
 projections:{map:[...labels],feed:[...labels],history:[...labels]},detailOpened:true,inboxCounts:[0,0,3],inboxLabels:['Ändrad yta · inom','Avlägsen yta · inom','Ny yta · nära'],
 notificationOpened:true,markedRead:1,logoutCleared:true,accountB:'B',accountBAreas:0,accountBInbox:0,accountBReadyCount:3,revokedStatus:'denied',revokedCount:0,revokeCleared:true,networkAttempts:0,pageErrors:0};}
function mock(row){
 const p=pFor(row),e=M.expected(p),base={common:common(p)};
 let observation;
 if(row.test==='portal')observation={...base,headings:['App-prototyp','Skarp app','Webb-prototyp','Skarp webb'],links:[...urls],
  disabled:[{name:'Skarp app',disabled:true,hasHref:false},{name:'Skarp webb',disabled:true,hasHref:false}],columns:e.portalColumns,keyboardOrder:[...urls],
  destinations:[...urls],returnPaths:['browser-back','visible-local-link'],targets:[target(),target()],textFits:true,sharpNavigationCount:0};
 else if(row.test.endsWith('-layout')){
  const split=row.test==='web-layout'&&e.webSplit,left=e.sidebar?280:0,right=p.width-16,mid=left+(right-left)/2;
  observation={...base,sidebar:e.sidebar,navOrder:views.slice(0,4),secondaryOrder:views.slice(4),
   views:views.map(view=>({view,current:[view],panel:view==='watch'?'watch':view==='inbox'?'inbox-panel':'results'})),
   navBox:e.sidebar?r(16,100,260,400):r(0,400,p.width,460),contentBox:r(left,100,right,800),
   mapPanel:r(left,100,split?mid-8:right,250),flowPanel:split?r(mid+8,100,right,250):r(left,260,right,410),
   historyPanel:r(left,split?260:420,right,550),webSplit:split,photoReserveOnlyStart:true,textFits:true,focusTargets:Array.from({length:6},target),returnLink:row.test==='web-layout'};
 }else if(row.test==='cross-parity')observation={app:journey(),web:journey()};
 else observation=journey();
 return {...row,observation};
}
const fault=()=>({kind:'SYNTHETIC_REPOSITORY_SEAM_ONLY',
 preWriteFailure:{status:'status-unknown',enabled:null,writes:0,projectionCount:0,inboxCount:0,feedback:'unknown'},
 ackLost:{status:'status-unknown',enabled:null,writes:1,projectionCount:0,inboxCount:0,feedback:'unknown'},
 retryWhileUnknown:{status:'status-unknown',writes:1,projectionCount:0,inboxCount:0},
 refreshRecovery:{status:'paused',enabled:false,writes:1,projectionCount:0,inboxCount:0,feedback:'refreshed'}});
function lifecycle(kind){
 const areaId='A:fixture-1',eventIds=[{id:'a'.repeat(64),label:'Ändrad yta',type:'changed'},{id:'b'.repeat(64),label:'Ny yta',type:'first_seen'}];
 function state(name,on,detail,feedback){
  const label=on?'Aktiv':'Pausad',f=on?eventIds:[];
  return {selected:areaId,areaText:name+' · '+label,optionText:name+' · '+label,watchStatus:label,status:on?'ready':'paused',
   pause:{visible:on,disabled:!on,label:'Pausa bevakning: '+name},resume:{visible:!on,disabled:on,label:'Återaktivera bevakning: '+name},
   feedback,map:structuredClone(f),feed:structuredClone(f),history:structuredClone(f),detailVisible:detail};
 }
 return {kind,areaId,active:state('Min testskog',true,true,''),paused:state('Min testskog',false,false,'Bevakningsstatus bekräftad.'),
  renamed:state('Nytt namn',false,false,''),resumed:state('Nytt namn',true,false,'Bevakningsstatus bekräftad.'),
  focus:[{control:'resume',...target()},{control:'pause',...target()}],pending:{pauseDisabled:true,resumeDisabled:true,projectionCount:0}};
}
function statusMock(p){
 const prior=[{label:'Ändrad yta · inom',read:true},{label:'Avlägsen yta · inom',read:false},{label:'Ny yta · nära',read:false}];
 return {width:p.width,height:p.height,lifecycles:[lifecycle('radius'),lifecycle('polygon')],
  receipts:{initialDays:[0,0,3],beforePause:structuredClone(prior),whilePaused:[],afterResume:structuredClone(prior),repeatCompleteDay:structuredClone(prior),pausedThroughCompleteDay:[],afterReactivation:[]},
  sessions:{signedOut:{account:null,areaIds:[],projectionCount:0,inboxCount:0,detailVisible:false},
   otherAccount:{account:'B',areaIds:[],projectionCount:0,inboxCount:0,detailVisible:false},
   sameAccountRelogin:{account:'A',areaIds:['A:fixture-1'],selected:null,areaStatus:'Pausad',projectionCount:0,inboxCount:0,detailVisible:false}},
  fault:fault(),networkAttempts:0,pageErrors:0};
}
const q=a=>({url:a.url,method:'GET',resourceType:a.resourceType,isMainFrame:true,redirected:false,hasBody:false,hasRange:false,hasAuthorization:false,hasCookie:false});
function traceContext(c,v){
 const spec=P.contextSpec(files,v),start=spec.allowed.find(a=>a.url===spec.initialURL);
 const rest=spec.allowed.filter(a=>a!==start&&a.resourceType!=='document').map(q);
 const docs=A.surfaceBinding(c,v).observedNavigation.map(u=>q(spec.allowed.find(a=>a.url===u)));
 return {id:A.contextId(c,v),variant:v,elapsedMs:100,pageErrors:0,timedOut:false,requests:[q(start),...rest,...docs.slice(1)]};
}
function record(row){
 const c=A.caseSpec(row),p=c.profile,data=c.controlledFaultSeam?(c.test==='status-cross-parity'?{app:statusMock(p),web:statusMock(p)}:statusMock(p)):mock(row).observation;
 return {id:c.id,profile:row.profile,test:row.test,contexts:c.variants.map(v=>traceContext(c,v)),observation:{surfaces:c.variants.map(v=>A.surfaceBinding(c,v)),data}};
}
function packet(records=[]){return {...A.binding(),records};}
function failure(i,mutate,stage){
 const records=plan.map(record);mutate(records[i]);const out=A.replay(files,packet(records));
 assert.equal(out.rows[i].stage,stage);assert.deepEqual(out.counts,{MOCK_PASS:i,MOCK_FAIL:1,NOT_RUN:44-i});assert.equal(out.release,'HOLD');
}
test('exact separately pinned V3 plan, variants, navigation and no authority',()=>{
 const pre=A.preflight(files);assert.equal(pre.planned,45);assert.equal(pre.cases.filter(c=>c.controlledFaultSeam).length,12);
 assert(pre.cases.every(c=>c.status==='NOT_RUN'));assert.equal(pre.actualBrowserRuns,0);assert.equal(pre.statusFaultBrowserSeamQualified,false);
 assert.equal(pre.release,'HOLD');assert.equal(pre.browserAuthorized,false);assert.equal(pre.publicationAuthorized,false);
 assert.deepEqual(pre.cases[35].variants,['app','web']);assert.deepEqual(A.surfaceBinding(pre.cases[0],'portal').observedNavigation.map(x=>x.split('/').pop()),['pm035-status-entry.html','pm035-status-app-candidate.html','pm035-status-entry.html','pm035-status-portal-web.html','pm035-status-entry.html']);
 assert.throws(()=>A.caseSpec({profile:'mobile-320',test:'sharp'}));
});
test('all 45 fictional case observations and 53 declared media receipts, never real evidence',()=>{
 const result=A.replay(files,packet(plan.map(record)));assert.deepEqual(result.counts,{MOCK_PASS:45,MOCK_FAIL:0,NOT_RUN:0});
 assert.equal(result.rows.flatMap(r=>r.media).length,53);assert.equal(result.actualBrowserRuns,0);assert.equal(result.actualStatusFaultBrowserRuns,0);
 assert.equal(result.release,'HOLD');assert.equal(result.statusFaultBrowserSeamQualified,false);assert.equal(result.browserAuthorized,false);assert.equal(result.publicationAuthorized,false);
 assert(Buffer.byteLength(JSON.stringify(result))<=A.MAX_REPORT_BYTES);assert(!JSON.stringify(result).includes(P.ORIGIN));
});
test('old V1 and V2 contract, revision, URL, links and return cannot substitute',()=>{
 const old=require('./pm035-entry-measurement.cjs'),v2=require('./pm035-entry-requalification.cjs');
 for(const [key,value] of [['schema',old.SCHEMA],['portalRevision',v2.SOURCE_REVISION],['assetSourceRevision',old.SOURCE_REVISION],['manifestSha256',v2.MANIFEST_SHA],['portalContractSha256',A.MATRIX_SHA]]){
  const p=packet();p[key]=value;assert.throws(()=>A.replay(files,p));
 }
 assert.throws(()=>A.replay(M.loadAssets(),packet()));assert.throws(()=>old.runMockTrace(M.loadAssets(),packet()));
 failure(0,r=>r.observation.data.links=['./pm035-shell-candidate.html','./pm035-web-candidate.html'],'OBSERVATION');
 failure(2,r=>r.observation.surfaces[0].returnHref='./pm035-entry.html','OBSERVATION');
 failure(0,r=>r.contexts[0].requests[0].url=old.ORIGIN+'/'+P.DOC.portal,'MEDIA');
 failure(0,r=>r.observation.surfaces[0].observedNavigation[2]=P.ORIGIN+'/'+P.DOC.web,'OBSERVATION');
});
test('prefix, ordering, context identity, missing and extra context fail closed',()=>{
 assert.equal(A.replay(files,packet()).counts.NOT_RUN,45);
 assert.deepEqual(A.replay(files,packet(plan.slice(0,33).map(record))).counts,{MOCK_PASS:33,MOCK_FAIL:0,NOT_RUN:12});
 failure(1,r=>r.id='different','CASE_CONTRACT');
 failure(5,r=>r.contexts[1]=r.contexts[0],'CONTEXT_CONTRACT');
 failure(0,r=>r.contexts.push(r.contexts[0]),'CASE_CONTRACT');
 failure(0,r=>r.observation.surfaces[0].contextId='other','OBSERVATION');
});
test('media, missing scenario reload, portal document order, context error, timeout and total ceiling',()=>{
 failure(0,r=>r.contexts[0].requests.splice(1,1),'MEDIA');
 failure(0,r=>r.contexts[0].requests.reverse(),'MEDIA');
 failure(33,r=>r.contexts[0].requests.pop(),'MEDIA');
 failure(0,r=>r.contexts[0].pageErrors=1,'PAGE_ERROR');
 failure(0,r=>r.contexts[0].timedOut=true,'DEADLINE');
 const rec=plan.slice(0,2).map(record);rec[0].contexts[0].elapsedMs=899999;rec[1].contexts[0].elapsedMs=2;
 assert.equal(A.replay(files,packet(rec)).rows[1].stage,'DEADLINE');
});
test('status gating rejects false active, stale projections/detail, changed selection, event drift and pending controls',()=>{
 for(const mutate of [
  o=>o.lifecycles[0].paused.watchStatus='Aktiv',
  o=>o.lifecycles[1].renamed.status='ready',
  o=>o.lifecycles[0].paused.feed=['a'.repeat(64)],
  o=>o.lifecycles[0].paused.detailVisible=true,
  o=>o.lifecycles[0].resumed.selected='A:other',
  o=>o.lifecycles[0].resumed.map[0].id='c'.repeat(64),
  o=>o.lifecycles[0].pending.pauseDisabled=false,
  o=>o.lifecycles[0].paused.resume.label='Återaktivera bevakning',
  o=>o.lifecycles.reverse()
 ])failure(33,r=>mutate(r.observation.data),'OBSERVATION');
});
test('status receipt history, session separation, focus and controlled fault receipt mutations rejected',()=>{
 for(const mutate of [
  o=>o.receipts.afterResume[0].read=false,
  o=>o.receipts.afterReactivation.push(o.receipts.beforePause[0]),
  o=>o.sessions.otherAccount.areaIds=['A:fixture-1'],
  o=>o.sessions.sameAccountRelogin.areaStatus='Aktiv',
  o=>o.lifecycles[0].focus[0].rect.right=20,
  o=>o.lifecycles[0].focus[0].focused=false,
  o=>o.fault.kind='BROWSER_PASS',
  o=>o.fault.preWriteFailure.writes=1,
  o=>o.fault.ackLost.enabled=false,
  o=>o.fault.refreshRecovery.feedback='changed'
 ])failure(33,r=>mutate(r.observation.data),'OBSERVATION');
});
test('cross-parity, unknown keys, input bounds and CLI only',()=>{
 failure(35,r=>{r.observation.data.web.lifecycles[0].areaId='A:other';for(const s of ['active','paused','renamed','resumed'])r.observation.data.web.lifecycles[0][s].selected='A:other';r.observation.data.web.sessions.sameAccountRelogin.areaIds=['A:other'];},'OBSERVATION');
 const p=packet();p.browserAuthorized=true;assert.throws(()=>A.replay(files,p));
 const oversized=packet([record(plan[0])]);oversized.records[0].observation.data.extra='x'.repeat(A.MAX_INPUT_BYTES);assert.throws(()=>A.replay(files,oversized));
 assert.throws(()=>A.replay(files,packet(Array(46).fill({}))));
 const script=path.join(__dirname,'pm035-status-measurement.cjs');
 for(const flag of ['--browser','--run','--serve','--replay'])assert.equal(child.spawnSync(process.execPath,[script,flag]).status,2);
 assert.equal(child.spawnSync(process.execPath,[script,'--preflight']).status,0);
});
test('controlled repository fault seam produces exact normalized mock receipt against real synthetic workspace',async()=>{
 const {createStatusJourney}=await import('../browser/customer-journey/pm035-status-model.mjs');
 const {createStatusWorkspace}=await import('../browser/customer-journey/pm035-status-workspace.mjs');
 const observe=(s,writes)=>{assert.equal(s.feed.length,s.map.length);assert.equal(s.feed.length,s.history.length);assert.equal(s.detail,null);
  return {status:s.status,enabled:s.areas.find(a=>a.id===s.selected)?.enabled,writes,projectionCount:s.feed.length,inboxCount:s.inbox.length,feedback:s.statusFeedback};};
 let preFail=false,preWrites=0;
 const pre=createStatusWorkspace({model:createStatusJourney({wrapRepository:repo=>({...repo,list:async(...a)=>{if(preFail)throw Error('synthetic read');return repo.list(...a);},
  setEnabled:async(...a)=>{preWrites++;return repo.setEnabled(...a);}})})});
 await pre.login('A');const p=await pre.addArea('Min testskog','radius');preFail=true;
 const preWriteFailure=observe(await pre.setEnabled(p.selected,true,false),preWrites);
 let fail=false,ack=false,writes=0;
 const c=createStatusWorkspace({model:createStatusJourney({wrapRepository:repo=>({...repo,list:async(...a)=>{if(fail)throw Error('synthetic list');return repo.list(...a);},
  setEnabled:async(...a)=>{writes++;const result=await repo.setEnabled(...a);if(ack){fail=true;throw Error('synthetic ack loss');}return result;}})})});
 await c.login('A');const active=await c.addArea('Min testskog','radius');ack=true;
 const ackLost=observe(await c.setEnabled(active.selected,true,false),writes);
 const retry=await c.refreshAreas(),retryWhileUnknown={status:retry.status,writes,projectionCount:retry.feed.length,inboxCount:retry.inbox.length};
 fail=false;const refreshRecovery=observe(await c.refreshAreas(),writes);
 const receipt={kind:'SYNTHETIC_REPOSITORY_SEAM_ONLY',preWriteFailure,ackLost,retryWhileUnknown,refreshRecovery};
 assert(A.validateFaultReceipt(receipt));assert.deepEqual(receipt,fault());
});
