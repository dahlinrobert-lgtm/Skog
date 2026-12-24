'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),child=require('node:child_process'),path=require('node:path');
const M=require('./pm035-entry-acceptance.cjs');
const files=M.loadAssets(),plan=M.plan(),pFor=r=>M.profiles.find(p=>p.id===r.profile);
const r=(left,top,right,bottom)=>({left,top,right,bottom});
function target(){return {rect:r(16,16,76,60),focused:true,focusVisible:true,hit:true};}
const common=p=>({innerWidth:p.width,innerHeight:p.height,clientWidth:p.width,scrollWidth:p.width,rootPx:16*p.textScale,testStatusVisible:true,networkAttempts:0,pageErrors:0,logoCells:22});
const urls=['./pm035-shell-candidate.html','./pm035-web-candidate.html'];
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
test('exact manifest and sources, 33 distinct fixed cases, no actual authorization',()=>{
 const p=M.preflight(files);assert.equal(p.assetCount,18);assert.equal(p.planned,33);assert.equal(new Set(plan.map(r=>r.profile+':'+r.test)).size,33);
 assert.equal(p.actualBrowserRuns,0);assert.equal(p.browserAuthorized,false);assert.equal(p.publicationAuthorized,false);assert.equal(p.release,'HOLD');
});
test('all 18 asset byte changes, missing/extra member and same-length mutation rejected',()=>{
 for(const a of M.assets){const changed=new Map(files),b=Buffer.from(files.get(a.path));b[0]^=1;changed.set(a.path,b);assert.throws(()=>M.verifyAssets(changed));}
 const missing=new Map(files);missing.delete(M.assets[0].path);assert.throws(()=>M.verifyAssets(missing));
 assert.throws(()=>M.verifyAssets(new Map([...files,['extra',Buffer.from('x')]])));
});
test('baseline, text stress and breakpoint rows are explicit',()=>{
 assert.deepEqual(M.profiles.slice(0,5).map(p=>[p.width,p.height,p.textScale]),[[320,640,1],[390,844,1],[1024,768,1],[1440,900,1],[390,844,2]]);
 const by=w=>M.expected(M.profiles.find(p=>p.width===w));
 assert.equal(by(640).portalColumns,1);assert.equal(by(641).portalColumns,2);assert.equal(by(1023).sidebar,false);assert.equal(by(1024).sidebar,true);assert.equal(by(1279).webSplit,false);assert.equal(by(1280).webSplit,true);
});
test('all fictional observations validate but are never actual acceptance',()=>{
 const out=M.rehearse(files,plan.map(mock));assert.deepEqual(out.counts,{MOCK_PASS:33,MOCK_FAIL:0,NOT_RUN:0});
 assert.equal(out.mode,'MOCK_ONLY');assert.equal(out.actualBrowserRuns,0);assert.equal(out.visualAcceptance,false);assert.equal(out.browserAuthorized,false);assert.equal(out.publicationAuthorized,false);assert.equal(out.release,'HOLD');
});
test('empty and partial evidence remain NOT_RUN; malformed or reordered fails closed',()=>{
 assert.equal(M.rehearse(files,[]).counts.NOT_RUN,33);
 assert.deepEqual(M.rehearse(files,plan.slice(0,2).map(mock)).counts,{MOCK_PASS:2,MOCK_FAIL:0,NOT_RUN:31});
 const rows=plan.map(mock);rows[1]=rows[2];assert.deepEqual(M.rehearse(files,rows).counts,{MOCK_PASS:1,MOCK_FAIL:1,NOT_RUN:31});
 assert.throws(()=>M.rehearse(files,[...plan.map(mock),mock(plan[0])]));
});
test('portal wrong route, enabled sharp button, unexpected focus, clipped/tiny and overflow are rejected',()=>{
 const row=plan[0];for(const mutate of [o=>o.links[0]='https://nowhere.invalid',o=>o.disabled[0].disabled=false,o=>o.disabled[1].hasHref=true,
 o=>o.keyboardOrder.reverse(),o=>o.returnPaths[0]='fake-return',o=>o.targets[0].rect.right=40,o=>o.targets[0].hit=false,
 o=>o.targets[0].rect.bottom=700,o=>o.common.scrollWidth+=2,o=>o.sharpNavigationCount=1,o=>o.columns=2]){
  const item=mock(row);mutate(item.observation);assert.throws(()=>M.validate(row,item.observation));}
});
test('layout rejects wrong view, focus, sidebar overlap, web split and history width',()=>{
 const row=plan.find(r=>r.profile==='desktop-1440'&&r.test==='web-layout');
 for(const mutate of [o=>o.views[0].current=['feed'],o=>o.focusTargets[3].focusVisible=false,o=>o.navBox.right=o.contentBox.left+4,
 o=>o.flowPanel.left=o.mapPanel.right-4,o=>o.historyPanel.right=o.flowPanel.right-5,o=>o.webSplit=false,o=>o.photoReserveOnlyStart=false,o=>o.returnLink=false,o=>o.textFits=false]){
  const item=mock(row);mutate(item.observation);assert.throws(()=>M.validate(row,item.observation));}
});
test('journey catches false baseline/partial, loss of parity, false alerts and customer leakage',()=>{
 const row=plan.find(r=>r.test==='app-journey');
 for(const mutate of [o=>o.beforeConfirm=1,o=>o.partCount=1,o=>o.dayStates[1].count=1,o=>o.dayStates[2].status='ready',o=>o.projections.map.pop(),
 o=>o.inboxCounts[1]=1,o=>o.markedRead=0,o=>o.logoutCleared=false,o=>o.accountBAreas=1,o=>o.accountBInbox=1,o=>o.accountBReadyCount=0,o=>o.revokedStatus='ready',o=>o.revokedCount=1,o=>o.revokeCleared=false,o=>o.networkAttempts=1]){
  const item=mock(row);mutate(item.observation);assert.throws(()=>M.validate(row,item.observation));}
});
test('cross parity requires both exact successful synthetic journey observations',()=>{
 const row=plan.find(r=>r.test==='cross-parity');const o=mock(row).observation;o.web.projections.map.reverse();assert.throws(()=>M.validate(row,o));
 const o2=mock(row).observation;delete o2.web;assert.throws(()=>M.validate(row,o2));
});
test('unknown observations, nonfinite geometry, text scale, network and error fail',()=>{
 const row=plan[0];for(const mutate of [o=>o.extra=true,o=>o.common.rootPx=32,o=>o.common.logoCells=21,o=>o.common.networkAttempts=1,o=>o.common.pageErrors=1,o=>o.targets[0].rect.left=NaN]){
  const o=mock(row).observation;mutate(o);assert.throws(()=>M.validate(row,o));}
});
test('CLI preflight only; launch and unrecognized flags are refused',()=>{
 const script=path.join(__dirname,'pm035-entry-acceptance.cjs');const run=arg=>child.spawnSync(process.execPath,[script,arg],{encoding:'utf8'});
 const pre=run('--preflight');assert.equal(pre.status,0);assert.equal(JSON.parse(pre.stdout).planned,33);
 for(const arg of ['--browser','--run','--serve']){const res=run(arg);assert.equal(res.status,2);assert.match(res.stderr,/HOLD/);}
});
