'use strict';
// Inert, partial ordinary-status collector. No browser acquisition, network/server or fault injection.
// Not a full status-case observation: pending/fault/repeat actions need separate reviewed seams.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const SOURCE_REVISION='d6fac94ce97c5b8ebc95fa38e654167dfe1315f9';
const BRIDGE_SHA='3bcd7c340d6514356dabfdd85b3d8102359f26dd8ffeeef4e23f94b87350c4be';
const JOURNEY_SHA='202eb40ef2cdbacaaf4401e9d221ca460e1d9cc51846c53e03ec94e400683d2e';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
for(const [file,sha] of [['pm035-status-measurement.cjs',BRIDGE_SHA],['pm035-status-journey-dom.cjs',JOURNEY_SHA]])
 assert.equal(hash(fs.readFileSync(path.join(__dirname,file))),sha,'reviewed dependency drift');
const COLLECTOR_SHA=hash(fs.readFileSync(__filename));
const A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs'),J=require('./pm035-status-journey-dom.cjs');
const CASES=()=>P.plan().filter(c=>['app-status','web-status','status-cross-parity'].includes(c.test)).map(({profile,test})=>({profile,test}));
const REQUIRED=['ownerExecutionApproved','exactRevisionReviewed','runtimeProvenanceReviewed','externalNoEgressReviewed','freshDisposableContextReviewed','routeOwnershipReviewed','externalDeadlineReviewed','captureCustodyReviewed'];
const SCENARIOS=Object.freeze(['radius-session','polygon','property-receipts','paused-through-complete']);
const NOT_RUN=Object.freeze(['controlled-prewrite-and-ack-loss-browser-fault','pending-browser-observation','repeat-complete-day-action']);
const DAYS=Object.freeze(['2026-01-01','2026-01-02','2026-01-03']),MAX_TABS=64;
const hold=()=>({caseStatus:'NOT_RUN',actualBrowserRuns:null,actualStatusFaultBrowserRuns:0,visualAcceptance:false,browserAuthorized:false,publicationAuthorized:false,release:'HOLD'});
const exclusions=()=>NOT_RUN.map(id=>({id,status:'NOT_RUN'}));
const binding=()=>({...A.binding(),collectorSourceRevision:SOURCE_REVISION,collectorSha256:COLLECTOR_SHA,bridgeSha256:BRIDGE_SHA,journeyReaderSha256:JOURNEY_SHA});
function evidenceGate(e,row){
 const spec=A.caseSpec(row),expected={...binding(),caseId:spec.id,contextIds:spec.variants.map(v=>A.contextId(spec,v))};
 assert(e&&typeof e==='object'&&!Array.isArray(e));
 assert.deepEqual(Object.keys(e).sort(),[...Object.keys(expected),'approvalReference',...REQUIRED].sort(),'exact declaration keys');
 for(const [k,v] of Object.entries(expected))assert.deepEqual(e[k],v,'exact candidate evidence required');
 assert(typeof e.approvalReference==='string'&&e.approvalReference.trim().length>0&&e.approvalReference.length<=256);
 for(const k of REQUIRED)assert.equal(e[k],true,'missing declared external review');
}
function preflight(files){
 A.preflight(files);
 return {...binding(),scenarios:[...SCENARIOS],cases:CASES().map(r=>({...r,status:'NOT_RUN',ordinaryCollector:'PARTIAL_CANDIDATE',notRun:exclusions()})),
  planned:CASES().length,plannedContexts:CASES().reduce((n,r)=>n+A.caseSpec(r).variants.length,0),plannedDocuments:64,
  fullMatrixPlanned:P.plan().length,statusFaultBrowserSeamQualified:false,...hold(),actualBrowserRuns:0};
}
// Serialized callback only reads the actual focus/rect/hit/outline. No injected focus, event or model mutation.
function readStatusFocus(){
 const e=document.activeElement,root=document.documentElement;
 if(!e||!['pause','resume'].includes(e.id))return null;
 const r=e.getBoundingClientRect(),s=getComputedStyle(e),hit=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);
 return {control:e.id,clientWidth:root.clientWidth,innerHeight:window.innerHeight,
  rect:{left:r.left,top:r.top,right:r.right,bottom:r.bottom},focused:e===document.activeElement&&!e.disabled,
  focusVisible:e.matches(':focus-visible')&&!['none','hidden'].includes(s.outlineStyle)&&parseFloat(s.outlineWidth)>=2,
  hit:!!hit&&e.contains(hit)};
}
function checkedFocus(x,p,control){
 assert(x&&x.control===control&&x.focused&&x.focusVisible&&x.hit);
 assert(Number.isInteger(x.clientWidth)&&x.clientWidth>0&&x.clientWidth<=p.width&&x.innerHeight===p.height);
 const r=x.rect;assert(Object.values(r).every(Number.isFinite)&&r.right-r.left>=43.9&&r.bottom-r.top>=43.9&&r.left>=-1&&r.right<=x.clientWidth+1&&r.top>=-1&&r.bottom<=x.innerHeight+1);
 return {control:x.control,rect:r,focused:x.focused,focusVisible:x.focusVisible,hit:x.hit};
}
function cleared(s,{inbox=false,property=false}={}){
 assert([s.map,s.feed,s.history,...(inbox?[s.inbox]:[])].every(a=>a.length===0));
 assert(s.emptyTexts.slice(0,inbox?4:3).every(t=>t===''));
 assert(!s.detailVisible&&s.detailChildren.length===0);
 if(property)assert(s.candidates.length===0&&s.searchStatus===''&&!s.previewVisible&&s.previewChildren.length===0&&s.confirmDisabled);
}
function checkedState(s,p,v,w){
 const {account,view,status,name=null,active=null,id,selected=!!name,property=false,feedback=''}=w,watch=!!account&&view==='watch';
 assert.equal(s.web,v==='web');assert.equal(s.returnCount,v==='web'?1:0);assert.equal(s.returnLink,v==='web');assert.equal(s.returnHref,v==='web'?'./pm035-status-entry.html':null);
 assert.equal(s.width,p.width);assert.equal(s.height,p.height);assert(s.marker);assert.equal(s.error,'');
 assert.equal(s.account,account?'Testkonto '+account:'');assert.equal(s.loginVisible,!account);assert.equal(s.workspaceVisible,!!account);
 assert.deepEqual(s.current,[view]);assert.equal(s.status,status);assert.equal(s.day,DAYS[2]);
 assert.deepEqual(s.panes,!account?[]:[view==='watch'?'watch':view==='inbox'?'inbox-panel':'results']);
 assert.deepEqual(s.subpanes,view==='overview'&&account?['map-panel','event-panel','history-panel']:[]);
 // Distinct list and select labels for a property; no hidden foreign area/selection.
 assert.equal(s.areas.length,name?1:0);assert.equal(s.options.length,name?2:1);
 assert.deepEqual(s.options[0],{value:'',text:'Välj bevakning',disabled:true});
 const label=active===true?'Aktiv':'Pausad';
 let observedId=null;
 if(name){
  assert(typeof active==='boolean'&&account);
  const a=s.areas[0],o=s.options[1];assert(a.shape&&typeof o.value==='string'&&/^[AB]:[A-Za-z0-9_-]{1,80}$/.test(o.value)&&o.value.startsWith(account+':'));
  observedId=o.value;if(id!==undefined)assert.equal(observedId,id,'area identity changed');
  assert.deepEqual(a,{shape:true,text:name+(property?' · 500 m testbuffert':'')+' · '+label,pressed:String(selected),visible:watch});
  assert.equal(o.text,name+' · '+label);assert.equal(o.disabled,false);
 }
 assert.equal(s.selected,selected?observedId:'');
 const x=s.statusUi,known=!!name&&selected,on=known&&active===true,off=known&&active===false;
 assert.equal(x.watchText,known?label:'Välj en bevakning');assert.equal(x.watchVisible,watch);assert.equal(x.watchRole,'status');
 assert.equal(x.feedback,feedback);assert.equal(x.feedbackRole,'status');
 const checkControl=(c,text,label,visible,disabled,hidden)=>assert.deepEqual(c,{tag:'BUTTON',text,label,visible,disabled,hidden});
 checkControl(x.pause,'Pausa bevakning',known?'Pausa bevakning: '+name:'Pausa bevakning',watch&&on,!on,!on);
 checkControl(x.resume,'Återaktivera bevakning',known?'Återaktivera bevakning: '+name:'Återaktivera bevakning',watch&&off,!off,!off);
 checkControl(x.refresh,'Uppdatera bevakningar',null,watch,!account,false);
 if(['watch','inbox'].includes(view))cleared(s);
 if(status==='paused'||status==='signed-out'||status==='choose-area')cleared(s);
 if(status==='paused')assert.equal(s.statusText,'Bevakningen är pausad – inga händelser visas');
 if(status==='ready')assert.equal(s.statusText,'Syntetiska händelser');
 return {account,view,status,areaIds:s.options.slice(1).map(o=>o.value),selected:s.selected||null,areaText:s.areas[0]?.text??null,
  optionText:s.options[1]?.text??null,watchStatus:x.watchText,feedback:x.feedback,pause:x.pause,resume:x.resume,refresh:x.refresh,
  detailVisible:s.detailVisible,projectionCount:s.feed.length,inboxCount:s.inbox.length};
}
function readyEvents(s){
 const sort=a=>a.sort((x,y)=>x.id.localeCompare(y.id));
 const flow=a=>{assert.equal(a.length,2);const rows=a.map(b=>{assert(b.shape&&b.visible&&b.enabled&&/^[0-9a-f]{64}$/.test(b.id));
  const m=/^(Ändrad yta|Ny yta) · (changed|first_seen)$/.exec(b.text);assert(m);return {id:b.id,label:m[1],type:m[2]};});
  assert.equal(new Set(rows.map(x=>x.id)).size,2);assert.deepEqual(rows.map(x=>x.label+' · '+x.type).sort(),['Ny yta · first_seen','Ändrad yta · changed'].sort());return sort(rows);};
 const f=flow(s.feed);assert.deepEqual(flow(s.history),f);assert.equal(s.map.length,2);
 const map=s.map.map(b=>{assert(b.shape&&b.visible&&b.enabled);const e=f.find(x=>x.id===b.id);assert(e&&b.text==='● '+e.label);return e;});
 assert.deepEqual(sort(map),f);
 return f;
}
function checkedDetail(s,e){
 assert(s.detailVisible&&s.detailChildren.length===3);
 assert.equal(s.detailChildren[0],e.label);assert.equal(s.detailChildren[1],e.id+' · '+DAYS[2]);
 assert(/^Syntetisk punkt: -?\d+(?:\.\d+)?, -?\d+(?:\.\d+)?$/.test(s.detailChildren[2]));
}
function receiptRows(s,name,count){
 assert.equal(s.inbox.length,count);
 const end=' · '+name+' · '+DAYS[2],rows=s.inbox.map(b=>{
  assert(b.shape&&b.visible&&b.openEnabled&&b.text.endsWith(end));
  const label=b.text.slice(0,-end.length);assert(['Ändrad yta · inom','Avlägsen yta · inom','Ny yta · nära'].includes(label));
  assert(b.readText==='Läst'?b.readDisabled:b.readText==='Markera läst'&&!b.readDisabled);
  return {label,read:b.readDisabled};
 });
 assert.equal(new Set(rows.map(x=>x.label)).size,count);return rows.sort((a,b)=>a.label.localeCompare(b.label));
}
async function blank(pair){
 const {context,page}=pair,frame=page.mainFrame();assert(page.context()===context&&context.pages().length===1&&context.pages()[0]===page,'one bound blank page');
 assert.equal(page.url(),'about:blank');assert.deepEqual(page.frames(),[frame]);assert.deepEqual(await context.cookies(),[]);assert.deepEqual(context.serviceWorkers(),[]);return frame;
}
async function runSurface({files,spec,variant,pair}){
 const {context,page}=pair,frame=await blank(pair),profile=spec.profile,url=P.ORIGIN+'/'+P.DOC[variant];
 const media=P.createMediaSession(files,variant),routeHandler=P.makeRouteHandler(media,frame);
 const navigation=[],documentRequests=[],results=[];let stage='ATTACH',pageErrors=0,netFailures=0,unexpected=0,closing=false,result=null,receipt=null,expectedNav=0;
 const onPage=()=>{unexpected++;},onError=()=>{pageErrors++;},onFailed=()=>{netFailures++;},onClose=()=>{if(!closing)unexpected++;};
 const onFrame=f=>{if(f!==frame||f.url()!==url||navigation.length+1!==expectedNav){unexpected++;return;}navigation.push(f.url());};
 const route=async r=>{try{const req=r.request(),out=await routeHandler(r);if(out.decision!=='FULFILLED')netFailures++;else if(req.resourceType()==='document')documentRequests.push(req.url());}catch{media.fault();netFailures++;}};
 const alive=()=>{assert.equal(pageErrors+netFailures+unexpected,0,'unexpected browser event');assert(context.pages().length===1&&context.pages()[0]===page&&page.frames().length===1&&page.frames()[0]===frame);assert.deepEqual(context.serviceWorkers(),[]);};
 const exactURL=()=>{alive();assert.equal(page.url(),url);assert.equal(navigation.length,expectedNav);assert.deepEqual(documentRequests,Array(expectedNav).fill(url));};
 const click=async selector=>{exactURL();await page.locator(selector).click({timeout:2500});exactURL();};
 const nth=async(selector,i)=>{exactURL();await page.locator(selector).nth(i).click({timeout:2500});exactURL();};
 const fill=async(selector,value)=>{exactURL();await page.locator(selector).fill(value,{timeout:2500});exactURL();};
 const select=async(selector,value)=>{exactURL();await page.locator(selector).selectOption(value,{timeout:2500});exactURL();};
 const read=async()=>{exactURL();const s=await page.evaluate(J.readJourneyDom);exactURL();return s;};
 const wait=async w=>{const want={...w,areas:w.name?1:0,selected:w.selected??!!w.name,day:DAYS[2]};const h=await page.waitForFunction(J.settled,want,{timeout:2500,polling:'raf'});await h.dispose();
  const s=await read();return {s,trace:checkedState(s,profile,variant,want)};};
 const watch=(name,active,id,property=false,feedback='')=>({account:'A',view:'watch',status:name?(active?'ready':'paused'):'choose-area',name,active,id,property,feedback});
 const noArea=(account)=>({account,view:'watch',status:account?'choose-area':'signed-out',selected:false});
 const nav=async(w,view,extra={})=>{await click('button[data-view="'+view+'"]');return wait({...w,view,status:view==='inbox'?'inbox':w.status,feedback:'',...extra});};
 const refreshDoc=async label=>{stage='INITIAL_'+label;alive();assert(expectedNav<SCENARIOS.length);expectedNav++;await page.goto(url,{waitUntil:'load',timeout:5000});exactURL();
  assert.deepEqual(await context.cookies(),[]);const x=await wait(noArea(null));cleared(x.s,{inbox:true,property:true});return x.s.returnHref;};
 const login=async account=>{await click('#login-'+account.toLowerCase());const x=await wait(noArea(account));cleared(x.s,{inbox:true,property:true});return x;};
 const add=async kind=>{await login('A');await fill('#name','Min testskog');await select('#kind',kind);await click('#add');return wait(watch('Min testskog',true));};
 const property=async()=>{await login('A');await fill('#property-query','TEST 1:1');await click('#property-search');let x=await wait({...noArea('A'),search:2});
  assert(x.s.candidates.every(x=>x.shape&&x.visible&&x.enabled));assert.deepEqual(x.s.candidates.map(c=>c.id).sort(),['fixture-property-north','fixture-property-south']);
  const i=x.s.candidates.findIndex(c=>c.id==='fixture-property-north'&&c.text==='TEST NORR · TEST 1:1 · 2 delområden');assert(i>=0&&x.s.confirmDisabled);
  await fill('#property-buffer','500');await nth('#property-candidates button',i);x=await wait({...noArea('A'),preview:true});
  assert.deepEqual(x.s.previewChildren,['TEST NORR · TEST 1:1','2 ursprungliga delområden · 500 m testbuffert','Originalgeometrin bevaras. Närhet är separat från inom/gränspunkt.']);
  assert(x.s.previewVisible&&!x.s.confirmDisabled&&x.s.buffer==='500');await click('#property-confirm');x=await wait(watch('TEST NORR TEST 1:1',true,undefined,true));assert(!x.s.previewVisible&&x.s.confirmDisabled);return x;};
 const keyboardChange=async(control,to,w)=>{
  let x=null;
  for(let i=0;i<MAX_TABS;i++){await page.keyboard.press('Tab');exactURL();const f=await page.evaluate(readStatusFocus);if(f?.control===control){x=checkedFocus(f,profile,control);break;}}
  assert(x,'bounded keyboard traversal failed');await page.keyboard.press('Enter');exactURL();
  const state=await wait({...w,feedback:'Bevakningsstatus bekräftad.'});
  const focus=checkedFocus(await page.evaluate(readStatusFocus),profile,to);return {state,focus,before:x};
 };
 const clickChange=async(control,w)=>{await click('#'+control);return wait({...w,feedback:'Bevakningsstatus bekräftad.'});};
 async function lifecycle(kind,withSession){
  stage='ADD_'+kind;const a=await add(kind),id=a.trace.selected;
  let w=watch('Min testskog',true,id),active=a.trace;
  stage='ACTIVE_'+kind;let o=await nav(w,'overview'),events=readyEvents(o.s);
  const target=events[0],i=o.s.feed.findIndex(b=>b.id===target.id);await nth('#events button',i);
  o=await wait({...w,view:'overview',detail:true});assert.deepEqual(readyEvents(o.s),events);checkedDetail(o.s,target);
  const activeOverview=o.trace;
  stage='PAUSE_'+kind;await nav(w,'watch');w=watch('Min testskog',false,id);const paused=await keyboardChange('pause','resume',w);
  o=await nav(w,'overview');cleared(o.s);const pausedOverview=o.trace;
  stage='RENAME_'+kind;await nav(w,'watch');await fill('#name','Nytt namn');await click('#rename');w=watch('Nytt namn',false,id);
  const renamed=await wait(w);o=await nav(w,'overview');cleared(o.s);const renamedOverview=o.trace;
  stage='RESUME_'+kind;await nav(w,'watch');w=watch('Nytt namn',true,id);const resumed=await keyboardChange('resume','pause',w);
  o=await nav(w,'overview');assert.deepEqual(readyEvents(o.s),events);assert(!o.s.detailVisible&&o.s.detailChildren.length===0);const resumedOverview=o.trace;
  let sessions=null;
  if(withSession){
   stage='SESSION_PAUSE';await nav(w,'watch');w=watch('Nytt namn',false,id);await clickChange('pause',w);
   stage='SESSION_LOGOUT';await click('#logout');const out=await wait(noArea(null));cleared(out.s,{inbox:true,property:true});
   stage='SESSION_B';const b=await login('B');await click('#logout');const bOut=await wait(noArea(null));cleared(bOut.s,{inbox:true,property:true});
   stage='SESSION_A_RETURN';await click('#login-a');const again=await wait({...w,status:'choose-area',selected:false});cleared(again.s,{inbox:true,property:true});
   sessions={signedOut:out.trace,otherAccount:b.trace,sameAccountRelogin:again.trace};
  }
  return {kind,areaId:id,events,active:{watch:active,overview:activeOverview},paused:{watch:paused.state.trace,overview:pausedOverview},
   renamed:{watch:renamed.trace,overview:renamedOverview},resumed:{watch:resumed.state.trace,overview:resumedOverview},
   focus:[paused.before,paused.focus,resumed.before,resumed.focus],sessions};
 }
 async function process(w,index,count){
  const messages=['Komplett testdag – inga nya aviseringar · 0 olästa','Partiell testdag – inga nya aviseringar · 0 olästa',count?'Nya testaviseringar · '+count+' olästa':'Komplett testdag – inga nya aviseringar · 0 olästa'];
  await click('#inbox-next');const x=await wait({...w,view:'inbox',status:'inbox',feedback:'',inboxNext:index===2?'Inga fler testdagar':'Bearbeta '+DAYS[index+1],inboxStatus:messages[index],inboxCount:count});
  assert.equal(x.s.inboxNextDisabled,index===2);return x;
 }
 async function receiptJourney(){
  stage='PROPERTY';const a=await property(),id=a.trace.selected,name='TEST NORR TEST 1:1';let w=watch(name,true,id,true);
  stage='RECEIPTS_DAYS';let x=await nav(w,'inbox',{inboxNext:'Bearbeta '+DAYS[0],inboxCount:0});assert(!x.s.inboxNextDisabled);
  const initialDays=[];for(const [i,n] of [[0,0],[1,0],[2,3]]){x=await process(w,i,n);initialDays.push(receiptRows(x.s,name,n).length);}
  stage='RECEIPTS_READ';const mark=x.s.inbox.findIndex(r=>r.text.startsWith('Ändrad yta · inom · '));assert(mark>=0);await nth('#inbox-list button[data-inbox-read]',mark);
  x=await wait({...w,view:'inbox',status:'inbox',inboxCount:3,marked:1,inboxStatus:'Nya testaviseringar · 2 olästa'});const prior=receiptRows(x.s,name,3);
  assert.deepEqual(prior.filter(r=>r.read).map(r=>r.label),['Ändrad yta · inom']);
  stage='RECEIPTS_PAUSE';await nav(w,'watch');w=watch(name,false,id,true);await clickChange('pause',w);
  x=await nav(w,'inbox',{inboxCount:0});const whilePaused=receiptRows(x.s,name,0);assert(x.s.inboxNextDisabled);
  stage='RECEIPTS_RESUME';await nav(w,'watch');w=watch(name,true,id,true);await clickChange('resume',w);
  x=await nav(w,'inbox',{inboxCount:3,marked:1});const afterResume=receiptRows(x.s,name,3);assert.deepEqual(afterResume,prior);assert(x.s.inboxNextDisabled);
  // Real UI does not permit repeating a completed day. Observe the disabled control and unchanged rows on revisit.
  stage='RECEIPTS_REVISIT';await nav(w,'watch');x=await nav(w,'inbox',{inboxCount:3,marked:1});assert(x.s.inboxNextDisabled&&x.s.inboxNext==='Inga fler testdagar');
  const revisit=receiptRows(x.s,name,3);assert.deepEqual(revisit,prior);
  return {areaId:id,initialDays,beforePause:prior,whilePaused,afterResume,revisit,repeatButtonDisabled:x.s.inboxNextDisabled,repeatCompleteDay:'NOT_RUN'};
 }
 async function noBackfill(){
  stage='NO_BACKFILL_ADD';const a=await add('radius'),id=a.trace.selected,name='Min testskog';let w=watch(name,true,id);
  stage='NO_BACKFILL_BASELINE';await nav(w,'inbox',{inboxNext:'Bearbeta '+DAYS[0]});let x=await process(w,0,0);receiptRows(x.s,name,0);
  stage='NO_BACKFILL_PAUSE';await nav(w,'watch');w=watch(name,false,id);await clickChange('pause',w);
  await nav(w,'inbox',{inboxNext:'Bearbeta '+DAYS[1]});x=await process(w,1,0);receiptRows(x.s,name,0);
  stage='NO_BACKFILL_COMPLETE';x=await process(w,2,0);const pausedThroughCompleteDay=receiptRows(x.s,name,0);
  stage='NO_BACKFILL_RESUME';await nav(w,'watch');w=watch(name,true,id);await clickChange('resume',w);
  x=await nav(w,'inbox',{inboxCount:0});assert(x.s.inboxNextDisabled&&x.s.inboxNext==='Inga fler testdagar');const afterReactivation=receiptRows(x.s,name,0);
  return {areaId:id,pausedThroughCompleteDay,afterReactivation,repeatButtonDisabled:x.s.inboxNextDisabled,repeatCompleteDay:'NOT_RUN'};
 }
 try{
  context.on('page',onPage);context.on('serviceworker',onPage);page.on('frameattached',onPage);page.on('framedetached',onPage);page.on('download',onPage);page.on('pageerror',onError);page.on('crash',onError);page.on('requestfailed',onFailed);page.on('framenavigated',onFrame);page.on('close',onClose);
  await context.route('**/*',route);page.setDefaultTimeout(2500);page.setDefaultNavigationTimeout(5000);await page.setViewportSize({width:profile.width,height:profile.height});alive();
  const href=await refreshDoc(SCENARIOS[0]);results.push(await lifecycle('radius',true));
  assert.equal(await refreshDoc(SCENARIOS[1]),href);results.push(await lifecycle('polygon',false));
  assert.equal(await refreshDoc(SCENARIOS[2]),href);const receipts=await receiptJourney();
  assert.equal(await refreshDoc(SCENARIOS[3]),href);const backfill=await noBackfill();
  stage='OBSERVATION';exactURL();assert.equal(expectedNav,4);assert.deepEqual(await context.cookies(),[]);
  const surface={contextId:A.contextId(spec,variant),variant,initialURL:url,returnHref:href,observedNavigation:[...navigation]};
  assert.deepEqual(surface,A.surfaceBinding(spec,variant));
  stage='MEDIA_SEAL';receipt=media.close();assert(receipt.complete);
  result={status:'ORDINARY_CANDIDATE_VALIDATED',surface,ordinary:{width:profile.width,height:profile.height,lifecycles:results,receipts,backfill,networkAttempts:netFailures,pageErrors},media:receipt,...hold()};
 }catch{receipt=media.close();result={status:'HOLD',stage,media:receipt,...hold()};}
 finally{closing=true;try{await context.close();assert.equal(context.pages().length,0);if(result?.status==='ORDINARY_CANDIDATE_VALIDATED')assert.equal(pageErrors+netFailures+unexpected,0);}catch{result={status:'HOLD',stage:'DISPOSAL',media:receipt,...hold()};}}
 return result;
}
// Rectangles can legitimately differ across layouts. Each is independently checked; compare ordinary semantics.
function semantic(o){return {...o,lifecycles:o.lifecycles.map(l=>({...l,focus:l.focus.map(({rect,...f})=>f)}))};}
async function collectStatusCandidate({files,row,pairs,evidence}){
 preflight(files);assert(CASES().some(c=>c.profile===row?.profile&&c.test===row?.test),'status case only');evidenceGate(evidence,row);
 const spec=A.caseSpec(row),variants=spec.variants;assert(Array.isArray(pairs)&&pairs.length===variants.length);
 assert.equal(new Set(pairs.map(p=>p.context)).size,pairs.length);assert.equal(new Set(pairs.map(p=>p.page)).size,pairs.length);
 const frames=[];for(const [i,pair] of pairs.entries()){assert.equal(pair.variant,variants[i]);frames.push(await blank(pair));}assert.equal(new Set(frames).size,pairs.length);
 const media=[],surfaces=[],ordinary={};let stage='SURFACE',result=null,next=0;
 try{
  for(const [i,pair] of pairs.entries()){
   stage='SURFACE_'+pair.variant;const x=await runSurface({files,spec,variant:pair.variant,pair});next=i+1;media.push({variant:pair.variant,...x.media});
   if(x.status!=='ORDINARY_CANDIDATE_VALIDATED'){stage+='_'+x.stage;throw Error('surface HOLD');}
   surfaces.push(x.surface);ordinary[pair.variant]=x.ordinary;
  }
  stage='PARITY';if(row.test==='status-cross-parity')assert.deepEqual(semantic(ordinary.app),semantic(ordinary.web),'ordinary status semantic parity');
  // Do not call full validateObservation with fabricated fault or pending receipts. This is a separate partial schema.
  result={status:'PARTIAL_CANDIDATE_OBSERVATION_VALIDATED',profile:row.profile,test:row.test,surfaces,ordinary,notRun:exclusions(),statusFaultBrowserSeamQualified:false,media,...hold()};
 }catch{result={status:'HOLD',profile:row.profile,test:row.test,stage,notRun:exclusions(),media,...hold()};}
 finally{for(let i=next;i<pairs.length;i++)try{await pairs[i].context.close();assert.equal(pairs[i].context.pages().length,0);}catch{result={status:'HOLD',profile:row.profile,test:row.test,stage:'DISPOSAL_UNUSED',notRun:exclusions(),media,...hold()};}}
 return result;
}
module.exports={SOURCE_REVISION,COLLECTOR_SHA,BRIDGE_SHA,JOURNEY_SHA,CASES,SCENARIOS,NOT_RUN,MAX_TABS,binding,evidenceGate,preflight,readStatusFocus,checkedState,collectStatusCandidate};
if(require.main===module){
 if(process.argv.length!==3||process.argv[2]!=='--preflight'){console.error('HOLD: --preflight only. No browser launch or publication.');process.exitCode=2;}
 else{try{console.log(JSON.stringify(preflight(P.loadAssets()),null,2));}catch{console.error('HOLD: exact sources unavailable or changed.');process.exitCode=2;}}
}
