'use strict';
// Inert, caller-supplied disposable context(s) only. No runtime acquisition, launch, server, captures or release authority.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const SOURCE_REVISION='d1211d8f1bce7df83c1480a39b48ff3d5345635a';
const BRIDGE_SHA='c33be97c4ea5c6c63a572b784dfd9b21a8aa3298fea61d1163477da6aeb8ebd6';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
assert.equal(hash(fs.readFileSync(path.join(__dirname,'pm035-entry-measurement.cjs'))),BRIDGE_SHA,'bridge drift');
const COLLECTOR_SHA=hash(fs.readFileSync(__filename));
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-entry-measurement.cjs');
const CASES=()=>M.plan().filter(c=>['app-journey','web-journey','cross-parity'].includes(c.test));
const DAYS=Object.freeze(['2026-01-01','2026-01-02','2026-01-03']);
const REQUIRED=['ownerExecutionApproved','exactRevisionReviewed','runtimeProvenanceReviewed','externalNoEgressReviewed','freshDisposableContextReviewed','routeOwnershipReviewed','externalDeadlineReviewed','captureCustodyReviewed'];
const hold=()=>({actualBrowserRuns:null,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'});
const sort=a=>[...a].sort((a,b)=>a<b?-1:a>b?1:0);
function evidenceGate(e){
 assert(e&&e.sourceRevision===SOURCE_REVISION&&e.collectorSha256===COLLECTOR_SHA&&e.bridgeSha256===BRIDGE_SHA&&e.matrixSha256===A.MATRIX_SHA&&e.manifestSha256===M.MANIFEST_SHA,'exact candidate evidence required');
 assert(typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0,'separate approval reference');
 for(const k of REQUIRED)assert.equal(e[k],true,'missing declared external review');
}
function preflight(files){
 A.preflight(files);
 return {sourceRevision:SOURCE_REVISION,collectorSha256:COLLECTOR_SHA,bridgeSha256:BRIDGE_SHA,matrixSha256:A.MATRIX_SHA,manifestSha256:M.MANIFEST_SHA,
  cases:CASES(),planned:CASES().length,plannedContexts:CASES().reduce((n,r)=>n+A.caseSpec(r).contexts.length,0),fullMatrixPlanned:M.plan().length,...hold(),actualBrowserRuns:0};
}
// Serialized page callbacks: only ordinary locator input/activation, no model/event/focus injection.
// A wait is bounded and action-specific; a subsequent independent DOM read verifies its outcome.
function settled(w){
 const get=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s)),txt=s=>get(s)?.textContent.trim();
 if(txt('#error')!=='')return false;
 if(txt('#account')!==(w.account?'Testkonto '+w.account:''))return false;
 if(get('#workspace')?.hidden!==!w.account||get('#login')?.hidden!==!!w.account)return false;
 const active=all('[data-view][aria-current="page"]');
 if(active.length!==1||active[0].getAttribute('data-view')!==w.view||get('#status')?.getAttribute('data-status')!==w.status)return false;
 if(w.day!==undefined&&get('#day')?.value!==w.day)return false;
 if(w.areas!==undefined&&all('#areas li').length!==w.areas)return false;
 if(w.selected!==undefined&&!!get('#active-area')?.value!==w.selected)return false;
 if(w.search!==undefined&&(all('#property-candidates li').length!==w.search||txt('#property-status')!==w.search+' syntetiska kandidater'))return false;
 if(w.preview!==undefined&&(get('#property-preview')?.hidden===w.preview||get('#property-confirm')?.disabled===w.preview))return false;
 if(w.detail!==undefined&&get('#detail')?.hidden===w.detail)return false;
 if(w.inboxNext!==undefined&&txt('#inbox-next')!==w.inboxNext)return false;
 if(w.inboxStatus!==undefined&&txt('#inbox-status')!==w.inboxStatus)return false;
 if(w.inboxCount!==undefined&&all('#inbox-list li').length!==w.inboxCount)return false;
 if(w.marked!==undefined&&all('#inbox-list button[data-inbox-read]').filter(b=>b.disabled&&b.textContent.trim()==='Läst').length!==w.marked)return false;
 return true;
}
function readJourneyDom(){
 const get=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s)),txt=e=>e?.textContent.trim()??null;
 const visible=e=>!!e&&!e.closest('[hidden]')&&e.getClientRects().length>0&&getComputedStyle(e).display!=='none'&&getComputedStyle(e).visibility==='visible'&&getComputedStyle(e).opacity!=='0';
 const children=s=>Array.from(get(s)?.children??[]);
 const buttonRow=b=>({id:b.getAttribute('data-event-id'),text:txt(b),visible:visible(b),enabled:!b.disabled});
 const list=(s,map=false)=>children(s).map(e=>{
  const bs=map?[e]:Array.from(e.querySelectorAll('button'));
  const b=bs[0];return {shape:bs.length===1&&b?.tagName==='BUTTON'&&(map||e.tagName==='LI'&&e.getAttribute('data-event-id')===b.getAttribute('data-event-id')),
   ...(b?buttonRow(b):{id:null,text:null,visible:false,enabled:false})};
 });
 const areas=children('#areas').map(li=>{const b=Array.from(li.querySelectorAll('button'));return {shape:li.tagName==='LI'&&b.length===1,text:txt(b[0]),pressed:b[0]?.getAttribute('aria-pressed'),visible:visible(b[0])};});
 const candidates=children('#property-candidates').map(li=>{const b=Array.from(li.querySelectorAll('button'));return {shape:li.tagName==='LI'&&b.length===1,id:b[0]?.getAttribute('data-property-id'),text:txt(b[0]),visible:visible(b[0]),enabled:!b[0]?.disabled};});
 const opts=Array.from(get('#active-area')?.options??[]).map(o=>({value:o.value,text:txt(o),disabled:o.disabled}));
 const inbox=children('#inbox-list').map(li=>{
  const bs=Array.from(li.querySelectorAll('button')),open=bs[0],read=bs[1];
  return {shape:li.tagName==='LI'&&bs.length===2&&open?.getAttribute('data-inbox-open')==='true'&&read?.getAttribute('data-inbox-read')==='true',
   text:txt(open),visible:visible(open)&&visible(read),openEnabled:!open?.disabled,readText:txt(read),readDisabled:!!read?.disabled};
 });
 const status=get('#status'),detail=get('#detail'),preview=get('#property-preview'),back=get('header .pm035-return');
 return {web:document.body.classList.contains('pm035-web'),width:window.innerWidth,height:window.innerHeight,
  marker:visible(get('header p'))&&/Syntetisk testmiljö · inga riktiga konton, foton eller kartdata/.test(txt(get('header p'))),
  loginVisible:visible(get('#login')),workspaceVisible:visible(get('#workspace')),account:txt(get('#account')),error:txt(get('#error')),
  current:all('[data-view][aria-current="page"]').map(e=>e.getAttribute('data-view')),panes:['watch','results','inbox-panel'].filter(id=>visible(get('#'+id))),
  subpanes:['map-panel','event-panel','history-panel'].filter(id=>visible(get('#'+id))),
  status:status?.getAttribute('data-status'),statusText:txt(status),day:get('#day')?.value,selected:get('#active-area')?.value,options:opts,areas,
  query:get('#property-query')?.value,buffer:get('#property-buffer')?.value,searchStatus:txt(get('#property-status')),candidates,
  previewVisible:visible(preview),previewChildren:children('#property-preview').map(txt),confirmDisabled:get('#property-confirm')?.disabled,
  map:list('#map-grid',true),feed:list('#events'),history:list('#history-list'),inbox,
  emptyTexts:['#map-grid','#events','#history-list','#inbox-list'].map(s=>txt(get(s))),
  detailVisible:visible(detail),detailChildren:children('#detail').map(txt),
  inboxNext:txt(get('#inbox-next')),inboxNextDisabled:get('#inbox-next')?.disabled,inboxStatus:txt(get('#inbox-status')),
  returnLink:visible(back)&&back.getAttribute('href')==='./pm035-entry.html'};
}
function checked(s,p,variant,account,view,status){
 assert.equal(s.web,variant==='web');assert.equal(s.returnLink,variant==='web');assert.equal(s.width,p.width);assert.equal(s.height,p.height);assert(s.marker);assert.equal(s.error,'');
 assert.equal(s.account,account?'Testkonto '+account:'');assert.equal(s.loginVisible,!account);assert.equal(s.workspaceVisible,!!account);
 assert.deepEqual(s.current,[view]);assert.equal(s.status,status);
 assert.deepEqual(s.panes,!account?[]:[view==='watch'?'watch':view==='inbox'?'inbox-panel':'results']);
 assert.deepEqual(s.subpanes,!account?[]:view==='overview'?['map-panel','event-panel','history-panel']:view==='map'?['map-panel']:['feed','history'].includes(view)?['event-panel']:[]);
 // DOM lists and their option list must agree, even when hidden.
 assert(s.areas.every(a=>a.shape&&typeof a.text==='string'&&['true','false'].includes(a.pressed)));
 assert.equal(s.options.length,s.areas.length+1);assert.deepEqual(s.options[0],{value:'',text:'Välj bevakning',disabled:true});
 assert.deepEqual(s.options.slice(1).map(o=>o.text),s.areas.map(a=>a.text));assert(s.options.slice(1).every(o=>o.value&&!o.disabled));
 assert.equal(new Set(s.options.map(o=>o.value)).size,s.options.length);
 const chosen=s.areas.map((a,i)=>a.pressed==='true'?s.options[i+1].value:null).filter(Boolean);
 assert.deepEqual(chosen,s.selected?[s.selected]:[]);
}
function cleared(s,{areas=false,inbox=false,property=false}={}){
 const lists=[s.map,s.feed,s.history,...(inbox?[s.inbox]:[])];assert(lists.every(a=>a.length===0));
 const texts=s.emptyTexts.slice(0,inbox?4:3);assert(texts.every(t=>t===''));
 assert(!s.detailVisible&&s.detailChildren.length===0);
 if(areas)assert(s.areas.length===0&&s.selected==='');
 if(property)assert(s.candidates.length===0&&s.searchStatus===''&&!s.previewVisible&&s.previewChildren.length===0&&s.confirmDisabled);
 return true;
}
function checkedReadyOverview(s){
 assert(s.map.length===s.feed.length&&s.feed.length===s.history.length,'projection counts differ');
 const rows=[s.map,s.feed,s.history];for(const group of rows){
  assert(group.every(b=>b.shape&&b.visible&&b.enabled&&typeof b.id==='string'&&/^[0-9a-f]{64}$/.test(b.id)&&typeof b.text==='string'&&b.text.length<160));
  assert.equal(new Set(group.map(x=>x.id)).size,group.length);
 }
 const flow=new Map(s.feed.map(b=>[b.id,b.text]));
 for(const b of s.history)assert.equal(b.text,flow.get(b.id),'history association differs');
 const map=s.map.map(b=>{assert(b.text.startsWith('● '));const label=b.text.slice(2),flowText=flow.get(b.id);assert(typeof flowText==='string'&&(flowText===label+' · changed'||flowText===label+' · first_seen'),'map event label/id/type mismatch');return flowText;});
 return {map:sort(map),feed:sort(s.feed.map(b=>b.text)),history:sort(s.history.map(b=>b.text))};
}
function detailMatches(s,b,day){
 assert(s.detailVisible&&s.detailChildren.length===3&&typeof b.text==='string');
 const label=b.text.replace(/ · (?:changed|first_seen)$/,'');assert.notEqual(label,b.text);
 assert.equal(s.detailChildren[0],label);assert.equal(s.detailChildren[1],b.id+' · '+day);assert(/^Syntetisk punkt: -?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?$/.test(s.detailChildren[2]));
 return true;
}
function inboxRows(s,areaName,day){
 const suffix=' · '+areaName+' · '+day;
 assert(s.inbox.every(b=>b.shape&&b.visible&&b.openEnabled&&typeof b.text==='string'&&b.text.endsWith(suffix)));
 assert(s.inbox.every(b=>b.readText==='Läst'?b.readDisabled:b.readText==='Markera läst'&&!b.readDisabled));
 const labels=s.inbox.map(b=>b.text.slice(0,-suffix.length));assert.equal(new Set(labels).size,labels.length);
 return labels;
}
async function blank(pair){
 const {context,page}=pair,frame=page.mainFrame();assert(page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'one bound blank page');
 assert.equal(page.url(),'about:blank');assert.deepEqual(page.frames(),[frame]);assert.deepEqual(await context.cookies(),[]);assert.deepEqual(context.serviceWorkers(),[]);return frame;
}
async function runSurface({files,profile,variant,pair}){
 const {context,page}=pair,frame=await blank(pair),url=A.contextSpec(variant).initialURL,media=A.createMediaSession(files,variant),routeHandler=A.makeRouteHandler(media,frame);
 let stage='ATTACH',pageErrors=0,netFailures=0,unexpected=0,navigations=0,closing=false,result=null,receipt=null;
 const onPage=()=>{unexpected++;},onError=()=>{pageErrors++;},onFailed=()=>{netFailures++;},onClose=()=>{if(!closing)unexpected++;};
 const onFrame=f=>{if(f!==frame||f.url()!==url||++navigations!==1)unexpected++;};
 const route=async r=>{try{const out=await routeHandler(r);if(out.decision!=='FULFILLED')netFailures++;}catch{media.fault();netFailures++;}};
 const alive=()=>{assert.equal(pageErrors+netFailures+unexpected,0);assert(context.pages().length===1&&context.pages()[0]===page&&page.frames().length===1&&page.frames()[0]===frame);assert.deepEqual(context.serviceWorkers(),[]);};
 const exactURL=()=>{assert.equal(page.url(),url);assert.equal(navigations,1);alive();};
 const read=async()=>{exactURL();const s=await page.evaluate(readJourneyDom);exactURL();return s;};
 const wait=async w=>{const handle=await page.waitForFunction(settled,w,{timeout:2500,polling:'raf'});await handle.dispose();const s=await read();checked(s,profile,variant,w.account,w.view,w.status);return s;};
 const click=async selector=>{exactURL();await page.locator(selector).click({timeout:2500});exactURL();};
 const nth=async(selector,i)=>{exactURL();await page.locator(selector).nth(i).click({timeout:2500});exactURL();};
 const fill=async(selector,value)=>{exactURL();await page.locator(selector).fill(value,{timeout:2500});exactURL();};
 const nav=async(account,view,status,extra={})=>{await click('button[data-view="'+view+'"]');return wait({account,view,status,...extra});};
 const setup=async account=>{
  stage='LOGIN_'+account;await click('#login-'+account.toLowerCase());let s=await wait({account,view:'watch',status:'choose-area',areas:0,selected:false});
  cleared(s,{areas:true,inbox:true,property:true});const initial=s;
  stage='SEARCH_'+account;await fill('#property-query','TEST 1:1');await click('#property-search');s=await wait({account,view:'watch',status:'choose-area',areas:0,selected:false,search:2});
  assert.equal(s.query,'TEST 1:1');assert(s.candidates.every(x=>x.shape&&x.visible&&x.enabled));
  assert.deepEqual(sort(s.candidates.map(x=>x.id)),['fixture-property-north','fixture-property-south']);
  const searchCount=s.candidates.length,beforeConfirm=s.areas.length,north=s.candidates.findIndex(x=>x.text==='TEST NORR · TEST 1:1 · 2 delområden');assert(north>=0&&s.candidates[north].id==='fixture-property-north');
  assert.equal(s.previewVisible,false);assert(s.confirmDisabled);
  stage='PREVIEW_'+account;await fill('#property-buffer','500');await nth('#property-candidates button',north);s=await wait({account,view:'watch',status:'choose-area',areas:0,selected:false,preview:true});
  assert(s.previewVisible&&!s.confirmDisabled);assert.equal(s.areas.length,beforeConfirm);assert.equal(s.buffer,'500');
  const match=/^(\d+) ursprungliga delområden · (\d+) m testbuffert$/.exec(s.previewChildren[1]);assert(match&&s.previewChildren.length===3&&s.previewChildren[0]==='TEST NORR · TEST 1:1'&&s.previewChildren[2]==='Originalgeometrin bevaras. Närhet är separat från inom/gränspunkt.');
  const partCount=Number(match[1]),bufferM=Number(match[2]);assert.equal(partCount,2);assert.equal(bufferM,500);
  stage='CONFIRM_'+account;await click('#property-confirm');s=await wait({account,view:'watch',status:'ready',areas:1,selected:true,day:DAYS[2]});
  assert.equal(s.areas[0].text,'TEST NORR TEST 1:1 · '+bufferM+' m testbuffert');assert(s.confirmDisabled&&!s.previewVisible&&s.previewChildren.length===0);
  const afterConfirm=s.areas.length,areaName=s.areas[0].text.slice(0,-(' · '+bufferM+' m testbuffert').length);
  stage='OVERVIEW_'+account;s=await nav(account,'overview','ready',{day:DAYS[2],areas:1,selected:true});
  checkedReadyOverview(s);assert.equal(s.feed.length,3);return {initial,s,searchCount,beforeConfirm,partCount,bufferM,afterConfirm,areaName};
 };
 try{
  context.on('page',onPage);page.on('pageerror',onError);page.on('crash',onError);page.on('requestfailed',onFailed);page.on('framenavigated',onFrame);page.on('close',onClose);
  await context.route('**/*',route);page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);
  await page.setViewportSize({width:profile.width,height:profile.height});alive();
  stage='INITIAL';await page.goto(url,{waitUntil:'load',timeout:5000});exactURL();const initial=await wait({account:null,view:'watch',status:'signed-out',areas:0,selected:false});cleared(initial,{areas:true,inbox:true,property:true});
  const a=await setup('A'),accountA=a.initial.account.slice(-1),dayStates=[];
  let s=a.s;dayStates.push({day:s.day,status:s.status,count:s.feed.length});
  for(const [day,status] of [[DAYS[0],'baseline'],[DAYS[1],'unavailable'],[DAYS[2],'ready']]){
   stage='DAY_'+day;exactURL();await page.locator('#day').selectOption(day,{timeout:2500});exactURL();s=await wait({account:'A',view:'overview',status,day,areas:1,selected:true});
   const expectedText={baseline:'Tyst första baslinje – inga händelser',unavailable:'Snapshot inte verifierad – inga resultat visas',ready:'Syntetiska händelser'}[status];assert.equal(s.statusText,expectedText);
   if(status!=='ready')cleared(s);else checkedReadyOverview(s);
   dayStates.push({day:s.day,status:s.status,count:s.feed.length});
  }
  stage='PROJECTIONS';const projections=checkedReadyOverview(s);assert.equal(s.feed.length,3);
  const event=s.feed.find(b=>b.text==='Ändrad yta · inom · changed');assert(event);
  stage='DETAIL';await nth('#events button',s.feed.indexOf(event));s=await wait({account:'A',view:'overview',status:'ready',day:DAYS[2],detail:true});const detailOpened=detailMatches(s,event,DAYS[2]);
  stage='INBOX';s=await nav('A','inbox','inbox',{inboxNext:'Bearbeta '+DAYS[0],inboxCount:0});assert.equal(s.inboxStatus,'Inga testdagar bearbetade · 0 olästa');assert(!s.inboxNextDisabled);
  const inboxCounts=[];
  for(const [i,msg,count] of [[0,'Komplett testdag – inga nya aviseringar · 0 olästa',0],[1,'Partiell testdag – inga nya aviseringar · 0 olästa',0],[2,'Nya testaviseringar · 3 olästa',3]]){
   stage='INBOX_DAY_'+i;await click('#inbox-next');s=await wait({account:'A',view:'inbox',status:'inbox',inboxNext:i===2?'Inga fler testdagar':'Bearbeta '+DAYS[i+1],inboxStatus:msg,inboxCount:count});
   assert.equal(s.inboxNextDisabled,i===2);const labels=inboxRows(s,a.areaName,DAYS[2]);inboxCounts.push(labels.length);
  }
  const inboxLabels=sort(inboxRows(s,a.areaName,DAYS[2]));const notifyIndex=inboxRows(s,a.areaName,DAYS[2]).indexOf('Ändrad yta · inom');assert(notifyIndex>=0);
  stage='NOTIFICATION_OPEN';await nth('#inbox-list button[data-inbox-open]',notifyIndex);s=await wait({account:'A',view:'overview',status:'ready',day:DAYS[2],detail:true});
  checkedReadyOverview(s);const matching=s.feed.find(b=>b.text===event.text);assert(matching&&matching.id===event.id);const notificationOpened=detailMatches(s,matching,DAYS[2]);
  stage='MARK_READ';s=await nav('A','inbox','inbox',{inboxCount:3});const markIndex=inboxRows(s,a.areaName,DAYS[2]).indexOf('Ändrad yta · inom');assert(markIndex>=0&&!s.inbox[markIndex].readDisabled);
  await nth('#inbox-list button[data-inbox-read]',markIndex);s=await wait({account:'A',view:'inbox',status:'inbox',inboxCount:3,marked:1,inboxStatus:'Nya testaviseringar · 2 olästa'});
  const labelsAfter=inboxRows(s,a.areaName,DAYS[2]);assert.deepEqual(sort(labelsAfter),inboxLabels);assert(s.inbox[labelsAfter.indexOf('Ändrad yta · inom')].readDisabled);const markedRead=s.inbox.filter(b=>b.readText==='Läst'&&b.readDisabled).length;
  // Make both projections and prior notification list nonempty again before logout, including a visible detail.
  stage='LOGOUT';s=await nav('A','overview','ready',{day:DAYS[2],inboxCount:3});checkedReadyOverview(s);assert.equal(s.feed.length,3);
  const last=s.feed.find(b=>b.text===event.text);assert(last);await nth('#events button',s.feed.indexOf(last));s=await wait({account:'A',view:'overview',status:'ready',detail:true});detailMatches(s,last,DAYS[2]);
  await click('#logout');s=await wait({account:null,view:'watch',status:'signed-out',areas:0,selected:false});const logoutCleared=cleared(s,{areas:true,inbox:true,property:true});
  const b=await setup('B'),accountB=b.initial.account.slice(-1),accountBAreas=b.initial.areas.length,accountBInbox=b.initial.inbox.length,accountBReadyCount=b.s.feed.length;
  stage='REVOKE';s=b.s;const before=s.feed.find(x=>x.text===event.text);assert(before);
  await nth('#events button',s.feed.indexOf(before));s=await wait({account:'B',view:'overview',status:'ready',detail:true});detailMatches(s,before,DAYS[2]);
  await click('#revoke');s=await wait({account:'B',view:'overview',status:'denied',detail:false,areas:1,selected:true});assert.equal(s.statusText,'Åtkomst nekad');
  const revokedStatus=s.status,revokedCount=s.feed.length,revokeCleared=cleared(s,{inbox:true,property:true});
  stage='OBSERVATION';exactURL();
  const observation={accountA,searchCount:a.searchCount,beforeConfirm:a.beforeConfirm,partCount:a.partCount,bufferM:a.bufferM,afterConfirm:a.afterConfirm,dayStates,projections,detailOpened,inboxCounts,inboxLabels,notificationOpened,markedRead,logoutCleared,accountB,accountBAreas,accountBInbox,accountBReadyCount,revokedStatus,revokedCount,revokeCleared,networkAttempts:netFailures,pageErrors};
  M.validate({profile:profile.id,test:variant+'-journey'},observation);stage='MEDIA_SEAL';receipt=media.close();assert(receipt.complete);
  result={status:'CANDIDATE_OBSERVATION_VALIDATED',observation,media:receipt,...hold()};
 }catch{receipt=media.close();result={status:'HOLD',stage,media:receipt,...hold()};}
 finally{closing=true;try{await context.close();assert.equal(context.pages().length,0);if(result?.status==='CANDIDATE_OBSERVATION_VALIDATED')assert.equal(pageErrors+netFailures+unexpected,0);}catch{result={status:'HOLD',stage:'DISPOSAL',media:receipt,...hold()};}}
 return result;
}
// All declared context pairs are checked before any mutation; fresh, separate contexts for parity.
async function collectJourneyCandidate({files,row,pairs,evidence}){
 preflight(files);evidenceGate(evidence);assert(CASES().some(c=>c.profile===row?.profile&&c.test===row?.test),'journey/parity case only');
 const profile=M.profiles.find(p=>p.id===row.profile),variants=A.caseSpec(row).contexts.map(x=>x.variant);
 assert(Array.isArray(pairs)&&pairs.length===variants.length);assert.equal(new Set(pairs.map(x=>x.context)).size,pairs.length);assert.equal(new Set(pairs.map(x=>x.page)).size,pairs.length);
 const frames=[];for(const [i,pair] of pairs.entries()){assert.equal(pair.variant,variants[i]);frames.push(await blank(pair));}assert.equal(new Set(frames).size,pairs.length);
 const media=[],observed={};let stage='SURFACE',result=null,next=0;
 try{
  for(const [i,pair] of pairs.entries()){
   stage='SURFACE_'+pair.variant;const x=await runSurface({files,profile,variant:pair.variant,pair});next=i+1;media.push({variant:pair.variant,...x.media});
   if(x.status!=='CANDIDATE_OBSERVATION_VALIDATED'){stage+='_'+x.stage;throw Error('surface HOLD');}
   observed[pair.variant]=x.observation;
  }
  stage='PARITY_OR_JOURNEY';const observation=row.test==='cross-parity'?{app:observed.app,web:observed.web}:observed[variants[0]];
  M.validate(row,observation);result={status:'CANDIDATE_OBSERVATION_VALIDATED',profile:row.profile,test:row.test,observation,media,...hold()};
 }catch{result={status:'HOLD',profile:row.profile,test:row.test,stage,media,...hold()};}
 finally{
  // Close not-yet-run, previously reviewed disposable pairs; never run the second after a first failure.
  for(let i=next;i<pairs.length;i++)try{await pairs[i].context.close();assert.equal(pairs[i].context.pages().length,0);}catch{result={status:'HOLD',profile:row.profile,test:row.test,stage:'DISPOSAL_UNUSED',media,...hold()};}
 }
 return result;
}
module.exports={SOURCE_REVISION,COLLECTOR_SHA,BRIDGE_SHA,CASES,evidenceGate,preflight,settled,readJourneyDom,collectJourneyCandidate};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No browser launch or publication.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(M.loadAssets()),null,2));}catch{console.error('HOLD: exact sources unavailable or changed.');process.exitCode=2;}}
}
