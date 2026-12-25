'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),{EventEmitter}=require('node:events'),child=require('node:child_process'),path=require('node:path');
const M=require('./pm035-entry-acceptance.cjs'),A=require('./pm035-status-measurement.cjs'),P=require('./pm035-status-portal.cjs'),D=require('./pm035-status-journey-dom.cjs');
const files=P.loadAssets(),days=['2026-01-01','2026-01-02','2026-01-03'];
const profileFor=row=>M.profiles.find(p=>p.id===row.profile),appRow=D.CASES().find(r=>r.test==='app-journey'),parityRow=D.CASES().find(r=>r.test==='cross-parity');
const evidence=(row=appRow)=>{const spec=A.caseSpec(row);return {...A.binding(),collectorSourceRevision:D.SOURCE_REVISION,collectorSha256:D.COLLECTOR_SHA,bridgeSha256:D.BRIDGE_SHA,caseId:spec.id,contextIds:spec.variants.map(v=>A.contextId(spec,v)),
 approvalReference:'FAKE-V3-JOURNEY-ONLY',ownerExecutionApproved:true,exactRevisionReviewed:true,runtimeProvenanceReviewed:true,externalNoEgressReviewed:true,freshDisposableContextReviewed:true,routeOwnershipReviewed:true,externalDeadlineReviewed:true,captureCustodyReviewed:true};};
function el(tagName='DIV',text='',opts={}){
 const e={tagName,textContent:text,hidden:!!opts.hidden,disabled:!!opts.disabled,value:opts.value??'',children:opts.children??[],
  getAttribute:k=>opts.attrs?.[k]??null,getClientRects:()=>opts.hidden?[]:[{}],closest:s=>s==='[hidden]'&&opts.hidden?e:null,
  querySelectorAll:s=>s==='button'?e.children.filter(x=>x.tagName==='BUTTON'):[],computed:{display:opts.hidden?'none':'block',visibility:'visible',opacity:'1'},...opts};
 if(e.children.length&&text==='')e.textContent=e.children.map(x=>x.textContent).join('');return e;
}
// Explicit fictional DOM renderer built from the actual in-memory fixture model, not from matrix answers.
// This is NOT a DOM/browser runtime and does not execute pm035-status-ui.mjs; the exact reader/wait functions are executed in VM.
function fakeDom(state,opts={}){
 const s=state.modelState,account=s.account,view=s.view,status=s.status,selected=s.selected,day=s.day,phase=state.phase;
 const watchHidden=!account||view!=='watch',resultHidden=!account||['watch','inbox'].includes(view),inboxHidden=!account||view!=='inbox';
 const mapHidden=resultHidden||!['overview','map'].includes(view),flowHidden=resultHidden||view==='map',histHidden=resultHidden||view!=='overview';
 const areaState=a=>a.enabled===true?'Aktiv':a.enabled===false?'Pausad':'Status okänd';
 const areaText=a=>a.name+(a.property?' · '+a.property.bufferM+' m testbuffert':'')+' · '+(opts.staleAreaLabel?'Pausad':areaState(a));
 const areas=s.areas.map(a=>el('LI','',{children:[el('BUTTON',areaText(a),{hidden:watchHidden,attrs:{'aria-pressed':String(a.id===selected)}})]}));
 const options=[el('OPTION','Välj bevakning',{disabled:true}),...s.areas.map(a=>el('OPTION',a.name+' · '+(opts.staleOption?'Pausad':areaState(a)),{value:opts.foreignOption&&account==='B'?'A:'+a.id.slice(2):opts.changedId&&phase==='DAY'?a.id+'-changed':opts.alternateId?a.id+'-other':a.id}))];
 const search=s.propertySearch,preview=s.propertyPreview;
 let candidates=(search?.candidates??[]).map(c=>el('LI','',{children:[el('BUTTON',c.municipality+' · '+c.designation+' · '+c.partCount+' delområden',{hidden:watchHidden,attrs:{'data-property-id':c.id}})]}));
 if(opts.missingCandidate&&phase==='SEARCH')candidates=candidates.slice(0,1);
 const previewChildren=preview?[el('STRONG',preview.municipality+' · '+preview.designation),el('P',(opts.badParts?1:preview.partCount)+' ursprungliga delområden · '+preview.bufferM+' m testbuffert'),el('P','Originalgeometrin bevaras. Närhet är separat från inom/gränspunkt.')]:[];
 const confirmed=!!preview&&state.query.trim().toUpperCase().replace(/ +/g,' ')===search?.query&&state.buffer!==''&&Number(state.buffer)===preview.bufferM;
 const makeEvent=(e,hidden,map=false)=>el('BUTTON',map?'● '+e.label:e.label+' · '+e.type,{hidden,attrs:{'data-event-id':e.eventId}});
 const makeList=(items,hidden)=>items.map(e=>el('LI','',{attrs:{'data-event-id':e.eventId},children:[makeEvent(e,hidden)]}));
 let map=['overview','map'].includes(view)?s.map.map(e=>makeEvent(e,mapHidden,true)):[],feed=makeList(view==='history'?s.history:['overview','feed'].includes(view)?s.feed:[],flowHidden),history=makeList(view==='overview'?s.history:[],histHidden);
 if(opts.badMapId&&view==='overview'&&map.length)map[0].getAttribute=k=>k==='data-event-id'?'f'.repeat(64):null;
 if(opts.wrongLabel&&view==='overview'&&map.length)map[0].textContent='● fel';
 if(opts.wrongHistory&&view==='overview'&&history.length)history[0].children[0].textContent='Fel · changed';
 if(opts.partialLeak&&status==='unavailable')feed=[el('LI','',{children:[el('BUTTON','stale')]})];
 if(opts.revokeLeak&&status==='denied')map=[el('BUTTON','stale')];
 if(opts.logoutLeak&&!account&&phase==='LOGOUT')history=[el('LI','',{children:[el('BUTTON','stale')]})];
 const detail=s.detail?[el('STRONG',opts.badDetail?'Fel':s.detail.label),el('P',s.detail.eventId+' · '+s.detail.day),el('P','Syntetisk punkt: '+s.detail.coordinates.join(', '))]:[];
 const inbox=(s.inbox??[]).map(r=>el('LI','',{children:[
  el('BUTTON',r.label+' · '+(s.areas.find(x=>x.id===r.areaId)?.name??'Testbevakning')+' · '+(opts.badInboxDate?'2026-01-02':r.day),{hidden:inboxHidden,attrs:{'data-inbox-open':'true'}}),
  el('BUTTON',r.read?'Läst':'Markera läst',{hidden:inboxHidden,disabled:r.read,attrs:{'data-inbox-read':'true'}})]}));
 if(opts.bLeak&&account==='B'&&phase==='LOGIN')inbox.push(el('LI','stale'));
 const selectedArea=s.areas.find(a=>a.id===selected),known=selectedArea&&typeof selectedArea.enabled==='boolean';
 const ns=s.inboxState,msgs={idle:'Inga testdagar bearbetade',partial:'Partiell testdag – inga nya aviseringar',complete:'Komplett testdag – inga nya aviseringar',new:'Nya testaviseringar',denied:'Åtkomst nekad'};
 const texts={baseline:'Tyst första baslinje – inga händelser',unavailable:'Snapshot inte verifierad – inga resultat visas',denied:'Åtkomst nekad',empty:'Inga matchande syntetiska händelser',ready:'Syntetiska händelser','choose-area':'Välj en bevakning'};
 const current=[el('BUTTON',view,{attrs:{'data-view':view}})];
 const ones={'#error':el('P',opts.error&&phase==='SEARCH'?'Fel':''),'#account':el('STRONG',account?'Testkonto '+account:''),
  '#status':el('P',texts[status]??'Inte inloggad',{attrs:{'data-status':status}}),'#day':el('SELECT','',{value:day}),
  '#login':el('SECTION','',{hidden:!!account}),'#workspace':el('SECTION','',{hidden:!account}),
  '#watch':el('SECTION','',{hidden:watchHidden}),'#results':el('SECTION','',{hidden:resultHidden}),'#inbox-panel':el('SECTION','',{hidden:inboxHidden}),
  '#map-panel':el('DIV','',{hidden:mapHidden}),'#event-panel':el('DIV','',{hidden:flowHidden}),'#history-panel':el('DIV','',{hidden:histHidden}),
  '#active-area':el('SELECT','',{value:opts.changedId&&phase==='DAY'&&selected?selected+'-changed':opts.alternateId&&selected?selected+'-other':selected??'',options}),'#areas':el('UL','',{children:areas}),
  '#property-query':el('INPUT','',{value:state.query}),'#property-buffer':el('INPUT','',{value:state.buffer}),
  '#property-status':el('P',search?.status==='ok'?search.candidates.length+' syntetiska kandidater':''),
  '#property-candidates':el('UL','',{children:candidates}),'#property-preview':el('DIV','',{hidden:!preview||watchHidden,children:previewChildren}),
  // hidden property is owned by ui.mjs, not the ancestor: wait only examines preview.hidden while in watch.
  '#property-confirm':el('BUTTON','',{disabled:!confirmed}),'#map-grid':el('DIV','',{children:map}),'#events':el('UL','',{children:feed}),
  '#history-list':el('UL','',{children:history}),'#detail':el('DIV','',{hidden:!s.detail||resultHidden,children:detail}),
  '#inbox-list':el('UL','',{children:inbox}),'#inbox-next':el('BUTTON',ns?.nextDay?'Bearbeta '+ns.nextDay:'Inga fler testdagar',{disabled:status==='unavailable'||!ns?.nextDay}),
  '#inbox-status':el('P',status==='unavailable'?'Kunde inte verifiera testaviseringar':(msgs[ns?.status]??'')+(ns?.status==='denied'?'':' · '+(s.inbox??[]).filter(x=>!x.read).length+' olästa')),
  '#watch-status':el('P',opts.badWatchStatus&&selectedArea?'Pausad':selectedArea?areaState(selectedArea):'Välj en bevakning',{hidden:watchHidden,attrs:{role:opts.badRole?'note':'status'}}),
  '#watch-feedback':el('P',opts.badFeedback&&selectedArea?'Status kunde inte bekräftas. Uppdatera bevakningarna.':'',{hidden:watchHidden,attrs:{role:'status'}}),
  '#pause':el('BUTTON','Pausa bevakning',{hidden:!known||selectedArea.enabled!==true,disabled:opts.badPause&&selectedArea?true:!known||selectedArea.enabled!==true||status==='denied',attrs:{'aria-label':selectedArea?'Pausa bevakning: '+selectedArea.name:'Pausa bevakning'}}),
  '#resume':el('BUTTON','Återaktivera bevakning',{hidden:!known||selectedArea.enabled!==false,disabled:!known||selectedArea.enabled!==false||status==='denied',attrs:{'aria-label':selectedArea?'Återaktivera bevakning: '+selectedArea.name:'Återaktivera bevakning'}}),
  '#refresh-areas':el('BUTTON','Uppdatera bevakningar',{disabled:!account}),
  'header p':el('P',opts.badMarker?'Fel':'Statusprov · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata'),
  'header .pm035-return':state.variant==='web'?el('A','Till ingångssidan',{attrs:{href:opts.oldReturn?'./pm035-entry.html':'./pm035-status-entry.html'}}):null};
 // Model hidden flag and ancestor visibility are independent; the exact reader checks both.
 for(const id of ['#pause','#resume','#refresh-areas']){const e=ones[id];const ownClosest=e.closest;e.closest=q=>q==='[hidden]'&&watchHidden?{}:ownClosest(q);}
 const lists={'header .pm035-return':ones['header .pm035-return']?[ones['header .pm035-return']]:[],'[data-view][aria-current="page"]':current,'#areas li':areas,'#property-candidates li':candidates,'#inbox-list li':inbox,'#inbox-list button[data-inbox-read]':inbox.map(x=>x.children[1]).filter(Boolean)};
 return {document:{body:{classList:{contains:c=>c==='pm035-web'&&state.variant==='web'}},querySelector:s=>ones[s]??null,querySelectorAll:s=>lists[s]??[]},
  window:{innerWidth:state.width,innerHeight:state.height},getComputedStyle:e=>e.computed};
}
function execute(fn,arg,state,opts){
 const out=vm.runInNewContext('('+fn.toString()+')(arg)',{...fakeDom(state,opts),arg});return out===undefined?undefined:JSON.parse(JSON.stringify(out));
}
async function fakeBrowser(profile,variant,opts={}){
 const {createStatusWorkspace}=await import('../browser/customer-journey/pm035-status-workspace.mjs'),model=createStatusWorkspace();
 const state={url:'about:blank',width:profile.width,height:profile.height,variant,query:'TEST 1:1',buffer:'0',modelState:await model.state(),phase:'INITIAL'};
 const calls=[],ctx=new EventEmitter(),page=new EventEmitter();let closed=false,routeFn=null;
 const frame={url:()=>state.url};
 ctx.pages=()=>closed?[]:opts.extraPage?[page,{}]:[page];ctx.cookies=async()=>opts.cookies||opts.lateCookie&&state.phase==='REVOKE'?[{}]:[];ctx.serviceWorkers=()=>opts.worker?[{}]:[];
 ctx.route=async(pattern,h)=>{assert.equal(pattern,'**/*');assert.equal(routeFn,null);calls.push('route');routeFn=h;};
 ctx.close=async()=>{calls.push('close');if(opts.disposeFailure)throw Error('fake');closed=true;page.emit('close');};
 page.context=()=>ctx;page.frames=()=>opts.frameEscape?[frame,{}]:[frame];page.mainFrame=()=>frame;page.url=()=>state.url;
 page.setDefaultTimeout=()=>{};page.setDefaultNavigationTimeout=()=>{};page.setViewportSize=async p=>{calls.push('viewport');state.width=p.width;state.height=p.height;};
 page.goto=async url=>{
  assert(routeFn);calls.push('nav');state.url=url;const spec=P.contextSpec(files,variant);assert.equal(url,spec.initialURL);
  for(const a of [...spec.allowed].sort((a,b)=>Number(b.url===spec.initialURL)-Number(a.url===spec.initialURL))){
   if(opts.missingResource&&a===spec.allowed.at(-1))continue;
   const req={url:()=>opts.network&&a.url===spec.initialURL?'https://outside.invalid/secret':a.url,method:()=> 'GET',resourceType:()=>a.resourceType,frame:()=>frame,redirectedFrom:()=>null,postData:()=>null,allHeaders:async()=>({})};
   await routeFn({request:()=>req,fulfill:async x=>{assert.equal(x.status,200);assert.deepEqual(x.body,files.get(a.path));},abort:async()=>{calls.push('abort');page.emit('requestfailed');}});
  }
  page.emit('framenavigated',frame);if(opts.pageError)page.emit('pageerror',Error('fake'));if(opts.transientWorker)ctx.emit('serviceworker',{});if(opts.transientFrame)page.emit('frameattached',{});if(opts.download)page.emit('download',{});
 };
 page.evaluate=async(fn,arg)=>execute(fn,arg,state,opts);
 page.waitForFunction=async(fn,arg,settings)=>{assert.equal(settings.timeout,2500);assert(execute(fn,arg,state,opts),'fictional wait not settled');return {dispose:async()=>{}};};
 const change=async(name,...args)=>{state.modelState=await model[name](...args);};
 async function click(sel,i){
  calls.push('click:'+sel+(i===undefined?'':':'+i));let s=state.modelState;
  if(sel==='#login-a'||sel==='#login-b'){state.phase='LOGIN';await change('login',opts.wrongAccount?'B':sel.at(-1).toUpperCase());}
  else if(sel==='#property-search'){state.phase='SEARCH';await change('searchProperty',state.query);}
  else if(sel==='#property-candidates button'){state.phase='PREVIEW';await change('previewProperty',s.propertySearch.candidates[i].id,Number(state.buffer));}
  else if(sel==='#property-confirm'){state.phase='CONFIRM';if(opts.skipConfirm)return;await change('confirmProperty',s.propertyPreview.id,Number(state.buffer));}
  else if(sel.startsWith('button[data-view=')){state.phase='NAV';const v=/^button\[data-view="([a-z]+)"\]$/.exec(sel)[1];await change('navigate',v);}
  else if(sel==='#events button'){state.phase='DETAIL';await change('openDetail',s.feed[i].eventId);}
  else if(sel==='#inbox-next'){state.phase='INBOX_DAY';await change('processInboxDay',s.inboxState.nextDay);}
  else if(sel==='#inbox-list button[data-inbox-open]'){state.phase='NOTIFICATION_OPEN';if(opts.noNotificationOpen)return;await change('openNotification',s.inbox[i].id);}
  else if(sel==='#inbox-list button[data-inbox-read]'){state.phase='MARK_READ';if(opts.noRead)return;await change('markNotificationRead',s.inbox[i].id);}
  else if(sel==='#logout'){state.phase='LOGOUT';await change('logout');}
  else if(sel==='#revoke'){state.phase='REVOKE';if(opts.noRevoke)return;await change('revoke');}
  else throw Error('unexpected selector '+sel);
  if(opts.repeatNavigation&&state.phase==='SEARCH')page.emit('framenavigated',frame);
  if(opts.extraDocument&&state.phase==='SEARCH'){
   const req={url:()=>state.url,method:()=> 'GET',resourceType:()=> 'document',frame:()=>frame,redirectedFrom:()=>null,postData:()=>null,allHeaders:async()=>({})};
   await routeFn({request:()=>req,fulfill:async()=>{},abort:async()=>page.emit('requestfailed')});}

 }
 page.locator=sel=>({click:async()=>click(sel),nth:i=>({click:async()=>click(sel,i)}),fill:async v=>{calls.push('fill:'+sel);if(sel==='#property-query')state.query=v;else if(sel==='#property-buffer')state.buffer=v;else throw Error('unexpected fill');},selectOption:async v=>{assert.equal(sel,'#day');calls.push('day:'+v);state.phase='DAY';await change('chooseDay',v);}});
 return {variant,context:ctx,page,calls,state};
}
async function run(row=appRow,opts={},e=evidence(row)){
 const variants=A.caseSpec(row).variants;const pairs=await Promise.all(variants.map(v=>fakeBrowser(profileFor(row),v,opts[v]??opts)));
 return {pairs,result:await D.collectJourneyCandidate({files,row,pairs,evidence:e})};
}
test('exact twelve case rows, 8 single surfaces and 4 pairs; 16 contexts, no authorization',()=>{
 const p=D.preflight(files);assert.equal(p.planned,12);assert.equal(p.plannedContexts,16);assert.equal(p.fullMatrixPlanned,45);assert.equal(p.cases.filter(r=>r.test==='cross-parity').length,4);assert.equal(p.actualBrowserRuns,0);assert.equal(p.release,'HOLD');
});
test('all twelve fictional journeys via real in-memory fixture state and serialized DOM functions, independent parity contexts',async()=>{
 for(const row of D.CASES()){
  const {pairs,result}=await run(row);assert.equal(result.status,'CANDIDATE_OBSERVATION_VALIDATED',JSON.stringify(result));assert.equal(result.actualBrowserRuns,null);assert.equal(result.release,'HOLD');assert.equal(result.visualAcceptance,false);assert.equal(result.publicationAuthorized,false);assert.equal(result.browserAuthorized,false);
  assert(A.validateObservation(row,result.observation));assert.equal(result.media.length,pairs.length);assert(result.media.every(x=>x.complete));
  for(const p of pairs){assert.equal(p.calls[0],'route');assert.equal(p.calls.at(-1),'close');assert.equal(p.calls.filter(x=>x==='click:#property-confirm').length,2);assert.equal(p.calls.filter(x=>x==='click:#inbox-next').length,3);assert.equal(p.calls.filter(x=>x==='click:#logout').length,1);assert.equal(p.calls.filter(x=>x==='click:#revoke').length,1);}
  if(row.test==='cross-parity'){assert.deepEqual(result.observation.data.app,result.observation.data.web);assert.deepEqual(result.statusJourney.app,result.statusJourney.web);}
  for(const [i,p] of pairs.entries()){const surface=result.observation.surfaces[i],spec=A.caseSpec(row);assert.deepEqual(surface,{contextId:A.contextId(spec,p.variant),variant:p.variant,initialURL:P.ORIGIN+'/'+P.DOC[p.variant],returnHref:p.variant==='web'?'./pm035-status-entry.html':null,observedNavigation:[P.ORIGIN+'/'+P.DOC[p.variant]]});
   const trace=result.statusJourney[p.variant],active=trace.find(x=>x.selected&&x.account==='A'&&x.view==='watch');
   assert.equal(active.areaText,'TEST NORR TEST 1:1 · 500 m testbuffert · Aktiv');assert.equal(active.optionText,'TEST NORR TEST 1:1 · Aktiv');assert(active.pauseVisible&&!active.pauseDisabled&&!active.resumeVisible&&active.resumeDisabled);
   assert(trace.some(x=>x.account==='B'&&x.status==='denied'&&x.pauseDisabled));}
 }
});
test('wrong gate, missing case, or mismatched context variants fail before mutation',async()=>{
 for(const mutate of [e=>e.ownerExecutionApproved=false,e=>e.collectorSourceRevision='bad',e=>e.collectorSha256='bad',e=>e.matrixSha256='bad',e=>e.portalRevision='bad',e=>e.manifestSha256='bad',e=>e.caseId='bad',e=>e.contextIds=['bad'],e=>e.extra=true,e=>e.externalNoEgressReviewed=false,e=>e.approvalReference='']){
  const e=evidence();mutate(e);const p=await fakeBrowser(profileFor(appRow),'app');await assert.rejects(D.collectJourneyCandidate({files,row:appRow,pairs:[p],evidence:e}));assert.deepEqual(p.calls,[]);
 }
 const p=await fakeBrowser(profileFor(appRow),'web');await assert.rejects(D.collectJourneyCandidate({files,row:appRow,pairs:[p],evidence:evidence()}));assert.deepEqual(p.calls,[]);
 await assert.rejects(D.collectJourneyCandidate({files,row:{...appRow,test:'portal'},pairs:[p],evidence:evidence()}));
});
test('context exclusivity: cookies, worker, extra page/frame and shared/swapped parity pairs fail before starting either',async()=>{
 for(const opts of [{cookies:true},{worker:true},{extraPage:true},{frameEscape:true}]){
  const a=await fakeBrowser(profileFor(parityRow),'app'),b=await fakeBrowser(profileFor(parityRow),'web',opts);
  await assert.rejects(D.collectJourneyCandidate({files,row:parityRow,pairs:[a,b],evidence:evidence(parityRow)}));assert.deepEqual(a.calls,[]);assert.deepEqual(b.calls,[]);
 }
 const a=await fakeBrowser(profileFor(parityRow),'app'),b=await fakeBrowser(profileFor(parityRow),'web');
 for(const pairs of [[a,a],[b,a],[a]])await assert.rejects(D.collectJourneyCandidate({files,row:parityRow,pairs,evidence:evidence(parityRow)}));assert.deepEqual(a.calls,[]);assert.deepEqual(b.calls,[]);
});
test('account, candidate count, preview parts, confirmation and error markers are observed',async()=>{
 for(const [opts,stage] of [[{wrongAccount:true},'LOGIN_A'],[{missingCandidate:true},'SEARCH_A'],[{badParts:true},'PREVIEW_A'],[{skipConfirm:true},'CONFIRM_A'],[{error:true},'SEARCH_A'],[{badMarker:true},'INITIAL']]){
  const {pairs,result}=await run(appRow,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'SURFACE_app_'+stage);assert(!Object.hasOwn(result,'observation'));assert.equal(pairs[0].calls.at(-1),'close');
 }
});
test('map/flow/history associations and partial snapshot stale data fail closed',async()=>{
 for(const opts of [{badMapId:true},{wrongLabel:true},{wrongHistory:true}]){
  const {result}=await run(appRow,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'SURFACE_app_OVERVIEW_A');
 }
 const {result}=await run(appRow,{partialLeak:true});assert.equal(result.stage,'SURFACE_app_DAY_2026-01-02');assert.equal(result.status,'HOLD');
});
test('detail pointer matching, inbox receipt metadata, notification open and marked status are real observations',async()=>{
 for(const [opts,stage] of [[{badDetail:true},'DETAIL'],[{badInboxDate:true},'INBOX_DAY_2'],[{noNotificationOpen:true},'NOTIFICATION_OPEN'],[{noRead:true},'MARK_READ']]){
  const {result}=await run(appRow,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'SURFACE_app_'+stage);
 }
});
test('logout, second account isolation, and revoke must clear DOM content including hidden data',async()=>{
 for(const [opts,stage] of [[{logoutLeak:true},'LOGOUT'],[{bLeak:true},'LOGIN_B'],[{noRevoke:true},'REVOKE'],[{revokeLeak:true},'REVOKE']]){
  const {result}=await run(appRow,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'SURFACE_app_'+stage);
 }
});
test('network/page errors, repeated document navigation, missing asset and failed disposal are terminal',async()=>{
 for(const [opts,stage] of [[{network:true},'INITIAL'],[{pageError:true},'INITIAL'],[{repeatNavigation:true},'SEARCH_A'],[{missingResource:true},'MEDIA_SEAL'],[{disposeFailure:true},'DISPOSAL']]){
  const {result}=await run(appRow,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'SURFACE_app_'+stage);assert(!Object.hasOwn(result,'observation'));assert(!JSON.stringify(result).includes('outside.invalid'));
 }
});
test('parity failure does not run second context and closes unused; second failure never emits partial parity',async()=>{
 const first=await run(parityRow,{app:{badMarker:true},web:{}});assert.equal(first.result.status,'HOLD');assert.equal(first.result.stage,'SURFACE_app_INITIAL');assert.deepEqual(first.pairs[1].calls,['close']);assert(!Object.hasOwn(first.result,'observation'));
 const second=await run(parityRow,{app:{},web:{badDetail:true}});assert.equal(second.result.status,'HOLD');assert.equal(second.result.stage,'SURFACE_web_DETAIL');assert(!Object.hasOwn(second.result,'observation'));assert.equal(second.pairs[0].calls.at(-1),'close');assert.equal(second.pairs[1].calls.at(-1),'close');
 const dispose=await run(parityRow,{app:{badMarker:true},web:{disposeFailure:true}});assert.equal(dispose.result.stage,'DISPOSAL_UNUSED');assert.equal(dispose.result.status,'HOLD');
});
test('V3 area button vs option, selected owner, roles and active controls reject mismatches',async()=>{
 for(const [opts,stage] of [[{staleAreaLabel:true},'CONFIRM_A'],[{staleOption:true},'CONFIRM_A'],[{badWatchStatus:true},'CONFIRM_A'],[{badRole:true},'INITIAL'],[{badFeedback:true},'CONFIRM_A'],[{badPause:true},'CONFIRM_A'],[{changedId:true},'DAY_2026-01-01'],[{foreignOption:true},'CONFIRM_B']]){
  const {result}=await run(appRow,opts);assert.equal(result.status,'HOLD',JSON.stringify(opts));assert.equal(result.stage,'SURFACE_app_'+stage);assert(!Object.hasOwn(result,'observation'));
 }
});
test('V3 exact route binding, transient worker/frame/download, duplicate document and late cookies are rejected',async()=>{
 const web=D.CASES().find(x=>x.test==='web-journey');
 const old=await run(web,{oldReturn:true});assert.equal(old.result.stage,'SURFACE_web_INITIAL');
 for(const [opts,stage] of [[{transientWorker:true},'INITIAL'],[{transientFrame:true},'INITIAL'],[{download:true},'INITIAL'],[{extraDocument:true},'OBSERVATION'],[{lateCookie:true},'OBSERVATION']]){
  const {result}=await run(appRow,opts);assert.equal(result.status,'HOLD');assert.equal(result.stage,'SURFACE_app_'+stage);assert(!Object.hasOwn(result,'observation'));
 }
});
test('valid individual surface diagnostics with different selection identities fail cross parity',async()=>{
 const {pairs,result}=await run(parityRow,{app:{},web:{alternateId:true}});
 assert.equal(result.status,'HOLD');assert.equal(result.stage,'PARITY_OR_JOURNEY');assert(!Object.hasOwn(result,'observation'));assert(!Object.hasOwn(result,'statusJourney'));
 assert(pairs.every(p=>p.calls.at(-1)==='close'));
});
test('CLI preflight only; launch/serve/run/capture rejected',()=>{
 const script=path.join(__dirname,'pm035-status-journey-dom.cjs'),run=a=>child.spawnSync(process.execPath,[script,a],{encoding:'utf8'});
 const pre=run('--preflight');assert.equal(pre.status,0);assert.equal(JSON.parse(pre.stdout).planned,12);
 for(const a of ['--browser','--run','--serve','--capture']){const r=run(a);assert.equal(r.status,2);assert.match(r.stderr,/HOLD/);}
});
