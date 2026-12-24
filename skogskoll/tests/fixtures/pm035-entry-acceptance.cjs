'use strict';
// Fixed acceptance contract only; no browser, runtime acquisition, server, captures or deployment.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const BASE='1b6569eb9cd6e917fee44f253ed21bbee2971bc3',MANIFEST_SHA='2d1c98521ad94fbfc16514a3808a86dca3af02ac8d3358156c79ce599fa6faa5';
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const manifestBytes=fs.readFileSync(path.join(__dirname,'pm035-entry-acceptance-assets.json'));
assert.equal(digest(manifestBytes),MANIFEST_SHA,'asset manifest changed');
const assets=Object.freeze(JSON.parse(manifestBytes).map(Object.freeze));
assert.equal(assets.length,18);
const root=path.resolve(__dirname,'../../..');
const profiles=Object.freeze([
 {id:'mobile-320',width:320,height:640,textScale:1},{id:'mobile-390',width:390,height:844,textScale:1},
 {id:'desktop-1024',width:1024,height:768,textScale:1},{id:'desktop-1440',width:1440,height:900,textScale:1},
 {id:'text-stress-390',width:390,height:844,textScale:2},
 ...[640,641,1023,1279,1280].map(width=>({id:'edge-'+width,width,height:900,textScale:1}))
].map(Object.freeze));
const full=['portal','app-layout','web-layout','app-journey','web-journey','cross-parity'];
const plan=()=>[
 ...profiles.slice(0,4).flatMap(p=>full.map(test=>({profile:p.id,test}))),
 ...full.slice(0,3).map(test=>({profile:'text-stress-390',test})),
 ...[640,641].map(w=>({profile:'edge-'+w,test:'portal'})),
 ...['app-layout','web-layout'].map(test=>({profile:'edge-1023',test})),
 ...[1279,1280].map(w=>({profile:'edge-'+w,test:'web-layout'}))
];
const nav=['overview','feed','watch','map'],secondary=['history','inbox'];
const urls=['./pm035-shell-candidate.html','./pm035-web-candidate.html'];
const labels=['Ändrad yta · inom · changed','Avlägsen yta · inom · first_seen','Ny yta · nära · first_seen'];
const inboxLabels=['Ändrad yta · inom','Avlägsen yta · inom','Ny yta · nära'];
const exactKeys=(o,keys)=>{assert(o&&typeof o==='object'&&!Array.isArray(o));assert.deepEqual(Object.keys(o).sort(),[...keys].sort(),'exact observation keys');};
const sorted=a=>[...a].sort((a,b)=>a<b?-1:a>b?1:0);
function verifyAssets(files){
 assert(files instanceof Map);assert.deepEqual(sorted(files.keys()),sorted(assets.map(x=>x.path)),'exact asset membership');
 for(const a of assets){const b=files.get(a.path);assert(Buffer.isBuffer(b),a.path);assert.equal(b.length,a.bytes,a.path);assert.equal(digest(b),a.sha256,a.path);}
 return true;
}
function loadAssets(){return new Map(assets.map(a=>[a.path,fs.readFileSync(path.join(root,a.path))]));}
function expected(p){return {portalColumns:p.width<=640?1:2,sidebar:p.width>=1024,webSplit:p.width>=1280,rootPx:16*p.textScale};}
// 200% root text stress is not browser zoom, and not an accessibility conformance audit.
function preflight(files){
 verifyAssets(files);return {base:BASE,manifestSha256:MANIFEST_SHA,assetCount:assets.length,assetBytes:assets.reduce((n,a)=>n+a.bytes,0),profiles:profiles.map(p=>({...p,...expected(p)})),
  cases:plan(),planned:plan().length,proposedCeilings:{maxRuns:1,maxSeconds:900,maxReportBytes:65536,maxCaptures:0},actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
function rect(r){exactKeys(r,['left','top','right','bottom']);assert(Object.values(r).every(Number.isFinite)&&r.right>r.left&&r.bottom>r.top,'invalid rectangle');}
function target(t,m){exactKeys(t,['rect','focused','focusVisible','hit']);rect(t.rect);
 assert(t.rect.right-t.rect.left>=43.9&&t.rect.bottom-t.rect.top>=43.9,'44 CSS px target');
 assert(t.rect.left>=-1&&t.rect.right<=m.clientWidth+1&&t.rect.top>=-1&&t.rect.bottom<=m.innerHeight+1,'target clipped');
 assert.equal(t.focused,true);assert.equal(t.focusVisible,true);assert.equal(t.hit,true);}
function common(m,p){
 exactKeys(m,['innerWidth','innerHeight','clientWidth','scrollWidth','rootPx','testStatusVisible','networkAttempts','pageErrors','logoCells']);
 assert.equal(m.innerWidth,p.width);assert.equal(m.innerHeight,p.height);
 assert(Number.isInteger(m.clientWidth)&&m.clientWidth>0&&m.clientWidth<=p.width);
 assert(Number.isInteger(m.scrollWidth)&&m.scrollWidth>=m.clientWidth&&m.scrollWidth-m.clientWidth<=1,'horizontal overflow');
 assert(Number.isFinite(m.rootPx)&&Math.abs(m.rootPx-expected(p).rootPx)<=.5,'root text stress');
 assert.equal(m.testStatusVisible,true);assert.equal(m.networkAttempts,0,'unexpected network');assert.equal(m.pageErrors,0);assert.equal(m.logoCells,22);
}
function portal(o,p){
 exactKeys(o,['common','headings','links','disabled','columns','keyboardOrder','destinations','returnPaths','targets','textFits','sharpNavigationCount']);
 common(o.common,p);assert.deepEqual(o.headings,['App-prototyp','Skarp app','Webb-prototyp','Skarp webb']);
 assert.deepEqual(o.links,urls);assert.deepEqual(o.disabled,[{name:'Skarp app',disabled:true,hasHref:false},{name:'Skarp webb',disabled:true,hasHref:false}]);
 assert.equal(o.columns,expected(p).portalColumns);assert.deepEqual(o.keyboardOrder,urls);
 assert.deepEqual(o.destinations,urls);assert.deepEqual(o.returnPaths,['browser-back','visible-local-link']);assert.equal(o.sharpNavigationCount,0);
 assert.equal(o.textFits,true);assert.equal(o.targets.length,2);o.targets.forEach(t=>target(t,o.common));
}
function layout(o,p,variant){
 exactKeys(o,['common','sidebar','navOrder','secondaryOrder','views','navBox','contentBox','mapPanel','flowPanel','historyPanel','webSplit','photoReserveOnlyStart','textFits','focusTargets','returnLink']);
 common(o.common,p);assert.equal(o.sidebar,expected(p).sidebar);
 assert.deepEqual(o.navOrder,nav);assert.deepEqual(o.secondaryOrder,secondary);
 assert.deepEqual(o.views,[...nav,...secondary].map(view=>({view,current:[view],panel:view==='watch'?'watch':view==='inbox'?'inbox-panel':'results'})));
 for(const r of [o.navBox,o.contentBox,o.mapPanel,o.flowPanel,o.historyPanel])rect(r);
 if(o.sidebar)assert(o.navBox.right<=o.contentBox.left+1,'sidebar overlaps content');
 assert.equal(o.webSplit,variant==='web'&&expected(p).webSplit);
 if(o.webSplit){
  assert(o.mapPanel.right<=o.flowPanel.left+1&&Math.abs(o.mapPanel.top-o.flowPanel.top)<=2,'desktop map/flow not side-by-side');
  assert(o.historyPanel.top>=Math.max(o.mapPanel.bottom,o.flowPanel.bottom)-1&&o.historyPanel.left<=o.mapPanel.left+1&&o.historyPanel.right>=o.flowPanel.right-1,'desktop history not full width');
 }
 assert.equal(o.photoReserveOnlyStart,true);assert.equal(o.textFits,true);
 assert.equal(o.focusTargets.length,6);o.focusTargets.forEach(t=>target(t,o.common));
 assert.equal(o.returnLink,variant==='web');
}
function journey(o){
 exactKeys(o,['accountA','searchCount','beforeConfirm','partCount','bufferM','afterConfirm','dayStates','projections','detailOpened','inboxCounts','inboxLabels','notificationOpened','markedRead','logoutCleared','accountB','accountBAreas','accountBInbox','accountBReadyCount','revokedStatus','revokedCount','revokeCleared','networkAttempts','pageErrors']);
 assert.equal(o.accountA,'A');assert.equal(o.searchCount,2);assert.equal(o.beforeConfirm,0);assert.equal(o.partCount,2);assert.equal(o.bufferM,500);assert.equal(o.afterConfirm,1);
 assert.deepEqual(o.dayStates,[{day:'2026-01-03',status:'ready',count:3},{day:'2026-01-01',status:'baseline',count:0},{day:'2026-01-02',status:'unavailable',count:0},{day:'2026-01-03',status:'ready',count:3}]);
 exactKeys(o.projections,['map','feed','history']);for(const key of ['map','feed','history'])assert.deepEqual(sorted(o.projections[key]),sorted(labels));
 assert.equal(o.detailOpened,true);assert.deepEqual(o.inboxCounts,[0,0,3]);assert.deepEqual(sorted(o.inboxLabels),sorted(inboxLabels));
 assert.equal(o.notificationOpened,true);assert.equal(o.markedRead,1);assert.equal(o.logoutCleared,true);
 assert.equal(o.accountB,'B');assert.equal(o.accountBAreas,0);assert.equal(o.accountBInbox,0);assert.equal(o.accountBReadyCount,3);assert.equal(o.revokedStatus,'denied');assert.equal(o.revokedCount,0);assert.equal(o.revokeCleared,true);assert.equal(o.networkAttempts,0);assert.equal(o.pageErrors,0);
}
function validate(row,o){
 const p=profiles.find(x=>x.id===row.profile);assert(p&&plan().some(r=>r.profile===row.profile&&r.test===row.test),'unplanned case');
 if(row.test==='portal')portal(o,p);
 else if(row.test==='app-layout'||row.test==='web-layout')layout(o,p,row.test.split('-')[0]);
 else if(row.test==='app-journey'||row.test==='web-journey')journey(o);
 else if(row.test==='cross-parity'){exactKeys(o,['app','web']);journey(o.app);journey(o.web);assert.deepEqual(o.app,o.web,'normalized semantic parity');}
 else throw Error('unplanned case');
 return true;
}
// Offline rehearsal only. Never converts supplied observations into real-browser evidence.
function rehearse(files,observations){
 preflight(files);assert(Array.isArray(observations)&&observations.length<=plan().length);
 const rows=[];let stopped=false;
 for(const [i,row] of plan().entries()){
  if(stopped||i>=observations.length){rows.push({...row,status:'NOT_RUN'});stopped=true;continue;}
  try{const item=observations[i];exactKeys(item,['profile','test','observation']);assert.equal(item.profile,row.profile);assert.equal(item.test,row.test);validate(row,item.observation);rows.push({...row,status:'MOCK_PASS'});}
  catch{rows.push({...row,status:'MOCK_FAIL'});stopped=true;}
 }
 const counts=Object.fromEntries(['MOCK_PASS','MOCK_FAIL','NOT_RUN'].map(s=>[s,rows.filter(r=>r.status===s).length]));
 return {mode:'MOCK_ONLY',planned:rows.length,counts,rows,actualBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'};
}
module.exports={BASE,MANIFEST_SHA,assets,profiles,plan,expected,loadAssets,verifyAssets,preflight,validate,rehearse};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only; no browser or server launch.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(loadAssets()),null,2));}catch{console.error('HOLD: exact assets unavailable or changed.');process.exitCode=2;}}
}
